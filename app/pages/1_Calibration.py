"""
Calibration Page

Multi-step calibration process for load cells with HX711.
"""

import streamlit as st
import sys
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.pin_config import render_sidebar
from utils.arduino_serial import get_arduino_connection
from utils.calibration import (
    load_calibration_data,
    save_calibration_data,
    clear_calibration_data,
    save_temp_calibration,
    clear_temp_calibration,
    add_calibration_point,
    calculate_calibration_factor,
    has_calibration_data,
)

st.set_page_config(
    page_title="Calibration - Load Cell Test Rig",
    page_icon="⚖️",
    layout="wide",
)

# Sidebar with port selector and wiring config
render_sidebar()

st.title("⚖️ Calibration")
st.markdown("Calibrate the load cells using known weights.")

# Initialize session state
if 'calibration_step' not in st.session_state:
    st.session_state.calibration_step = None
if 'calibration_data' not in st.session_state:
    st.session_state.calibration_data = None
if 'calibration_mode' not in st.session_state:
    st.session_state.calibration_mode = None
if 'last_weight_added' not in st.session_state:
    st.session_state.last_weight_added = 0
if 'cumulative_weight' not in st.session_state:
    st.session_state.cumulative_weight = 0


def reset_calibration_state():
    """Reset all calibration session state."""
    st.session_state.calibration_step = None
    st.session_state.calibration_data = None
    st.session_state.calibration_mode = None
    st.session_state.last_weight_added = 0
    st.session_state.cumulative_weight = 0
    clear_temp_calibration()


def get_arduino_reading() -> int | None:
    """Get a reading from Arduino, return None if not connected."""
    arduino = get_arduino_connection()
    if not arduino.is_connected():
        return None
    return arduino.read_average(10)


# ============== DIALOGS ==============

@st.dialog("Step 1: Zero Point")
def step1_zero_point_dialog():
    """Dialog for recording the zero point (no load)."""
    st.markdown("""
    ### Record Zero Point
    
    Ensure the load cells have **no weight** on them (natural loading only).
    
    This establishes the baseline reading for 0 grams.
    """)
    
    arduino = get_arduino_connection()
    if not arduino.is_connected():
        st.error("⚠️ Arduino not connected! Please connect using the sidebar first.")
        if st.button("Cancel"):
            reset_calibration_state()
            st.rerun()
        return
    
    # Initialize captured reading in session state
    if 'captured_reading_step1' not in st.session_state:
        st.session_state.captured_reading_step1 = None
    
    col_read1, col_read2 = st.columns([2, 1])
    with col_read1:
        if st.session_state.captured_reading_step1 is not None:
            st.metric("Zero Point Reading", f"{st.session_state.captured_reading_step1:,}")
        else:
            st.info("Click 'Capture Zero' when load cells are unloaded")
    
    with col_read2:
        if st.button("🎯 Capture Zero", use_container_width=True):
            reading = get_arduino_reading()
            if reading is not None:
                st.session_state.captured_reading_step1 = reading
                st.rerun()
            else:
                st.error("Failed to read")
    
    st.markdown("---")
    col1, col2 = st.columns(2)
    
    with col1:
        can_proceed = st.session_state.captured_reading_step1 is not None
        if st.button("✅ Next", type="primary", use_container_width=True, disabled=not can_proceed):
            reading = st.session_state.captured_reading_step1
            st.session_state.calibration_data = pd.DataFrame({
                'raw_reading': [reading],
                'weight_grams': [0.0]
            })
            save_temp_calibration(st.session_state.calibration_data)
            st.session_state.captured_reading_step1 = None
            st.session_state.calibration_step = 2
            st.session_state.cumulative_weight = 0
            st.rerun()
    
    with col2:
        if st.button("Cancel", use_container_width=True):
            st.session_state.captured_reading_step1 = None
            reset_calibration_state()
            st.rerun()


@st.dialog("Step 2: First Weight")
def step2_first_weight_dialog():
    """Dialog for recording the first calibration weight."""
    st.markdown("""
    ### Add First Calibration Weight
    
    Place a **known weight** on the load cells, then click **Capture Reading** when stable.
    """)
    
    arduino = get_arduino_connection()
    if not arduino.is_connected():
        st.error("⚠️ Arduino not connected!")
        if st.button("Cancel"):
            reset_calibration_state()
            st.rerun()
        return
    
    # Initialize captured reading in session state
    if 'captured_reading_step2' not in st.session_state:
        st.session_state.captured_reading_step2 = None
    
    # Capture reading button
    col_read1, col_read2 = st.columns([2, 1])
    with col_read1:
        if st.session_state.captured_reading_step2 is not None:
            st.metric("Captured Reading", f"{st.session_state.captured_reading_step2:,}")
        else:
            st.info("Click 'Capture Reading' when weight is placed and stable")
    
    with col_read2:
        if st.button("🎯 Capture Reading", use_container_width=True):
            reading = get_arduino_reading()
            if reading is not None:
                st.session_state.captured_reading_step2 = reading
                st.rerun()
            else:
                st.error("Failed to read")
    
    weight_input = st.number_input(
        "Enter weight (grams)",
        min_value=0.1,
        value=100.0,
        step=10.0,
        format="%.1f",
        key="step2_weight_input"
    )
    
    col1, col2 = st.columns(2)
    
    with col1:
        can_proceed = st.session_state.captured_reading_step2 is not None
        if st.button("✅ Next", type="primary", use_container_width=True, disabled=not can_proceed):
            reading = st.session_state.captured_reading_step2
            st.session_state.calibration_data = add_calibration_point(
                st.session_state.calibration_data,
                reading,
                weight_input
            )
            save_temp_calibration(st.session_state.calibration_data)
            st.session_state.last_weight_added = weight_input
            st.session_state.cumulative_weight = weight_input
            st.session_state.captured_reading_step2 = None  # Reset for next time
            st.session_state.calibration_step = 3
            st.rerun()
    
    with col2:
        if st.button("Cancel", use_container_width=True):
            st.session_state.captured_reading_step2 = None
            reset_calibration_state()
            st.rerun()


@st.dialog("Step 3: Additional Weights")
def step3_additional_weight_dialog():
    """Dialog for adding additional calibration weights."""
    st.markdown(f"""
    ### Add More Calibration Points
    
    **Current cumulative weight:** {st.session_state.cumulative_weight:.1f}g  
    **Last weight added:** {st.session_state.last_weight_added:.1f}g
    """)
    
    arduino = get_arduino_connection()
    if not arduino.is_connected():
        st.error("⚠️ Arduino not connected!")
        if st.button("Cancel"):
            reset_calibration_state()
            st.rerun()
        return
    
    # Initialize captured reading in session state
    if 'captured_reading_step3' not in st.session_state:
        st.session_state.captured_reading_step3 = None
    
    # Show current data points
    if st.session_state.calibration_data is not None:
        st.markdown(f"**Data points recorded:** {len(st.session_state.calibration_data)}")
    
    # Complete calibration button - always visible at top
    st.markdown("---")
    if st.button("✅ Complete Calibration & Save", type="secondary", use_container_width=True):
        save_calibration_data(st.session_state.calibration_data)
        clear_temp_calibration()
        st.session_state.captured_reading_step3 = None
        st.session_state.calibration_step = "complete"
        st.rerun()
    
    st.markdown("---")
    st.markdown("**Or add another data point:**")
    
    # Option buttons for adding more points
    option = st.radio(
        "Weight to add:",
        options=["added_same", "different_weight"],
        format_func=lambda x: {
            "added_same": f"➕ Same as last (+{st.session_state.last_weight_added:.1f}g)",
            "different_weight": "🔢 Different weight",
        }[x],
        key="step3_option",
        horizontal=True
    )
    
    # Show weight input if different weight selected
    new_weight = None
    if option == "different_weight":
        new_weight = st.number_input(
            "Enter the weight you added (grams)",
            min_value=0.1,
            value=100.0,
            step=10.0,
            format="%.1f",
            key="step3_weight_input"
        )
    
    # Capture reading section
    col_read1, col_read2 = st.columns([2, 1])
    with col_read1:
        if st.session_state.captured_reading_step3 is not None:
            st.metric("Captured Reading", f"{st.session_state.captured_reading_step3:,}")
        else:
            st.info("Click 'Capture Reading' when weight is added and stable")
    
    with col_read2:
        if st.button("🎯 Capture Reading", use_container_width=True):
            reading = get_arduino_reading()
            if reading is not None:
                st.session_state.captured_reading_step3 = reading
                st.rerun()
            else:
                st.error("Failed to read")
    
    col1, col2 = st.columns(2)
    
    with col1:
        can_proceed = st.session_state.captured_reading_step3 is not None
        if st.button("✅ Record & Add More", type="primary", use_container_width=True, disabled=not can_proceed):
            reading = st.session_state.captured_reading_step3
            if option == "added_same":
                weight_added = st.session_state.last_weight_added
            else:
                weight_added = new_weight
            
            st.session_state.cumulative_weight += weight_added
            st.session_state.last_weight_added = weight_added
            
            st.session_state.calibration_data = add_calibration_point(
                st.session_state.calibration_data,
                reading,
                st.session_state.cumulative_weight
            )
            save_temp_calibration(st.session_state.calibration_data)
            st.session_state.captured_reading_step3 = None  # Reset for next point
            st.rerun()
    
    with col2:
        if st.button("Cancel", use_container_width=True):
            st.session_state.captured_reading_step3 = None
            reset_calibration_state()
            st.rerun()


# ============== MAIN PAGE ==============

# Load existing calibration data
existing_data = load_calibration_data()
has_data = existing_data is not None and len(existing_data) > 0

# Display calibration graph if data exists
if has_data:
    st.subheader("📈 Current Calibration Curve")
    
    slope, intercept, r_squared = calculate_calibration_factor(existing_data)
    
    # Create scatter plot with best-fit line
    fig = px.scatter(
        existing_data,
        x='raw_reading',
        y='weight_grams',
        title='Calibration Data: Raw Reading vs Weight',
        labels={'raw_reading': 'Raw Reading', 'weight_grams': 'Weight (grams)'}
    )
    
    # Add best-fit line
    x_range = np.linspace(existing_data['raw_reading'].min(), existing_data['raw_reading'].max(), 100)
    y_fit = slope * x_range + intercept
    
    fig.add_trace(go.Scatter(
        x=x_range,
        y=y_fit,
        mode='lines',
        name=f'Best Fit (R²={r_squared:.4f})',
        line=dict(color='red', dash='dash')
    ))
    
    fig.update_layout(
        xaxis_title="Raw Reading",
        yaxis_title="Weight (grams)",
        showlegend=True
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Display calibration stats
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Data Points", len(existing_data))
    with col2:
        st.metric("Slope", f"{slope:.6f}")
    with col3:
        st.metric("R² Value", f"{r_squared:.4f}")

else:
    st.info("📊 No calibration data yet. Start a new calibration to create the calibration curve.")

st.markdown("---")

# Calibration options
st.subheader("🔧 Calibration Options")

col1, col2 = st.columns(2)

with col1:
    if st.button("🆕 New Calibration", type="primary", use_container_width=True):
        clear_calibration_data()
        st.session_state.calibration_mode = "new"
        st.session_state.calibration_step = 1
        st.session_state.calibration_data = None
        st.rerun()

with col2:
    if st.button("➕ Add to Calibration", use_container_width=True, disabled=not has_data):
        st.session_state.calibration_mode = "add"
        st.session_state.calibration_step = 3
        st.session_state.calibration_data = existing_data.copy()
        # Set last weight from existing data for "add same" feature
        if len(existing_data) >= 2:
            weights = existing_data['weight_grams'].values
            st.session_state.last_weight_added = weights[-1] - weights[-2] if len(weights) >= 2 else weights[-1]
            st.session_state.cumulative_weight = weights[-1]
        else:
            st.session_state.last_weight_added = 100.0
            st.session_state.cumulative_weight = existing_data['weight_grams'].iloc[-1]
        st.rerun()

# Show dialogs based on calibration step
if st.session_state.calibration_step == 1:
    step1_zero_point_dialog()
elif st.session_state.calibration_step == 2:
    step2_first_weight_dialog()
elif st.session_state.calibration_step == 3:
    step3_additional_weight_dialog()
elif st.session_state.calibration_step == "complete":
    st.success("✅ Calibration completed and saved!")
    reset_calibration_state()
    st.rerun()
