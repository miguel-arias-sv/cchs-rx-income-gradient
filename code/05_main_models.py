#!/usr/bin/env python3
"""
CCHS 2022 PUMF, ECON 8270 final paper: main regressions and robustness checks (run of 2026-12-04).

Question: among adults 18+ in the ten provinces who had a prescription in the past 12 months, how does
cost-related prescription non-adherence (CRNA, StatCan derived variable PCNDGCRA) differ across national
household income quintiles (INCDGRCA, Q5 = highest = reference)?

Method (after the 26 Nov feedback: no Heckman, no Gelbach):
  Weighted linear probability model (LPM) = Equation (1) of the proposal. Weight WTS_M; standard errors from the
  1,000 bootstrap weights, var = mean_b (theta_b - theta_hat)^2 (same rule as all earlier runs).

Models
  M1  raw gaps (income quintiles only)
  M2  + age group, sex, province
  M3  + education, chronic conditions, immigrant / visible minority / Indigenous  = Equation (1), MAIN
  M4  M3 + no drug insurance (sensitivity: "gap among people reporting the same coverage"; NOT a share explained)
Insurance (secondary question, reframed): Equation (1) for insured and uninsured respondents separately, and one
  pooled model with income x no-insurance interactions (tests whether the gaps differ between the two groups).
H1 tests: beta1 > beta2 > beta3 > beta4 > 0 (differences with bootstrap SEs) and a joint bootstrap Wald test.
Robustness checks (each re-estimates Equation 1 with one change)
  R1 logit, average marginal effects (AMEs)
  R2 provincial instead of national income quintiles (INCDGRPR)
  R3 people without a prescription kept and coded 0 (all adults 18+)
  R4 respondents with missing controls kept (a "not stated" indicator per control)
  R5 / R6 ages 18-64 and 65+ separately
Also: sample funnel, missing-value counts, weighted descriptives by quintile, full Equation (1) coefficients,
and a reproduction check of the 10 Oct raw gap (9.29 pp, SE 0.86).

Usage
  python code/05_main_models.py --main data/cchs_2022_pumf_v1.dta --bsw data/bsw_stata.zip --out results/main_models
Microdata are read only; no respondent-level file is written.
"""
import argparse
import os
import tempfile
import time
import zipfile

import numpy as np
import pandas as pd
from scipy import stats

PROV = {10: "NL", 11: "PE", 12: "NS", 13: "NB", 24: "QC", 35: "ON", 46: "MB", 47: "SK", 48: "AB", 59: "BC"}
PROV_DUMMIES = [f"prov_{v}" for k, v in PROV.items() if v != "ON"]  # Ontario = reference (as in the proposal)
DEMOG = ["age35_49", "age50_64", "age65p", "female"] + PROV_DUMMIES
OTHER = ["edu_sec", "edu_post", "diab", "hbp", "chol", "mood", "anx", "heart", "msk", "imm", "vismin", "indig"]
CONTROLS = DEMOG + OTHER  # order of Equation (1) is restored in the tables
QTERMS = ["Q1", "Q2", "Q3", "Q4"]
LABELS = {
    "const": "Constant", "Q1": "Income quintile 1 (lowest)", "Q2": "Income quintile 2", "Q3": "Income quintile 3",
    "Q4": "Income quintile 4", "NoIns": "No prescription drug insurance", "age35_49": "Age 35-49",
    "age50_64": "Age 50-64", "age65p": "Age 65+", "female": "Female", "edu_sec": "Household education: secondary",
    "edu_post": "Household education: post-secondary", "diab": "Diabetes", "hbp": "High blood pressure",
    "chol": "High blood cholesterol", "mood": "Mood disorder", "anx": "Anxiety disorder",
    "heart": "Heart disease or stroke (asked 35+)", "msk": "Musculoskeletal condition", "imm": "Immigrant",
    "vismin": "Visible minority", "indig": "Indigenous identity",
    **{f"prov_{v}": f"Province: {v}" for v in PROV.values()},
    "noins": "No prescription drug insurance",
    **{f"QxNoIns{k}": f"Quintile {k} x no insurance" for k in range(1, 5)},
}


# ----------------------------------------------------------------------------------------------------- loading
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
    assert len(rep) == 1000, len(rep)
    return df, bsw, rep


def yn(s, zero_codes=()):
    """1 = yes (code 1), 0 = no (code 2) and any extra codes given; everything else (not stated etc.) = NaN."""
    out = pd.Series(np.nan, index=s.index)
    out[s == 1] = 1.0
    out[s == 2] = 0.0
    for c in zero_codes:
        out[s == c] = 0.0
    return out


def build(df):
    ad = df[(df["dhhgage"] >= 2) & (df["geogprv"] < 60)].copy()
    ad["has_rx"] = yn(ad["pcn_05"])
    ad["crna"] = yn(ad["pcndgcra"])
    ad["q"] = ad["incdgrca"].where(ad["incdgrca"].between(1, 5))
    ad["qp"] = ad["incdgrpr"].where(ad["incdgrpr"].between(1, 5))
    ad["noins"] = np.where(ad["inp_05"] == 2, 1.0, np.where(ad["inp_05"] == 1, 0.0, np.nan))  # DK / NS -> NaN
    ad["age35_49"] = (ad["dhhgage"] == 3).astype(float)
    ad["age50_64"] = (ad["dhhgage"] == 4).astype(float)
    ad["age65p"] = (ad["dhhgage"] == 5).astype(float)
    ad["female"] = np.where(ad["dhh_sex"] == 2, 1.0, np.where(ad["dhh_sex"] == 1, 0.0, np.nan))
    ad["edu_sec"] = np.where(ad["eddvh3"] == 2, 1.0, np.where(ad["eddvh3"].isin([1, 3]), 0.0, np.nan))
    ad["edu_post"] = np.where(ad["eddvh3"] == 3, 1.0, np.where(ad["eddvh3"].isin([1, 2]), 0.0, np.nan))
    ad["diab"] = yn(ad["ccc_05"])
    ad["hbp"] = yn(ad["ccc_80"])
    ad["chol"] = yn(ad["ccc_90"])
    ad["mood"] = yn(ad["ccc_135"])
    ad["anx"] = yn(ad["cc1_140"])
    # CCCDGCAR is asked only at 35+. In the PUMF .dta both "valid skip" and "not stated" are read as missing (NaN),
    # so the skip is recovered from age: 18-34 -> 0 ("not asked", never dropped); NaN at 35+ = not stated.
    ad["heart"] = yn(ad["cccdgcar"], zero_codes=(6,))
    ad.loc[ad["dhhgage"] == 2, "heart"] = 0.0
    ad["msk"] = yn(ad["cccdgskl"], zero_codes=(6,))  # valid skip applies only to ages 12-17 (not in the sample)
    ad["imm"] = np.where(ad["sdcdgimm"] == 2, 1.0, np.where(ad["sdcdgimm"] == 1, 0.0, np.nan))
    ad["vismin"] = yn(ad["sdcdvfla"])
    ad["indig"] = yn(ad["sdcdvabt"])
    for k, v in PROV.items():
        ad[f"prov_{v}"] = (ad["geogprv"] == k).astype(float)
    return ad


# ------------------------------------------------------------------------------------------------- estimation
def design(d, qvar="q", extra=(), controls=CONTROLS):
    parts = {"const": np.ones(len(d))}
    for k in range(1, 5):
        parts[f"Q{k}"] = (d[qvar].to_numpy() == k).astype(float)
    for c in list(extra) + list(controls):
        parts[c] = d[c].to_numpy(np.float64)
    X = pd.DataFrame(parts, index=d.index)
    keep = [c for c in X.columns if c == "const" or X[c].std() > 0]  # e.g. age dummies inside an age subgroup
    X = X[keep]
    rank = np.linalg.matrix_rank(X.to_numpy(np.float64))
    if rank < X.shape[1]:  # guard: a collinear design (e.g. a whole reference group dropped) must stop the run
        raise RuntimeError(f"Design matrix is collinear: rank {rank} < {X.shape[1]} columns {list(X.columns)}")
    return X


def weights(d, bsw, rep):
    return np.column_stack([d["wts_m"].to_numpy(np.float64),
                            bsw.loc[d["adm_rno"].to_numpy(), rep].to_numpy(np.float64)])


def wls_all(X, y, W):
    """Weighted LS with the main weight (column 0) and every bootstrap weight. Returns (B+1, k) coefficients."""
    out = np.empty((W.shape[1], X.shape[1]))
    for b in range(W.shape[1]):
        Xw = X * W[:, b][:, None]
        out[b] = np.linalg.solve(Xw.T @ X, Xw.T @ y)
    return out


def logit_fit(X, y, w, b=None, tol=1e-9, max_iter=50):
    b = np.zeros(X.shape[1]) if b is None else b.copy()
    for _ in range(max_iter):
        p = 1.0 / (1.0 + np.exp(-(X @ b)))
        g = X.T @ (w * (y - p))
        H = (X * (w * p * (1 - p))[:, None]).T @ X
        step = np.linalg.solve(H, g)
        b += step
        if np.max(np.abs(step)) < tol:
            break
    return b


def logit_ame_all(X, y, W, qidx):
    """AME of each income dummy vs Q5 (discrete change), main weight and every bootstrap weight. (B+1, 4)."""
    out = np.empty((W.shape[1], len(qidx)))
    base = X.copy()
    base[:, qidx] = 0.0
    b0 = None
    for r in range(W.shape[1]):
        w = W[:, r]
        b = logit_fit(X, y, w, b0)
        if r == 0:
            b0 = b
        p0 = 1.0 / (1.0 + np.exp(-(base @ b)))
        for j, qi in enumerate(qidx):
            xb = base @ b + b[qi]
            out[r, j] = np.sum(w * (1.0 / (1.0 + np.exp(-xb)) - p0)) / np.sum(w)
    return out


def se_of(draws):
    """draws: (B+1, ...) with the full-sample estimate in row 0."""
    return np.sqrt(np.mean((draws[1:] - draws[0]) ** 2, axis=0))


def stars(p):
    return "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.10 else ""


# ------------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", required=True)
    ap.add_argument("--bsw", required=True)
    ap.add_argument("--out", default=".")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    t0 = time.time()
    log = []

    def p(m=""):
        print(m, flush=True)
        log.append(str(m))

    df, bsw, rep = load(a)
    p(f"Loaded {len(df)} respondents and {len(rep)} bootstrap weights ({time.time() - t0:.0f} s)")
    ad = build(df)

    # ---------------- sample funnel and missing values ----------------
    funnel = [("All respondents, CCHS 2022 PUMF", len(df)),
              ("Ten provinces (territories excluded)", int((df["geogprv"] < 60).sum())),
              ("Aged 18+ (analysis population)", len(ad)),
              ("  had a prescription, past 12 months (PCN_05 = yes)", int((ad["has_rx"] == 1).sum())),
              ("  no prescription (excluded: outcome not asked)", int((ad["has_rx"] == 0).sum())),
              ("  prescription question not stated (excluded)", int(ad["has_rx"].isna().sum()))]
    rx = ad[ad["has_rx"] == 1]
    funnel.append(("Prescription holders with the outcome stated", int(rx["crna"].notna().sum())))
    rx = rx[rx["crna"].notna()]
    funnel.append(("  ... and national income quintile stated", int(rx["q"].notna().sum())))
    rx_q = rx[rx["q"].notna()]
    est = rx_q.dropna(subset=CONTROLS)
    funnel.append(("  ... and every control stated = ESTIMATION SAMPLE", len(est)))
    funnel.append(("  ... and drug insurance yes/no stated (insurance models)", int(est["noins"].notna().sum())))
    p("")
    p("SAMPLE FUNNEL (unweighted counts)")
    for lab, n in funnel:
        p(f"  {lab:<70}{n:>8,}")
    p("")
    p("Missing ('not stated' / don't know) among prescription holders with the outcome and income stated:")
    miss = {c: int(rx_q[c].isna().sum()) for c in CONTROLS + ["noins"] if rx_q[c].isna().sum() > 0}
    for c, n in sorted(miss.items(), key=lambda t: -t[1]):
        p(f"  {LABELS.get(c, c):<45}{n:>6}  ({100 * n / len(rx_q):.1f}%)")
    p(f"  Income not stated: {int(rx['q'].isna().sum())} of {len(rx)}")
    dropped = rx_q[rx_q[CONTROLS].isna().any(axis=1)]
    p(f"  Dropped for any missing control: {len(dropped)} ({100 * len(dropped) / len(rx_q):.1f}%); "
      f"weighted CRNA among dropped {100 * np.average(dropped['crna'], weights=dropped['wts_m']):.1f}% vs kept "
      f"{100 * np.average(est['crna'], weights=est['wts_m']):.1f}%")
    pd.DataFrame(funnel, columns=["step", "n_unweighted"]).to_csv(os.path.join(a.out, "sample_funnel.csv"), index=False)

    # ---------------- descriptives (estimation sample) ----------------
    desc_vars = ["crna", "noins"] + ["age35_49", "age50_64", "age65p", "female", "edu_sec", "edu_post"] + \
                ["diab", "hbp", "chol", "mood", "anx", "heart", "msk", "imm", "vismin", "indig"]
    rows = []
    groups = [("All", est)] + [(f"Q{k}", est[est["q"] == k]) for k in range(1, 6)]
    for v in desc_vars:
        r = {"variable": LABELS.get(v, "Cost-related non-adherence" if v == "crna" else v)}
        for g, d in groups:
            dd = d[d[v].notna()]
            r[g] = 100 * np.average(dd[v], weights=dd["wts_m"])
        rows.append(r)
    rows.append({"variable": "Respondents (unweighted n)", **{g: len(d) for g, d in groups}})
    rows.append({"variable": "Population represented (weighted, millions)",
                 **{g: d["wts_m"].sum() / 1e6 for g, d in groups}})
    desc = pd.DataFrame(rows)
    desc.to_csv(os.path.join(a.out, "descriptives_by_quintile.csv"), index=False)

    results = []   # long table of every reported estimate
    store = {}     # draws kept for differences / tests

    def record(model, terms, draws, n, ybar, note=""):
        se = se_of(draws)
        for j, t in enumerate(terms):
            b, s = draws[0, j], se[j]
            z = b / s if s > 0 else np.nan
            pv = 2 * stats.norm.sf(abs(z)) if s > 0 else np.nan
            results.append(dict(model=model, term=t, coef_pp=100 * b, se_pp=100 * s, ci_low=100 * (b - 1.96 * s),
                                ci_high=100 * (b + 1.96 * s), z=z, p=pv, n=n, mean_y_pct=100 * ybar, note=note))

    def run_lpm(model, d, ycol="crna", qvar="q", extra=(), controls=CONTROLS, keep_all=False, note=""):
        t1 = time.time()
        X = design(d, qvar, extra, controls)
        W = weights(d, bsw, rep)
        y = d[ycol].to_numpy(np.float64)
        draws = wls_all(X.to_numpy(np.float64), y, W)
        ybar = np.average(y, weights=W[:, 0])
        cols = list(X.columns)
        terms = cols if keep_all else [c for c in cols if c in QTERMS + ["NoIns"] or c.startswith("QxNoIns")]
        idx = [cols.index(t) for t in terms]
        record(model, terms, draws[:, idx], len(d), ybar, note)
        store[model] = (cols, draws)
        dropped_cols = [c for c in ["const"] + QTERMS + list(extra) + list(controls) if c not in cols]
        p(f"  {model:<48} n = {len(d):>6,}  mean y = {100 * ybar:5.2f}%  "
          + "  ".join(f"{t} {100 * draws[0, cols.index(t)]:6.2f} ({100 * se_of(draws[:, cols.index(t)]):.2f})"
                      for t in QTERMS if t in cols)
          + (f"  [dropped constant: {', '.join(dropped_cols)}]" if dropped_cols else "")
          + f"  {time.time() - t1:.0f} s")
        del W
        return cols, draws

    # ---------------- reproduction check ----------------
    p("")
    p("REPRODUCTION CHECK: raw Q1-Q5 gap on all prescription holders with income stated (10 Oct: 9.29, SE 0.86)")
    run_lpm("CHECK raw gap, all Rx holders with income", rx_q, controls=())

    # ---------------- main models ----------------
    p("")
    p("MAIN MODELS (weighted LPM, coefficients in percentage points, bootstrap SE)")
    run_lpm("M1 raw", est, controls=())
    run_lpm("M2 + age, sex, province", est, controls=DEMOG)
    run_lpm("M3 Equation (1), MAIN", est, keep_all=True)
    est_i = est[est["noins"].notna()].copy()
    est_i["NoIns"] = est_i["noins"]
    run_lpm("M3 on insurance-stated sample", est_i)
    run_lpm("M4 Equation (1) + NoIns (sensitivity)", est_i, extra=("NoIns",))

    # ---------------- H1 tests on the main model ----------------
    cols, draws = store["M3 Equation (1), MAIN"]
    qi = [cols.index(t) for t in QTERMS]
    B = draws[:, qi]
    p("")
    p("H1 TESTS (main model)")
    tests = []
    for lab, vec in [("beta1 - beta2", B[:, 0] - B[:, 1]), ("beta2 - beta3", B[:, 1] - B[:, 2]),
                     ("beta3 - beta4", B[:, 2] - B[:, 3]), ("beta4 (Q4 vs Q5)", B[:, 3])]:
        s = se_of(vec)
        z = vec[0] / s
        tests.append(dict(test=lab, estimate_pp=100 * vec[0], se_pp=100 * s, z=z, p_one_sided=stats.norm.sf(z)))
        p(f"  {lab:<18}{100 * vec[0]:7.2f} pp (SE {100 * s:.2f}), z = {z:5.2f}, one-sided p = {stats.norm.sf(z):.4f}")
    V = ((B[1:] - B[0]).T @ (B[1:] - B[0])) / (B.shape[0] - 1)  # same rule as the SEs: mean over the 1,000 replicates
    wald = float(B[0] @ np.linalg.solve(V, B[0]))
    p(f"  Joint Wald (beta1 = ... = beta4 = 0): chi2(4) = {wald:.1f}, p = {stats.chi2.sf(wald, 4):.2e}")
    tests.append(dict(test="Joint Wald: all four gaps = 0, chi2(4)", estimate_pp=wald, se_pp=np.nan, z=np.nan,
                      p_one_sided=stats.chi2.sf(wald, 4)))
    R = np.array([[1, -1, 0, 0], [0, 1, -1, 0], [0, 0, 1, -1]], float)
    RB = B @ R.T
    VR = ((RB[1:] - RB[0]).T @ (RB[1:] - RB[0])) / (B.shape[0] - 1)
    w2 = float(RB[0] @ np.linalg.solve(VR, RB[0]))
    p(f"  Joint Wald (beta1 = beta2 = beta3 = beta4): chi2(3) = {w2:.1f}, p = {stats.chi2.sf(w2, 3):.2e}")
    tests.append(dict(test="Joint Wald: four gaps equal, chi2(3)", estimate_pp=w2, se_pp=np.nan, z=np.nan,
                      p_one_sided=stats.chi2.sf(w2, 3)))
    pd.DataFrame(tests).to_csv(os.path.join(a.out, "h1_tests.csv"), index=False)

    # ---------------- insurance: stratified and interaction ----------------
    p("")
    p("INSURANCE (secondary question): Equation (1) by reported drug coverage")
    run_lpm("I1 insured (NoIns = 0)", est_i[est_i["NoIns"] == 0])
    run_lpm("I2 uninsured (NoIns = 1)", est_i[est_i["NoIns"] == 1])
    for k in range(1, 5):
        est_i[f"QxNoIns{k}"] = (est_i["q"] == k).astype(float) * est_i["NoIns"]
    run_lpm("I3 pooled with Q x NoIns interactions", est_i, extra=("NoIns",) + tuple(f"QxNoIns{k}" for k in range(1, 5)))
    cols, draws = store["I3 pooled with Q x NoIns interactions"]
    ii = [cols.index(f"QxNoIns{k}") for k in range(1, 5)]
    BI = draws[:, ii]
    VI = ((BI[1:] - BI[0]).T @ (BI[1:] - BI[0])) / (BI.shape[0] - 1)
    wi = float(BI[0] @ np.linalg.solve(VI, BI[0]))
    p(f"  Joint Wald (all four interactions = 0): chi2(4) = {wi:.1f}, p = {stats.chi2.sf(wi, 4):.4f}")
    results.append(dict(model="I3 pooled with Q x NoIns interactions", term="Joint Wald chi2(4), interactions = 0",
                        coef_pp=wi, se_pp=np.nan, ci_low=np.nan, ci_high=np.nan, z=np.nan,
                        p=stats.chi2.sf(wi, 4), n=len(est_i), mean_y_pct=np.nan, note="statistic, not pp"))

    # ---------------- robustness ----------------
    p("")
    p("ROBUSTNESS CHECKS (each = Equation 1 with one change)")
    # R1 logit AMEs
    t1 = time.time()
    X = design(est)
    W = weights(est, bsw, rep)
    y = est["crna"].to_numpy(np.float64)
    amed = logit_ame_all(X.to_numpy(np.float64), y, W, [list(X.columns).index(t) for t in QTERMS])
    record("R1 logit, average marginal effects", QTERMS, amed, len(est), np.average(y, weights=W[:, 0]))
    p(f"  {'R1 logit, average marginal effects':<48} n = {len(est):>6,}  "
      + "  ".join(f"{t} {100 * amed[0, j]:6.2f} ({100 * se_of(amed[:, j]):.2f})" for j, t in enumerate(QTERMS))
      + f"  {time.time() - t1:.0f} s")
    del W
    # R2 provincial quintiles
    est_p = rx[rx["qp"].notna()].dropna(subset=CONTROLS)
    run_lpm("R2 provincial income quintiles", est_p, qvar="qp")
    # R3 no-Rx coded 0
    all18 = ad[ad["has_rx"].notna() & ad["q"].notna()].copy()
    all18["crna0"] = np.where(all18["has_rx"] == 1, all18["crna"], 0.0)
    all18 = all18[all18["crna0"].notna()].dropna(subset=CONTROLS)
    run_lpm("R3 no prescription coded 0 (all adults)", all18, ycol="crna0")
    # R4 missing controls kept with indicators
    est_m = rx_q.copy()
    ind_cols = []
    for c in OTHER + ["female"]:
        if est_m[c].isna().any():
            est_m[f"miss_{c}"] = est_m[c].isna().astype(float)
            est_m[c] = est_m[c].fillna(0.0)
            ind_cols.append(f"miss_{c}")
    # one indicator per source question (edu_sec/edu_post share EDDVH3)
    if "miss_edu_sec" in ind_cols and "miss_edu_post" in ind_cols:
        ind_cols.remove("miss_edu_post")
    run_lpm("R4 missing controls kept (indicators)", est_m, controls=CONTROLS + ind_cols)
    # R5 / R6 age groups
    run_lpm("R5 ages 18-64", est[est["age65p"] == 0])
    run_lpm("R6 ages 65+", est[est["age65p"] == 1])

    # ---------------- save ----------------
    res = pd.DataFrame(results)
    res.to_csv(os.path.join(a.out, "estimates.csv"), index=False)

    # ---------------- markdown tables ----------------
    def cell(model, term):
        r = res[(res["model"] == model) & (res["term"] == term)]
        if r.empty:
            return "", ""
        r = r.iloc[0]
        return f"{r.coef_pp:.2f}{stars(r.p)}", f"({r.se_pp:.2f})"

    def nline(model):
        r = res[res["model"] == model].iloc[0]
        return f"{int(r.n):,}", f"{r.mean_y_pct:.1f}"

    def table(models, heads, terms, title, notes):
        lines = [f"**{title}**", "", "| | " + " | ".join(heads) + " |", "|---|" + "---:|" * len(heads)]
        for t in terms:
            c = [cell(m, t) for m in models]
            lines.append(f"| {LABELS.get(t, t)} | " + " | ".join(x[0] for x in c) + " |")
            lines.append("| | " + " | ".join(x[1] for x in c) + " |")
        lines.append("| Respondents (n) | " + " | ".join(nline(m)[0] for m in models) + " |")
        lines.append("| Mean of outcome (%) | " + " | ".join(nline(m)[1] for m in models) + " |")
        lines += ["", notes, ""]
        return lines

    common = ("Weighted linear probability models (weight WTS_M); coefficients in percentage points; bootstrap "
              "standard errors (1,000 Statistics Canada bootstrap weights) in parentheses. Reference group: income "
              "quintile 5 (highest). *** p < 0.01, ** p < 0.05, * p < 0.10.")
    md = ["# Results tables, run of 2026-12-04 (CCHS 2022 PUMF)", "",
          "Working tables for the final paper. Every number comes from `estimates.csv` in this folder.", ""]
    md += ["**Table A. Sample construction (unweighted counts)**", "", "| Step | n |", "|---|---:|"]
    md += [f"| {lab.strip()} | {n:,} |" for lab, n in funnel]
    md += ["", ""]
    md += ["**Table B. Characteristics of the estimation sample by income quintile (weighted %)**", "",
           "| Variable | All | Q1 | Q2 | Q3 | Q4 | Q5 |", "|---|---:|---:|---:|---:|---:|---:|"]
    for _, r in desc.iterrows():
        if r["variable"].startswith("Respondents"):
            md.append(f"| {r['variable']} | " + " | ".join(f"{int(r[g]):,}" for g, _ in groups) + " |")
        else:
            md.append(f"| {r['variable']} | " + " | ".join(f"{r[g]:.1f}" for g, _ in groups) + " |")
    md += ["", "No drug insurance: share among respondents answering yes/no (don't know / not stated excluded). "
           "Heart disease or stroke asked only at 35+ (younger respondents coded 0). Province shares not shown.", ""]
    md += table(["M1 raw", "M2 + age, sex, province", "M3 Equation (1), MAIN", "M4 Equation (1) + NoIns (sensitivity)"],
                ["(1) Raw", "(2) + age, sex, province", "(3) Equation (1), main", "(4) (3) + no insurance"],
                QTERMS + ["NoIns"], "Table C. Cost-related non-adherence and household income",
                common + " Column 3 adds household education, seven chronic conditions, immigrant, visible minority "
                "and Indigenous identity. Column 4 is a sensitivity check on the sample that answered the insurance "
                "question yes/no; it shows the gap among people reporting the same coverage and is not a share "
                "'explained' by insurance (insurance partly depends on income).")
    md += table(["M3 on insurance-stated sample", "I1 insured (NoIns = 0)", "I2 uninsured (NoIns = 1)",
                 "I3 pooled with Q x NoIns interactions"],
                ["(1) All", "(2) Insured", "(3) Uninsured", "(4) Pooled, interactions"],
                QTERMS + ["NoIns"] + [f"QxNoIns{k}" for k in range(1, 5)],
                "Table D. Does the income gap persist within reported drug coverage?",
                common + " All columns use Equation (1) controls on respondents who answered the insurance "
                "question yes/no. Column 4 pools both groups: the Q rows are the gaps among the insured, the "
                f"interaction rows (QxNoIns) are how much larger or smaller each gap is among the uninsured. Joint "
                f"test that all four interactions are zero: chi2(4) = {wi:.1f}, p = {stats.chi2.sf(wi, 4):.3f}.")
    rob = ["M3 Equation (1), MAIN", "R1 logit, average marginal effects", "R2 provincial income quintiles",
           "R3 no prescription coded 0 (all adults)", "R4 missing controls kept (indicators)", "R5 ages 18-64",
           "R6 ages 65+"]
    md += table(rob, ["(1) Main", "(2) Logit AME", "(3) Provincial quintiles", "(4) No-Rx coded 0",
                      "(5) Missing kept", "(6) Age 18-64", "(7) Age 65+"], QTERMS,
                "Table E. Robustness checks",
                common + " (2) logit, average marginal effects of each quintile vs Q5. (3) income quintiles ranked "
                "within the province (INCDGRPR) instead of nationally. (4) all adults 18+, people without a "
                "prescription coded 0. (5) respondents with a missing control kept, with a 'not stated' indicator. "
                "(6)-(7) Equation (1) by age group.")
    md += ["**Table F. Tests of H1 (main model)**", "", "| Test | Estimate | SE | z | p |", "|---|---:|---:|---:|---:|"]
    for t in tests:
        se = "" if np.isnan(t["se_pp"]) else f"{t['se_pp']:.2f}"
        z = "" if np.isnan(t["z"]) else f"{t['z']:.2f}"
        md.append(f"| {t['test']} | {t['estimate_pp']:.2f} | {se} | {z} | {t['p_one_sided']:.4f} |")
    md += ["", "Differences in percentage points with bootstrap SEs, one-sided p (H1 predicts each difference > 0). "
           "Wald rows: statistic and p-value from the bootstrap covariance matrix.", ""]
    # full Equation (1)
    full = res[res["model"] == "M3 Equation (1), MAIN"]
    md += ["**Table G. Equation (1), all coefficients (appendix)**", "", "| Variable | Coef. (pp) | SE | 95% CI |",
           "|---|---:|---:|---:|"]
    for _, r in full.iterrows():
        md.append(f"| {LABELS.get(r.term, r.term)} | {r.coef_pp:.2f}{stars(r.p)} | {r.se_pp:.2f} | "
                  f"[{r.ci_low:.2f}, {r.ci_high:.2f}] |")
    md += ["", f"n = {int(full.iloc[0].n):,}; weighted mean of the outcome {full.iloc[0].mean_y_pct:.1f}%. "
           "References: income Q5, age 18-34, male, household education less than secondary, Ontario.", ""]
    with open(os.path.join(a.out, "results_tables.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")

    p("")
    p(f"Done in {time.time() - t0:.0f} s. Files: estimates.csv, h1_tests.csv, sample_funnel.csv, "
      "descriptives_by_quintile.csv, results_tables.md, run_log.txt")
    with open(os.path.join(a.out, "run_log.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(log) + "\n")


if __name__ == "__main__":
    main()
