from __future__ import annotations

import os
from datetime import datetime

import pandas as pd
import streamlit as st

from processor import process_frames
from simulator import get_demo_frames
from storage import (
    DEFAULT_DB,
    clear_demo_data,
    count_frames,
    get_alerts,
    get_frames,
    get_locations,
    init_db,
    insert_alert,
    insert_frame
)
from ai_layer import analyze_frames
from rules import evaluate_alerts
from qa import answer_question

st.set_page_config(page_title="AeroSentinel | Drone Security Analyst", page_icon="🛰️", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 1.8rem; padding-bottom: 2.2rem; max-width: 1450px;}
.hero {padding: 1.3rem 1.5rem; border-radius: 16px; background: linear-gradient(110deg,#101d35,#1b3d5b); color: white; margin-bottom: 1rem;}
.hero h1 {margin:0; font-size:2rem; color:white;}
.hero p {margin:.4rem 0 0 0; color:#c9d7e8;}
.metric {border:1px solid rgba(128,128,128,.25); padding:1rem; border-radius:13px;}
.small-muted {color: #8793a5; font-size: .85rem;}
.alert-high {border-left:5px solid #d94848; padding:.7rem 1rem; border-radius:8px; background:rgba(217,72,72,.08); margin:.4rem 0;}
.alert-info {border-left:5px solid #3986c8; padding:.7rem 1rem; border-radius:8px; background:rgba(57,134,200,.08); margin:.4rem 0;}
</style>
""", unsafe_allow_html=True)


def get_secret(name: str, default: str = "") -> str:
    try:
        value = st.secrets.get(name, default)
        if value:
            return str(value)
    except Exception:
        pass
    return os.getenv(name, default)

DB_PATH = DEFAULT_DB
init_db(DB_PATH)

# Seed demo evidence on first launch so the deployed reviewer sees a working prototype immediately.
if count_frames(DB_PATH) == 0:
    frames = get_demo_frames()
    api_key = get_secret("GEMINI_API_KEY")
    # Use the shared processor's default database path; set env before imports are used.
    process_frames(frames, api_key=api_key or None)

st.markdown("""
<div class="hero">
  <h1>AeroSentinel</h1>
  <p>Agentic AI prototype for drone-based property monitoring · Simulated video + telemetry · Frame-level event memory</p>
</div>
""", unsafe_allow_html=True)

frames = get_frames()
alerts = get_alerts()

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Indexed frames", len(frames))
with col2:
    st.metric("Security alerts", sum(1 for a in alerts if a["severity"] == "High"))
with col3:
    st.metric("Locations monitored", len(set(f["location"] for f in frames)))
with col4:
    st.metric("Objects / activity logs", sum(len(f["objects"]) for f in frames))

with st.sidebar:
    st.header("Control centre")
    st.caption("Prototype controls")
    if st.button("Re-run demo simulation", use_container_width=True):
        clear_demo_data()
        label = process_frames(get_demo_frames(), api_key=get_secret("GEMINI_API_KEY") or None)
        st.session_state["analyzer_label"] = label
        st.success("Demo timeline reprocessed.")
        st.rerun()
    st.divider()
    st.markdown("**AI analysis mode**")
    if get_secret("GEMINI_API_KEY"):
        st.success("Gemini API key configured")
    else:
        st.info("Rules fallback active. Add GEMINI_API_KEY to enable Gemini frame interpretation.")
    st.caption("All events shown are synthetic demo data, not live drone observations.")


tab_overview, tab_frames, tab_alerts, tab_ask, tab_ingest = st.tabs(
    ["Overview", "Frame explorer", "Alerts", "Ask the agent", "Add simulated frame"]
)

with tab_overview:
    left, right = st.columns([1.3, 1])
    with left:
        st.subheader("Recent activity timeline")
        if frames:
            df = pd.DataFrame(frames)
            df["time"] = pd.to_datetime(df["timestamp"]).dt.strftime("%d %b · %H:%M:%S")
            display = df[["time", "location", "objects", "activity", "summary"]].sort_values("time", ascending=False)
            st.dataframe(display, use_container_width=True, hide_index=True)
        else:
            st.info("No indexed frames yet.")
    with right:
        st.subheader("Priority alerts")
        high_alerts = [a for a in alerts if a["severity"] == "High"]
        if high_alerts:
            for alert in high_alerts[:5]:
                st.markdown(f"<div class='alert-high'><b>{alert['severity']} · {alert['timestamp'][11:16]}</b><br>{alert['message']}</div>", unsafe_allow_html=True)
        else:
            st.success("No high-priority alerts.")
        st.subheader("Prototype summary")
        st.write("The agent combines AI-assisted semantic interpretation with deterministic safety rules. Telemetry is stored alongside every simulated frame for traceability.")
        st.caption("Current analysis source: " + (st.session_state.get("analyzer_label", "Gemini AI or rules fallback")))

with tab_frames:
    st.subheader("Search the frame index")
    search_col, location_col = st.columns([2, 1])
    with search_col:
        search_text = st.text_input("Search by object, activity, description or timestamp", placeholder="e.g. truck, person, gate, 2026-12-31")
    with location_col:
        location_options = ["All"] + get_locations()
        selected_location = st.selectbox("Location", location_options)
    matching = get_frames(search=search_text, location=selected_location)
    st.caption(f"{len(matching)} matching frame(s). The index stores one record per simulated frame.")
    if matching:
        rows = [{"Frame": f["frame_no"], "Timestamp": f["timestamp"], "Location": f["location"],
                 "Objects": ", ".join(f["objects"]), "Activity": f["activity"],
                 "Telemetry": f"{f['altitude_m']} m altitude · {f['speed_mps']} m/s", "Summary": f["summary"]}
                for f in matching]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.warning("No matching frames. Try a broader search term.")

with tab_alerts:
    st.subheader("Alert centre")
    if alerts:
        for alert in alerts:
            css = "alert-high" if alert["severity"] == "High" else "alert-info"
            st.markdown(f"<div class='{css}'><b>{alert['severity']} · {alert['timestamp']}</b><br>{alert['message']}<br><span class='small-muted'>Rule: {alert['rule_name']}</span></div>", unsafe_allow_html=True)
    else:
        st.info("No alerts generated yet.")
    st.caption("Alert rules are deterministic and explainable. A real deployment would calibrate restricted hours and thresholds with the property owner.")

with tab_ask:
    st.subheader("Ask questions about the monitored property")
    st.write("Examples: **What vehicles were seen?** · **Show person activity near the gate** · **When was the blue Ford F150 detected?**")
    question = st.text_input("Your question", key="agent_question", placeholder="Ask about objects, events or timestamps...")
    if st.button("Ask agent", type="primary", disabled=not question.strip()):
        with st.spinner("Retrieving indexed evidence and generating an answer..."):
            answer, evidence = answer_question(question, api_key=get_secret("GEMINI_API_KEY") or None)
        st.markdown("**Agent response**")
        st.write(answer)
        with st.expander(f"Evidence used ({len(evidence)} frame(s))"):
            for f in evidence[:12]:
                st.write(f"{f['timestamp']} · {f['location']} · {f['summary']}")

with tab_ingest:
    st.subheader("Add a simulated frame")
    st.caption("This form simulates a new frame and drone telemetry record. It does not connect to a real drone.")
    with st.form("new_frame_form"):
        c1, c2 = st.columns(2)
        with c1:
            timestamp = st.text_input("Timestamp (ISO format)", value=datetime.now().replace(microsecond=0).isoformat())
            location = st.selectbox("Location", ["main gate", "garage", "loading dock", "parking lot", "perimeter fence", "roof"])
            altitude = st.number_input("Altitude (metres)", min_value=0.0, max_value=120.0, value=40.0, step=0.5)
        with c2:
            speed = st.number_input("Drone speed (m/s)", min_value=0.0, max_value=30.0, value=1.0, step=0.1)
            description = st.text_area("Frame description", placeholder="Example: A person is standing near the main gate.")
        submitted = st.form_submit_button("Analyse and index frame", type="primary")
    if submitted:
        try:
            parsed = datetime.fromisoformat(timestamp)
            if not description.strip():
                st.error("Enter a frame description.")
            else:
                next_no = max([f["frame_no"] for f in frames], default=0) + 1
                from models import SimulatedFrame
                new_frame = SimulatedFrame(next_no, parsed.isoformat(), location, float(altitude), float(speed), description.strip())
                analyses, analyzer_label = analyze_frames([new_frame], api_key=get_secret("GEMINI_API_KEY") or None)
                analysis = analyses[0]
                prior = get_frames()
                frame_id = insert_frame(new_frame, analysis)
                for alert in evaluate_alerts(new_frame, analysis, prior):
                    insert_alert(frame_id, new_frame.timestamp, alert["severity"], alert["rule_name"], alert["message"])
                st.success(f"Frame #{next_no} analysed and indexed using {analyzer_label}.")
                st.rerun()
        except ValueError:
            st.error("Timestamp must be valid ISO format, for example 2026-12-30T23:58:00.")

st.divider()
