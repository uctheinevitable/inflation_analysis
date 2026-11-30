# Inflation Expectations vs Realized CPI

**Do households know inflation? Measure the gap between what they expect and what prices actually did, predict who over-expects, and test whether the rupee moves prices.**

Three public Reserve Bank of India datasets - the Inflation Expectations Survey of Households, the category-level CPI and the daily USD/INR exchange rate - are cleaned and merged in seven Jupyter notebooks, aggregated through SQL Server views, and summarized in a five-page Streamlit dashboard. Every number on screen traces back to a notebook cell and a SQL view.

<!-- SCREENSHOT 01: run the dashboard (streamlit run dashboard/app.py), open the Overview page in a maximized browser and capture the full page. Save as docs/screenshots/01_overview.png -->
![Dashboard Overview page: three question headlines, five KPI cards and the expectations-vs-CPI hero chart](docs/screenshots/01_overview.png)

---

## Table of contents

1. [What problem does it solve?](#what-problem-does-it-solve)
2. [How it works](#how-it-works)
3. [Models and results](#models-and-results)
4. [Using the dashboard](#using-the-dashboard)
5. [The SQL layer](#the-sql-layer)
6. [Getting started](#getting-started)
7. [Project structure](#project-structure)
8. [The notebooks](#the-notebooks)
9. [Data](#data)
10. [Limitations](#limitations)
11. [Future ideas](#future-ideas)
12. [Tech stack](#tech-stack)

---

## What problem does it solve?

Every two months the Reserve Bank of India asks roughly 6,000 urban households what they think inflation is. The median answer is almost always higher than the official CPI number - and by a lot. That gap is not a curiosity: it drives wage demands, savings choices and how people react to policy.

The raw material arrives as three unrelated Excel releases: a survey file per round, a CPI table and a daily exchange-rate table. This project joins them and turns the result into three precise questions:

| Question | What it asks | Answered with |
|---|---|---|
| **Q1 - Expectation gap** | How far are household inflation expectations from realized CPI, how did the gap move from 2013 to 2026, and which groups (age, gender, occupation, city) over-estimate most? | Medians per survey round, gap = expectation - actual CPI, breakdowns by four demographics |
| **Q2 - Prediction** | Can a model flag households that report high expectations (>=16%)? And can ML beat seasonal baselines at forecasting next-month CPI? | Logistic regression, Random Forest and XGBoost classifier; six forecasters on a 12-month holdout |
| **Q3 - Causality** | Does rupee depreciation help predict CPI - and do prices feed back into the rupee? | ADF stationarity tests, pairwise Granger causality on two panels, VAR with impulse response |

Here is one round of the Q1 answer, so the idea is concrete (Round 85, Sep-2026, 5,987 households):

| Measure | Value |
|---|---|
| Median expected inflation | 8.5% |
| Realized CPI (YoY) that month | 5.54% |
| Gap (expectation - actual) | +2.96 pp |
| Households expecting >=16% | 15.0% |

Run over every round since 2013, the same computation becomes a time series: the expectation line sits above the CPI line almost throughout, and the gap widens when food inflation spikes. Households anchor to the prices they see every week, not to the headline basket. That is the core finding the dashboard walks through: what the gap is, who it is largest for, how predictable high expectations are, and whether exchange-rate moves reach CPI with a lag.

---

## How it works

```
RBI Excel files (survey Table 40, CPI Table 7, FX Table 24)
   |
   v
00_data_inventory.ipynb          verify files, sheets, coverage
01_preprocessing.ipynb           clean CPI + FX, merge every survey round
   |                             -> 6 CSVs in data/processed/
   v
SQL Server (one manual step in SSMS)
   |                             import the 6 CSVs as tables,
   |                             run sql/01_views.sql -> 9 views
   v
02_q1_expectation_gap.ipynb      gap per round + per demographic group
03_q2_ml_high_expectation.ipynb  train the >=16% classifier
04_q2_forecasting.ipynb          train six CPI forecasters
05_q3_granger.ipynb              Granger + VAR + impulse response
   |
   v
06_export_for_app.ipynb          completeness check + freshness metadata
   |
   v
data/app/*.csv                   17 static files - all the dashboard reads
   |
   v
streamlit run dashboard/app.py   five pages, no database at view time
```

1. **Inventory.** Notebook 00 lists what is on disk, checks sheet structures and reports date and round coverage, so surprises surface before any cleaning starts.
2. **Clean and merge.** Notebook 01 splices the two CPI base years (2012=100 and 2024=100) on their overlap, aggregates the daily FX table to month ends, and parses every survey round from its own Excel layout. The output is six tidy CSVs.
3. **Load into SQL Server.** One manual step in SSMS: import the six CSVs as tables and run `sql/01_views.sql`. It creates the nine analysis views - all alignment joins, `PERCENTILE_CONT` medians and per-group window aggregations happen here, once, in the database.
4. **Model.** Notebooks 02-05 read only those views and do the statistics in pandas: gap aggregates, the classifier, the forecasters, the causality tests.
5. **Export.** Notebook 06 verifies every dashboard file exists and is fresh, and writes the metadata shown in the dashboard footer.
6. **Show.** The Streamlit dashboard reads `data/app/` only - it never touches SQL Server, so it starts instantly and works on any machine.

---

## Models and results

Three classifiers compete on the same task - predict which households report >=16% inflation - scored with 5-fold cross-validation plus a 20% holdout that is never used for training.

| Model | Idea | CV ROC-AUC | Holdout ROC-AUC | Holdout PR-AUC | Holdout accuracy |
|---|---|---|---|---|---|
| **Logistic regression** | Linear baseline on one-hot demographics + macro context | 0.72 +/- 0.01 | **0.71** | 0.27 | 0.63 |
| **Random Forest** | 300 trees on the same features | 0.72 +/- 0.01 | 0.71 | **0.29** | 0.63 |
| XGBoost | Gradient boosting (GPU when one is present) | 0.70 +/- 0.02 | 0.68 | 0.26 | 0.62 |

Six forecasters compete on the same 12 held-out months of CPI (Oct-2025 to Sep-2026). Error is in percentage points.

| Model | Idea | RMSE | MAE |
|---|---|---|---|
| **XGBoost + lags** | Gradient boosting on 12 CPI lags + FX | **0.61** | **0.50** |
| Random Forest + lags | Same features, bagged trees | 0.69 | 0.62 |
| 3-month moving average | Mean of the last three months | 1.00 | 0.88 |
| Seasonal naive | Value from the same month last year | 2.99 | 2.46 |

The winning model's next-month point forecast is **6.1%** with a 95% interval of **4.8 - 7.3%** (Nov-2026). For Q3, the pairwise Granger tests find that INR depreciation significantly improves predictions of both headline and food CPI at lags 9-12 (all p < 0.02), and that CPI feeds back into the rupee at lags 5-6 (p < 0.05). The Q3 dashboard page shows the full p-value matrix for both panels.

**How to read this**

- Logistic regression and Random Forest finish in a dead heat; the run cannot separate them. XGBoost lands two to three points of ROC-AUC behind.
- ROC-AUC around 0.7 means demographics plus macro context carry real but moderate signal. Only about 15% of households are positives, which is why PR-AUC sits near 0.3 - the class is rare.
- City dummies dominate the feature ranking, followed by age and occupation; the macro context at the survey date (CPI, FX) contributes almost nothing.
- The lag models roughly halve the seasonal-naive error (0.61 vs 2.99 pp RMSE). MAPE is exported as well, but months of near-zero inflation inflate it - RMSE and MAE in percentage points are the fair yardsticks.
- SARIMAX (with FX as an exogenous input) and LightGBM compete as well; their rows appear in the metrics file once their packages import cleanly. Both are in `requirements.txt`.

> **Reference run.** These numbers come from the shipped reference run. The forecasting table uses the full CPI history, so it reproduces as-is; the classifier table reflects the one bundled survey round (Round 85, Sep-2026, 5,987 households). Drop rounds 31-84 into `data/raw/survey/` and re-run notebooks 01-06 to refresh every number with the full 2013-2026 history.

<!-- SCREENSHOT 02: on the dashboard, open the Q2 page and capture the classifier section (metrics table + feature importance chart). Save as docs/screenshots/02_q2_classifier.png -->
![Q2 page, classifier section: metrics table and feature importance ranking](docs/screenshots/02_q2_classifier.png)

---

## Using the dashboard

```bash
streamlit run dashboard/app.py
```

No SQL Server is needed at view time - the dashboard reads static CSV exports. Re-run the notebooks and restart Streamlit to refresh it. Color language is fixed across every chart: **CPI is always blue, expectations are always orange, gaps are red, forecasts are teal.**

**Overview.** The one-screen answer: three question headlines, five KPI cards (rounds analysed, households in the latest round, median expectation, actual CPI, median gap), the hero chart with the gap shaded between the two lines, one tile per question, and a so-what box with the caveats.

**Q1 Expectation gap.** A sidebar filters the raw household table (survey round, age group, gender, occupation, city) and every statistic on the page - including the demographic charts - recomputes from the filtered rows, just like the app recomputes medians in pandas. Five KPIs, the expectations-vs-CPI time series, and gap breakdowns by age, occupation, gender and city.

<!-- SCREENSHOT 03: on the Q1 page, pick a round and one age filter in the sidebar, then capture the KPI row plus the gap-over-rounds chart. Save as docs/screenshots/03_q1_gap.png -->
![Q1 page: KPI row and the expectation-vs-CPI chart across rounds](docs/screenshots/03_q1_gap.png)

**Q2 ML results.** Classifier metrics (cross-validation and holdout), the feature importance ranking, the forecaster league table, the holdout overlay of actual vs predicted CPI, and the next-month forecast with its 95% interval.

<!-- SCREENSHOT 04: still on the Q2 page, capture the forecaster section: metrics table, holdout overlay and next-month forecast. Save as docs/screenshots/04_q2_forecast.png -->
![Q2 page, forecaster section: model comparison and next-month forecast with 95% interval](docs/screenshots/04_q2_forecast.png)

**Q3 Granger causality.** The survey panel chart, the Granger p-value heatmap (toggle between the bimonthly survey panel and the monthly macro cross-check), the significant-directions table, ADF stationarity checks, and the USD-shock impulse response once the panel is long enough.

<!-- SCREENSHOT 05: on the Q3 page, set the panel toggle to bimonthly (after your full 55-round run) and capture the p-value heatmap and significant findings table. Save as docs/screenshots/05_q3_granger.png -->
![Q3 page: Granger p-value heatmap and the significant directions table](docs/screenshots/05_q3_granger.png)

**Data and methods.** Sources, the pipeline, the cleaning steps, previews of each processed table, and the caveats behind every number.

<!-- SCREENSHOT 06: capture the Data and methods page (collapse or expand the previews as you prefer). Save as docs/screenshots/06_data_methods.png -->
![Data and methods page: sources, pipeline and table previews](docs/screenshots/06_data_methods.png)

Every page ends with the same footer: which tables feed the project, the latest round label and household count, and when the exports were generated.

---

## The SQL layer

All heavy data lifting happens in SQL Server, written once and re-runnable, not in Python at report time. `sql/01_views.sql` creates nine views with `CREATE OR ALTER` (safe to re-run) and ends with a row-count smoke test - every count must be greater than zero.

| View | What it returns |
|---|---|
| `v_households_enriched` | Every household joined to CPI and FX at its survey month - the analysis grain |
| `v_rounds_macro` | One row per round: household count, median and mean expectation, CPI, food CPI, USD/INR, gaps, share expecting >=16% |
| `v_bimonthly_timeseries` | The Q3 survey panel: per-round medians with macro context |
| `v_monthly_macro` | Monthly CPI by category joined to FX - the forecasting panel |
| `v_q1_by_round`, `v_q1_by_age`, `v_q1_by_gender`, `v_q1_by_occupation`, `v_q1_by_city` | The Q1 aggregates, one row per round and group |

- Medians use `PERCENTILE_CONT(0.5) WITHIN GROUP`; the per-group aggregates are window functions.
- Every column is wrapped in `TRY_CAST`, so it does not matter how the import wizard typed the CSV columns.
- Notebooks 02-06 only `SELECT` from views - no table writes after the initial import.
- `sql/example_queries.sql` holds eleven ready-to-run exploration batches for SSMS.

<!-- SCREENSHOT 07: in SSMS, run the smoke test at the bottom of 01_views.sql and capture the Object Explorer plus the nine views with their row counts. Save as docs/screenshots/07_ssms_views.png -->
![SSMS: the nine analysis views and the smoke-test row counts](docs/screenshots/07_ssms_views.png)

---

## Getting started

**You need:** Python 3.10 or newer, SQL Server (Express is fine) with SSMS and ODBC Driver 17, and the three RBI Excel files. A GPU is optional: notebooks 03 and 04 detect `nvidia-smi` automatically - XGBoost trains with `device='cuda'`, LightGBM tries its GPU build, and everything falls back to CPU when no GPU is present.

`config.py` is preset for `HIMANSHU\SQLEXPRESS` with Windows authentication. Override with the environment variables `DB_SERVER`, `DB_NAME`, `DB_UID` and `DB_PWD` if your server differs.

### 1. Clone and install

```bash
git clone <your-repo-url>
cd inflation-expectations
pip install -r requirements.txt
```

### 2. Put the data in place

```
data/raw/cpi/table7_cpi_categories.xlsx     (bundled)
data/raw/fx/table24_daily_fx.xlsx           (bundled)
data/raw/survey/31.xlsx ... 85.xlsx         (copy your rounds in; 85.xlsx is bundled)
```

### 3. Run notebooks 00 and 01 (no database needed)

Notebook 00 verifies the files; notebook 01 writes six clean CSVs to `data/processed/`: `cpi_long`, `cpi_combined`, `fx_daily`, `fx_monthly`, `survey_households`, `survey_rounds_index`.

### 4. The one manual SQL step

1. In SSMS: `CREATE DATABASE inflation;`
2. Right-click the database, Tasks, Import Data, Flat File Source - import each CSV from `data/processed/` with these exact table names: `cpi_long`, `cpi_combined`, `fx_daily`, `fx_monthly`, `survey_households`, `survey_rounds_index`.
3. Open `sql/01_views.sql` and press F5. All nine views appear and the smoke test prints - every count must be greater than zero.

### 5. Run notebooks 02 to 06 (in order; 06 must be last)

Each one reads the views and writes its results to `data/app/` as CSV.

### 6. Start the dashboard

```bash
streamlit run dashboard/app.py
```

Troubleshooting (server not found, views missing after import, GPU not used) is in `setup_guide.md`.

---

## Project structure

```
inflation-expectations/
|-- dashboard/
|   |-- app.py                    Overview page and entry point
|   |-- helpers.py                CSV loaders, palette, chart styling
|   |-- pages/                    Q1, Q2, Q3 and Data & Methods pages
|   `-- .streamlit/config.toml    Dashboard theme
|-- notebooks/                    The pipeline, run in order 00 to 06
|-- sql/
|   |-- 01_views.sql              The 9 analysis views + smoke test
|   `-- example_queries.sql       11 exploration batches for SSMS
|-- data/
|   |-- raw/                      RBI Excel files (survey round 85 bundled)
|   |-- processed/                6 clean CSVs (created by notebook 01)
|   `-- app/                      17 static export files (created by notebooks 02-06)
|-- config.py                     SQL Server connection settings
|-- db.py                         Read-only view access for the notebooks
|-- requirements.txt              Library list
`-- setup_guide.md                Detailed setup and troubleshooting
```

`data/processed/` and `data/app/` are rebuilt by the notebooks, so they can be excluded from version control; `data/raw/survey/` holds whatever rounds you add.

---

## The notebooks

| # | Notebook | What it does |
|---|---|---|
| 00 | `00_data_inventory` | Files on disk, sheet structure, date coverage, round coverage. No database needed |
| 01 | `01_preprocessing` | Splices the CPI base years, aggregates FX to monthly, merges every survey round; writes 6 CSVs |
| 02 | `02_q1_expectation_gap` | Gap per round and per demographic group, straight from the views |
| 03 | `03_q2_ml_high_expectation` | Logistic / Random Forest / XGBoost classifier with 5-fold CV and a 20% holdout; ROC and PR curves, confusion matrix, feature importance |
| 04 | `04_q2_forecasting` | Seasonal naive, 3-month moving average, SARIMAX, XGBoost, LightGBM and Random Forest on a 12-month holdout; next-month point forecast with a 95% interval |
| 05 | `05_q3_granger` | ADF tests, pairwise Granger on both panels, VAR and impulse response |
| 06 | `06_export_for_app` | Verifies every dashboard file exists and is fresh; must run last |

Run order matters: 00 and 01 first, then the SSMS step, then 02-06 top to bottom. The training notebooks print progress as they go - fit tables, fold-by-fold scores, holdout charts - so the whole training process is visible in one place.

<!-- SCREENSHOT 08: open notebook 04 in Jupyter after a run and capture the training-progress cells (GPU flag, per-model holdout table, holdout chart). Save as docs/screenshots/08_notebook_training.png -->
![Notebook 04 in Jupyter: GPU detection, model training progress and the holdout comparison chart](docs/screenshots/08_notebook_training.png)

---

## Data

| Source | What it provides |
|---|---|
| **Inflation Expectations Survey of Households** (RBI Table 40) | Bimonthly rounds 31-85, Mar-2013 to Sep-2026; about 6,000 households per round in 19 cities; age group, gender, occupation and city; current-period inflation expectations |
| **CPI** (RBI Table 7) | Monthly year-on-year index for headline CPI plus eight categories (food and beverages, fuel and light, housing, health, education, transport and communication, clothing and footwear, pan and tobacco, misc) |
| **Exchange rate** (RBI Table 24) | Daily USD/INR, aggregated to month-end levels and year-on-year depreciation |

Notes on the data:

- Expectations are collected as buckets ("8-9%", "10-15%"), so each answer is converted to its bucket midpoint; a household counts as a **high expecter** at >=16%.
- The CPI file combines the 2012=100 and 2024=100 series; notebook 01 splices them on the overlapping months.
- Round 85 is bundled so the dashboard runs immediately; add rounds 31-84 and re-run to analyse the full history. All three sources are public RBI releases.

---

## Limitations

- **Urban skew.** The survey covers 19 cities; rural households are absent.
- **Bucketed answers.** Midpoints smooth the distribution - the tails are coarser than they look.
- **Bundled demo round.** With only Round 85 in `data/raw/survey/`, survey-dependent results (Q1 medians, the classifier, the bimonthly Granger panel) reflect one round until the full set is added.
- **Granger is not causation.** It tests whether one series improves in-sample prediction of another; it says nothing about structural mechanisms.
- **Rare positives.** With roughly 15% of households expecting >=16%, PR-AUC stays low even for a decent classifier.
- **Spliced CPI.** The base-year change leaves a small seam at the overlap, which lands inside the sample.
- **Mixed frequencies.** Expectations are bimonthly, CPI and FX are monthly; the survey panel has half the observations of the macro panel.

---

## Future ideas

- Add the RBI Survey of Professional Forecasters and compare households against professionals on the same rounds.
- Model the gap asymmetrically: what drives over-estimation may differ from what drives under-estimation.
- Retrain the classifier round by round and track how feature importance drifts over 2013-2026.
- Ensemble the best tree model with SARIMAX instead of picking one winner.
- Bootstrap confidence bands around the median gaps.
- A what-if page: shock the rupee in the VAR and watch the CPI response path.
- City-level CPI in place of the national index, so the gap is measured against the prices each city actually sees.

---

## Tech stack

Python, Jupyter, pandas, scikit-learn, XGBoost, LightGBM, statsmodels (SARIMAX, VAR, Granger, ADF), SQL Server and SSMS (views, window functions, `PERCENTILE_CONT`), pyodbc and SQLAlchemy, Streamlit, Plotly.

---

Feedback, ideas and bug reports are welcome - open an issue on the repository.
