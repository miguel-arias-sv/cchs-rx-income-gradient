#!/usr/bin/env python3
"""Figure 1 for the final paper, drawn from estimates.csv (run 2026-12-04). No microdata needed.

Usage: python code/06_make_chart.py --est results/main_models/estimates.csv --out results/main_models/fig_income_gaps.png
"""
import argparse

import matplotlib.pyplot as plt
import pandas as pd

GREY, RED = "#9c8d88", "#8d1216"             # comparison series, highlighted series (portfolio palette)
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"


def panel(ax, est, series, title):
    xs = range(1, 5)
    for j, (model, label, color, marker) in enumerate(series):
        d = est[(est["model"] == model) & est["term"].isin(["Q1", "Q2", "Q3", "Q4"])].set_index("term")
        d = d.loc[["Q1", "Q2", "Q3", "Q4"]]
        off = -0.12 if j == 0 else 0.12
        x = [k + off for k in xs]
        ax.vlines(x, d["ci_low"], d["ci_high"], color=color, lw=2, zorder=2)
        ax.scatter(x, d["coef_pp"], s=64, color=color, marker=marker, edgecolor="white", linewidth=2,
                   zorder=3, label=label)
        # direct label on the Q1 point only (selective labelling)
        ax.annotate(f"{d.loc['Q1', 'coef_pp']:.1f}", (x[0], d.loc["Q1", "coef_pp"]),
                    xytext=(-8 if j == 0 else 8, 0), textcoords="offset points", va="center",
                    ha="right" if j == 0 else "left", fontsize=9, color=TEXT)
    ax.axhline(0, color=TEXT2, lw=1, zorder=1)
    ax.set_xticks(list(xs), ["Q1\n(lowest)", "Q2", "Q3", "Q4"])
    ax.set_xlim(0.5, 4.5)
    ax.set_title(title, loc="left", fontsize=11, color=TEXT)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.tick_params(colors=TEXT2, labelsize=9)
    ax.legend(frameon=False, fontsize=9, loc="upper right", labelcolor=TEXT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--est", default="estimates.csv")
    ap.add_argument("--out", default="fig_income_gaps.png")
    a = ap.parse_args()
    est = pd.read_csv(a.est)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    panel(axes[0], est, [("M1 raw", "Raw gap", GREY, "o"),
                         ("M3 Equation (1), MAIN", "Adjusted, Equation (1)", RED, "s")],
          "A. Raw and adjusted gaps")
    panel(axes[1], est, [("I1 insured (NoIns = 0)", "Insured", RED, "o"),
                         ("I2 uninsured (NoIns = 1)", "Uninsured", GREY, "s")],
          "B. Adjusted gaps by reported drug coverage")
    axes[0].set_ylabel("Gap vs income quintile 5 (percentage points)", fontsize=9, color=TEXT2)
    fig.text(0.01, 0.01, "Points: weighted LPM estimates; bars: 95% CIs from 1,000 bootstrap weights. "
             "Adults 18+ with a prescription, ten provinces. Source: CCHS 2022 PUMF.", fontsize=8, color=TEXT2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(a.out, dpi=200)


if __name__ == "__main__":
    main()
