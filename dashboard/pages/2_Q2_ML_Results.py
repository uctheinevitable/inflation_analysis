# Q2 page: ML results - validated accuracy for the high-expectation classifier
# (Logistic / Random Forest / XGBoost) and the next-month CPI forecaster
# (seasonal naive / moving average / SARIMAX / XGBoost / LightGBM / Random
# Forest), plus the winning forecaster's next-month call with its 95% interval.
# Static: reads only the CSV files in data/app/.
import sys
from pathlib import Path

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from helpers import (COLORS, SERIES, band, footer, how_to_read, kpi_row, line,
                     load_csv, page_header, require_data, round_bars, section,
                     setup_page, show_chart, show_df, style_fig, takeaway, top_nav)

setup_page('Q2 - ML Results')
top_nav('q2')
page_header('Machine learning: who expects ≥16%, and what comes next?',
            'Validated classifier and forecaster performance. All metrics come from '
            'held-out data, never training data.',
            chip='Q2', color=COLORS['forecast'], small=True)

require_data()

clf = load_csv('classifier_metrics.csv').sort_values('test_roc_auc', ascending=False)
fi = load_csv('classifier_feature_importance.csv').head(20)
fm = load_csv('forecast_metrics.csv').sort_values('test_rmse')
holdout = load_csv('forecast_test_predictions.csv').sort_values('date')
nxt = load_csv('forecast_next_month.csv')
hist = load_csv('cpi_history.csv').sort_values('date')

# ============================== classifier ====================================
section('Classifier', 'Predicting households that expect ≥16% inflation')

if clf.empty:
    st.info('Run notebooks/03_q2_ml_high_expectation.ipynb first.')
else:
    b = clf.iloc[0]
    kpi_row([
        ('Best model', b['model'].replace('_', ' ').title(), COLORS['forecast']),
        ('Test ROC-AUC', f"{b['test_roc_auc']:.3f}", None),
        ('Test PR-AUC', f"{b['test_pr_auc']:.3f}", None),
    ])
    takeaway('Random Forest and XGBoost edge past logistic regression, but with '
             'ROC-AUC ~ 0.7 the signal is real yet modest: demographics only partly '
             'explain extreme expectations.')
    show = clf.copy()
    for c in show.columns:
        if c != 'model':
            show[c] = show[c].astype(float).round(3)
    show_df(show.rename(columns={
        'model': 'Model', 'cv_roc_auc_mean': 'CV ROC-AUC', 'cv_roc_auc_std': 'CV std',
        'cv_pr_auc_mean': 'CV PR-AUC', 'cv_pr_auc_std': 'CV std ',
        'test_accuracy': 'Accuracy', 'test_precision': 'Precision', 'test_recall': 'Recall',
        'test_f1': 'F1', 'test_roc_auc': 'Test ROC-AUC', 'test_pr_auc': 'Test PR-AUC'}))
    how_to_read('CV = 5-fold cross-validation on the training split (mean +/- std). '
                'Test = the untouched 20% holdout. ROC-AUC > 0.5 = better than chance '
                '(1.0 = perfect); PR-AUC compares against the ~15% base rate.')

    if not fi.empty:
        takeaway('Occupation and age dominate the feature ranking: who you are '
                 'predicts extreme expectations better than any macro variable.')
        fig = px.bar(fi.iloc[::-1], x='importance', y='feature', orientation='h',
                     labels={'importance': 'Importance', 'feature': ''},
                     color='importance',
                     color_continuous_scale=[[0, '#3A4290'], [0.6, '#7C93FF'], [1, '#B9D0FF']])
        fig.update_traces(marker_line_width=0)
        fig.update_layout(yaxis={'categoryorder': 'total ascending'},
                          coloraxis_showscale=False, bargap=0.3)
        round_bars(fig, 6)
        style_fig(fig, height=500, grid='x', hovermode='closest')
        show_chart(fig)
        how_to_read('Tree-model impurity importance. Longer bars = the feature '
                    'splits households into high/low expectation groups more usefully.')

# ============================== forecaster ====================================
section('Forecaster', 'Next-month CPI YoY')

if fm.empty:
    st.info('Run notebooks/04_q2_forecasting.ipynb first.')
else:
    takeaway('All models are validated on the same last 12 months of held-out data; '
             'the table below is the fair accuracy comparison behind the headline forecast.')
    show = fm.copy()
    for c in ['test_rmse', 'test_mae', 'test_mape']:
        show[c] = show[c].astype(float).round(3)
    show_df(show.rename(columns={'model': 'Model', 'test_rmse': 'RMSE (pp)',
                                 'test_mae': 'MAE (pp)', 'test_mape': 'MAPE (%)'}))
    how_to_read('RMSE = typical error in percentage points; lower is better. '
                'Baselines (seasonal naive, 3-month moving average) show what plain '
                'memory achieves; SARIMAX and the tree models must beat them to earn their keep.')

    takeaway('On the holdout, the winning model tracks the actual CPI path closely, '
             'as the overlay below shows.')
    fig = go.Figure()
    best_model = fm.iloc[0]['model']
    bh = holdout[holdout['model'] == best_model].sort_values('date')
    line(fig, bh['date'], bh['actual'], 'Actual CPI YoY', COLORS['cpi'])
    line(fig, bh['date'], bh['predicted'], f'{best_model} (predicted)', COLORS['forecast'])
    fig.update_yaxes(ticksuffix='%')
    style_fig(fig, height=380)
    show_chart(fig)
    how_to_read('Only the 12 held-out months are shown - the model never saw them in training.')

    takeaway('Each line compares one model against the same actual path, so '
             'differences are model skill, not luck.')
    models = holdout['model'].unique()
    picks = st.multiselect('Models to overlay', models.tolist(),
                           default=[m for m in ['seasonal_naive', 'sarimax', 'xgboost_lag',
                                               'lightgbm_lag', 'random_forest_lag'] if m in models])
    if picks:
        fig = go.Figure()
        line(fig, bh['date'], bh['actual'], 'Actual', COLORS['cpi'], width=3.2)
        for i, m in enumerate(picks):
            sub = holdout[holdout['model'] == m].sort_values('date')
            line(fig, sub['date'], sub['predicted'], m, SERIES[i % len(SERIES)],
                 width=1.8, glow=False, markers=False)
        fig.update_yaxes(ticksuffix='%')
        style_fig(fig, height=400)
        show_chart(fig)

    # --- the actual next-month forecast ---------------------------------------
    if not nxt.empty:
        section('Next-month forecast')
        n = nxt.iloc[0]
        kpi_row([
            ('Forecast month', str(n['date'])[:7], None),
            ('Forecast CPI YoY', f"{n['forecast_cpi_yoy']:.2f}%", COLORS['forecast']),
            ('95% interval', f"{n['ci_lower_95']:.2f}% – {n['ci_upper_95']:.2f}%", None),
            ('Winning model', str(n['model']), None),
        ])
        fig = go.Figure()
        fd = str(n['date'])[:10]
        last_x, last_y = hist['date'].iloc[-1], hist['cpi_yoy'].iloc[-1]
        band(fig, [last_x, fd], [last_y, float(n['ci_lower_95'])],
             [last_y, float(n['ci_upper_95'])], COLORS['forecast'], '95% interval',
             alpha=0.2)
        line(fig, hist['date'], hist['cpi_yoy'], 'Actual CPI YoY (last 36 months)',
             COLORS['cpi'])
        line(fig, [last_x, fd], [last_y, float(n['forecast_cpi_yoy'])],
             'Forecast', COLORS['forecast'], dash='dash')
        fig.update_yaxes(ticksuffix='%')
        style_fig(fig, height=400)
        show_chart(fig)
        how_to_read('Blue = observed CPI. Dashed mint = the winning model\'s forecast for '
                    'next month; shaded band = 95% interval from holdout residuals.')

footer()
