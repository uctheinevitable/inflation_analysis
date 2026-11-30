# Shared dashboard helpers - dark "dusk" theme.
# The dashboard is STATIC: it only reads CSV files exported by the notebooks
# into data/app/ - no SQL Server connection at view time.
# Palette (same meaning on every chart): CPI = periwinkle, expectations =
# saffron, gaps = rose, forecasts = mint. All lines are smoothed splines.
import inspect
import json
import re
from html import escape
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

DASH_DIR = Path(__file__).resolve().parent
APP_DATA = DASH_DIR.parent / 'data' / 'app'

COLORS = {
    'cpi': '#86A8FF',          # actual CPI - periwinkle
    'expectation': '#FFB35C',  # household expectations - saffron
    'gap': '#FF7A9A',          # gaps / warnings - rose
    'forecast': '#62E6C6',     # forecasts - mint
    'neutral': '#8F96C2',      # supporting series - dusty lilac
    'violet': '#B69CFF',
    'text': '#E9EAF7',
    'muted': '#9A9FC4',
    'grid': 'rgba(165, 175, 255, 0.09)',
    'line': 'rgba(165, 175, 255, 0.16)',
}
# Colours for charts that overlay several models.
SERIES = [COLORS['forecast'], COLORS['gap'], COLORS['violet'],
          '#7DD3FC', '#F9A8D4', COLORS['neutral']]
FONT = "Figtree, ui-sans-serif, system-ui, -apple-system, 'Segoe UI', sans-serif"
TEMPLATE = 'plotly_dark'
pio.templates.default = TEMPLATE


# ------------------------------------------------------------------ data ----
@st.cache_data(show_spinner=False)
def load_csv(name, **kwargs):
    """Load one static CSV exported by the notebooks."""
    return pd.read_csv(APP_DATA / name, **kwargs)


@st.cache_data(show_spinner=False)
def load_csv_if_exists(name, **kwargs):
    """Load a CSV when it exists, else return an empty DataFrame."""
    p = APP_DATA / name
    return pd.read_csv(p, **kwargs) if p.exists() else pd.DataFrame()


@st.cache_data(show_spinner=False)
def app_meta():
    """Freshness metadata written by notebook 06."""
    with open(APP_DATA / 'app_meta.json') as f:
        return json.load(f)


def data_ready():
    return (APP_DATA / 'rounds_macro.csv').exists()


def require_data():
    """Stop the page with instructions when the app data has not been generated."""
    if not data_ready():
        st.error('Dashboard data not found in data/app/.')
        st.markdown(
            'The dashboard reads static CSV files exported by the notebooks:\n'
            '1. Run `notebooks/01_preprocessing.ipynb`\n'
            '2. Import the CSVs from `data/processed/` into SQL Server (database '
            '`inflation`) and run `sql/01_views.sql` in SSMS\n'
            '3. Run notebooks 02 - 06 in order\n'
            '4. Restart this dashboard.')
        st.stop()


# ------------------------------------------------------------ small utils ---
def rgba(hex_color, alpha):
    h = hex_color.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f'rgba({r},{g},{b},{alpha})'


def md(markup):
    """Render trusted HTML. Newlines are collapsed so markdown never splits a block."""
    st.markdown(re.sub(r'\s*\n\s*', ' ', markup).strip(), unsafe_allow_html=True)


def _stretch_kwargs(fn):
    """Newer Streamlit uses width='stretch'; older uses use_container_width=True."""
    try:
        p = inspect.signature(fn).parameters.get('width')
        if p is not None and p.default == 'stretch':
            return {'width': 'stretch'}
    except (TypeError, ValueError):
        pass
    return {'use_container_width': True}


_PLOT_KW = _stretch_kwargs(st.plotly_chart)
_DF_KW = _stretch_kwargs(st.dataframe)


def show_chart(fig):
    st.plotly_chart(fig, theme=None, config={'displayModeBar': False}, **_PLOT_KW)


def show_df(df):
    st.dataframe(df, hide_index=True, **_DF_KW)


# -------------------------------------------------------------------- css ---
_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,600;12..96,700&family=Figtree:wght@400;500;600;700&display=swap');
:root{--bg:#0D0F20;--surface:#151833;--surface2:#1B1F3F;--line:rgba(165,175,255,.16);--text:#E9EAF7;--muted:#9A9FC4;--cpi:#86A8FF;--exp:#FFB35C;--gap:#FF7A9A;--fc:#62E6C6;--violet:#B69CFF;--display:'Bricolage Grotesque','Figtree',ui-sans-serif,system-ui,sans-serif;--body:'Figtree',ui-sans-serif,system-ui,-apple-system,'Segoe UI',sans-serif}
.stApp{background:radial-gradient(900px 520px at 92% -8%,rgba(134,168,255,.10),transparent 62%),radial-gradient(760px 480px at -8% 4%,rgba(255,122,154,.07),transparent 60%),var(--bg);background-attachment:fixed;color:var(--text)}
.stApp,.stApp p,.stApp li,.stApp label,.stApp input,.stApp textarea,.stApp button,.stApp summary,.stApp td,.stApp th{font-family:var(--body)}
.element-container:has(style),[data-testid="stElementContainer"]:has(style){display:none}
.stApp [data-testid="stHeader"]{background:transparent;pointer-events:none!important}
[data-testid="stToolbar"],[data-testid="stDecoration"],#MainMenu,footer{display:none!important}
[data-testid="stSidebarNav"]{display:none}
[data-testid="stSidebar"]{background:#10132A;border-right:1px solid var(--line)}
.stApp .block-container{max-width:1240px;padding:1.4rem 2rem 4rem}
.stApp .brand{display:flex;align-items:center;gap:.6rem;height:2.5rem;font-family:var(--display);font-weight:600;font-size:1.02rem;letter-spacing:-.01em;color:var(--text);white-space:nowrap}
.stApp .brand span{display:flex}
.stApp .brand i{display:inline-block;width:.75rem;height:.75rem;border-radius:50%}
.stApp .brand i.a{background:var(--exp);box-shadow:0 0 14px rgba(255,179,92,.65)}
.stApp .brand i.b{background:var(--cpi);margin-left:-.38rem;box-shadow:0 0 14px rgba(134,168,255,.65)}
.stApp .navpill{display:inline-flex;align-items:center;height:2.5rem;padding:0 1rem;border-radius:999px;font-size:.92rem;font-weight:600;color:var(--text);background:rgba(134,168,255,.14);border:1px solid rgba(134,168,255,.4);white-space:nowrap}
.stApp [data-testid="stPageLink"] a{display:inline-flex;width:fit-content;height:2.5rem;padding:0 1rem;border-radius:999px;border:1px solid transparent;color:var(--muted);transition:background .15s,color .15s;white-space:nowrap}
.stApp [data-testid="stPageLink"] a:hover{background:rgba(165,175,255,.09);color:var(--text)}
.stApp [data-testid="stPageLink"] a:focus-visible{outline:2px solid var(--cpi);outline-offset:2px}
.stApp [data-testid="stPageLink"] a p{margin:0;font-size:.92rem;font-weight:500;color:inherit}
.stApp .hero{padding:2.2rem 0 .4rem}
.stApp .hero-title{font-family:var(--display);font-weight:700;font-size:clamp(2.4rem,5.4vw,3.9rem);letter-spacing:-.035em;line-height:1.04;margin:.9rem 0 .7rem;padding:0;color:var(--text)}
.stApp .hero-title.sm{font-size:clamp(1.9rem,3.8vw,2.8rem);letter-spacing:-.03em}
.stApp .hero-sub{color:var(--muted);font-size:1.08rem;line-height:1.6;max-width:64ch;margin:0}
.stApp .chip{display:inline-block;font-size:.82rem;font-weight:600;padding:.22rem .75rem;border-radius:999px}
.stApp .kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));margin:1.8rem 0 .2rem}
.stApp .kpi{padding:.35rem 1.3rem;border-left:1px solid var(--line);min-width:0}
.stApp .kpi:first-child{border-left:none;padding-left:0}
.stApp .kpi-l{color:var(--muted);font-size:.86rem;font-weight:500;margin-bottom:.2rem}
.stApp .kpi-v{font-family:var(--display);font-weight:600;font-size:clamp(1.5rem,2.5vw,2.15rem);letter-spacing:-.025em;line-height:1.15;font-variant-numeric:tabular-nums;color:var(--text);overflow-wrap:anywhere}
.stApp .kpi-n{color:var(--muted);font-size:.78rem;margin-top:.15rem}
.stApp .takeaway{font-size:1.1rem;font-weight:500;line-height:1.5;color:var(--text);max-width:72ch;margin:2rem 0 .3rem}
.stApp .sec{font-family:var(--display);font-weight:600;font-size:1.7rem;letter-spacing:-.02em;line-height:1.2;margin:3rem 0 .25rem;padding:0;color:var(--text)}
.stApp .sec-sub{color:var(--muted);margin:0 0 .4rem;max-width:70ch;line-height:1.55}
.stApp .tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:1rem;margin:1.2rem 0 1.4rem}
.stApp .tile{background:var(--surface);border:1px solid var(--line);border-radius:20px;padding:1.3rem 1.45rem 1.5rem}
.stApp .tile-title{font-family:var(--display);font-weight:600;font-size:1.2rem;letter-spacing:-.015em;margin:.8rem 0 .55rem;color:var(--text)}
.stApp .tile-lead{color:var(--text);font-size:1rem;line-height:1.55;margin:0 0 .65rem}
.stApp .tile-body{color:var(--muted);font-size:.94rem;line-height:1.6;margin:0}
.stApp .sowhat{margin:1.4rem 0;padding:1.7rem 1.9rem;border-radius:22px;background:linear-gradient(135deg,rgba(255,179,92,.09),rgba(255,122,154,.06));border:1px solid rgba(255,179,92,.26)}
.stApp .sowhat-title{font-family:var(--display);font-weight:600;font-size:1.3rem;letter-spacing:-.015em;margin-bottom:.6rem;color:var(--text)}
.stApp .sowhat-body{font-size:1.02rem;line-height:1.7;color:var(--text);max-width:74ch;margin:0}
.stApp .sowhat-note{margin-top:1.1rem;padding-top:1rem;border-top:1px solid rgba(255,179,92,.2);color:var(--muted);font-size:.86rem;line-height:1.6;max-width:92ch}
.stApp .sowhat-note b{color:var(--text);font-weight:600}
.stApp ol.steps{list-style:none;counter-reset:s;margin:.8rem 0 0;padding:0}
.stApp ol.steps li{counter-increment:s;position:relative;padding:.15rem 0 1.2rem 3rem;color:var(--text);line-height:1.65;max-width:84ch}
.stApp ol.steps li::before{content:counter(s);position:absolute;left:0;top:0;width:1.95rem;height:1.95rem;border-radius:50%;background:rgba(134,168,255,.14);border:1px solid rgba(134,168,255,.38);color:var(--cpi);font-weight:700;font-size:.85rem;display:flex;align-items:center;justify-content:center}
.stApp ol.steps li:not(:last-child)::after{content:'';position:absolute;left:.97rem;top:2.1rem;bottom:.15rem;width:1px;background:var(--line)}
.stApp ul.pts{margin:.6rem 0 0;padding-left:1.3rem;color:var(--text);line-height:1.7;max-width:84ch}
.stApp ul.pts li{margin-bottom:.35rem}
.stApp ul.pts li::marker{color:var(--gap)}
.stApp code{background:rgba(134,168,255,.12);color:#BFD0FF;border-radius:6px;padding:.1rem .4rem;font-size:.86em}
.stApp table.clean{width:100%;border-collapse:collapse;margin:.8rem 0}
.stApp table.clean th{text-align:left;color:var(--muted);font-weight:600;font-size:.86rem;padding:.7rem .9rem;border-bottom:1px solid var(--line)}
.stApp table.clean td{padding:.85rem .9rem;border-bottom:1px solid var(--line);color:var(--text);vertical-align:top;line-height:1.55}
.stApp .foot{margin-top:3.5rem;padding-top:1.2rem;border-top:1px solid var(--line);color:var(--muted);font-size:.82rem;line-height:1.7;display:flex;flex-wrap:wrap;gap:.2rem 1.8rem}
.stApp .foot b{color:var(--text);font-weight:600;margin-right:.35rem}
.stApp .side-title{font-family:var(--display);font-weight:600;font-size:1.3rem;letter-spacing:-.015em;margin:.4rem 0 .5rem;color:var(--text)}
.stApp [data-testid="stExpander"] details{border:1px solid var(--line);border-radius:14px;background:rgba(21,24,51,.55)}
.stApp [data-testid="stExpander"] summary,
.stApp [data-testid="stExpander"] details>summary,
.stApp [data-testid="stExpander"] summary span,
.stApp [data-testid="stExpander"] summary p,
.stApp [data-testid="stExpander"] summary div{color:var(--muted) !important;font-weight:500}
.stApp [data-testid="stExpander"] summary:hover,
.stApp [data-testid="stExpander"] summary:hover span,
.stApp [data-testid="stExpander"] summary:hover p,
.stApp [data-testid="stExpander"] summary:hover div{color:var(--text) !important}
.stApp [data-testid="stExpander"] details[open]>summary,
.stApp [data-testid="stExpander"] details[open]>summary span,
.stApp [data-testid="stExpander"] details[open]>summary p{color:var(--muted) !important}
.stApp [data-testid="stExpander"] p{color:var(--muted);line-height:1.65}
.stApp [data-testid="stExpander"] [data-testid="stExpanderDetails"]{color:var(--text)}
.stApp [data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:14px;overflow:hidden}
.stApp [data-testid="stAlert"]{border-radius:14px}
.stApp [data-baseweb="select"]>div{background:rgba(255,255,255,.04);border-color:var(--line);border-radius:12px}
.stApp span[data-baseweb="tag"]{background:rgba(134,168,255,.2);border-radius:8px;color:var(--text)}
@media (max-width:720px){.stApp .block-container{padding:1rem 1rem 3rem}.stApp .kpi{border-left:none;padding-left:0}}
@media (prefers-reduced-motion:reduce){.stApp *{transition:none!important}}
"""


def inject_css():
    md('<style>' + _CSS + '</style>')


def setup_page(title, sidebar=False):
    """Must be the first Streamlit call on every page."""
    st.set_page_config(page_title=title, page_icon=None, layout='wide',
                       initial_sidebar_state='expanded' if sidebar else 'collapsed')
    inject_css()


# ------------------------------------------------------------- navigation ---
# (key, path relative to app.py, label). Edit paths if your page files differ.
NAV = [
    ('overview', 'app.py', 'Overview'),
    ('q1', 'pages/1_Q1_Expectation_Gap.py', 'Expectation gap'),
    ('q2', 'pages/2_Q2_ML_Results.py', 'ML results'),
    ('q3', 'pages/3_Q3_Granger_Causality.py', 'Causality'),
    ('sources', 'pages/4_Data_Sources.py', 'Data sources'),
]


def top_nav(active):
    cols = st.columns([2.4, 1, 1.55, 1.25, 1.25, 1.6], gap='small')
    with cols[0]:
        md('<div class="brand"><span><i class="a"></i><i class="b"></i></span>'
           'Expectations vs CPI</div>')
    for col, (key, path, label) in zip(cols[1:], NAV):
        with col:
            if key == active:
                md(f'<div class="navpill">{escape(label)}</div>')
            else:
                try:
                    st.page_link(path, label=label)
                except Exception:
                    md(f'<div class="navpill" style="opacity:.55">{escape(label)}</div>')


def page_header(title, sub=None, chip=None, color=None, small=False):
    c = color or COLORS['cpi']
    chip_html = (f'<span class="chip" style="color:{c};background:{rgba(c, .15)}">'
                 f'{escape(chip)}</span>') if chip else ''
    sub_html = f'<p class="hero-sub">{escape(sub)}</p>' if sub else ''
    cls = 'hero-title sm' if small else 'hero-title'
    md(f'<div class="hero">{chip_html}<h1 class="{cls}">{escape(title)}</h1>{sub_html}</div>')


# ------------------------------------------------------------- components ---
def kpi_row(items):
    """items: (label, value, colour_or_None[, note]) tuples."""
    cells = ''
    for item in items:
        label, value, color = item[:3]
        note = item[3] if len(item) > 3 else None
        cells += (f'<div class="kpi"><div class="kpi-l">{escape(label)}</div>'
                  f'<div class="kpi-v" style="color:{color or COLORS["text"]}">'
                  f'{escape(str(value))}</div>'
                  + (f'<div class="kpi-n">{escape(str(note))}</div>' if note else '')
                  + '</div>')
    md(f'<div class="kpis">{cells}</div>')


def takeaway(text):
    """One-sentence takeaway shown above a chart."""
    md(f'<p class="takeaway">{escape(text)}</p>')


def how_to_read(text, expanded=False):
    with st.expander('How to read this chart', expanded=expanded):
        st.write(text)


def section(title, sub=None):
    md(f'<h2 class="sec">{escape(title)}</h2>'
       + (f'<p class="sec-sub">{escape(sub)}</p>' if sub else ''))


def tiles(items):
    """items: dicts with chip, title, lead, body (trusted HTML) and colour."""
    cards = ''
    for t in items:
        c = t['color']
        cards += (f'<div class="tile"><span class="chip" style="color:{c};'
                  f'background:{rgba(c, .15)}">{t["chip"]}</span>'
                  f'<div class="tile-title">{t["title"]}</div>'
                  f'<p class="tile-lead">{t["lead"]}</p>'
                  f'<p class="tile-body">{t["body"]}</p></div>')
    md(f'<div class="tiles">{cards}</div>')


def callout(title, body, note=None):
    md(f'<div class="sowhat"><div class="sowhat-title">{escape(title)}</div>'
       f'<p class="sowhat-body">{escape(body)}</p>'
       + (f'<div class="sowhat-note">{note}</div>' if note else '') + '</div>')


def table(columns):
    """columns: {header: [cell, ...]} - cells are trusted HTML."""
    heads = list(columns)
    n = len(columns[heads[0]])
    head = ''.join(f'<th>{escape(h)}</th>' for h in heads)
    rows = ''.join('<tr>' + ''.join(f'<td>{columns[h][i]}</td>' for h in heads) + '</tr>'
                   for i in range(n))
    md(f'<table class="clean"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>')


def steps(items):
    md('<ol class="steps">' + ''.join(f'<li>{i}</li>' for i in items) + '</ol>')


def bullets(items):
    md('<ul class="pts">' + ''.join(f'<li>{i}</li>' for i in items) + '</ul>')


def footer():
    try:
        meta = app_meta()
        md('<div class="foot">'
           f'<span><b>Data</b>RBI IESH Table 40 ({meta["n_rounds"]} rounds, Mar-2013 to '
           f'{meta["latest_survey_date"][:7]}), RBI CPI Table 7, RBI FX Table 24</span>'
           f'<span><b>Latest round</b>{escape(str(meta["latest_round_label"]))} '
           f'({meta["latest_n_households"]:,} households)</span>'
           f'<span><b>Generated</b>{escape(str(meta["generated_at"]))}</span></div>')
    except Exception:
        pass


# ----------------------------------------------------------------- charts ---
def style_fig(fig, height=400, legend_x=0, legend_y=1.02, grid='y',
              hovermode='x unified'):
    """Apply the shared dark chart layout. grid: 'y', 'x' or None."""
    axis = dict(zeroline=False, showline=False, ticks='',
                tickfont=dict(color=COLORS['muted'], size=12),
                title_font=dict(color=COLORS['muted'], size=12),
                gridcolor=COLORS['grid'], griddash='dot')
    fig.update_layout(
        template=TEMPLATE, height=height,
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family=FONT, color=COLORS['muted'], size=13),
        margin=dict(t=46, b=12, l=8, r=14),
        colorway=SERIES,
        legend=dict(orientation='h', x=legend_x, y=legend_y, xanchor='left',
                    yanchor='bottom', bgcolor='rgba(0,0,0,0)',
                    font=dict(color=COLORS['text'], size=12.5)),
        hovermode=hovermode,
        hoverlabel=dict(bgcolor='#1B1F3F', bordercolor=COLORS['line'],
                        font=dict(family=FONT, color=COLORS['text'], size=13)),
    )
    fig.update_xaxes(showgrid=(grid == 'x'), **axis)
    fig.update_yaxes(showgrid=(grid == 'y'), **axis)
    return fig


def line(fig, x, y, name, color, dash=None, markers=True, width=2.6, glow=True):
    """Smooth spline trace with a soft glow underneath and a dot on the latest point."""
    x, y = list(x), list(y)
    spline = dict(shape='spline', smoothing=1.0)
    if glow and dash is None:
        fig.add_trace(go.Scatter(
            x=x, y=y, mode='lines', hoverinfo='skip', showlegend=False,
            line=dict(color=rgba(color, .13), width=width + 8, **spline)))
    fig.add_trace(go.Scatter(
        x=x, y=y, name=name, mode='lines',
        line=dict(color=color, width=width, dash=dash, **spline),
        hovertemplate='%{y:.2f}<extra>' + name + '</extra>'))
    if markers and x:
        fig.add_trace(go.Scatter(
            x=[x[-1]], y=[y[-1]], mode='markers', hoverinfo='skip', showlegend=False,
            marker=dict(size=9, color=color, line=dict(width=6, color=rgba(color, .25)))))
    return fig


def band(fig, x, lo, hi, color, name='Expectation gap', alpha=0.14):
    """Soft filled band between two curves. Add it BEFORE the lines it sits behind."""
    x = list(x)
    edge = dict(width=0, shape='spline', smoothing=1.0)
    fig.add_trace(go.Scatter(x=x, y=list(lo), mode='lines', line=edge,
                             hoverinfo='skip', showlegend=False))
    fig.add_trace(go.Scatter(x=x, y=list(hi), mode='lines', line=edge,
                             fill='tonexty', fillcolor=rgba(color, alpha),
                             hoverinfo='skip', name=name, showlegend=True))
    return fig


def round_bars(fig, radius=8):
    """Rounded bar corners (needs plotly >= 5.24; silently skipped otherwise)."""
    try:
        fig.update_layout(barcornerradius=radius)
    except Exception:
        pass
    return fig
