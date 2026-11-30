# Q1 page: the expectation gap - headline KPIs, gap over all rounds, and
# demographic breakdowns (age, gender, occupation, city), filtered in pandas
# on the static households.csv exported by notebook 02.
import sys
from pathlib import Path

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from helpers import (COLORS, band, footer, how_to_read, kpi_row, line, load_csv,
                     md, page_header, require_data, round_bars, setup_page,
                     show_chart, style_fig, takeaway, top_nav)

setup_page('Q1 - Expectation Gap', sidebar=True)
top_nav('q1')
page_header('Expectation gap: how far off are households?',
            'Household inflation expectations vs realised CPI, by round and by '
            'demographic group.',
            chip='Q1', color=COLORS['gap'], small=True)

require_data()

rounds = load_csv('rounds_macro.csv')
hh = load_csv('households.csv')

# --- filters (pandas on the static export; no SQL at view time) ---------------
with st.sidebar:
    md('<div class="side-title">Filters</div>')
    round_label = st.selectbox('Survey round', rounds['round_label'].tolist(),
                               index=len(rounds) - 1)
    f_age = st.multiselect('Age group', sorted(hh['age_group'].dropna().unique()))
    f_gender = st.multiselect('Gender', sorted(hh['gender'].dropna().unique()))
    f_occ = st.multiselect('Occupation', sorted(hh['occupation'].dropna().unique()))
    f_city = st.multiselect('City', sorted(hh['city_name'].dropna().unique()))

sel = hh[hh['round_label'] == round_label]
for col, picked in [('age_group', f_age), ('gender', f_gender),
                    ('occupation', f_occ), ('city_name', f_city)]:
    if picked:
        sel = sel[sel[col].isin(picked)]

if sel.empty:
    st.warning('No households match the selected filters.')
    st.stop()

row = rounds.loc[rounds['round_label'] == round_label].iloc[0]
sel_date = str(row['survey_date'])[:10]
cpi_at = float(row['cpi_yoy_at_survey'])

n = len(sel)
median_exp = float(sel['view_current_num'].median())
median_gap = float(sel['gap_vs_actual'].median())
share_high = float(sel['high_expectation'].mean()) * 100

kpi_row([
    ('Households', f'{n:,}', None, round_label),
    ('Median expectation', f'{median_exp:.1f}%', COLORS['expectation']),
    ('Actual CPI', f'{cpi_at:.2f}%', COLORS['cpi']),
    ('Median gap', f'{median_gap:+.2f} pp', COLORS['gap']),
    ('Expecting ≥16%', f'{share_high:.1f}%', None),
])

# --- gap over all rounds -------------------------------------------------------
takeaway('The gap widens when food inflation spikes: households anchor to the '
         'prices they see weekly, so expectation overshoot follows food, not headline CPI.')
fig = go.Figure()
band(fig, rounds['survey_date'], rounds['cpi_yoy_at_survey'],
     rounds['median_expectation'], COLORS['gap'], 'Expectation gap')
line(fig, rounds['survey_date'], rounds['median_expectation'],
     'Median expectation', COLORS['expectation'])
line(fig, rounds['survey_date'], rounds['cpi_yoy_at_survey'],
     'Actual CPI (YoY)', COLORS['cpi'])
# marker for the round picked in the sidebar
fig.add_shape(type='line', x0=sel_date, x1=sel_date, y0=0, y1=1, yref='paper',
              line=dict(color=COLORS['muted'], width=1, dash='dot'))
fig.update_yaxes(ticksuffix='%')
style_fig(fig, height=380)
show_chart(fig)
how_to_read('Bimonthly rounds 2013-2026. Orange above blue = households over-estimating. '
            'The dotted vertical line marks the round selected in the sidebar. '
            'Hover any point for the exact round values.')


# --- demographic breakdowns (filtered group, pandas medians) --------------------
BAR_SCALE = [[0, '#3A4290'], [0.5, '#7C93FF'], [1, '#C9B6FF']]


def gap_chart(dim, title, horizontal=False, height=380):
    takeaway(title)
    g = (sel.dropna(subset=[dim])
         .groupby(dim)
         .agg(n=('gap_vs_actual', 'size'),
              median_gap=('gap_vs_actual', 'median'),
              share_high=('high_expectation', 'mean'))
         .reset_index())
    if g.empty:
        st.info('No rows for this filter combination.')
        return
    g['share_high'] = g['share_high'] * 100
    g = g.sort_values('median_gap')  # horizontal bars: largest gap ends up on top
    fig = px.bar(g, x='median_gap' if horizontal else dim,
                 y=dim if horizontal else 'median_gap',
                 color='share_high', color_continuous_scale=BAR_SCALE,
                 text=g['median_gap'].map('{:+.2f}'.format),
                 labels={'median_gap': 'Median gap (pp)', 'share_high': 'Share ≥16%',
                         dim: ''},
                 orientation='h' if horizontal else 'v')
    fig.update_traces(textposition='outside', marker_line_width=0, cliponaxis=False,
                      textfont=dict(color=COLORS['text'], size=12.5))
    fig.update_layout(coloraxis_showscale=False, bargap=0.35)
    round_bars(fig)
    style_fig(fig, height=height, grid='x' if horizontal else 'y', hovermode='closest')
    show_chart(fig)
    how_to_read('Bars show the median gap vs actual CPI for the filtered group (positive = '
                'over-estimate). Brighter bars = larger share of ≥16% expecters in that group.')


gap_chart('age_group',
          'Older cohorts over-estimate more: the 45+ groups consistently report '
          'the largest gaps and the highest ≥16% shares.')
gap_chart('occupation',
          'Occupation is the strongest demographic split: retirees over-estimate most, '
          'homemakers least.', horizontal=True, height=420)

a, b = st.columns(2)
with a:
    gap_chart('gender', 'Men and women differ more in the tail than at the median.')
with b:
    gap_chart('city_name', 'City-level gaps span several percentage points.',
              horizontal=True, height=420)

footer()
