# Setup Guide - v6 (notebook edition)

Streamlit is static in v6: all SQL runs in SSMS (or from the notebooks before
launch), and the dashboard reads only CSV files.

## 1. Install once

```bash
pip install -r requirements.txt
```

Includes Jupyter (`jupyter lab` or `jupyter notebook`), the ML stack and
Streamlit. XGBoost and LightGBM automatically use your GPU when `nvidia-smi`
is visible; otherwise they train on CPU.

## 2. SQL Server + SSMS (you already have this from v4/v5)

- Server: `HIMANSHU\SQLEXPRESS` (preset in `config.py`)
- Driver: ODBC Driver 17 for SQL Server
- The connection is used only by notebooks 02-06 (read-only, views only).

## 3. Data files

```
data/raw/cpi/table7_cpi_categories.xlsx     (included)
data/raw/fx/table24_daily_fx.xlsx           (included)
data/raw/survey/31.xlsx ... 85.xlsx         (copy yours in; 85.xlsx included)
```

## 4. Run the notebooks in order

1. `00_data_inventory.ipynb` - verifies everything is in place (no database).
2. `01_preprocessing.ipynb` - cleans all three datasets and merges every survey
   round; writes 6 CSVs to `data/processed/`.

## 5. The SSMS step (the only manual SQL work)

1. Connect to `HIMANSHU\SQLEXPRESS` in SSMS.
2. Create the database: `CREATE DATABASE inflation;`
3. Right-click `inflation` -> Tasks -> Import Data -> Flat File Source.
   Import each CSV from `data/processed/`, one at a time, with these exact
   table names (remove the `.csv` the wizard suggests):
   - `cpi_long` from cpi_long.csv
   - `cpi_combined` from cpi_combined.csv
   - `fx_daily` from fx_daily.csv
   - `fx_monthly` from fx_monthly.csv
   - `survey_households` from survey_households.csv
   - `survey_rounds_index` from survey_rounds_index.csv
   (In the wizard's Column Mappings page, check that the date columns land as
   date or nvarchar - either works, the views TRY_CAST everything.)
4. Open `sql/01_views.sql` in SSMS and press F5. It creates the 9 analysis
   views and prints a row-count smoke test at the end - every count must be > 0.

## 6. Analysis notebooks

3. `02_q1_expectation_gap.ipynb`
4. `03_q2_ml_high_expectation.ipynb` (trains the classifier; GPU if available)
5. `04_q2_forecasting.ipynb` (trains 6 forecasters; GPU if available)
6. `05_q3_granger.ipynb`
7. `06_export_for_app.ipynb` (must be last - it checks completeness)

Each notebook writes its outputs to `data/app/` as CSV.

## 7. Launch the dashboard

```bash
streamlit run dashboard/app.py
```

No SQL Server needed at this point - the dashboard reads `data/app/` only.
Re-run the notebooks any time the data changes; restart Streamlit to refresh.

## Troubleshooting

**Notebook 02: `Cannot open server "HIMANSHU\SQLEXPRESS" requested by the login`**
Check the SQL Server (SQLEXPRESS) service is running (services.msc) and SQL
Server Browser is started for named instances.

**Notebook: view does not exist**
Re-run `sql/01_views.sql` in SSMS. Every notebook reads only views
(`v_rounds_macro`, `v_households_enriched`, ...), created by that script.

**Import wizard: date columns became nvarchar**
That is fine - the views wrap every column in `TRY_CAST`, so both date and
nvarchar imports work.

**Dashboard: "Dashboard data not found in data/app/"**
Run notebooks 02-06 (in order) after completing the SSMS step.

**GPU not used**
Run `nvidia-smi` in a terminal. If it fails, the notebook reports
`GPU available: False` and trains on CPU. For XGBoost on Windows GPU, install
the standard `pip install xgboost` (CUDA support is built in since 2.0).

**LightGBM GPU error**
LightGBM's pip wheel may lack GPU support; the notebook catches the error and
retrains on CPU automatically.
