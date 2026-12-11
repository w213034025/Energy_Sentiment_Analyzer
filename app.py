import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime
from engine import validate_payload, analyze_headline, fetch_instrument_market_data

st.set_page_config(page_title="Energy Commodities Desk: Real-Time Risk Console", layout="wide")

# --- CUSTOM CSS TO MATCH PROJECT BLUEPRINT MOCKUP ---
st.markdown("""
<style>
    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 1.5rem;
        max-width: 1350px;
    }
    .navy-banner {
        background-color: #1B3358;
        color: #FFFFFF;
        padding: 16px 20px;
        text-align: center;
        font-size: 22px;
        font-weight: 700;
        letter-spacing: 0.5px;
        border-radius: 2px;
        margin-bottom: 6px;
    }
    .sub-caption {
        text-align: center;
        font-style: italic;
        color: #555555;
        font-size: 13px;
        margin-bottom: 14px;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] {
        border: 1.5px solid #333333 !important;
        border-radius: 0px !important;
        padding: 14px 16px !important;
        background-color: #FFFFFF;
        min-height: 410px;
    }
    /* Blue-outlined Trader Action buttons matching Blueprint */
    div.stButton > button {
        border: 1.5px solid #2B7BBA !important;
        color: #2B7BBA !important;
        background-color: #FFFFFF !important;
        border-radius: 6px !important;
        font-weight: 700 !important;
        font-size: 12px !important;
        padding: 4px 10px !important;
        width: 100%;
    }
    div.stButton > button:hover {
        background-color: #EBF3FA !important;
        border-color: #1B3358 !important;
        color: #1B3358 !important;
    }
    .fallback-box {
        background-color: #FFF4E5;
        border: 1.5px solid #D97706;
        padding: 14px 18px;
        margin-top: 12px;
    }
</style>
""", unsafe_allow_html=True)

# --- TOP NAVY HEADER BANNER ---
st.markdown('<div class="navy-banner">ENERGY COMMODITIES DESK: REAL-TIME RISK CONSOLE</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-caption">Illustrative values only. Headlines, sentiment scores, confidence, and drivers are shown for design purposes.</div>', unsafe_allow_html=True)

# --- WIRE FEED SELECTOR (CONTROL BAR) ---
df_wires = pd.read_csv("data/sample_energy_wires.csv")
selected_idx = st.selectbox(
    "Select Incoming Wire Feed Event (Test Suite):",
    df_wires.index,
    format_func=lambda i: f"[{df_wires.loc[i, 'case_type']}] {df_wires.loc[i, 'headline']}"
)

record = df_wires.loc[selected_idx].to_dict()
is_valid, val_msg = validate_payload(record)

# Baseline card defaults so all 4 cards always populate realistically
DEFAULT_CARD_STATE = {
    "CL": {
        "score": 0.00, "status": "NEUTRAL", "conf": 88,
        "latest": "Reuters · 09:14 CT · \"OPEC+ monitors crude export compliance\"",
        "drivers": [
            "'OPEC+ signals unexpected 500k bpd cut'",
            "'Strait shipping route bottleneck'",
            "'Crude inventories draw for third straight week'"
        ]
    },
    "NG": {
        "score": 0.00, "status": "NEUTRAL", "conf": 82,
        "latest": "EIA · 09:30 CT · \"Storage injection of 15 Bcf tops forecast\"",
        "drivers": [
            "'Warm weather forecast lowers demand'",
            "'EIA reports +15 Bcf storage injection'",
            "'LNG feedgas outage trims export demand'"
        ]
    },
    "RB": {
        "score": 0.12, "status": "NEUTRAL", "conf": 91,
        "latest": "Reuters · 09:02 CT · \"Refiners hold utilization near 92%\"",
        "drivers": [
            "'Refinery utilization steady at 92%'",
            "'Seasonal demand matching historical'",
            "'Gasoline stocks within five-year range'"
        ]
    },
    "HO": {
        "score": -0.08, "status": "NEUTRAL", "conf": 85,
        "latest": "Reuters · 08:47 CT · \"Distillate stocks in seasonal range\"",
        "drivers": [
            "'Distillate stocks within normal range'",
            "'Freight transport index flat MoM'",
            "'Export demand steady week over week'"
        ]
    }
}

# Run inference if wire passes validation
active_tickers = []
ai_result = None
if is_valid:
    ai_result = analyze_headline(record["headline"], float(record["credibility_weight"]))
    active_tickers = ai_result["tickers"]
    for t in active_tickers:
        DEFAULT_CARD_STATE[t]["score"] = ai_result["net_score"]
        DEFAULT_CARD_STATE[t]["status"] = ai_result["status"]
        DEFAULT_CARD_STATE[t]["conf"] = ai_result["confidence"]
        DEFAULT_CARD_STATE[t]["latest"] = f"{record['source']} · 09:36 CT · \"{record['headline']}\""
        DEFAULT_CARD_STATE[t]["drivers"][0] = f"'{record['headline']}'"

def build_area_sparkline(history_series, line_color: str, fill_rgba: str, ticker: str):
    fig = go.Figure()
    if len(history_series) > 0:
        fig.add_trace(go.Scatter(
            y=history_series.values,
            mode="lines",
            line=dict(color=line_color, width=2),
            fill="tozeroy",
            fillcolor=fill_rgba
        ))
        y_min, y_max = history_series.min(), history_series.max()
        pad = (y_max - y_min) * 0.12 if y_max != y_min else 1.0
        fig.update_yaxes(range=[y_min - pad, y_max + pad], visible=False)
    fig.update_xaxes(visible=False)
    fig.update_layout(
        title=dict(text=f"6mo Trend ({ticker})", x=0.5, y=0.95, font=dict(size=11, color="#555555")),
        margin=dict(l=2, r=2, t=22, b=2),
        height=95,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False
    )
    return fig

# --- 2x2 INSTRUMENT GRID ---
row1_cols = st.columns(2, gap="medium")
row2_cols = st.columns(2, gap="medium")
grid_slots = [row1_cols[0], row1_cols[1], row2_cols[0], row2_cols[1]]

for idx, code in enumerate(["CL", "NG", "RB", "HO"]):
    with grid_slots[idx]:
        mkt = fetch_instrument_market_data(code)
        state = DEFAULT_CARD_STATE[code]
        score = state["score"]
        status = state["status"]
        conf = state["conf"]

        # Color-code sentiment & sparkline fill (Green=Bullish, Red=Bearish, Teal=Neutral)
        if "BULLISH" in status:
            score_color = "#1E7E34"
            line_hex = "#1E7E34"
            fill_rgba = "rgba(30, 126, 52, 0.14)"
        elif "BEARISH" in status:
            score_color = "#C82333"
            line_hex = "#C82333"
            fill_rgba = "rgba(200, 35, 51, 0.14)"
        else:
            score_color = "#555555"
            line_hex = "#1F6E7A"
            fill_rgba = "rgba(31, 110, 122, 0.14)"

        with st.container(border=True):
            top_left, top_right = st.columns([1.35, 1])
            with top_left:
                st.markdown(f"<div style='font-size:16px; font-weight:800; color:#111;'>{mkt['name']}</div>", unsafe_allow_html=True)
                st.markdown(f"<div style='font-size:13px; color:#555; margin-bottom:6px;'>Near-month {mkt['price']} ({mkt['pct_change']:+.1f}%)</div>", unsafe_allow_html=True)
                st.markdown(f"<div style='font-size:17px; font-weight:800; color:{score_color};'>Net score: {score:+.2f}</div>", unsafe_allow_html=True)
                st.markdown(f"<div style='font-size:12.5px; font-weight:600; color:{score_color};'>{status} &nbsp;|&nbsp; Model confidence: {conf}%</div>", unsafe_allow_html=True)
            with top_right:
                fig = build_area_sparkline(mkt["history"], line_hex, fill_rgba, code)
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

            st.markdown("<div style='font-size:13px; font-weight:700; margin-top:6px;'>Latest item:</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='font-size:12.5px; color:#333; margin-bottom:8px;'>{state['latest']}</div>", unsafe_allow_html=True)

            st.markdown("<div style='font-size:13px; font-weight:700;'>Top drivers:</div>", unsafe_allow_html=True)
            drivers_html = "".join([f"<li style='margin-bottom:3px;'>{d}</li>" for d in state["drivers"]])
            st.markdown(f"<ul style='font-size:12.5px; color:#222; padding-left:18px; margin-bottom:12px;'>{drivers_html}</ul>", unsafe_allow_html=True)

            if abs(score) >= 0.40:
                st.markdown("<div style='font-size:12.5px; font-weight:700; color:#B91C1C; margin-bottom:6px;'>Rule: |score| ≥ 0.40, so review hedge or limit</div>", unsafe_allow_html=True)
                act_lbl, b1, b2, b3 = st.columns([1.2, 1, 0.85, 1.05])
                act_lbl.markdown("<div style='font-size:13px; font-weight:700; padding-top:5px;'>Trader actions:</div>", unsafe_allow_html=True)
                if b1.button("APPROVE", key=f"app_{code}"):
                    st.toast(f"APPROVED hedge/exposure update for {code} at {datetime.now().strftime('%H:%M:%S')}")
                if b2.button("EDIT", key=f"edit_{code}"):
                    st.toast(f"Opened custom limit editor for {code}")
                if b3.button("OVERRIDE", key=f"ovr_{code}"):
                    st.toast(f"OVERRIDDEN & logged rationale for {code}")
            else:
                st.markdown("<div style='font-size:12.5px; font-style:italic; color:#555; padding-top:18px;'>No alert: standard tracking (logged)</div>", unsafe_allow_html=True)

# --- BOTTOM AMBER UNCERTAIN / MISSING-DATA FOOTER BOX ---
if not is_valid:
    fb_headline = f"{record['source']} · source unverified · 09:36 CT · \"{record['headline']}\""
    fb_reason = f"Validation Trigger ({val_msg}). Confidence below 0.70. Score withheld and no action suggested; the trader reads the item first, and automated alerting is suppressed."
else:
    fb_headline = "Natural gas item · source unverified · 09:36 CT · \"Pipeline maintenance may curb Gulf Coast gas output\""
    fb_reason = "Confidence below 0.70. Score withheld and no action suggested; the trader reads the item first, and automated alerting is suppressed."

st.markdown(f"""
<div class="fallback-box">
    <div style="font-size:14px; font-weight:800; color:#9A3412; margin-bottom:4px;">
        UNCERTAIN / MISSING-DATA STATE: MANUAL REVIEW REQUIRED
    </div>
    <div style="font-size:13px; color:#222; margin-bottom:4px;">{fb_headline}</div>
    <div style="font-size:13px; color:#222; margin-bottom:10px;">{fb_reason}</div>
</div>
""", unsafe_allow_html=True)

fb_lbl, fb_b1, fb_b2, fb_b3, fb_log = st.columns([1.1, 1.2, 1.3, 1.0, 2.4])
fb_lbl.markdown("<div style='font-size:13px; font-weight:700; padding-top:6px;'>Trader actions:</div>", unsafe_allow_html=True)
if fb_b1.button("OPEN FULL TEXT", key="fb_open"):
    st.info(f"Full Wire Payload: {record['headline']} (Source: {record['source']}, Credibility: {record['credibility_weight']})")
if fb_b2.button("MARK SOURCE OK", key="fb_ok"):
    st.toast("Source manually verified by Desk Trader; queued for FinBERT re-scoring.")
if fb_b3.button("DISMISS", key="fb_dismiss"):
    st.toast("Unverified wire dismissed and archived in audit log.")
fb_log.markdown("<div style='text-align:right; font-style:italic; font-size:12.5px; color:#555; padding-top:6px;'>Every action is logged.</div>", unsafe_allow_html=True)