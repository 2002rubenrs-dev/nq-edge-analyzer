"""
dashboard/app.py – Streamlit Dashboard
"""
import sys
from pathlib import Path

import math
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

_DB_PATH  = Path(__file__).parent.parent / "edge_analyzer.db"
_CSV_PATH = Path(__file__).parent / "data_export.csv"

if _DB_PATH.exists():
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from engine.database import load_setups

# ── Colors ───────────────────────────────────────────────────────────────
GREEN = "#2bd692"
RED   = "#e8394d"
BLUE  = "#4a9eff"
BG    = "#0d0d0f"
BOX   = "#17171a"
GREY  = "#555555"

MONTH_NAMES = ["Jan","Feb","Mar","Apr","May","Jun",
               "Jul","Aug","Sep","Oct","Nov","Dec"]

# ── Page config ──────────────────────────────────────────────────────────
st.set_page_config(
    page_title="NQ Edge Analyzer",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── CSS ──────────────────────────────────────────────────────────────────
st.markdown(f"""
<style>
  .stApp {{ background-color: {BG}; }}
  .block-container {{
    padding-top: 2rem !important;
    padding-bottom: 3rem !important;
    max-width: 70% !important;
    margin-left: auto !important;
    margin-right: auto !important;
  }}
  section[data-testid="stSidebar"] {{ display: none; }}
  #MainMenu, footer {{ visibility: hidden; }}
  div[data-testid="stDecoration"] {{ display: none; }}

  .metric-box {{
    background: {BOX};
    padding: 1.2rem 1.5rem;
    border: 1px solid #222226;
  }}
  .metric-label {{
    color: #aaaaaa;
    font-size: 0.68rem;
    font-family: 'Segoe UI', Arial, sans-serif;
    text-transform: uppercase;
    letter-spacing: 0.14em;
    margin-bottom: 0.4rem;
  }}
  .metric-value {{
    font-size: 1.9rem;
    font-weight: 600;
    font-family: 'Segoe UI', Arial, sans-serif;
    line-height: 1;
  }}
  .section-title {{
    color: #aaaaaa;
    font-size: 0.85rem;
    text-transform: none;
    letter-spacing: 0.02em;
    font-family: 'Segoe UI', Arial, sans-serif;
    margin: 1.8rem 0 0.4rem 0;
  }}
  h1, h2, h3, h4, p {{
    font-family: 'Segoe UI', Arial, sans-serif !important;
  }}
  /* All buttons: square, no border, no wrap */
  html body .stApp button {{
    border-radius: 0px !important;
    border: none !important;
    box-shadow: none !important;
    outline: none !important;
    white-space: nowrap !important;
    font-family: 'Segoe UI', Arial, sans-serif !important;
  }}
  /* Calendar hour input – narrow field */
  [data-testid="stTextInput"] input {{
    max-width: 60px !important;
  }}
  /* Select All/Clear – auto-width, 8px gap */
  [data-testid="stVerticalBlock"]:has(#sa-cl-start) [data-testid="stHorizontalBlock"] {{
    gap: 8px !important;
  }}
  /* AM/PM + Year filter – auto-width, 2px gap */
  [data-testid="stVerticalBlock"]:has(#am-pm-start) [data-testid="stHorizontalBlock"],
  [data-testid="stVerticalBlock"]:has(#yr-filter-start) [data-testid="stHorizontalBlock"] {{
    gap: 2px !important;
  }}
  /* sa-cl-start + am-pm-start + yr-filter-start: columns auto-width, buttons fit-content */
  [data-testid="stVerticalBlock"]:has(#sa-cl-start) [data-testid="stHorizontalBlock"] [data-testid="column"],
  [data-testid="stVerticalBlock"]:has(#am-pm-start) [data-testid="stHorizontalBlock"] [data-testid="column"],
  [data-testid="stVerticalBlock"]:has(#yr-filter-start) [data-testid="stHorizontalBlock"] [data-testid="column"] {{
    flex: 0 0 auto !important;
    width: auto !important;
    min-width: 0 !important;
    max-width: none !important;
    padding: 0 !important;
  }}
  [data-testid="stVerticalBlock"]:has(#sa-cl-start) [data-testid="stHorizontalBlock"] button,
  [data-testid="stVerticalBlock"]:has(#am-pm-start) [data-testid="stHorizontalBlock"] button,
  [data-testid="stVerticalBlock"]:has(#yr-filter-start) [data-testid="stHorizontalBlock"] button {{
    width: fit-content !important;
    min-width: 0 !important;
  }}
  [data-testid="stVerticalBlock"]:has(#am-pm-start) [data-testid="stHorizontalBlock"] button,
  [data-testid="stVerticalBlock"]:has(#yr-filter-start) [data-testid="stHorizontalBlock"] button {{
    padding-left: 1.5rem !important;
    padding-right: 1.5rem !important;
  }}
  /* Secondary (inactive) – dark grey */
  html body .stApp button[data-testid="baseButton-secondary"] {{
    background-color: #252525 !important;
    color: #888888 !important;
    font-size: 0.78rem !important;
    padding: 0.25rem 0.4rem !important;
  }}
  html body .stApp button[data-testid="baseButton-secondary"]:hover {{
    background-color: #333333 !important;
    color: #bbbbbb !important;
  }}
  /* Primary (active) – medium grey */
  html body .stApp button[data-testid="baseButton-primary"] {{
    background-color: #555555 !important;
    color: #ffffff !important;
    font-size: 0.78rem !important;
    padding: 0.25rem 0.4rem !important;
  }}
  html body .stApp button[data-testid="baseButton-primary"]:hover {{
    background-color: #666666 !important;
    color: #ffffff !important;
  }}
</style>
""", unsafe_allow_html=True)


# ── Load data ─────────────────────────────────────────────────────────────
@st.cache_data
def get_data() -> pd.DataFrame:
    if _DB_PATH.exists():
        df = load_setups()
    else:
        df = pd.read_csv(_CSV_PATH)
        df["signal_time"]    = pd.to_datetime(df["signal_time"],    utc=True)
        df["signal_time_ny"] = pd.to_datetime(df["signal_time_ny"], utc=True).dt.tz_convert("America/New_York")
    df["hour_ny"]    = df["signal_time_ny"].dt.hour
    df["year"]       = df["signal_time_ny"].dt.year.astype(int)
    df["month"]      = df["signal_time_ny"].dt.month.astype(int)
    df["is_success"] = (df["outcome"] == "SUCCESS").astype(int)
    return df

df = get_data()


# ── Plotly base layout ────────────────────────────────────────────────────
def base_layout(**extra) -> dict:
    return dict(
        paper_bgcolor=BOX,
        plot_bgcolor=BOX,
        font=dict(color="#999", family="Segoe UI, Arial, sans-serif", size=11),
        margin=dict(l=55, r=60, t=25, b=50),
        showlegend=False,
        **extra,
    )

AXIS = dict(gridcolor="#1e1e22", linecolor="#1e1e22", tickcolor="#1e1e22")


# ── Chart 1: Success Rate per Hour ────────────────────────────────────────
def chart_success_rate(data: pd.DataFrame) -> go.Figure:
    hours = list(range(24))
    sr    = data.groupby("hour_ny")["is_success"].mean().reindex(hours) * 100
    sr[[16, 17]] = np.nan
    avg   = data[~data["hour_ny"].isin([16, 17])]["is_success"].mean() * 100
    colors = [GREEN if (pd.notna(v) and v >= avg) else RED for v in sr]
    ymax   = sr.dropna().max() * 1.28 if sr.notna().any() else 100

    fig = go.Figure(go.Bar(
        x=hours, y=sr.values,
        marker_color=colors, marker_line_width=0,
        text=[f"{v:.0f}%" if pd.notna(v) else "" for v in sr],
        textposition="outside",
        textfont=dict(size=9, color="#cccccc"),
        hovertemplate="<b>%{x}:00 NY</b><br>Success Rate: %{y:.1f}%<extra></extra>",
    ))
    fig.add_hline(
        y=avg, line_color="#f5a623", line_dash="dot", line_width=1,
        annotation_text="Avg",
        annotation_font=dict(color="#f5a623", size=11),
        annotation_position="right",
    )
    fig.update_layout(
        **base_layout(height=330),
        xaxis=dict(**AXIS,
            tickvals=hours, ticktext=[str(h) for h in hours],
            title=dict(text="Hour (NY Time)", font=dict(size=11)),
        ),
        yaxis=dict(**AXIS,
            range=[0, ymax],
            title=dict(text="Success Rate %", font=dict(size=11)),
            ticksuffix="%",
        ),
    )
    return fig


# ── Chart 2: Avg Drawdown per Hour ───────────────────────────────────────
def chart_drawdown(data: pd.DataFrame) -> go.Figure:
    hours = list(range(24))
    dd    = data.groupby("hour_ny")["drawdown_pct"].mean().reindex(hours)
    dd[[16, 17]] = np.nan
    avg   = data[~data["hour_ny"].isin([16, 17])]["drawdown_pct"].mean()
    ymax  = dd.dropna().max() * 1.28 if dd.notna().any() else 100

    fig = go.Figure(go.Bar(
        x=hours, y=dd.values,
        marker_color=BLUE, marker_line_width=0,
        text=[f"{v:.0f}%" if pd.notna(v) else "" for v in dd],
        textposition="outside",
        textfont=dict(size=9, color="#cccccc"),
        hovertemplate="<b>%{x}:00 NY</b><br>Avg Drawdown: %{y:.1f}%<extra></extra>",
    ))
    fig.add_hline(
        y=avg, line_color="#f5a623", line_dash="dot", line_width=1,
        annotation_text="Avg",
        annotation_font=dict(color="#f5a623", size=11),
        annotation_position="right",
    )
    fig.update_layout(
        **base_layout(height=330),
        xaxis=dict(**AXIS,
            tickvals=hours, ticktext=[str(h) for h in hours],
            title=dict(text="Hour (NY Time)", font=dict(size=11)),
        ),
        yaxis=dict(**AXIS,
            range=[0, ymax],
            title=dict(text="Avg Drawdown %", font=dict(size=11)),
            ticksuffix="%",
        ),
    )
    return fig


# ── Chart 3: Calendar Heatmap ─────────────────────────────────────────────
def chart_calendar(data: pd.DataFrame) -> go.Figure:
    months = list(range(1, 13))
    years  = sorted(data["year"].unique().tolist())   # plain Python ints

    ym_agg     = data.groupby(["year", "month"])["is_success"].agg(["mean", "count"])
    pivot_sr   = (ym_agg["mean"] * 100).unstack("month").reindex(index=years, columns=months)
    pivot_n    = ym_agg["count"].unstack("month").reindex(index=years, columns=months)
    yearly_sr  = data.groupby("year")["is_success"].mean() * 100
    yearly_n   = data.groupby("year")["is_success"].count()

    def fmt(val, n=None) -> str:
        if pd.isna(val):
            return "–"
        return f"{math.floor(val)}%"

    z, texts = [], []

    for year in years:
        rz, rt = [], []
        for month in months:
            val = pivot_sr.at[year, month]
            n   = pivot_n.at[year, month]
            rz.append(None if pd.isna(val) else float(val))
            rt.append(fmt(val, n if not pd.isna(n) else None))
        yr   = float(yearly_sr.at[year]) if year in yearly_sr.index else None
        yr_n = int(yearly_n.at[year])    if year in yearly_n.index  else None
        rz.append(yr)
        rt.append(fmt(yr, yr_n))
        z.append(rz)
        texts.append(rt)

    # Reversed so Plotly renders y[0]="2026" at bottom, y[-1]="2018" at top
    y_labels = [str(y) for y in reversed(years)]
    z        = list(reversed(z))
    texts    = list(reversed(texts))

    x_labels = MONTH_NAMES + ["Total"]
    n_rows   = len(y_labels)

    fig = go.Figure(go.Heatmap(
        z=z, x=x_labels, y=y_labels,
        text=texts,
        texttemplate="%{text}",
        textfont=dict(size=16, color="#ffffff"),
        colorscale=[[0.0, RED], [0.5, "#2a2a2e"], [1.0, GREEN]],
        zmin=60, zmax=95,
        showscale=False,
        xgap=3, ygap=3,
        hovertemplate="%{y}  %{x}<br>Success Rate: %{text}<extra></extra>",
    ))
    fig.update_layout(
        paper_bgcolor=BOX,
        plot_bgcolor=BOX,
        font=dict(color="#999", family="Segoe UI, Arial, sans-serif", size=11),
        height=n_rows * 80 + 200,
        margin=dict(l=55, r=20, t=55, b=80),
        xaxis=dict(
            side="top",
            tickfont=dict(color="#777"),
            gridcolor="rgba(0,0,0,0)",
            linecolor="rgba(0,0,0,0)",
        ),
        yaxis=dict(
            tickfont=dict(color="#777"),
            gridcolor="rgba(0,0,0,0)",
            linecolor="rgba(0,0,0,0)",
        ),
    )
    return fig


# ── Table: Return Probability after Drawdown ─────────────────────────────
def table_return_probability(data: pd.DataFrame, hours: list) -> str:
    def cell_color(pct: float) -> str:
        # Anchors mixed 25% with #808080 grey for ~25% desaturation:
        # 0%  = #ce4b5a (muted red),  50% = #bfb050 (muted yellow),  75%+ = #40c08d (muted green)
        # RED(#6b1520) → dark(#2a2a2e) → GREEN(#2bd692)
        p = max(0.0, min(pct, 100.0))
        if p <= 40:
            t = p / 40
            r = int(0x6b + t * (0x2a - 0x6b))
            g = int(0x15 + t * (0x2a - 0x15))
            b = int(0x20 + t * (0x2e - 0x20))
        else:
            t = (p - 40) / 60
            r = int(0x2a + t * (0x2b - 0x2a))
            g = int(0x2a + t * (0xd6 - 0x2a))
            b = int(0x2e + t * (0x92 - 0x2e))
        return f"#{r:02x}{g:02x}{b:02x}"

    levels = list(range(0, 105, 5))
    bdr    = "1px solid #000000"

    th = (
        f"background:#17171a;color:#ffffff;font-size:0.68rem;font-weight:600;"
        f"text-transform:uppercase;letter-spacing:0.08em;"
        f"padding:0.9rem 0.3rem;text-align:center;border:{bdr};"
    )
    td_lvl = (
        f"padding:0.625rem 0.4rem;font-size:0.82rem;color:#ffffff;"
        f"background:#17171a;text-align:center;border:{bdr};"
        f"font-family:Segoe UI,Arial,sans-serif;font-weight:500;"
    )
    td_empty = (
        f"padding:0.625rem 0.4rem;font-size:0.82rem;color:#aaa;"
        f"background:#e8e8e8;text-align:center;border:{bdr};"
        f"font-family:Segoe UI,Arial,sans-serif;"
    )
    td_val = (
        f"padding:0.625rem 0.4rem;font-size:0.82rem;color:#000000;"
        f"text-align:center;border:{bdr};font-weight:600;"
        f"font-family:Segoe UI,Arial,sans-serif;"
    )

    header = f"<th style='{th}'>DD</th>"
    for h in hours:
        header += f"<th style='{th}'>{h}</th>"

    rows = []
    for level in levels:
        sub   = data[data["drawdown_pct"] >= level]
        cells = f"<td style='{td_lvl}'>{level}%</td>"
        for h in hours:
            if h in (16, 17):
                cells += f"<td style='background:#16161a;border:{bdr};'></td>"
                continue
            sh = sub[sub["hour_ny"] == h]
            n  = len(sh)
            if n == 0:
                cells += f"<td style='{td_empty}'>–</td>"
            else:
                sr  = sh["is_success"].mean() * 100
                bg  = cell_color(sr)
                cells += f"<td style='{td_val}background:{bg};color:#ffffff;'>{math.floor(sr)}%</td>"
        rows.append(f"<tr>{cells}</tr>")

    return (
        f"<table style='width:100%;table-layout:fixed;border-collapse:collapse;"
        f"font-family:Segoe UI,Arial,sans-serif;border:{bdr};'>"
        f"<thead><tr>{header}</tr></thead>"
        f"<tbody>{''.join(rows)}</tbody>"
        f"</table>"
    )


# ── Layout ────────────────────────────────────────────────────────────────

# Title
st.markdown(
    "<div style='font-size:1.35rem;font-weight:700;letter-spacing:0.1em;"
    "color:#fff;font-family:Segoe UI,Arial,sans-serif;margin-bottom:1.0rem'>H1 CONTINUATIONS</div>",
    unsafe_allow_html=True,
)

# ── Year filter (applies to charts + return table, NOT calendar) ──────────
if "yr_filter" not in st.session_state:
    st.session_state["yr_filter"] = "all"

_yr_options = ["All", "2018", "2019", "2020", "2021", "2022", "2023", "2024", "2025", "2026"]
with st.container():
    st.markdown('<div id="yr-filter-start"></div>', unsafe_allow_html=True)
    _yr_cols = st.columns([0.5] * len(_yr_options) + [5])
    for _i, _yr in enumerate(_yr_options):
        with _yr_cols[_i]:
            _key = _yr.lower()
            _active = (st.session_state["yr_filter"] == ("all" if _yr == "All" else int(_yr)))
            if st.button(_yr, key=f"yr_{_key}", type="primary" if _active else "secondary"):
                st.session_state["yr_filter"] = "all" if _yr == "All" else int(_yr)
                st.rerun()

# Filtered dataframe for charts/table (not calendar)
if st.session_state["yr_filter"] == "all":
    df_f = df
else:
    df_f = df[df["year"] == st.session_state["yr_filter"]]

# KPIs
kpis = [
    ("Total Setups",      f"{len(df_f):,}",                        "#ffffff"),
    ("Success Rate",      f"{df_f['is_success'].mean()*100:.1f}%", GREEN),
    ("Avg Drawdown",      f"{df_f['drawdown_pct'].mean():.1f}%",   "#ffffff"),
]

cols = st.columns(3)
for col, (label, value, color) in zip(cols, kpis):
    with col:
        st.markdown(
            f"<div class='metric-box'>"
            f"<div class='metric-label'>{label}</div>"
            f"<div class='metric-value' style='color:{color}'>{value}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

# Chart 1
st.markdown("<div class='section-title'>Success Rate per Hour</div>", unsafe_allow_html=True)
st.plotly_chart(chart_success_rate(df_f), width="stretch")

# Chart 2
st.markdown("<div class='section-title'>Avg Drawdown per Hour</div>", unsafe_allow_html=True)
st.plotly_chart(chart_drawdown(df_f), width="stretch")

# ── Return Probability Table ──────────────────────────────────────────────
st.markdown(
    "<div class='section-title'>Chance of Return after X% Drawdown</div>",
    unsafe_allow_html=True,
)

if "dd_ampm" not in st.session_state:
    st.session_state["dd_ampm"] = "AM"

with st.container():
    st.markdown('<div id="am-pm-start"></div>', unsafe_allow_html=True)
    _ac, _pc, _ = st.columns([0.5, 0.5, 9])
    with _ac:
        if st.button("AM", key="dd_am",
                     type="primary" if st.session_state["dd_ampm"] == "AM" else "secondary"):
            st.session_state["dd_ampm"] = "AM"
            st.rerun()
    with _pc:
        if st.button("PM", key="dd_pm",
                     type="primary" if st.session_state["dd_ampm"] == "PM" else "secondary"):
            st.session_state["dd_ampm"] = "PM"
            st.rerun()

_dd_hours = list(range(0, 12)) if st.session_state["dd_ampm"] == "AM" else list(range(12, 24))
st.markdown(table_return_probability(df_f, _dd_hours), unsafe_allow_html=True)

# ── Calendar (immer alle Jahre, eigener Stunden-Filter) ───────────────────
st.markdown("<div class='section-title'>Calendar Heatmap – Success Rate by Month / Year</div>",
            unsafe_allow_html=True)

if "cal_filter" not in st.session_state:
    st.session_state["cal_filter"] = "all"
if "cal_hr_input" not in st.session_state:
    st.session_state["cal_hr_input"] = ""
if "_cal_pending" not in st.session_state:
    st.session_state["_cal_pending"] = None

# Apply pending input update BEFORE the widget is instantiated
if st.session_state["_cal_pending"] is not None:
    st.session_state["cal_hr_input"] = st.session_state["_cal_pending"]
    st.session_state["_cal_pending"] = None

_SKIP = {16, 17}

_ca, _cb, _cc, _cd, _ = st.columns([1, 0.5, 1, 0.5, 7], gap="small")
with _ca:
    if st.button("All", key="btn_cal_all",
                 type="primary" if st.session_state["cal_filter"] == "all" else "secondary"):
        st.session_state["cal_filter"] = "all"
        st.session_state["_cal_pending"] = ""
        st.rerun()
with _cb:
    if st.button("<", key="btn_cal_prev",
                 disabled=st.session_state["cal_filter"] == "all"):
        _prev = (st.session_state["cal_filter"] - 1) % 24
        while _prev in _SKIP:
            _prev = (_prev - 1) % 24
        st.session_state["cal_filter"] = _prev
        st.session_state["_cal_pending"] = str(_prev)
        st.rerun()
with _cc:
    _h_input = st.text_input("", placeholder="–",
                              label_visibility="collapsed", key="cal_hr_input")
    if _h_input.strip().isdigit():
        _h = int(_h_input.strip())
        if 0 <= _h <= 23 and _h not in _SKIP and st.session_state["cal_filter"] != _h:
            st.session_state["cal_filter"] = _h
            st.rerun()
with _cd:
    if st.button(">", key="btn_cal_next",
                 disabled=st.session_state["cal_filter"] == "all"):
        _next = (st.session_state["cal_filter"] + 1) % 24
        while _next in _SKIP:
            _next = (_next + 1) % 24
        st.session_state["cal_filter"] = _next
        st.session_state["_cal_pending"] = str(_next)
        st.rerun()

if st.session_state["cal_filter"] == "all":
    df_cal = df
else:
    df_cal = df[df["hour_ny"] == st.session_state["cal_filter"]]

st.plotly_chart(chart_calendar(df_cal), width="stretch")
