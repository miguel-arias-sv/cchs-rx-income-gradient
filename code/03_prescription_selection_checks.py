#!/usr/bin/env python3
"""
CCHS 2022 PUMF: checks for Prof. Chen's proposal feedback (Nov 2026).

Q2 "Does the sample contain only patients with prescriptions? How are people without prescriptions treated?"
  - Counts: adults 18+, ten provinces, by PCN_05 (had a prescription in past 12 months) and PCNDGCRA.
  - Share of adults with a prescription, by national income quintile (is "having a prescription" related to income?).
  - Alternative coding: people without a prescription coded 0 (denominator = all adults), by quintile,
    compared with the main coding (people without a prescription excluded).
All estimates weighted by WTS_M; SEs from 1,000 bootstrap weights (same rule as the 2026-10-10 run).

Usage
  python code/03_prescription_selection_checks.py --main data/cchs_2022_pumf_v1.dta --bsw data/bsw_stata.zip --out results/earlier_checks
"""
import argparse
import os
import tempfile
import zipfile

import numpy as np
import pandas as pd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", required=True)
    ap.add_argument("--bsw", required=True)
    ap.add_argument("--out", default=".")
    a = ap.parse_args()
    log = []

    def p(m=""):
        print(m)
        log.append(str(m))

    df = pd.read_stata(a.main, convert_categoricals=False)
    df.columns = [c.lower() for c in df.columns]
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(a.bsw) as z:
            name = [n for n in z.namelist() if n.lower().endswith(".dta")][0]
            z.extract(name, tmp)
        bsw = pd.read_stata(os.path.join(tmp, name), convert_categoricals=False)
    bsw.columns = [c.lower() if c.lower() in ("adm_rno", "fwgt") else c for c in bsw.columns]
    bsw = bsw.set_index("adm_rno")
    rep = [c for c in bsw.columns if c.upper().startswith("BSW")]
    assert len(rep) == 1000

    ad = df[(df["dhhgage"] >= 2) & (df["geogprv"] < 60)].copy()
    p(f"Adults 18+, ten provinces: {len(ad)}")
    p("PCN_05 (had a prescription, 12 mo): " + str(ad["pcn_05"].value_counts().sort_index().to_dict()))
    p("PCNDGCRA (1 = CRNA, 2 = no, 6 = valid skip, 9 = not stated): "
      + str(ad["pcndgcra"].value_counts().sort_index().to_dict()))
    p("Cross-tab PCN_05 x PCNDGCRA:\n" + pd.crosstab(ad["pcn_05"], ad["pcndgcra"]).to_string())

    W = np.column_stack([ad["wts_m"].to_numpy(np.float64),
                         bsw.loc[ad["adm_rno"].values, rep].to_numpy(np.float64)])
    f = lambda c: np.asarray(c, dtype=np.float64)
    q = ad["incdgrca"].to_numpy()
    pcn = ad["pcn_05"].to_numpy()
    y = ad["pcndgcra"].to_numpy()
    valid_pcn = f(np.isin(pcn, [1, 2]))          # answered the prescription question
    has_rx = f(pcn == 1)
    crna = f(y == 1)

    rows, reps = [], {}

    def add(group, stat, num, den, n_num, n_den):
        th = (num @ W) / (den @ W)
        reps[(group, stat)] = th
        se = np.sqrt(np.mean((th[1:] - th[0]) ** 2))
        rows.append(dict(group=group, statistic=stat, value=100 * th[0], se=100 * se,
                         n_den=int(n_den), n_num=int(n_num)))

    groups = {f"Q{k}": f(q == k) for k in range(1, 6)}
    groups["All"] = np.ones(len(ad))
    for g, m in groups.items():
        add(g, "has_prescription", m * has_rx, m * valid_pcn, (m * has_rx).sum(), (m * valid_pcn).sum())
        add(g, "crna_among_rx_holders", m * crna, m * has_rx, (m * crna).sum(), (m * has_rx).sum())
        add(g, "crna_no_rx_coded_0", m * crna, m * valid_pcn, (m * crna).sum(), (m * valid_pcn).sum())
    for st in ["has_prescription", "crna_among_rx_holders", "crna_no_rx_coded_0"]:
        d = reps[("Q1", st)] - reps[("Q5", st)]
        rows.append(dict(group="Q1-Q5 (pp)", statistic=st, value=100 * d[0],
                         se=100 * np.sqrt(np.mean((d[1:] - d[0]) ** 2)), n_den=np.nan, n_num=np.nan))
        r = reps[("Q1", st)] / reps[("Q5", st)]
        rows.append(dict(group="Q1/Q5 (ratio)", statistic=st, value=r[0],
                         se=np.sqrt(np.mean((r[1:] - r[0]) ** 2)), n_den=np.nan, n_num=np.nan))

    out = pd.DataFrame(rows)
    out["ci95_low"] = out["value"] - 1.96 * out["se"]
    out["ci95_high"] = out["value"] + 1.96 * out["se"]
    out["release_flag"] = np.where(out["n_num"].isna() | (out["n_num"] >= 30), "OK", "<30 cases")
    out.to_csv(os.path.join(a.out, "feedback_checks.csv"), index=False, float_format="%.4f")
    wide = out[out.group.isin(list(groups))].pivot(index="statistic", columns="group", values="value")
    p("\n" + wide[["Q1", "Q2", "Q3", "Q4", "Q5", "All"]].round(1).to_string())
    p("\n" + out[out.group.str.contains("Q1")].round(2).to_string())
    with open(os.path.join(a.out, "run_log.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(log))


if __name__ == "__main__":
    main()
