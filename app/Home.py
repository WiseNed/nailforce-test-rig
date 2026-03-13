"""
Load Cell Test Rig - Home Page

Main entry point for the Streamlit application.
"""

import streamlit as st
import sys
from pathlib import Path

# Add utils to path
sys.path.insert(0, str(Path(__file__).parent))

from utils.pin_config import render_pin_config, render_sidebar
from utils.arduino_serial import get_arduino_connection

st.set_page_config(
    page_title="Load Cell Test Rig",
    page_icon="⚖️",
    layout="wide",
)

st.title("⚖️ Load Cell Test Rig")
st.markdown("Welcome to the Load Cell Test Rig application for Arduino UNO with HX711.")

# Render sidebar with port selector and wiring config
render_sidebar()

# Main content
st.markdown("---")

# Pin configuration display
render_pin_config(in_expander=True, expanded=True)

st.markdown("---")

# Arduino connection status and controls
st.subheader("🔗 Arduino Connection")

arduino = get_arduino_connection()
selected_port = st.session_state.get('selected_port', None)

col1, col2 = st.columns(2)

with col1:
    if arduino.is_connected():
        st.success(f"🟢 Connected to **{selected_port}**")
        if st.button("Disconnect"):
            arduino.disconnect()
            st.rerun()
    elif selected_port:
        st.info(f"🔴 Not connected - Port selected: **{selected_port}**")
        if st.button("Connect", type="primary"):
            with st.spinner("Connecting..."):
                if arduino.connect(selected_port):
                    st.rerun()
                else:
                    st.error("❌ Failed to connect. Check wiring and port.")
    else:
        st.warning("⚠️ No port selected - Use the sidebar to select a COM port")

with col2:
    if arduino.is_connected():
        st.markdown("### 📊 Test Reading")
        if st.button("Read Current Value"):
            reading = arduino.read_average(10)
            if reading is not None:
                st.metric("Raw Reading (avg of 10)", f"{reading:,}")
            else:
                st.error("Failed to read from Arduino")

st.markdown("---")

# Navigation info
st.subheader("📑 Pages")
st.markdown("""
- **Calibration**: Calibrate the load cells with known weights
- **Test**: Run tests with the calibrated system (coming soon)
- **Results**: View and export test results (coming soon)

Use the sidebar to navigate between pages.
""")
