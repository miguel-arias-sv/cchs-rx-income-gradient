<p><img src="assets/maple-leaf.svg" width="56" alt=""></p>

# Who Skips Prescriptions Because of Cost?

**The income gradient in cost-related prescription non-adherence in Canada, 2022**

Miguel Geovanny Arias Rodas · Department of Economics, University of Windsor
Research paper for ECON 8270 (Research Project), Fall 2026

> **Status:** draft of 5 December 2026. The final version is due 22 December 2026 and will replace the draft PDF.

Use as much or as little of this repository as you need. You can read the paper only, check how a single number was
computed, or rerun the whole analysis. Rerunning needs the survey microdata, which this repository does not include
(see [Data](#data)).

## Start here

| I want to… | Go to |
|---|---|
| Read the paper | [`paper/`](paper/) (PDF) |
| See every estimate in the paper | [`results/main_models/results_tables.md`](results/main_models/results_tables.md) |
| See the chart | [`results/main_models/fig_income_gaps.png`](results/main_models/fig_income_gaps.png) |
| Check how a number was computed | [`code/05_main_models.py`](code/05_main_models.py) |
| Rerun the analysis | [Reproduce](#reproduce) |
| See how the literature was found | [`literature/`](literature/) and [`code/literature/`](code/literature/) |

## The question and the answer

Prescription drugs taken outside hospital are not publicly covered for everyone in Canada. Among adults aged 18 and
older in the ten provinces who had a prescription in the past 12 months, how does cost-related non-adherence (not
filling, skipping, reducing or delaying a prescription because of cost) vary across national household income
quintiles? And does the gap persist among adults who report the same drug insurance status?

Survey-weighted linear probability models on the 2022 Canadian Community Health Survey (39,724 respondents), with
standard errors from Statistics Canada's 1,000 bootstrap weights, give these gaps relative to the highest income
quintile (Q5), in percentage points (standard errors in parentheses):

| Group | Q1 (lowest) | Q2 | Q3 | Q4 |
|---|---:|---:|---:|---:|
| All prescription holders (main model) | 9.25 (0.99) | 5.12 (0.88) | 3.80 (0.79) | 0.22 (0.63) |
| Reporting drug insurance | 8.04 (1.08) | 4.39 (0.89) | 2.65 (0.74) | 0.45 (0.60) |
| Aged 18–64 | 12.40 (1.41) | 6.25 (1.19) | 4.22 (1.01) | 0.22 (0.76) |
| Aged 65 and older | 2.12 (0.88) | 1.01 (0.80) | 1.34 (0.90) | −0.12 (0.83) |

The gradient covers the bottom three quintiles, persists among insured adults, and is concentrated among working-age
adults. The estimates are associations, not causal effects; the paper discusses why.

## Data

The analysis uses the **Canadian Community Health Survey (CCHS) 2022, Public Use Microdata File** (Statistics Canada,
2025), available to members of subscribing institutions through ODESI:
<https://doi.org/10.5683/SP3/FFQB3B>.

The microdata are **not included** here: they are distributed under Statistics Canada's terms, and this repository
does not redistribute them. [`.gitignore`](.gitignore) blocks data files so they cannot be committed by accident.
To rerun, download the two files below and put them in [`data/`](data/):

| File | What it is |
|---|---|
| `cchs_2022_pumf_v1.dta` | Main PUMF file, Stata format (unzip the download) |
| `bsw_stata.zip` | The 1,000 bootstrap replicate weights, Stata format (about 513 MB; keep it zipped) |

Every number published here is an aggregate estimate, and every reported cell has at least 30 respondents.

## Reproduce

Tested with Python 3.14 on Windows (numpy 2.5, pandas 3.0, scipy 1.18, matplotlib 3.11).

```bash
pip install -r requirements.txt

# Main models, robustness checks and H1 tests (about 90 seconds): writes the files in results/main_models/
python code/05_main_models.py --main data/cchs_2022_pumf_v1.dta --bsw data/bsw_stata.zip --out results/main_models

# Chart 1 (needs only the estimates, not the microdata)
python code/06_make_chart.py --est results/main_models/estimates.csv --out results/main_models/fig_income_gaps.png
```

Earlier checks, in the order they were run (each takes the same `--main`, `--bsw` and `--out` arguments):

| Script | What it checks | Output in `results/earlier_checks/` |
|---|---|---|
| `01_descriptive_bootstrap_check.py` | Weighted non-adherence rates by quintile, bootstrap SEs | `cchs2022_bootstrap_results.csv` |
| `02_descriptives_by_quintile.py` | Rates by quintile and reported insurance | `table_by_quintile.csv` |
| `03_prescription_selection_checks.py` | Who has a prescription; coding non-holders as zero | `prescription_selection_checks.csv` |
| `04_heckman_and_insurance_checks.py` | Candidate selection variables; insurance by income and age | `heckman_insurance_checks.csv` |

Literature search (OpenAlex public API, no key needed; results change as new papers appear). Run from an empty
scratch folder: `python code/literature/chase.py .`, then `round2.py`, `shortlist.py` and `biblio.py`.

## Repository layout

```
paper/                 the paper (PDF)
code/                  analysis scripts, numbered in the order they were run
code/literature/       citation-chase scripts (OpenAlex)
results/main_models/   estimates, tests, tables and chart used in the paper
results/earlier_checks/ descriptive and feasibility checks that shaped the final design
literature/            all 563 screened records, with the screening decision for each
data/                  empty: put the CCHS files here (never committed)
```

## How the design changed

The proposal planned a Heckman sample-selection model and a Gelbach decomposition of the share of the income gap
explained by insurance. Following instructor feedback on 26 November 2026, both were dropped: the 2022 public file has
no credible exclusion restriction, and insurance partly depends on income and is misreported. Insurance is instead
studied through stratified and interaction models. Section 3.6 of the paper explains the change, and
`04_heckman_and_insurance_checks.py` holds the checks behind it.

## AI use

Claude (Anthropic) helped write and run the analysis scripts, ran the citation chase, formatted tables and references,
fact-checked the draft and condensed it to the page limit. Gemini (Google) drafted first-version answers to a question
workbook built from the project files. The author chose the questions, methods and interpretations, and verified the
numbers and citations. Appendix B of the paper gives the full disclosure.

## License

- Code: [MIT License](LICENSE).
- Paper text, tables and chart: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- CCHS microdata: © Statistics Canada, not included and not covered by these licenses.

To cite this work, use [`CITATION.cff`](CITATION.cff) (GitHub shows a "Cite this repository" button).
