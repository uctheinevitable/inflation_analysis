# Data sources page: where the data came from, what it looks like, and what
# to keep in mind when reading the dashboard - with small previews of the
# processed and final tables.
# Static: reads only the CSV files in data/ (no SQL Server needed).
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from helpers import (COLORS, bullets, footer, page_header, section, setup_page,
                     show_df, table, top_nav)

setup_page('Data sources')
top_nav('sources')
page_header('Data sources',
            'Where the data comes from, what it looks like, and the caveats to '
            'keep in mind when reading the dashboard.',
            chip='Sources', color=COLORS['violet'], small=True)

# --- sources ---------------------------------------------------------------------
section('Sources')
table({
    'Dataset': ['IESH survey (Table 40)', 'CPI category-wise (Table 7)', 'Daily FX (Table 24)'],
    'Provider': ['RBI', 'RBI', 'RBI'],
    'Frequency': ['Bimonthly rounds (Mar-2013 to Sep-2026)', 'Monthly', 'Daily'],
    'Scope': ['Unit-level, 19 cities', '10 matched categories, 2012/2024 bases spliced',
              'USD, GBP, EUR, JPY per INR'],
    'SQL tables': ['<code>survey_households</code>, <code>survey_rounds_index</code>',
                   '<code>cpi_long</code>, <code>cpi_combined</code>',
                   '<code>fx_daily</code>, <code>fx_monthly</code>'],
})

# --- previews ----------------------------------------------------------------------
section('Previews', 'A few rows from each key table: the processed data as imported, '
                    'and the final analysis view.')

ROOT = Path(__file__).resolve().parent.parent.parent
PROCESSED = ROOT / 'data' / 'processed'
APP = ROOT / 'data' / 'app'


def preview(title, path, note, n=5):
    with st.expander(title, expanded=False):
        try:
            df = pd.read_csv(path).head(n)
        except Exception as e:
            st.error(str(e))
            return
        st.caption(f'{note} - {len(df)} rows shown, {df.shape[1]} columns.')
        show_df(df)


preview('Processed | survey_households (merged from every round, imported into SQL)',
        PROCESSED / 'survey_households.csv',
        'One row per household, one column per survey question')
preview('Processed | cpi_long (as parsed from Table 7)',
        PROCESSED / 'cpi_long.csv',
        'Long format: one row per (month, category, base year)')
preview('Processed | fx_daily (as parsed from Table 24)',
        PROCESSED / 'fx_daily.csv',
        'Daily rupee rates against four currencies')
preview('App | households.csv (the analysis view exported by notebook 02)',
        APP / 'households.csv',
        'Households joined to CPI and FX at their survey month; gap_vs_actual is the Q1 measure')
preview('App | rounds_macro.csv (one row per survey round)',
        APP / 'rounds_macro.csv',
        'Medians computed in T-SQL with PERCENTILE_CONT, exported by notebook 02')
preview('App | forecast_next_month.csv (the winning forecaster\'s call)',
        APP / 'forecast_next_month.csv',
        'Point forecast + 95% interval from holdout residuals')

# --- caveats -------------------------------------------------------------------------
section('Caveats')
bullets([
    'Expectations are self-reported and bucketed; midpoints are a smoothing assumption.',
    'The survey covers 19 Indian cities, so conclusions are urban.',
    'CPI is the combined spliced 2012=100 / 2024=100 series; category mapping across the two '
    'classifications is close but not perfect.',
    'Granger causality is in-sample predictive precedence, not structural causality.',
    'Classifier metrics reflect a ~15% positive base rate: PR-AUC is the honest headline there.',
    'Forecasts are 1-month-ahead point estimates with intervals from holdout residuals.',
])

footer()
