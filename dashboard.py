
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import requests
from datetime import datetime

# ============================================================
# CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="EGB | Trading Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# DESIGN SYSTEM
# ============================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;500;600;700;800&display=swap');

:root {
    --bg: #080e19;
    --panel: #101a2a;
    --panel2: #142136;
    --border: #24344a;
    --text: #edf3fc;
    --muted: #8292a9;
    --blue: #66aaff;
    --green: #38d9a9;
    --red: #ff6b78;
    --gold: #f3c969;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background: var(--bg);
    color: var(--text);
}

header[data-testid="stHeader"] {
    background: transparent;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1500px;
}

[data-testid="stSidebar"] {
    background: #0c1523;
    border-right: 1px solid var(--border);
}

[data-testid="stSidebar"] * {
    color: var(--text);
}

h1, h2, h3 {
    color: var(--text) !important;
    letter-spacing: -0.5px;
}

p, label, .stMarkdown {
    color: var(--text);
}

[data-testid="stMetric"] {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 17px 20px;
}

[data-testid="stMetricLabel"] {
    color: var(--muted) !important;
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 1px;
}

[data-testid="stMetricValue"] {
    color: var(--text) !important;
    font-family: 'DM Mono', monospace;
    font-size: 1.65rem;
}

[data-testid="stMetricDelta"] {
    font-family: 'DM Mono', monospace;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    border-bottom: 1px solid var(--border);
}

.stTabs [data-baseweb="tab"] {
    background: transparent;
    color: var(--muted);
    border-radius: 8px 8px 0 0;
    padding: 12px 20px;
}

.stTabs [aria-selected="true"] {
    color: var(--blue) !important;
    border-bottom: 2px solid var(--blue);
}

div[data-testid="stVerticalBlock"] div[data-testid="stHorizontalBlock"] {
    gap: 1rem;
}

.stButton > button {
    background: var(--blue);
    color: #07111f;
    border: none;
    border-radius: 8px;
    font-weight: 700;
    padding: 0.55rem 1rem;
}

.stButton > button:hover {
    background: #91c2ff;
    color: #07111f;
}

.stSelectbox > div > div,
.stNumberInput input {
    background: var(--panel);
    color: var(--text);
    border-color: var(--border);
}

hr {
    border-color: var(--border);
}

[data-testid="stDataFrame"] {
    border: 1px solid var(--border);
    border-radius: 10px;
}

.eyebrow {
    color: var(--blue);
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-bottom: 5px;
}

.hero-title {
    font-size: 2.15rem;
    font-weight: 800;
    letter-spacing: -1.3px;
    color: #f4f7fc;
    margin: 0;
}

.hero-subtitle {
    color: var(--muted);
    font-size: 0.92rem;
    margin-top: 5px;
}

.panel {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 18px 20px;
    margin-bottom: 12px;
}

.panel-title {
    font-size: 0.82rem;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 1.2px;
    font-weight: 700;
    margin-bottom: 12px;
}

.status-dot {
    display: inline-block;
    height: 7px;
    width: 7px;
    border-radius: 50%;
    background: var(--green);
    margin-right: 7px;
}

.small-muted {
    color: var(--muted);
    font-size: 0.78rem;
}

.big-number {
    font-family: 'DM Mono', monospace;
    font-size: 1.8rem;
    font-weight: 500;
    color: var(--text);
}

.positive { color: var(--green); }
.negative { color: var(--red); }
.gold { color: var(--gold); }

footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# ============================================================
# DATA
# ============================================================

SERIES = {
    "France": "IRLTLT01FRM156N",
    "Germany": "IRLTLT01DEM156N",
    "Italy": "IRLTLT01ITM156N",
    "Spain": "IRLTLT01ESM156N"
}

COUNTRY_COLORS = {
    "France": "#66aaff",
    "Germany": "#f3c969",
    "Italy": "#38d9a9",
    "Spain": "#c49bff"
}

@st.cache_data(ttl=3600)
def load_market_data():
    ids = ",".join(SERIES.values())
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={ids}"

    response = requests.get(url, timeout=20)
    response.raise_for_status()

    from io import StringIO
    raw = pd.read_csv(StringIO(response.text))

    date_col = raw.columns[0]
    raw[date_col] = pd.to_datetime(raw[date_col])

    reverse_map = {v: k for k, v in SERIES.items()}
    raw = raw.rename(columns=reverse_map)
    raw = raw.rename(columns={date_col: "Date"})

    for country in SERIES:
        raw[country] = pd.to_numeric(raw[country], errors="coerce")

    raw = raw.dropna(subset=list(SERIES.keys()), how="all")
    raw = raw.sort_values("Date").set_index("Date")

    # Monthly sovereign yields, expressed in percentage points
    return raw

def make_chart_layout(fig, height=390):
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans", color="#edf3fc", size=12),
        margin=dict(l=10, r=10, t=25, b=10),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            font=dict(color="#edf3fc", size=12)
        ),
        xaxis=dict(
            showgrid=False,
            linecolor="#52647d",
            zeroline=False,
            tickfont=dict(color="#edf3fc", size=11),
            title_font=dict(color="#edf3fc")
        ),
        yaxis=dict(
            gridcolor="#26364b",
            zeroline=False,
            ticksuffix="%",
            tickfont=dict(color="#edf3fc", size=11),
            title_font=dict(color="#edf3fc")
        ),
        hoverlabel=dict(
            bgcolor="#142136",
            bordercolor="#52647d",
            font=dict(color="#ffffff", size=12)
        ),
        hovermode="x unified"
    )
    return fig

def format_bps(value):
    return f"{value:+.1f} bps"

def dv01(notional, modified_duration):
    return notional * modified_duration * 0.0001

def bond_pnl(notional, modified_duration, yield_change_bps, direction):
    exposure = dv01(notional, modified_duration)
    pnl = -exposure * yield_change_bps
    if direction == "Short":
        pnl = -pnl
    return pnl

# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:
    st.markdown("""
    <div style="padding: 8px 0 22px 0;">
        <div style="font-size:0.72rem; color:#66aaff; letter-spacing:2px; font-weight:700;">
            FIXED INCOME
        </div>
        <div style="font-size:1.55rem; font-weight:800; color:#f4f7fc;">
            EGB TERMINAL
        </div>
        <div style="font-size:0.75rem; color:#8292a9;">
            Sovereign rates · Relative value · Risk
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("#### MARKET SETTINGS")

    period = st.selectbox(
        "Historical window",
        ["1Y", "3Y", "5Y", "10Y"],
        index=2
    )

    period_map = {"1Y": 12, "3Y": 36, "5Y": 60, "10Y": 120}

    st.markdown("---")
    st.markdown("#### DATA SOURCE")
    st.markdown("""
    <div class="small-muted">
    <span class="status-dot"></span> FRED data source<br><br>
    Monthly 10Y sovereign yields<br>
    France · Germany · Italy · Spain
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    if st.button("↻ Refresh market data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.markdown("""
    <div style="position:fixed; bottom:25px; color:#52647d; font-size:0.68rem;">
        EGB TRADING DASHBOARD<br>
        INDEPENDENT PERSONAL PROJECT
    </div>
    """, unsafe_allow_html=True)

# ============================================================
# LOAD DATA
# ============================================================

try:
    market = load_market_data()
except Exception as error:
    st.error(f"Unable to retrieve market data: {error}")
    st.info("Check your internet connection and try refreshing the data.")
    st.stop()

months = period_map[period]
hist = market.tail(months).copy()

if hist.empty:
    st.error("No market data available for the selected period.")
    st.stop()

latest = market.dropna(how="all").iloc[-1]
previous = market.dropna(how="all").iloc[-2] if len(market.dropna(how="all")) > 1 else latest
last_date = market.dropna(how="all").index[-1]

# Spreads in basis points
spreads = pd.DataFrame(index=market.index)
spreads["OAT - Bund"] = (market["France"] - market["Germany"]) * 100
spreads["BTP - Bund"] = (market["Italy"] - market["Germany"]) * 100
spreads["Bonos - Bund"] = (market["Spain"] - market["Germany"]) * 100

# ============================================================
# HEADER
# ============================================================

left, right = st.columns([3, 1])

with left:
    st.markdown('<div class="eyebrow">EUROPEAN GOVERNMENT BONDS</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-title">EGB Trading Dashboard</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="hero-subtitle">Sovereign rates monitoring · Relative value · Risk analytics</div>',
        unsafe_allow_html=True
    )

with right:
    st.markdown(
        f"""
        <div style="text-align:right; padding-top:10px;">
            <div class="small-muted">LATEST AVAILABLE OBSERVATION</div>
            <div style="font-family:'DM Mono'; font-size:1rem; color:#edf3fc;">
                {last_date.strftime("%d %b %Y")}
            </div>
            <div class="small-muted">Monthly data · FRED</div>
        </div>
        """,
        unsafe_allow_html=True
    )

st.markdown("<br>", unsafe_allow_html=True)

# ============================================================
# TOP MARKET SNAPSHOT
# ============================================================

st.markdown('<div class="eyebrow">01 / MARKET SNAPSHOT</div>', unsafe_allow_html=True)

countries = ["France", "Germany", "Italy", "Spain"]
cols = st.columns(4)

for col, country in zip(cols, countries):
    current = latest[country]
    prior = previous[country]
    change = (current - prior) * 100 if pd.notna(current) and pd.notna(prior) else 0

    with col:
        st.metric(
            label=f"{country.upper()} · 10Y",
            value=f"{current:.3f}%",
            delta=f"{change:+.1f} bps vs previous observation",
            delta_color="inverse"
        )

st.markdown("<br>", unsafe_allow_html=True)

# ============================================================
# TABS
# ============================================================

tab_market, tab_rv, tab_risk, tab_sim = st.tabs([
    "◈  Market Overview",
    "⇄  Relative Value",
    "⌁  Risk Analytics",
    "◎  Trading Simulator"
])

# ============================================================
# TAB 1 — MARKET OVERVIEW
# ============================================================

with tab_market:

    st.markdown("### Sovereign yield curves")
    st.caption("Historical evolution of 10-year government bond yields.")

    yield_fig = go.Figure()

    for country in countries:
        yield_fig.add_trace(go.Scatter(
            x=hist.index,
            y=hist[country],
            name=country,
            mode="lines",
            line=dict(width=2.3, color=COUNTRY_COLORS[country])
        ))

    make_chart_layout(yield_fig, 420)
    st.plotly_chart(yield_fig, use_container_width=True)

    st.markdown("### Market levels")

    levels = pd.DataFrame({
        "Country": countries,
        "10Y Yield (%)": [latest[c] for c in countries],
        "Previous observation (%)": [previous[c] for c in countries],
        "Change (bps)": [
            (latest[c] - previous[c]) * 100
            for c in countries
        ]
    })

    levels["10Y Yield (%)"] = levels["10Y Yield (%)"].round(3)
    levels["Previous observation (%)"] = levels["Previous observation (%)"].round(3)
    levels["Change (bps)"] = levels["Change (bps)"].round(1)

    st.dataframe(
        levels,
        hide_index=True,
        use_container_width=True
    )

    st.caption(
        "Note: these are monthly 10-year benchmark yield observations, "
        "not live or intraday market quotes."
    )

# ============================================================
# TAB 2 — RELATIVE VALUE
# ============================================================

with tab_rv:

    st.markdown("### Sovereign spread monitor")
    st.caption("Core-periphery spread analysis, expressed in basis points.")

    spread_cols = st.columns(3)

    spread_names = ["OAT - Bund", "BTP - Bund", "Bonos - Bund"]

    for col, spread_name in zip(spread_cols, spread_names):
        series = spreads[spread_name].dropna()
        current_spread = series.iloc[-1]
        previous_spread = series.iloc[-2] if len(series) > 1 else current_spread
        change = current_spread - previous_spread

        with col:
            st.metric(
                spread_name,
                f"{current_spread:.1f} bps",
                f"{change:+.1f} bps",
                delta_color="inverse"
            )

    st.markdown("<br>", unsafe_allow_html=True)

    selected_spread = st.selectbox(
        "Select spread",
        spread_names
    )

    spread_history = spreads[selected_spread].dropna().tail(months)

    spread_fig = go.Figure()

    spread_fig.add_trace(go.Scatter(
        x=spread_history.index,
        y=spread_history,
        name=selected_spread,
        mode="lines",
        line=dict(color="#66aaff", width=2.5),
        fill="tozeroy",
        fillcolor="rgba(102,170,255,0.08)"
    ))

    mean_spread = spread_history.mean()

    spread_fig.add_hline(
        y=mean_spread,
        line_dash="dash",
        line_color="#f3c969",
        annotation_text=f"Historical mean: {mean_spread:.1f} bps"
    )

    spread_fig.update_layout(
        title=f"{selected_spread} · Historical spread",
        yaxis_title="Basis points",
        yaxis_ticksuffix=" bps"
    )

    make_chart_layout(spread_fig, 380)
    st.plotly_chart(spread_fig, use_container_width=True)

    # Z-score
    st.markdown("### Statistical valuation")

    std_spread = spread_history.std()
    current_spread = spread_history.iloc[-1]

    zscore = (
        (current_spread - mean_spread) / std_spread
        if std_spread and not np.isnan(std_spread)
        else 0
    )

    c1, c2, c3 = st.columns(3)

    with c1:
        st.metric("Current spread", f"{current_spread:.1f} bps")

    with c2:
        st.metric("Historical average", f"{mean_spread:.1f} bps")

    with c3:
        st.metric("Z-score", f"{zscore:.2f}")

    if zscore > 1:
        st.warning("The spread is above its historical average.")
    elif zscore < -1:
        st.success("The spread is below its historical average.")
    else:
        st.info("The spread is relatively close to its historical average.")

    st.caption(
        "Z-score = (current spread - historical mean) / historical standard deviation. "
        "A statistical deviation is not, by itself, a trading signal."
    )

# ============================================================
# TAB 3 — RISK ANALYTICS
# ============================================================

with tab_risk:

    st.markdown("### Bond risk calculator")
    st.caption("First-order DV01 and P&L estimation based on modified duration.")

    left, right = st.columns([1, 1.3])

    with left:
        st.markdown("#### Position parameters")

        notional = st.number_input(
            "Notional (€)",
            min_value=100000,
            max_value=1000000000,
            value=10000000,
            step=1000000,
            format="%d"
        )

        duration = st.number_input(
            "Modified duration",
            min_value=0.1,
            max_value=30.0,
            value=8.0,
            step=0.1
        )

        shock = st.slider(
            "Yield shock (bps)",
            min_value=-100,
            max_value=100,
            value=10,
            step=1
        )

        direction = st.radio(
            "Position",
            ["Long", "Short"],
            horizontal=True
        )

    exposure = dv01(notional, duration)
    estimated_pnl = bond_pnl(notional, duration, shock, direction)

    with right:
        st.markdown("#### Risk output")

        r1, r2 = st.columns(2)

        with r1:
            st.metric("DV01", f"€{exposure:,.0f}")

        with r2:
            st.metric(
                "Estimated P&L",
                f"€{estimated_pnl:,.0f}",
                delta=f"{estimated_pnl:,.0f} EUR",
                delta_color="normal"
            )

        st.markdown("""
        <div class="panel">
            <div class="panel-title">Interpretation</div>
            <div style="color:#edf3fc; line-height:1.7;">
                <b>DV01</b> measures the approximate change in the bond's value
                for a 1 bp move in yield.<br><br>
                For a <b>long bond position</b>, a rise in yields generates a loss.
                A fall in yields generates a gain.<br><br>
                For a <b>short bond position</b>, the relationship is reversed.
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("### P&L sensitivity")

    shocks = np.arange(-50, 55, 5)

    sensitivity = pd.DataFrame({
        "Yield shock (bps)": shocks,
        "P&L (€)": [
            bond_pnl(notional, duration, s, direction)
            for s in shocks
        ]
    })

    pnl_fig = px.bar(
        sensitivity,
        x="Yield shock (bps)",
        y="P&L (€)"
    )

    pnl_fig.update_traces(
        marker_color=[
            "#38d9a9" if value >= 0 else "#ff6b78"
            for value in sensitivity["P&L (€)"]
        ]
    )

    pnl_fig.update_layout(
        xaxis_title="Yield shock (bps)",
        yaxis_title="Estimated P&L (€)"
    )

    make_chart_layout(pnl_fig, 350)
    st.plotly_chart(pnl_fig, use_container_width=True)

    st.caption(
        "Approximation: P&L ≈ -DV01 × yield change. "
        "Convexity, carry, financing, accrued interest and basis effects are excluded."
    )

# ============================================================
# TAB 4 — TRADING SIMULATOR
# ============================================================

with tab_sim:

    st.markdown("### OAT / Bund relative-value trade")
    st.caption(
        "Simulate a long OAT / short Bund position and estimate its sensitivity "
        "to changes in both yields."
    )

    left, right = st.columns([1, 1.2])

    with left:
        st.markdown("#### Trade construction")

        oat_notional = st.number_input(
            "OAT notional (€)",
            min_value=100000,
            max_value=500000000,
            value=10000000,
            step=1000000,
            key="oat_notional"
        )

        oat_duration = st.number_input(
            "OAT modified duration",
            min_value=0.1,
            max_value=30.0,
            value=8.0,
            step=0.1,
            key="oat_duration"
        )

        bund_duration = st.number_input(
            "Bund modified duration",
            min_value=0.1,
            max_value=30.0,
            value=8.5,
            step=0.1,
            key="bund_duration"
        )

        hedge_ratio = st.number_input(
            "Bund notional / OAT notional",
            min_value=0.1,
            max_value=3.0,
            value=1.0,
            step=0.05
        )

        bund_notional = oat_notional * hedge_ratio

        st.markdown(
            f"**Implied Bund notional:** €{bund_notional:,.0f}"
        )

    with right:
        st.markdown("#### Market scenarios")

        scenarios = pd.DataFrame({
            "Scenario": [
                "Parallel sell-off",
                "OAT underperformance",
                "Spread tightening",
                "Spread widening",
                "Bullish convergence",
                "Bearish divergence"
            ],
            "OAT shock (bps)": [10, 10, -5, 5, -10, 10],
            "Bund shock (bps)": [10, 5, 0, 0, -5, 0]
        })

        st.dataframe(
            scenarios,
            hide_index=True,
            use_container_width=True
        )

    oat_dv01 = dv01(oat_notional, oat_duration)
    bund_dv01 = dv01(bund_notional, bund_duration)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("### Scenario analysis")

    results = []

    for _, row in scenarios.iterrows():
        oat_pnl = -oat_dv01 * row["OAT shock (bps)"]
        bund_pnl = bund_dv01 * row["Bund shock (bps)"]

        total_pnl = oat_pnl + bund_pnl

        results.append({
            "Scenario": row["Scenario"],
            "OAT P&L (€)": oat_pnl,
            "Bund P&L (€)": bund_pnl,
            "Total P&L (€)": total_pnl
        })

    result_df = pd.DataFrame(results)

    display_df = result_df.copy()
    for col in ["OAT P&L (€)", "Bund P&L (€)", "Total P&L (€)"]:
        display_df[col] = display_df[col].round(0).map(lambda x: f"€{x:,.0f}")

    st.dataframe(
        display_df,
        hide_index=True,
        use_container_width=True
    )

    scenario_fig = go.Figure()

    scenario_fig.add_trace(go.Bar(
        x=result_df["Scenario"],
        y=result_df["OAT P&L (€)"],
        name="Long OAT",
        marker_color="#66aaff"
    ))

    scenario_fig.add_trace(go.Bar(
        x=result_df["Scenario"],
        y=result_df["Bund P&L (€)"],
        name="Short Bund",
        marker_color="#f3c969"
    ))

    scenario_fig.add_trace(go.Bar(
        x=result_df["Scenario"],
        y=result_df["Total P&L (€)"],
        name="Total P&L",
        marker_color="#38d9a9"
    ))

    scenario_fig.update_layout(
        barmode="group",
        yaxis_title="P&L (€)",
        xaxis_title=""
    )

    make_chart_layout(scenario_fig, 390)
    st.plotly_chart(scenario_fig, use_container_width=True)

    best = result_df.loc[result_df["Total P&L (€)"].idxmax()]
    worst = result_df.loc[result_df["Total P&L (€)"].idxmin()]

    a, b = st.columns(2)

    with a:
        st.metric(
            "Best scenario",
            best["Scenario"],
            f"€{best['Total P&L (€)']:,.0f}"
        )

    with b:
        st.metric(
            "Worst scenario",
            worst["Scenario"],
            f"€{worst['Total P&L (€)']:,.0f}"
        )

    st.caption(
        "Trade convention: long OAT / short Bund. "
        "P&L is a first-order DV01 approximation. "
        "The hedge ratio is based on notional, not DV01 neutrality."
    )

# ============================================================
# FOOTER
# ============================================================

st.markdown("---")

st.markdown("""
<div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:10px;">
    <div class="small-muted">
        EGB TRADING DASHBOARD · PERSONAL PROJECT
    </div>
    <div class="small-muted">
        Data: Federal Reserve Bank of St. Louis (FRED) · Monthly observations
    </div>
</div>
""", unsafe_allow_html=True)
