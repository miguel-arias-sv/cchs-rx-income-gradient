#!/usr/bin/env python3
"""
CCHS 2022 PUMF: summary statistics by national income quintile for the Nov 26 presentation.

Sample: adults 18+ with a prescription in the past 12 months (PCNDGCRA in {1, 2}), ten provinces.
All estimates weighted by WTS_M; standard errors from the 1,000 bootstrap weights (BSW1-BSW1000),
same variance rule as the 2026-10-10 run: var = mean_b (theta_b - theta_hat)^2.
Each percentage is computed among respondents with a valid answer to that variable.
Release rule (CCHS 2022 User Guide 10.4): flag any cell with fewer than 30 unweighted respondents
having the characteristic.

Outputs (aggregates only, no microdata):
  table_by_quintile.csv   long format: group, statistic, value, se, ci95, n_den, n_num, flag
  table_by_quintile.md    the slide table, formatted
  fig_insurance_channel.png
  run_log.txt

Usage
  python code/02_descriptives_by_quintile.py --main data/cchs_2022_pumf_v1.dta --bsw data/bsw_stata.zip --out results/earlier_checks
"""
import argparse
import os
import tempfile
import zipfile

import numpy as np
import pandas as pd

LOG = []


def log(m=""):
    print(m)
    LOG.append(str(m))


def load_bsw(path, tmp):
    with zipfile.ZipFile(path) as z:
        name = [n for n in z.namelist() if n.lower().endswith(".dta")][0]
        z.extract(name, tmp)
    return pd.read_stata(os.path.join(tmp, name), convert_categoricals=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", required=True)
    ap.add_argument("--bsw", required=True)
    ap.add_argument("--out", default=".")
    a = ap.parse_args()

    df = pd.read_stata(a.main, convert_categoricals=False)
    df.columns = [c.lower() for c in df.columns]
    log(f"Main file: {df.shape}")

    with tempfile.TemporaryDirectory() as tmp:
        bsw = load_bsw(a.bsw, tmp)
    bsw.columns = [c.lower() if c.lower() in ("adm_rno", "fwgt") else c for c in bsw.columns]
    bsw = bsw.set_index("adm_rno")
    rep = [c for c in bsw.columns if c.upper().startswith("BSW")]
    log(f"Replicates: {len(rep)}")
    assert len(rep) == 1000

    # ---- sample: adults 18+ with a prescription, provinces ----
    s = df[df["pcndgcra"].isin([1, 2]) & (df["dhhgage"] >= 2) & (df["geogprv"] < 60)].copy()
    log(f"Sample (18+, Rx, provinces): {len(s)}  cases: {(s['pcndgcra'] == 1).sum()}")
    W = np.column_stack([s["wts_m"].to_numpy(np.float64),
                         bsw.loc[s["adm_rno"].values, rep].to_numpy(np.float64)])
    log(f"Weight matrix: {W.shape}")

    def ind(cond):
        return np.asarray(cond, dtype=np.float64)

    y = ind(s["pcndgcra"] == 1)
    q = s["incdgrca"].to_numpy()
    ins = s["inp_05"].to_numpy()

    # statistic name -> (numerator indicator, denominator indicator) within a group
    def stats_for(g):
        """g = 0/1 indicator for the group."""
        v_ins = np.isin(ins, [1, 2])
        e = s["eddvh3"].to_numpy()
        r = s["rhc_05"].to_numpy()
        im = s["sdcdgimm"].to_numpy()
        vm = s["sdcdvfla"].to_numpy()
        d = s["ccc_05"].to_numpy()
        bp = s["ccc_80"].to_numpy()
        return {
            "nonadherence": (g * y, g),
            "no_drug_insurance": (g * ind(ins == 2), g * ind(v_ins)),
            "nonadherence_if_insured": (g * y * ind(ins == 1), g * ind(ins == 1)),
            "nonadherence_if_uninsured": (g * y * ind(ins == 2), g * ind(ins == 2)),
            "age_65_plus": (g * ind(s["dhhgage"] == 5), g),
            "female": (g * ind(s["dhh_sex"] == 2), g),
            "hh_postsecondary": (g * ind(e == 3), g * ind(np.isin(e, [1, 2, 3]))),
            "diabetes": (g * ind(d == 1), g * ind(np.isin(d, [1, 2]))),
            "high_blood_pressure": (g * ind(bp == 1), g * ind(np.isin(bp, [1, 2]))),
            "immigrant": (g * ind(im == 2), g * ind(np.isin(im, [1, 2]))),
            "visible_minority": (g * ind(vm == 1), g * ind(np.isin(vm, [1, 2]))),
            "no_regular_provider": (g * ind(r == 5), g * ind(np.isin(r, [1, 2, 3, 4, 5]))),
        }

    groups = {f"Q{k}": ind(q == k) for k in range(1, 6)}
    groups["All"] = np.ones(len(s))
    rows, reps = [], {}
    for gname, g in groups.items():
        st = stats_for(g)
        # population represented (weighted count of the group)
        pop = g @ W
        rows.append(dict(group=gname, statistic="population_thousands", value=pop[0] / 1000,
                         se=np.sqrt(np.mean((pop[1:] - pop[0]) ** 2)) / 1000,
                         n_den=int(g.sum()), n_num=int(g.sum())))
        for name, (num, den) in st.items():
            th = (num @ W) / (den @ W)
            reps[(gname, name)] = th
            se = np.sqrt(np.mean((th[1:] - th[0]) ** 2))
            rows.append(dict(group=gname, statistic=name, value=100 * th[0], se=100 * se,
                             n_den=int(den.sum()), n_num=int(num.sum())))
    # Q1 - Q5 gaps in percentage points
    for name in ["nonadherence", "no_drug_insurance", "nonadherence_if_insured", "nonadherence_if_uninsured"]:
        d = reps[("Q1", name)] - reps[("Q5", name)]
        rows.append(dict(group="Q1-Q5 (pp)", statistic=name, value=100 * d[0],
                         se=100 * np.sqrt(np.mean((d[1:] - d[0]) ** 2)), n_den=np.nan, n_num=np.nan))
    # insurance gap within each quintile (uninsured - insured), pp
    for gname in groups:
        d = reps[(gname, "nonadherence_if_uninsured")] - reps[(gname, "nonadherence_if_insured")]
        rows.append(dict(group=gname, statistic="insurance_gap_pp", value=100 * d[0],
                         se=100 * np.sqrt(np.mean((d[1:] - d[0]) ** 2)), n_den=np.nan, n_num=np.nan))

    out = pd.DataFrame(rows)
    out["ci95_low"] = out["value"] - 1.96 * out["se"]
    out["ci95_high"] = out["value"] + 1.96 * out["se"]
    out["release_flag"] = np.where(out["n_num"].isna() | (out["n_num"] >= 30), "OK", "<30 cases")
    out.to_csv(os.path.join(a.out, "table_by_quintile.csv"), index=False, float_format="%.4f")
    log(f"Flags: {(out['release_flag'] != 'OK').sum()} cells below 30 cases")
    log(f"Missing income quintile in sample: {int((~np.isin(q, [1, 2, 3, 4, 5])).sum())}")

    # ---- slide table (markdown) ----
    order = ["population_thousands", "nonadherence", "no_drug_insurance", "nonadherence_if_insured",
             "nonadherence_if_uninsured", "age_65_plus", "female", "hh_postsecondary", "diabetes",
             "high_blood_pressure", "immigrant", "visible_minority", "no_regular_provider"]
    wide = out[out["group"].isin(list(groups))].pivot(index="statistic", columns="group", values="value")
    wide = wide.loc[order, ["Q1", "Q2", "Q3", "Q4", "Q5", "All"]]
    nrow = {g: int(groups[g].sum()) for g in groups}
    with open(os.path.join(a.out, "table_by_quintile.md"), "w", encoding="utf-8") as f:
        f.write("| Statistic | " + " | ".join(wide.columns) + " |\n|---|" + "---:|" * 6 + "\n")
        f.write("| n (unweighted) | " + " | ".join(f"{nrow[g]:,}" for g in wide.columns) + " |\n")
        for st, r in wide.iterrows():
            fmt = (lambda v: f"{v:,.0f}") if st == "population_thousands" else (lambda v: f"{v:.1f}")
            f.write(f"| {st} | " + " | ".join(fmt(v) for v in r.values) + " |\n")
    log(wide.round(1).to_string())

    # ---- figure (for the paper; the deck uses native PowerPoint charts) ----
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    g5 = ["Q1", "Q2", "Q3", "Q4", "Q5"]
    get = lambda gname, st: out[(out.group == gname) & (out.statistic == st)].iloc[0]
    fig, ax = plt.subplots(1, 2, figsize=(10, 4), gridspec_kw={"width_ratios": [1, 1.4]})
    x = np.arange(5)
    v = [get(g, "no_drug_insurance") for g in g5]
    ax[0].bar(x, [r.value for r in v], yerr=[1.96 * r.se for r in v], color="#B5553C", capsize=4)
    ax[0].set_title("A. No prescription drug insurance (%)", loc="left", fontsize=11)
    for b, (i, r) in zip(x, enumerate(v)):
        ax[0].text(b, r.value + 1.96 * r.se + 0.8, f"{r.value:.1f}", ha="center", fontsize=9)
    for k, (st, col, lab) in enumerate([("nonadherence_if_insured", "#2E5E6E", "Insured"),
                                        ("nonadherence_if_uninsured", "#B5553C", "Uninsured")]):
        v = [get(g, st) for g in g5]
        ax[1].bar(x + (k - 0.5) * 0.38, [r.value for r in v], width=0.38, color=col, label=lab,
                  yerr=[1.96 * r.se for r in v], capsize=3)
    ax[1].set_title("B. Cost-related non-adherence by insurance (%)", loc="left", fontsize=11)
    ax[1].legend(frameon=False)
    for a_ in ax:
        a_.set_xticks(x, ["Q1\n(lowest)", "Q2", "Q3", "Q4", "Q5\n(highest)"])
        a_.spines[["top", "right"]].set_visible(False)
        a_.grid(axis="y", alpha=0.3)
    fig.text(0.01, 0.01, "Adults 18+ with a prescription, ten provinces. CCHS 2022 PUMF, weighted; "
             "95% CIs from 1,000 bootstrap weights.", fontsize=8, color="#555555")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(os.path.join(a.out, "fig_insurance_channel.png"), dpi=200)

    with open(os.path.join(a.out, "run_log.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(LOG))


if __name__ == "__main__":
    main()
