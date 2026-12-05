#!/usr/bin/env python3
"""
CCHS 2022 PUMF: checks after Prof. Chen's presentation feedback (2026-11-26).

A. Heckman feasibility. A selection model needs an "exclusion restriction": a variable Z that changes the chance
   of HAVING a prescription but has no direct effect on cost-related non-adherence (CRNA). The 2022 PUMF has no
   GP/specialist visit counts (Zhang & Laporte used those with the 2015 file). Candidates tested here:
     Z1 = has a regular health care provider (RHC_05 = 1-4 vs 5)
     Z2 = had a seasonal flu vaccine, 12 mo (FLU_05)
   Two weighted linear probability models with the same controls (income quintile, no drug insurance, age group,
   sex, province, diabetes, high blood pressure, mood disorder):
     (S) selection:  has_rx on controls + Z1 + Z2      (adults 18+; Z must matter here)
     (O) outcome:    CRNA   on controls + Z1 + Z2      (Rx holders; Z must NOT matter here)
   A Z that clearly moves the outcome is not a credible exclusion restriction. (A zero in (O) would not prove
   validity either; this is only a falsification check.)

B. Insurance and income. Who is uninsured, by income quintile, split by age (<65 / 65+) and, for 18-64, by
   working status; plus the "don't know" share of the insurance question by quintile.

Weights WTS_M; SEs from the 1,000 bootstrap weights (same rule as earlier runs).

Usage
  python code/04_heckman_and_insurance_checks.py --main data/cchs_2022_pumf_v1.dta --bsw data/bsw_stata.zip --out results/earlier_checks
"""
import argparse
import os
import tempfile
import zipfile

import numpy as np
import pandas as pd


def load(a):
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
    return df, bsw, rep


def wls_boot(X, y, W):
    """Weighted LS for the main weight (col 0) and every bootstrap weight; returns (beta, se)."""
    betas = np.empty((W.shape[1], X.shape[1]))
    for b in range(W.shape[1]):
        w = W[:, b]
        Xw = X * w[:, None]
        betas[b] = np.linalg.solve(Xw.T @ X, Xw.T @ y)
    se = np.sqrt(np.mean((betas[1:] - betas[0]) ** 2, axis=0))
    return betas[0], se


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

    df, bsw, rep = load(a)
    ad = df[(df["dhhgage"] >= 2) & (df["geogprv"] < 60)].copy()
    p(f"Adults 18+, ten provinces: {len(ad)}")

    # ---------- variables ----------
    ad["has_rx"] = np.where(ad["pcn_05"] == 1, 1.0, np.where(ad["pcn_05"] == 2, 0.0, np.nan))
    ad["crna"] = np.where(ad["pcndgcra"] == 1, 1.0, np.where(ad["pcndgcra"] == 2, 0.0, np.nan))
    ad["noins"] = np.where(ad["inp_05"] == 2, 1.0, np.where(ad["inp_05"] == 1, 0.0, np.nan))  # DK / NS -> missing
    ad["z_regprov"] = np.where(ad["rhc_05"].isin([1, 2, 3, 4]), 1.0, np.where(ad["rhc_05"] == 5, 0.0, np.nan))
    ad["z_flu"] = np.where(ad["flu_05"] == 1, 1.0, np.where(ad["flu_05"] == 2, 0.0, np.nan))
    for c, v in [("diab", "ccc_05"), ("hbp", "ccc_80"), ("mood", "ccc_135")]:
        ad[c] = np.where(ad[v] == 1, 1.0, np.where(ad[v] == 2, 0.0, np.nan))
    ad["q"] = ad["incdgrca"].where(ad["incdgrca"].between(1, 5))
    ad["female"] = (ad["dhh_sex"] == 2).astype(float)

    def design(d):
        parts = [pd.Series(1.0, index=d.index, name="const")]
        parts += [(d["q"] == k).astype(float).rename(f"Q{k}") for k in range(1, 5)]  # Q5 = base
        parts += [d["noins"].rename("NoIns")]
        parts += [(d["dhhgage"] == k).astype(float).rename(f"age{k}") for k in (3, 4, 5)]  # 18-34 base
        parts += [d["female"].rename("female")]
        provs = sorted(d["geogprv"].unique())
        parts += [(d["geogprv"] == g).astype(float).rename(f"prov{int(g)}") for g in provs[1:]]
        parts += [d[c].rename(c) for c in ("diab", "hbp", "mood", "z_regprov", "z_flu")]
        return pd.concat(parts, axis=1)

    need = ["q", "noins", "z_regprov", "z_flu", "diab", "hbp", "mood"]
    rows = []
    show = ["Q1", "Q2", "Q3", "Q4", "NoIns", "z_regprov", "z_flu"]

    for label, ycol, sub in [
        ("S: has a prescription (adults 18+)", "has_rx", ad),
        ("O: cost-related non-adherence (Rx holders)", "crna", ad[ad["has_rx"] == 1]),
    ]:
        d = sub.dropna(subset=need + [ycol])
        X = design(d)
        W = np.column_stack([d["wts_m"].to_numpy(np.float64),
                             bsw.loc[d["adm_rno"].values, rep].to_numpy(np.float64)])
        beta, se = wls_boot(X.to_numpy(np.float64), d[ycol].to_numpy(np.float64), W)
        p("")
        p(f"{label}: n = {len(d)} (dropped {len(sub) - len(d)} with missing values)")
        p(f"  {'term':<12}{'coef (pp)':>11}{'SE (pp)':>10}{'t':>8}")
        for name in show:
            i = list(X.columns).index(name)
            p(f"  {name:<12}{100 * beta[i]:>11.2f}{100 * se[i]:>10.2f}{beta[i] / se[i]:>8.1f}")
            rows.append(dict(model=label, term=name, coef_pp=100 * beta[i], se_pp=100 * se[i],
                             t=beta[i] / se[i], n=len(d)))
        del W

    # ---------- B. insurance and income ----------
    p("")
    p("B. Share WITHOUT drug insurance (INP_05 = No), % (bootstrap SE), adults 18+ answering yes/no")
    d = ad.dropna(subset=["q", "noins"])
    W = np.column_stack([d["wts_m"].to_numpy(np.float64),
                         bsw.loc[d["adm_rno"].values, rep].to_numpy(np.float64)])
    old = (d["dhhgage"] == 5).to_numpy(float)
    work = (d["lbfdgwss"] == 1).to_numpy(float)
    nojob = (d["lbfdgwss"] == 2).to_numpy(float)
    y = d["noins"].to_numpy(float)
    cells = {"All 18+": np.ones(len(d)), "Age 18-64": 1 - old, "Age 65+": old,
             "18-64 working": (1 - old) * work, "18-64 not working": (1 - old) * nojob}
    p(f"  {'group':<20}" + "".join(f"{'Q' + str(k):>14}" for k in range(1, 6)))
    for g, m in cells.items():
        line = f"  {g:<20}"
        for k in range(1, 6):
            mk = m * (d["q"].to_numpy() == k)
            th = ((mk * y) @ W) / (mk @ W)
            se = np.sqrt(np.mean((th[1:] - th[0]) ** 2))
            line += f"{100 * th[0]:>7.1f} ({100 * se:>4.1f})"
            rows.append(dict(model="B: uninsured share", term=f"{g} | Q{k}", coef_pp=100 * th[0],
                             se_pp=100 * se, t=np.nan, n=int(mk.sum())))
        p(line)
    del W

    p("")
    p("Insurance question answers by quintile (unweighted counts, adults 18+): 1 yes, 2 no, 3 don't know, 9 not stated")
    p(pd.crosstab(ad["q"], ad["inp_05"]).to_string())
    dk = ad.assign(dk=(ad["inp_05"] == 3).astype(float)).groupby("q").apply(
        lambda g: 100 * np.average(g["dk"], weights=g["wts_m"]))
    p("Weighted % 'don't know' by quintile: " + ", ".join(f"Q{int(k)} {v:.1f}" for k, v in dk.items()))

    pd.DataFrame(rows).to_csv(os.path.join(a.out, "heckman_insurance_checks.csv"), index=False)
    with open(os.path.join(a.out, "run_log.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(log) + "\n")


if __name__ == "__main__":
    main()
