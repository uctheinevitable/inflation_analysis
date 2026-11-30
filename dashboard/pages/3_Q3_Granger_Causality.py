# Q3 page: Granger causality - stationarity, the bimonthly survey panel
# (FX / CPI vs household expectations, the primary test), the monthly macro
# panel Granger results, and the USD -> CPI impulse response.
# Static: reads only the CSV files in data/app/.
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from helpers import (COLORS, band, footer, how_to_read, kpi_row, line, load_csv,
                     load_csv_if_exists, md, page_header, require_data, section,
                     setup_page, show_chart, show_df, style_fig, takeaway, top_nav)

setup_page('Q3 - Granger Causality')
top_nav('q3')
page_header('Granger causality: does the rupee move inflation?',
            'Does INR depreciation help predict CPI, and do prices feed back into the '
            'rupee? Tested on the monthly macro panel alongside the bimonthly survey panel.',
            chip='Q3', color=COLORS['cpi'], small=True)

require_data()

bim = load_csv('bimonthly_panel.csv').sort_values('survey_date')
granger = load_csv_if_exists('q3_granger_results.csv')
stat = load_csv('q3_stationarity.csv')
cpi_hist = load_csv('cpi_history.csv').sort_values('date')

kpi_row([
    ('Survey rounds in panel', f'{len(bim)}', None),
    ('Monthly observations', f'{len(cpi_hist)}', None),
    ('Significant links found',
     f"{int((granger['significant_5pct'] == 1).sum()) if not granger.empty else 0}",
     COLORS['forecast']),
])

# --- bimonthly survey panel: the hero of Q3 ------------------------------------
section('Survey panel', 'Expectations alongside CPI and FX')
takeaway(f'Across {len(bim)} bimonthly rounds, expectations (orange) track above '
         'actual CPI (blue): the gap from Q1, now visible as a time series.')
fig = go.Figure()
band(fig, bim['survey_date'], bim['cpi_yoy'], bim['median_expectation'],
     COLORS['gap'], 'Expectation gap')
line(fig, bim['survey_date'], bim['median_expectation'],
     'Median expectation', COLORS['expectation'])
line(fig, bim['survey_date'], bim['cpi_yoy'], 'Actual CPI (YoY)', COLORS['cpi'])
fig.update_yaxes(ticksuffix='%')
style_fig(fig, height=360)
show_chart(fig)
how_to_read('Bimonthly medians from the merged 2013-2026 IESH rounds. The persistent '
            'orange-over-blue pattern is the expectation gap from Q1, now visible as a time series.')


# --- Granger heatmap -------------------------------------------------------------
# p < 0.05 (significant) glows mint, 0.05-0.10 (marginal) is violet, the rest fades out.
P_SCALE = [[0.0, '#62E6C6'], [0.25, '#3FB89F'], [0.2501, '#5A5FB8'],
           [0.5, '#2F3470'], [1.0, '#1A1D3D']]


def granger_heatmap(pivot):
    x = [str(c) for c in pivot.columns]
    y = list(pivot.index)
    fig = go.Figure(go.Heatmap(
        z=pivot.values.astype(float), x=x, y=y, zmin=0, zmax=0.2,
        colorscale=P_SCALE, showscale=False, xgap=4, ygap=4,
        hovertemplate='%{y}<br>lag %{x}: p = %{z:.3f}<extra></extra>'))
    for i, pair in enumerate(y):
        for j, lag in enumerate(x):
            p = pivot.iloc[i, j]
            if pd.isna(p):
                continue
            fig.add_annotation(
                x=lag, y=pair, text=f'{p:.3f}', showarrow=False,
                font=dict(size=11.5, color='#062B24' if p < 0.05 else '#C9CCEF'))
    style_fig(fig, height=max(280, 48 * len(y) + 90), grid=None, hovermode='closest')
    fig.update_xaxes(type='category', title='Lag')
    fig.update_yaxes(autorange='reversed', automargin=True)
    return fig


section('Granger test results')
if granger.empty:
    st.info('Run notebooks/05_q3_granger.ipynb first (the bimonthly panel needs >= 20 rounds).')
else:
    takeaway('Mint cells (p < 0.05) mark lags where the row variable significantly '
             'improves prediction of the column variable. Read left-to-right: early '
             'mint = fast transmission.')
    # Monthly panel shown by default - the macro cross-check.
    freq = 'monthly'
    sub = granger[granger['freq'] == freq]
    if sub.empty:
        st.info(f'No {freq} results available.')
    else:
        sub = sub.copy()
        sub['pair'] = sub['cause'] + ' → ' + sub['effect']
        pivot = sub.pivot(index='pair', columns='lag', values='ssr_ftest_p')
        show_chart(granger_heatmap(pivot))
        how_to_read('Each row is one causal direction, each column a lag length in '
                    'months. Mint = significant at 5%, violet = marginal (5-10%), '
                    'dark = not significant.')
        sig = sub[sub['significant_5pct'] == 1]
        if not sig.empty:
            takeaway('These are the directions that pass the 5% significance bar: '
                     'the story Q3 tells.')
            summary = (sig.groupby(['cause', 'effect'])
                       .agg(n_lags=('lag', 'count'), min_p=('ssr_ftest_p', 'min'),
                            lags=('lag', lambda x: ', '.join(map(str, sorted(x)))))
                       .reset_index().sort_values('min_p'))
            show_df(summary.rename(columns={
                'cause': 'Cause', 'effect': 'Effect', 'n_lags': 'Significant lags',
                'min_p': 'Smallest p', 'lags': 'Lag list'}))

# --- stationarity ----------------------------------------------------------------
if not stat.empty:
    with st.expander('Stationarity checks (ADF)', expanded=False):
        st.caption('Non-stationary series were first-differenced before testing - '
                   'otherwise Granger p-values are spurious.')
        show_df(stat.rename(columns={'series': 'Series', 'adf_pvalue': 'ADF p-value',
                                     'verdict': 'Verdict'}))

# --- IRF image -------------------------------------------------------------------
irf_path = Path(__file__).resolve().parent.parent.parent / 'data' / 'app' / 'q3_var_irf.png'
if irf_path.exists():
    section('Impulse response', 'USD shock → CPI')
    takeaway('A one-standard-deviation depreciation shock builds into CPI over '
             'roughly a year, matching the significant Granger lags.')
    # The PNG is exported by notebook 05 on a white background; this recolours it
    # for the dark UI. Re-export it with a dark style to remove the filter.
    md('<style>.stApp [data-testid="stImage"] img{border-radius:16px;'
       'filter:invert(.9) hue-rotate(180deg) brightness(1.1) contrast(.95)}</style>')
    st.image(str(irf_path))

footer()
