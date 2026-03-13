"""
Test Page

Run tests with the load cell system and record data.
"""

import streamlit as st
import sys
import time
from pathlib import Path
import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.pin_config import render_sidebar
from utils.arduino_serial import get_arduino_connection
from utils.test_runner import get_test_runner
from utils.test_data import is_test_id_unique, save_test_data, load_existing_test_ids

st.set_page_config(
    page_title="Test - Load Cell Test Rig",
    page_icon="⚖️",
    layout="wide",
)

render_sidebar()

st.title("🧪 Test")
st.markdown("Run load cell tests and record data.")

if 'test_state' not in st.session_state:
    st.session_state.test_state = 'idle'
if 'current_test_id' not in st.session_state:
    st.session_state.current_test_id = ''
if 'test_error' not in st.session_state:
    st.session_state.test_error = None
if 'test_success' not in st.session_state:
    st.session_state.test_success = None

arduino = get_arduino_connection()
test_runner = get_test_runner()

st.markdown("---")

if not arduino.is_connected():
    st.error("⚠️ Arduino not connected! Please connect using the sidebar.")
    st.stop()

if st.session_state.test_state == 'idle':
    st.subheader("Start New Test")
    
    if st.session_state.test_success:
        st.success(st.session_state.test_success)
        st.session_state.test_success = None
    
    existing_ids = load_existing_test_ids()
    if existing_ids:
        with st.expander(f"📋 Existing test IDs ({len(existing_ids)} tests)"):
            st.write(", ".join(sorted(existing_ids)))
    
    test_id_input = st.text_input(
        "Test ID",
        value=st.session_state.current_test_id,
        placeholder="Enter a unique test identifier",
        help="This ID must be unique. It will be used to identify this test in the results."
    )
    
    if st.session_state.test_error:
        st.error(st.session_state.test_error)
    
    col1, col2 = st.columns([1, 3])
    with col1:
        if st.button("▶️ Start Test", type="primary", use_container_width=True):
            test_id = test_id_input.strip()
            
            if not test_id:
                st.session_state.test_error = "Please enter a test ID."
                st.rerun()
            elif not is_test_id_unique(test_id):
                st.session_state.test_error = f"Test ID '{test_id}' already exists. Please choose a unique ID."
                st.rerun()
            else:
                st.session_state.test_error = None
                st.session_state.current_test_id = test_id
                
                # Pass arduino connection to test_runner (required for background thread)
                if test_runner.start(arduino=arduino):
                    st.session_state.test_state = 'running'
                    st.rerun()
                else:
                    st.session_state.test_error = "Failed to start test. Check Arduino connection."
                    st.rerun()

elif st.session_state.test_state == 'running':
    st.subheader(f"Test Running: {st.session_state.current_test_id}")
    
    stop_col, info_col = st.columns([1, 3])
    with stop_col:
        if st.button("⏹️ Stop & Save", type="primary", use_container_width=True):
            csv_queue = test_runner.stop()
            
            points_saved = save_test_data(st.session_state.current_test_id, csv_queue)
            
            st.session_state.test_success = f"✅ Test '{st.session_state.current_test_id}' completed! {points_saved} data points saved."
            st.session_state.current_test_id = ''
            st.session_state.test_state = 'idle'
            st.rerun()
    
    with info_col:
        st.info(f"📊 Recording data for test **{st.session_state.current_test_id}**")
    
    st.markdown("---")
    
    graph_placeholder = st.empty()
    
    while st.session_state.test_state == 'running' and test_runner.is_running:
        with graph_placeholder.container():
            col1, col2, col3 = st.columns(3)
            
            with col1:
                reading = test_runner.latest_reading
                if reading is not None:
                    st.metric("Current Reading", f"{reading:,}")
                else:
                    st.metric("Current Reading", "---")
            
            with col2:
                st.metric("Elapsed Time", f"{test_runner.elapsed_time:.1f}s")
            
            with col3:
                st.metric("Data Points", f"{test_runner.reading_count:,}")
            
            graph_data = test_runner.get_graph_data()
            
            if graph_data:
                times = [d[0] for d in graph_data]
                readings = [d[1] for d in graph_data]
                
                # Convert to delta from first reading
                if readings:
                    baseline = readings[0]
                    delta_readings = [r - baseline for r in readings]
                else:
                    delta_readings = readings
                
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=times,
                    y=delta_readings,
                    mode='lines',
                    name='Delta Reading',
                    line=dict(color='#1f77b4', width=2)
                ))
                
                fig.update_layout(
                    title='Live Test Data (Delta from Start)',
                    xaxis_title='Elapsed Time (seconds)',
                    yaxis_title='Delta Raw Reading',
                    height=400,
                    margin=dict(l=60, r=20, t=40, b=40),
                    showlegend=False
                )
                
                st.plotly_chart(fig, use_container_width=True, key=f"live_graph_{time.time()}")
            else:
                st.info("Waiting for data...")
        
        time.sleep(0.5)
        
        if not test_runner.is_running:
            break
    
    if st.session_state.test_state == 'running' and not test_runner.is_running:
        st.session_state.test_state = 'idle'
        st.rerun()
