# Results tables, run of 2026-12-04 (CCHS 2022 PUMF)

Working tables for the final paper. Every number comes from `estimates.csv` in this folder.

**Table A. Sample construction (unweighted counts)**

| Step | n |
|---|---:|
| All respondents, CCHS 2022 PUMF | 67,079 |
| Ten provinces (territories excluded) | 65,130 |
| Aged 18+ (analysis population) | 61,471 |
| had a prescription, past 12 months (PCN_05 = yes) | 46,360 |
| no prescription (excluded: outcome not asked) | 14,773 |
| prescription question not stated (excluded) | 338 |
| Prescription holders with the outcome stated | 46,360 |
| ... and national income quintile stated | 45,729 |
| ... and every control stated = ESTIMATION SAMPLE | 39,724 |
| ... and drug insurance yes/no stated (insurance models) | 38,802 |


**Table B. Characteristics of the estimation sample by income quintile (weighted %)**

| Variable | All | Q1 | Q2 | Q3 | Q4 | Q5 |
|---|---:|---:|---:|---:|---:|---:|
| Cost-related non-adherence | 9.4 | 14.7 | 10.9 | 9.5 | 6.3 | 5.8 |
| No prescription drug insurance | 19.0 | 32.4 | 21.9 | 16.9 | 12.9 | 11.9 |
| Age 35-49 | 22.0 | 16.9 | 21.0 | 24.1 | 26.2 | 21.8 |
| Age 50-64 | 26.3 | 19.9 | 21.5 | 25.4 | 28.7 | 35.6 |
| Age 65+ | 29.6 | 41.7 | 34.2 | 29.8 | 22.3 | 20.5 |
| Female | 55.5 | 60.6 | 56.6 | 54.7 | 53.7 | 52.1 |
| Household education: secondary | 16.2 | 26.1 | 20.4 | 15.0 | 12.1 | 8.0 |
| Household education: post-secondary | 78.6 | 59.2 | 73.6 | 82.3 | 86.1 | 90.7 |
| Diabetes | 10.8 | 14.3 | 13.4 | 10.7 | 8.5 | 7.3 |
| High blood pressure | 27.2 | 33.0 | 28.9 | 27.6 | 24.5 | 22.6 |
| High blood cholesterol | 26.9 | 28.8 | 27.9 | 27.2 | 26.1 | 24.6 |
| Mood disorder | 14.8 | 19.5 | 16.7 | 13.9 | 13.5 | 10.7 |
| Anxiety disorder | 18.7 | 23.2 | 19.7 | 18.2 | 18.0 | 14.5 |
| Heart disease or stroke (asked 35+) | 8.8 | 13.2 | 9.8 | 8.7 | 6.5 | 6.2 |
| Musculoskeletal condition | 28.3 | 36.2 | 29.4 | 28.1 | 24.3 | 24.0 |
| Immigrant | 25.7 | 30.1 | 30.2 | 25.1 | 23.3 | 19.9 |
| Visible minority | 21.0 | 24.7 | 24.6 | 20.0 | 19.2 | 16.9 |
| Indigenous identity | 2.2 | 3.3 | 2.2 | 1.9 | 2.3 | 1.4 |
| Respondents (unweighted n) | 39,724 | 7,957 | 8,296 | 7,753 | 7,744 | 7,974 |
| Population represented (weighted, millions) | 18.7 | 3.6 | 3.8 | 3.7 | 3.8 | 3.8 |

No drug insurance: share among respondents answering yes/no (don't know / not stated excluded). Heart disease or stroke asked only at 35+ (younger respondents coded 0). Province shares not shown.

**Table C. Cost-related non-adherence and household income**

| | (1) Raw | (2) + age, sex, province | (3) Equation (1), main | (4) (3) + no insurance |
|---|---:|---:|---:|---:|
| Income quintile 1 (lowest) | 8.92*** | 10.69*** | 9.25*** | 7.34*** |
| | (0.93) | (0.98) | (0.99) | (1.01) |
| Income quintile 2 | 5.15*** | 6.23*** | 5.12*** | 4.56*** |
| | (0.83) | (0.86) | (0.88) | (0.87) |
| Income quintile 3 | 3.73*** | 4.50*** | 3.80*** | 3.39*** |
| | (0.78) | (0.79) | (0.79) | (0.78) |
| Income quintile 4 | 0.49 | 0.70 | 0.22 | 0.15 |
| | (0.61) | (0.61) | (0.63) | (0.62) |
| No prescription drug insurance |  |  |  | 10.49*** |
| |  |  |  | (0.93) |
| Respondents (n) | 39,724 | 39,724 | 39,724 | 38,802 |
| Mean of outcome (%) | 9.4 | 9.4 | 9.4 | 9.2 |

Weighted linear probability models (weight WTS_M); coefficients in percentage points; bootstrap standard errors (1,000 Statistics Canada bootstrap weights) in parentheses. Reference group: income quintile 5 (highest). *** p < 0.01, ** p < 0.05, * p < 0.10. Column 3 adds household education, seven chronic conditions, immigrant, visible minority and Indigenous identity. Column 4 is a sensitivity check on the sample that answered the insurance question yes/no; it shows the gap among people reporting the same coverage and is not a share 'explained' by insurance (insurance partly depends on income).

**Table D. Does the income gap persist within reported drug coverage?**

| | (1) All | (2) Insured | (3) Uninsured | (4) Pooled, interactions |
|---|---:|---:|---:|---:|
| Income quintile 1 (lowest) | 9.28*** | 8.04*** | 5.40* | 8.33*** |
| | (1.01) | (1.08) | (2.86) | (1.06) |
| Income quintile 2 | 5.51*** | 4.39*** | 5.40* | 4.46*** |
| | (0.88) | (0.89) | (2.86) | (0.88) |
| Income quintile 3 | 3.88*** | 2.65*** | 7.36** | 2.68*** |
| | (0.79) | (0.74) | (3.11) | (0.74) |
| Income quintile 4 | 0.27 | 0.45 | -0.99 | 0.35 |
| | (0.62) | (0.60) | (2.70) | (0.61) |
| No prescription drug insurance |  |  |  | 10.73*** |
| |  |  |  | (2.22) |
| Quintile 1 x no insurance |  |  |  | -3.11 |
| |  |  |  | (2.83) |
| Quintile 2 x no insurance |  |  |  | 0.48 |
| |  |  |  | (2.88) |
| Quintile 3 x no insurance |  |  |  | 4.17 |
| |  |  |  | (3.16) |
| Quintile 4 x no insurance |  |  |  | -1.55 |
| |  |  |  | (2.73) |
| Respondents (n) | 38,802 | 31,158 | 7,644 | 38,802 |
| Mean of outcome (%) | 9.2 | 7.2 | 18.0 | 9.2 |

Weighted linear probability models (weight WTS_M); coefficients in percentage points; bootstrap standard errors (1,000 Statistics Canada bootstrap weights) in parentheses. Reference group: income quintile 5 (highest). *** p < 0.01, ** p < 0.05, * p < 0.10. All columns use Equation (1) controls on respondents who answered the insurance question yes/no. Column 4 pools both groups: the Q rows are the gaps among the insured, the interaction rows (QxNoIns) are how much larger or smaller each gap is among the uninsured. Joint test that all four interactions are zero: chi2(4) = 7.0, p = 0.133.

**Table E. Robustness checks**

| | (1) Main | (2) Logit AME | (3) Provincial quintiles | (4) No-Rx coded 0 | (5) Missing kept | (6) Age 18-64 | (7) Age 65+ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Income quintile 1 (lowest) | 9.25*** | 8.99*** | 9.33*** | 5.50*** | 9.25*** | 12.40*** | 2.12** |
| | (0.99) | (0.98) | (0.97) | (0.67) | (0.92) | (1.41) | (0.88) |
| Income quintile 2 | 5.12*** | 4.91*** | 5.21*** | 3.20*** | 5.52*** | 6.25*** | 1.01 |
| | (0.88) | (0.85) | (0.86) | (0.62) | (0.84) | (1.19) | (0.80) |
| Income quintile 3 | 3.80*** | 3.69*** | 3.81*** | 2.17*** | 4.01*** | 4.22*** | 1.34 |
| | (0.79) | (0.79) | (0.77) | (0.54) | (0.74) | (1.01) | (0.90) |
| Income quintile 4 | 0.22 | 0.24 | 0.70 | -0.04 | 0.50 | 0.22 | -0.12 |
| | (0.63) | (0.61) | (0.62) | (0.43) | (0.59) | (0.76) | (0.83) |
| Respondents (n) | 39,724 | 39,724 | 39,724 | 52,718 | 45,729 | 21,624 | 18,100 |
| Mean of outcome (%) | 9.4 | 9.4 | 9.4 | 6.4 | 9.8 | 11.2 | 4.9 |

Weighted linear probability models (weight WTS_M); coefficients in percentage points; bootstrap standard errors (1,000 Statistics Canada bootstrap weights) in parentheses. Reference group: income quintile 5 (highest). *** p < 0.01, ** p < 0.05, * p < 0.10. (2) logit, average marginal effects of each quintile vs Q5. (3) income quintiles ranked within the province (INCDGRPR) instead of nationally. (4) all adults 18+, people without a prescription coded 0. (5) respondents with a missing control kept, with a 'not stated' indicator. (6)-(7) Equation (1) by age group.

**Table F. Tests of H1 (main model)**

| Test | Estimate | SE | z | p |
|---|---:|---:|---:|---:|
| beta1 - beta2 | 4.13 | 1.04 | 3.96 | 0.0000 |
| beta2 - beta3 | 1.32 | 0.92 | 1.44 | 0.0753 |
| beta3 - beta4 | 3.58 | 0.79 | 4.55 | 0.0000 |
| beta4 (Q4 vs Q5) | 0.22 | 0.63 | 0.35 | 0.3646 |
| Joint Wald: all four gaps = 0, chi2(4) | 120.46 |  |  | 0.0000 |
| Joint Wald: four gaps equal, chi2(3) | 102.50 |  |  | 0.0000 |

Differences in percentage points with bootstrap SEs, one-sided p (H1 predicts each difference > 0). Wald rows: statistic and p-value from the bootstrap covariance matrix.

**Table G. Equation (1), all coefficients (appendix)**

| Variable | Coef. (pp) | SE | 95% CI |
|---|---:|---:|---:|
| Constant | 3.91*** | 1.25 | [1.46, 6.36] |
| Income quintile 1 (lowest) | 9.25*** | 0.99 | [7.31, 11.18] |
| Income quintile 2 | 5.12*** | 0.88 | [3.40, 6.84] |
| Income quintile 3 | 3.80*** | 0.79 | [2.25, 5.34] |
| Income quintile 4 | 0.22 | 0.63 | [-1.01, 1.44] |
| Age 35-49 | -2.00* | 1.03 | [-4.01, 0.02] |
| Age 50-64 | -4.11*** | 0.98 | [-6.03, -2.18] |
| Age 65+ | -9.66*** | 1.00 | [-11.61, -7.71] |
| Female | 0.25 | 0.54 | [-0.82, 1.31] |
| Province: NL | 0.66 | 1.42 | [-2.12, 3.43] |
| Province: PE | -2.41 | 2.51 | [-7.32, 2.50] |
| Province: NS | 1.06 | 1.25 | [-1.39, 3.50] |
| Province: NB | 0.10 | 1.26 | [-2.36, 2.57] |
| Province: QC | -1.94*** | 0.68 | [-3.28, -0.60] |
| Province: MB | -0.71 | 1.16 | [-2.97, 1.56] |
| Province: SK | -0.33 | 1.43 | [-3.12, 2.47] |
| Province: AB | 1.57* | 0.85 | [-0.11, 3.24] |
| Province: BC | 1.94** | 0.91 | [0.15, 3.73] |
| Household education: secondary | 3.09*** | 0.90 | [1.33, 4.86] |
| Household education: post-secondary | 2.87*** | 0.79 | [1.32, 4.42] |
| Diabetes | 4.07*** | 0.98 | [2.16, 5.99] |
| High blood pressure | -1.01* | 0.56 | [-2.12, 0.10] |
| High blood cholesterol | 1.21** | 0.60 | [0.03, 2.39] |
| Mood disorder | 6.86*** | 1.09 | [4.72, 8.99] |
| Anxiety disorder | 3.45*** | 0.95 | [1.58, 5.31] |
| Heart disease or stroke (asked 35+) | 0.32 | 0.72 | [-1.10, 1.74] |
| Musculoskeletal condition | 2.87*** | 0.58 | [1.73, 4.01] |
| Immigrant | -0.54 | 0.97 | [-2.43, 1.36] |
| Visible minority | 2.12* | 1.14 | [-0.12, 4.36] |
| Indigenous identity | 1.30 | 1.96 | [-2.55, 5.14] |

n = 39,724; weighted mean of the outcome 9.4%. References: income Q5, age 18-34, male, household education less than secondary, Ontario.

