"""
Pin Configuration Display Component

Displays the wiring diagram for HX711 to Arduino UNO connection
with color-coded text for each wire.
Also provides COM port selection for the sidebar.
"""

import streamlit as st
import serial.tools.list_ports
from typing import Optional


PIN_CONFIG = {
    "DAT (Data)": {"arduino_pin": "D8", "color": "#FFD700", "color_name": "Yellow"},
    "CLK (Clock)": {"arduino_pin": "D9", "color": "#FFFFFF", "color_name": "White"},
    "VCC": {"arduino_pin": "5V", "color": "#FF0000", "color_name": "Red"},
    "GND": {"arduino_pin": "GND", "color": "#333333", "color_name": "Black"},
}


def get_available_ports() -> list[tuple[str, str]]:
    """Get list of available COM ports with descriptions."""
    ports = serial.tools.list_ports.comports()
    return [(port.device, port.description) for port in ports]


def render_port_selector_sidebar() -> Optional[str]:
    """
    Render COM port selector in the sidebar.
    
    Returns:
        Selected port name, or None if no port selected.
    """
    st.sidebar.markdown("### 🔌 Arduino Connection")
    
    available_ports = get_available_ports()
    
    if not available_ports:
        st.sidebar.warning("No COM ports detected")
        st.sidebar.markdown("*Connect your Arduino and refresh*")
        return None
    
    port_options = ["-- Select Port --"] + [f"{port} ({desc})" for port, desc in available_ports]
    port_devices = [None] + [port for port, _ in available_ports]
    
    # Get current selection from session state
    current_port = st.session_state.get('selected_port', None)
    current_index = 0
    if current_port and current_port in port_devices:
        current_index = port_devices.index(current_port)
    
    selected_index = st.sidebar.selectbox(
        "COM Port",
        range(len(port_options)),
        format_func=lambda i: port_options[i],
        index=current_index,
        key="port_selector_sidebar"
    )
    
    selected_port = port_devices[selected_index]
    
    # Get the arduino connection instance
    from utils.arduino_serial import get_arduino_connection
    arduino = get_arduino_connection()
    
    # Update session state and handle port changes
    if selected_port != st.session_state.get('selected_port'):
        st.session_state['selected_port'] = selected_port
        # Disconnect if port changed while connected
        if arduino.is_connected():
            arduino.disconnect()
    
    # Show connection status based on actual connection state
    if selected_port:
        if arduino.is_connected():
            st.sidebar.success(f"✅ Connected: **{selected_port}**")
        else:
            st.sidebar.info(f"Selected: **{selected_port}**")
            if st.sidebar.button("Connect", key="sidebar_connect_btn"):
                if arduino.connect(selected_port):
                    st.rerun()
                else:
                    st.sidebar.error("Connection failed")
    else:
        st.sidebar.info("Select a port to connect")
    
    st.sidebar.markdown("---")
    
    return selected_port


def render_pin_config(in_expander: bool = True, expanded: bool = False):
    """
    Render the pin configuration table with colored text.
    
    Args:
        in_expander: If True, wrap in an expander. If False, render directly.
        expanded: If in_expander is True, whether the expander starts expanded.
    """
    content = _generate_pin_config_html()
    
    if in_expander:
        with st.expander("🔌 Wiring Configuration (HX711 → Arduino UNO)", expanded=expanded):
            st.markdown(content, unsafe_allow_html=True)
    else:
        st.markdown("### 🔌 Wiring Configuration (HX711 → Arduino UNO)")
        st.markdown(content, unsafe_allow_html=True)


def _generate_pin_config_html() -> str:
    """Generate the HTML for the pin configuration table."""
    rows = []
    for hx711_pin, config in PIN_CONFIG.items():
        color = config["color"]
        color_name = config["color_name"]
        arduino_pin = config["arduino_pin"]
        
        # Use white text for dark colors (black wire)
        text_color = "#FFFFFF" if color_name == "Black" else "#000000"
        
        row = f"""
        <tr>
            <td style="padding: 8px; border: 1px solid #ddd;">{hx711_pin}</td>
            <td style="padding: 8px; border: 1px solid #ddd;"><strong>{arduino_pin}</strong></td>
            <td style="padding: 8px; border: 1px solid #ddd;">
                <span style="background-color: {color}; color: {text_color}; padding: 2px 8px; border-radius: 4px; font-weight: bold;">
                    {color_name}
                </span>
            </td>
        </tr>
        """
        rows.append(row)
    
    table_html = f"""
    <table style="width: 100%; border-collapse: collapse; margin: 10px 0;">
        <thead>
            <tr style="background-color: #f0f2f6;">
                <th style="padding: 10px; border: 1px solid #ddd; text-align: left;">HX711 Pin</th>
                <th style="padding: 10px; border: 1px solid #ddd; text-align: left;">Arduino UNO Pin</th>
                <th style="padding: 10px; border: 1px solid #ddd; text-align: left;">Wire Color</th>
            </tr>
        </thead>
        <tbody>
            {''.join(rows)}
        </tbody>
    </table>
    """
    
    return table_html


def render_pin_config_sidebar():
    """Render a compact version of pin config in the sidebar."""
    st.sidebar.markdown("### 🔌 Wiring")
    
    for hx711_pin, config in PIN_CONFIG.items():
        color = config["color"]
        color_name = config["color_name"]
        arduino_pin = config["arduino_pin"]
        text_color = "#FFFFFF" if color_name == "Black" else "#000000"
        
        st.sidebar.markdown(
            f'<span style="background-color: {color}; color: {text_color}; padding: 1px 6px; '
            f'border-radius: 3px; font-size: 0.8em;">{color_name}</span> '
            f'{hx711_pin} → **{arduino_pin}**',
            unsafe_allow_html=True
        )
    
    st.sidebar.markdown("---")


def render_sidebar():
    """
    Render the complete sidebar with port selector and wiring config.
    Call this on every page for consistent sidebar.
    """
    render_port_selector_sidebar()
    render_pin_config_sidebar()
