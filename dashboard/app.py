# Overview page: one-screen answer to the whole project.
# Layout: nav -> title + purpose -> five KPIs -> hero chart (expectations vs CPI
# over all rounds, with the gap shaded) -> three question tiles -> so-what box,
# caveats and data freshness.
# Static: reads only the CSV files in data/app/ (no SQL Server needed).
import sys
from pathlib import Path
from html import escape

import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
from helpers import (COLORS, band, callout, footer, how_to_read, kpi_row, line,
                     load_csv, page_header, require_data, setup_page, show_chart,
                     style_fig, takeaway, tiles, top_nav)

setup_page('Inflation Expectations vs Realized CPI')
top_nav('overview')
page_header('Do households know inflation?',
            'Expectation gap, machine-learning predictions and FX-CPI causality, '
            'built on RBI survey, CPI and exchange-rate data (2013-2026).')

require_data()

rounds = load_csv('rounds_macro.csv')
clf = load_csv('classifier_metrics.csv').sort_values('test_roc_auc', ascending=False)
fm = load_csv('forecast_metrics.csv').sort_values('test_rmse')
fcst_next = load_csv('forecast_next_month.csv')
granger = load_csv('q3_granger_results.csv')

latest = rounds.iloc[-1]
n_rounds = len(rounds)
median_exp, cpi = float(latest['median_expectation']), float(latest['cpi_yoy_at_survey'])
gap, share_high = float(latest['median_gap']), float(latest['share_high_expectation'])

# --- five KPIs -----------------------------------------------------------------
kpi_row([
    ('Survey rounds analysed', f'{n_rounds}', None),
    ('Households (latest round)', f'{int(latest["n_households"]):,}', None),
    ('Median expectation', f'{median_exp:.1f}%', COLORS['expectation']),
    ('Actual CPI (YoY)', f'{cpi:.2f}%', COLORS['cpi']),
    ('Median gap', f'+{gap:.2f} pp', COLORS['gap']),
])

# --- hero chart: expectations vs CPI over all rounds ---------------------------
neg = int((rounds['median_gap'] < 0).sum())
takeaway(f'Households have over-estimated inflation in {n_rounds - neg} of the {n_rounds} '
         f'surveyed rounds: the orange line (expectations) sits above the blue line '
         f'(actual CPI) almost throughout.')
fig = go.Figure()
band(fig, rounds['survey_date'], rounds['cpi_yoy_at_survey'],
     rounds['median_expectation'], COLORS['gap'], 'Expectation gap')
line(fig, rounds['survey_date'], rounds['median_expectation'],
     'Median household expectation', COLORS['expectation'])
line(fig, rounds['survey_date'], rounds['cpi_yoy_at_survey'],
     'Actual headline CPI (YoY)', COLORS['cpi'])
fig.update_yaxes(ticksuffix='%')
style_fig(fig, height=440)
show_chart(fig)
how_to_read('Each point is one bimonthly IESH survey round (2013-2026). Orange = median '
            'inflation expectation of surveyed households; blue = realised headline CPI YoY '
            'in that month. The shaded band is the expectation gap: wider = bigger overestimate.')

# --- three question tiles ------------------------------------------------------
n_sig = int((granger['significant_5pct'] == 1).sum()) if not granger.empty else 0
cards = [dict(
    chip='Q1', title='Expectation gap', color=COLORS['gap'],
    lead=f'Households expect <b>{median_exp:.1f}%</b> inflation vs actual '
         f'<b>{cpi:.2f}%</b>, a <b>+{gap:.2f} pp</b> overestimate.',
    body=f'<b>{share_high:.1f}%</b> of households expect ≥16%. Retirees over-estimate '
         'most, homemakers least: food prices, not headline CPI, anchor what people feel.')]

if not clf.empty:
    b = clf.iloc[0]
    model = escape(b['model'].replace('_', ' ').title())
    cards.append(dict(
        chip='Q2', title='Predicting ≥16% expecters', color=COLORS['forecast'],
        lead=f'<b>{model}</b> flags ≥16% expecters with '
             f'<b>ROC-AUC {b["test_roc_auc"]:.2f}</b>.',
        body=f'PR-AUC <b>{b["test_pr_auc"]:.2f}</b> on held-out households. '
             'Demographics dominate; macro context adds little.'))

if not fcst_next.empty and not fm.empty:
    nxt = fcst_next.iloc[0]
    q3_lead = (f'FX → CPI links tested with Granger; next-month CPI forecast '
               f'<b>{nxt["forecast_cpi_yoy"]:.1f}%</b> '
               f'({str(nxt["date"])[:7]}, {escape(str(fm.iloc[0]["model"]))}).')
else:
    q3_lead = 'FX → CPI links tested with Granger causality.'
cards.append(dict(
    chip='Q3', title='FX → CPI causality', color=COLORS['cpi'], lead=q3_lead,
    body=f'Granger tests across both panels find <b>{n_sig} significant</b> FX → macro '
         'links. USD depreciation feeds food CPI after ~9-12 months, and food inflation '
         'pushes back on the rupee within 6.'))
tiles(cards)

# --- so-what box ----------------------------------------------------------------
callout(
    'So what?',
    'Households systematically over-estimate inflation, and the overestimate is '
    'driven by salient food prices rather than the headline basket. That matters '
    'for policy communication (anchor the food narrative), for targeting (older '
    'households and retirees need different messaging) and for forecasting (FX '
    'shocks show up in food CPI with a 9-12 month lag).',
    note='<b>Caveats</b> Expectations are self-reported and bucketed (midpoints used); '
         'survey covers 19 cities (urban skew); CPI is the combined spliced '
         '2012=100/2024=100 series; Granger causality is prediction-within-sample, '
         'not structural causality.')

footer()
