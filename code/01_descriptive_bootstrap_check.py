#!/usr/bin/env python3
"""
CCHS 2022 PUMF: bootstrap-weight check and first estimates with proper standard errors.

What it does
  1. Loads the main file (cchs_2022_pumf_v1.dta) and the bootstrap-weight file (bsw_stata.zip or its .dta).
  2. Reports the structure of the bootstrap file (number of replicates, merge key, weight checks).
  3. Estimates cost-related medication non-adherence (pcndgcra == 1) among people with a prescription:
       - overall, by national income quintile (incdgrca), Q1-Q5 gap and ratio,
       - concentration index (and Erreygers-corrected index),
       - by drug insurance (INP_05) and by age group (dhhgage),
     each with a bootstrap standard error, 95% CI, CV and the unweighted case counts.
  4. Writes two small files (no microdata): results CSV and a run log.

Usage
  python code/01_descriptive_bootstrap_check.py --main data/cchs_2022_pumf_v1.dta --bsw data/bsw_stata.zip --out results/earlier_checks

Requires: pandas, numpy  (pip install pandas numpy)

Variance rule used (standard bootstrap form): var = mean_b (theta_b - theta_hat)^2 over the B replicates.
Confirm against Statistics Canada's bootstrap variance estimation document before reporting.
Release rule from the CCHS 2022 User Guide: at least 30 unweighted cases with the characteristic of interest.
"""
import argparse
import os
import sys
import tempfile
import zipfile

import numpy as np
import pandas as pd

LOG = []


def log(msg=""):
    print(msg)
    LOG.append(str(msg))


def find_col(cols, name):
    m = {c.lower(): c for c in cols}
    return m.get(name.lower())


def read_dta_float32(path, keep_cols=None):
    """Read a .dta in chunks, downcasting numeric columns to float32 to save memory."""
    parts = []
    reader = pd.read_stata(path, convert_categoricals=False, iterator=True, chunksize=10000)
    for chunk in reader:
        if keep_cols is not None:
            chunk = chunk[[c for c in chunk.columns if c in keep_cols]]
        for c in chunk.columns:
            if pd.api.types.is_float_dtype(chunk[c]) and chunk[c].dtype != np.float32:
                chunk[c] = chunk[c].astype(np.float32)
        parts.append(chunk)
    return pd.concat(parts, ignore_index=True)


def load_bsw(path, tmpdir):
    if path.lower().endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            names = [n for n in z.namelist() if n.lower().endswith(".dta")]
            log(f"Zip members: {z.namelist()}")
            if not names:
                sys.exit("No .dta file found inside the zip. Share the member list above.")
            z.extract(names[0], tmpdir)
            dta = os.path.join(tmpdir, names[0])
    else:
        dta = path
    return read_dta_float32(dta)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", required=True)
    ap.add_argument("--bsw", required=True)
    ap.add_argument("--out", default=".")
    args = ap.parse_args()

    # ---------- main file ----------
    df = pd.read_stata(args.main, convert_categoricals=False)
    cols = list(df.columns)
    need = {k: find_col(cols, k) for k in
            ["ADM_RNO", "pcndgcra", "incdgrca", "dhhgage", "INP_05", "WTS_M"]}
    missing = [k for k, v in need.items() if v is None]
    if missing:
        sys.exit(f"Missing columns in main file: {missing}")
    log(f"Main file: {df.shape[0]} rows, {df.shape[1]} columns")
    log(f"Sum of WTS_M: {df[need['WTS_M']].sum():,.0f}")

    # ---------- bootstrap file ----------
    with tempfile.TemporaryDirectory() as tmp:
        bsw = load_bsw(args.bsw, tmp)
    log(f"Bootstrap file: {bsw.shape[0]} rows, {bsw.shape[1]} columns")
    log(f"First columns: {list(bsw.columns[:6])}  last: {list(bsw.columns[-3:])}")

    bid = find_col(list(bsw.columns), "ADM_RNO")
    if bid is not None:
        bsw = bsw.set_index(bid)
        main_idx = df[need["ADM_RNO"]]
        if bsw.index.has_duplicates:
            sys.exit("Duplicate ADM_RNO in bootstrap file.")
        missing_ids = (~main_idx.isin(bsw.index)).sum()
        log(f"Merge key ADM_RNO: main ids missing from bootstrap file = {missing_ids}")
        if missing_ids:
            sys.exit("Some respondents have no bootstrap weights. Stop and check.")
        bsw = bsw.loc[main_idx.values]
    else:
        log("WARNING: no ADM_RNO in bootstrap file. Assuming identical row order if row counts match.")
        if len(bsw) != len(df):
            sys.exit("Row counts differ and there is no merge key.")

    wcols = [c for c in bsw.columns if pd.api.types.is_numeric_dtype(bsw[c])
             and c.lower() not in ("adm_rno", "wts_m", "fwgt")]  # FIX: fwgt = full-sample weight, not a replicate
    B = len(wcols)
    log(f"Number of bootstrap replicate weights found: {B}")
    W = bsw[wcols].to_numpy(dtype=np.float32)
    w0 = df[need["WTS_M"]].to_numpy(dtype=np.float64)
    sums = W.astype(np.float64).sum(axis=0)
    log(f"Replicate weight sums: min {sums.min():,.0f}  max {sums.max():,.0f}  (WTS_M sum {w0.sum():,.0f})")
    log(f"Smallest replicate weight: {np.nanmin(W):.6f}  | any NaN: {bool(np.isnan(W).any())}")

    # ---------- analysis variables ----------
    y_raw = df[need["pcndgcra"]].to_numpy()
    q = df[need["incdgrca"]].to_numpy()
    age = df[need["dhhgage"]].to_numpy()
    ins = df[need["INP_05"]].to_numpy()
    rx = np.isin(y_raw, [1, 2])
    y = (y_raw == 1).astype(np.float64)
    qv = np.isin(q, [1, 2, 3, 4, 5])
    log(f"People with a prescription (pcndgcra 1 or 2): {rx.sum()}  | cases: {int((y[rx] == 1).sum())}")

    Wall = np.column_stack([w0.astype(np.float32), W])  # column 0 = WTS_M, rest = replicates

    def run(sample_mask, label):
        """Compute all estimates for one sample; returns list of result rows."""
        rows = []
        m_rx = rx & sample_mask
        m_q = m_rx & qv
        results = {}

        def put(name, arr, n, cases):
            results[name] = (arr, n, cases)

        # accumulate over column chunks
        acc = {}
        for s in range(0, Wall.shape[1], 100):
            Wc = Wall[:, s:s + 100].astype(np.float64)

            def prev(mask):
                num = y[mask] @ Wc[mask]
                den = Wc[mask].sum(axis=0)
                return num / den

            part = {"overall": prev(m_rx)}
            ps, ss = [], []
            for k in [1, 2, 3, 4, 5]:
                mk = m_q & (q == k)
                part[f"quintile_{k}"] = prev(mk)
            # shares and concentration index
            tot = np.stack([Wc[m_q & (q == k)].sum(axis=0) for k in [1, 2, 3, 4, 5]])
            share = tot / tot.sum(axis=0)
            p = np.stack([part[f"quintile_{k}"] for k in [1, 2, 3, 4, 5]])
            mu = (share * p).sum(axis=0)
            cum = np.cumsum(share, axis=0)
            rank = cum - share / 2.0
            cov = (share * (p - mu) * (rank - 0.5)).sum(axis=0)
            part["concentration_index"] = 2.0 * cov / mu
            part["erreygers_index"] = 4.0 * mu * part["concentration_index"]  # binary outcome
            part["gap_Q1_minus_Q5_pp"] = 100.0 * (p[0] - p[4])
            part["ratio_Q1_over_Q5"] = p[0] / p[4]
            # insurance
            for k, nm in [(1, "has_drug_insurance"), (2, "no_drug_insurance")]:
                part[nm] = prev(m_rx & (ins == k))
            part["insurance_gap_no_minus_yes_pp"] = 100.0 * (part["no_drug_insurance"] - part["has_drug_insurance"])
            # age groups
            for k, nm in [(1, "age_12_17"), (2, "age_18_34"), (3, "age_35_49"), (4, "age_50_64"), (5, "age_65_plus")]:
                part[nm] = prev(m_rx & (age == k))
            for k_, v_ in part.items():
                acc.setdefault(k_, []).append(v_)

        full = {k: np.concatenate(v) for k, v in acc.items()}

        def counts(name):
            if name == "overall":
                mk = m_rx
            elif name.startswith("quintile_"):
                mk = m_q & (q == int(name.split("_")[1]))
            elif name in ("has_drug_insurance", "no_drug_insurance"):
                mk = m_rx & (ins == (1 if name.startswith("has") else 2))
            elif name.startswith("age_"):
                code = {"age_12_17": 1, "age_18_34": 2, "age_35_49": 3, "age_50_64": 4, "age_65_plus": 5}[name]
                mk = m_rx & (age == code)
            else:
                mk = m_q
            return int(mk.sum()), int((y[mk] == 1).sum())

        for name, arr in full.items():
            theta = arr[0]
            reps = arr[1:]
            se = float(np.sqrt(np.mean((reps - theta) ** 2)))
            scale = 100.0 if name in ("overall",) or name.startswith(("quintile_", "age_")) \
                or name in ("has_drug_insurance", "no_drug_insurance") else 1.0
            n, cases = counts(name)
            if n == 0:
                continue  # empty group in this sample (e.g., ages 12-17 in the adult sample)
            rows.append({
                "sample": label, "estimate": name, "value": theta * scale, "bootstrap_se": se * scale,
                "ci95_low": (theta - 1.96 * se) * scale, "ci95_high": (theta + 1.96 * se) * scale,
                "cv_percent": (100 * se / abs(theta)) if theta != 0 else np.nan,
                "n_respondents": n, "n_cases": cases, "release_flag": "OK" if cases >= 30 else "FEWER THAN 30 CASES",
                "unit": "percent" if scale == 100.0 else "index/ratio/pp",
            })
        return rows

    out_rows = []
    out_rows += run(np.ones(len(df), dtype=bool), "all ages 12+ with a prescription, provinces")
    out_rows += run(age >= 2, "adults 18+ with a prescription, provinces")
    res = pd.DataFrame(out_rows)

    os.makedirs(args.out, exist_ok=True)
    p_csv = os.path.join(args.out, "cchs2022_bootstrap_results.csv")
    p_log = os.path.join(args.out, "cchs2022_bootstrap_run_log.txt")
    res.round(4).to_csv(p_csv, index=False)
    pd.set_option("display.width", 200, "display.max_columns", 20, "display.max_rows", 200)
    log("\nRESULTS (percent unless noted):")
    log(res[["sample", "estimate", "value", "bootstrap_se", "ci95_low", "ci95_high", "n_cases", "release_flag"]]
        .round(3).to_string(index=False))
    with open(p_log, "w", encoding="utf-8") as f:
        f.write("\n".join(LOG))
    log(f"\nWrote {p_csv}\nWrote {p_log}")


if __name__ == "__main__":
    main()
