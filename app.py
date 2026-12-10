import streamlit as st
import pandas as pd
from engine.validator import validate_payload
from engine.sentiment_model import analyze_headline
from engine.market_data import fetch_instrument_market_data

st.set_page_config(page_title="Energy Desk Risk Console", layout="wide")
st.markdown("### ENERGY COMMODITIES DESK — REAL-TIME RISK CONSOLE")

# Load test cases CSV
df_wires = pd.read_csv("data/sample_energy_wires.csv")
selected_idx = st.selectbox(
    "Select Incoming Wire Feed Event (Test Suite):",
    df_wires.index,
    format_func=lambda i: f"[{df_wires.loc[i, 'case_type']}] {df_wires.loc[i, 'headline'][:75]}..."
)

record = df_wires.loc[selected_idx].to_dict()
is_valid, val_msg = validate_payload(record)

if not is_valid:
    st.warning(
        f"**UNCERTAIN / MISSING DATA STATE (AUTOMATED FALLBACK DISPLAY)**\n\n"
        f"Payload Incomplete: `{val_msg}` — Score: `0.00` | Automated Action Suppressed.\n\n"
        f"**Required User Action:** `[ MANUAL DESK REVIEW REQUIRED ]`"
    )
else:
    result = analyze_headline(record["headline"], record["credibility_weight"])
    # Render 2x2 Grid for CL, NG, RB, HO with live prices, sparklines, and Approve/Edit/Override buttons
    cols = st.columns(2)
    for idx, code in enumerate(["CL", "NG", "RB", "HO"]):
        with cols[idx % 2]:
            mkt = fetch_instrument_market_data(code)
            active = code in result["tickers"]
            score = result["net_score"] if active else 0.00
            status = result["status"] if active else "NEUTRAL"

            with st.container(border=True):
                c1, c2 = st.columns([2, 1])
                with c1:
                    st.subheader(mkt["name"])
                    st.write(f"**Near-Month Price:** {mkt['price']} ({mkt['pct_change']:+.2f}%)")
                    st.write(f"**Net Score:** `{score:+.2f}` **[{status}]** | **Conf:** {result['confidence'] if active else 90.0}%")
                with c2:
                    if len(mkt["history"]) > 0:
                        st.line_chart(mkt["history"], height=90)

                if active and "ALERT" in status:
                    st.info(f"**Driver:** '{record['headline']}'")
                    b1, b2, b3 = st.columns(3)
                    if b1.button("APPROVE", key=f"app_{code}"):
                        st.success(f"Logged APPROVED hedge/exposure action for {code}.")
                    if b2.button("EDIT", key=f"edit_{code}"):
                        st.warning(f"Opened manual order ticket for {code}.")
                    if b3.button("OVERRIDE", key=f"ovr_{code}"):
                        st.error(f"Alert OVERRIDDEN & archived for {code}.")
                else:
                    st.caption("Standard Tracking — No Action Needed")
