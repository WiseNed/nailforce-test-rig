"""
Results Page

View and analyze test results.
"""

import streamlit as st
import sys
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.pin_config import render_sidebar
from utils.test_data import load_test_data, load_existing_test_ids, get_test_summary
from utils.calibration import (
    load_calibration_data,
    calculate_calibration_factor,
    raw_to_grams,
    has_calibration_data,
)

st.set_page_config(
    page_title="Results - Load Cell Test Rig",
    page_icon="⚖️",
    layout="wide",
)

render_sidebar()

st.title("📊 Results")
st.markdown("View and analyze test results.")

st.markdown("---")

all_data = load_test_data()
existing_ids = load_existing_test_ids()

if all_data is None or len(existing_ids) == 0:
    st.info("📭 No test data yet. Run tests on the **Test** page to generate results.")
    st.stop()

calibration_data = load_calibration_data()
has_calibration = calibration_data is not None and len(calibration_data) >= 2

if has_calibration:
    slope, intercept, r_squared = calculate_calibration_factor(calibration_data)
    st.success(f"✅ Calibration data loaded (R² = {r_squared:.4f}) - displaying delta values in **kilograms**")
    y_axis_label = "Delta Force (kg)"
    
    def convert_reading(raw_value):
        grams = raw_to_grams(raw_value, slope, intercept)
        return grams / 1000.0  # Convert to kg
else:
    st.warning("⚠️ No calibration data - displaying **delta raw readings**")
    y_axis_label = "Delta Raw Reading"
    
    def convert_reading(raw_value):
        return raw_value

st.markdown("---")

st.subheader("🔍 Filter Tests")

sorted_ids = sorted(existing_ids)
selected_tests = st.multiselect(
    "Select tests to display",
    options=sorted_ids,
    default=[],
    placeholder="Select tests (leave empty to show all)",
    help="Select specific tests to view, or leave empty to display all tests"
)

if not selected_tests:
    selected_tests = sorted_ids
    st.info(f"Showing all {len(sorted_ids)} tests")
else:
    st.info(f"Showing {len(selected_tests)} of {len(sorted_ids)} tests")

filtered_data = all_data[all_data['test_id'].isin(selected_tests)].copy()

if has_calibration:
    filtered_data['converted_value'] = filtered_data['raw_reading'].apply(convert_reading)
    value_column = 'converted_value'
else:
    value_column = 'raw_reading'

st.markdown("---")

st.subheader("📈 Test Data Visualization")

fig = go.Figure()

colors = px.colors.qualitative.Plotly

for i, test_id in enumerate(selected_tests):
    test_data = filtered_data[filtered_data['test_id'] == test_id].copy()
    if len(test_data) > 0:
        # Calculate delta from first reading for this test
        baseline = test_data[value_column].iloc[0]
        test_data['delta_value'] = test_data[value_column] - baseline
        
        color = colors[i % len(colors)]
        fig.add_trace(go.Scatter(
            x=test_data['elapsed_seconds'],
            y=test_data['delta_value'],
            mode='lines',
            name=test_id,
            line=dict(color=color, width=2)
        ))

fig.update_layout(
    title='Test Results (Delta from Start)',
    xaxis_title='Elapsed Time (seconds)',
    yaxis_title=y_axis_label,
    height=500,
    legend=dict(
        yanchor="top",
        y=0.99,
        xanchor="left",
        x=1.02
    ),
    margin=dict(l=60, r=150, t=40, b=40),
)

st.plotly_chart(fig, use_container_width=True)

st.markdown("---")

st.subheader("📋 Test Summary")

summary = get_test_summary()
if summary is not None:
    summary_filtered = summary[summary['test_id'].isin(selected_tests)].copy()
    
    # Calculate peak delta (max change from baseline) for each test
    peak_values = []
    for test_id in summary_filtered['test_id']:
        test_data = filtered_data[filtered_data['test_id'] == test_id]
        if len(test_data) > 0:
            baseline = test_data[value_column].iloc[0]
            max_delta = test_data[value_column].max() - baseline
            peak_values.append(max_delta)
        else:
            peak_values.append(0)
    
    summary_filtered['peak_value'] = peak_values
    
    if has_calibration:
        summary_filtered['peak_value'] = summary_filtered['peak_value'].round(3)
        peak_col_name = 'Peak Delta (kg)'
    else:
        summary_filtered['peak_value'] = summary_filtered['peak_value'].astype(int)
        peak_col_name = 'Peak Delta (raw)'
    
    display_df = summary_filtered[['test_id', 'reading_count', 'duration_seconds', 'peak_value', 'timestamp']].copy()
    display_df.columns = ['Test ID', 'Data Points', 'Duration (s)', peak_col_name, 'Timestamp']
    display_df['Duration (s)'] = display_df['Duration (s)'].round(2)
    
    st.dataframe(display_df, use_container_width=True, hide_index=True)

st.markdown("---")

st.subheader("📥 Export Data")

col1, col2 = st.columns(2)

with col1:
    csv_raw = filtered_data.to_csv(index=False)
    st.download_button(
        label="⬇️ Download Filtered Data (CSV)",
        data=csv_raw,
        file_name="test_results_export.csv",
        mime="text/csv",
        use_container_width=True
    )

with col2:
    if has_calibration:
        export_df = filtered_data[['test_id', 'elapsed_seconds', 'converted_value', 'timestamp']].copy()
        export_df.columns = ['test_id', 'elapsed_seconds', 'force_kg', 'timestamp']
        csv_converted = export_df.to_csv(index=False)
        st.download_button(
            label="⬇️ Download Converted Data (kg)",
            data=csv_converted,
            file_name="test_results_converted_kg.csv",
            mime="text/csv",
            use_container_width=True
        )
    else:
        st.button("⬇️ Download Converted Data (kg)", disabled=True, use_container_width=True)
        st.caption("Requires calibration data")
