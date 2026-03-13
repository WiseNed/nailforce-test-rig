"""
Arduino Serial Communication Utility

Handles communication with Arduino UNO running the load cell reader sketch.
"""

import serial
import serial.tools.list_ports
import time
from typing import Optional, List, Tuple


class ArduinoConnection:
    """Manages serial connection to Arduino for load cell readings."""
    
    def __init__(self, port: Optional[str] = None, baudrate: int = 9600, timeout: float = 2.0):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.connection: Optional[serial.Serial] = None
    
    @staticmethod
    def list_available_ports() -> List[Tuple[str, str]]:
        """List all available COM ports with descriptions."""
        ports = serial.tools.list_ports.comports()
        return [(port.device, port.description) for port in ports]
    
    @staticmethod
    def find_arduino_port() -> Optional[str]:
        """Attempt to auto-detect Arduino port."""
        ports = serial.tools.list_ports.comports()
        for port in ports:
            desc_lower = port.description.lower()
            if 'arduino' in desc_lower or 'ch340' in desc_lower or 'usb serial' in desc_lower:
                return port.device
        return None
    
    def connect(self, port: Optional[str] = None) -> bool:
        """
        Establish connection to Arduino.
        
        Args:
            port: COM port to connect to. If None, uses self.port or auto-detects.
            
        Returns:
            True if connection successful, False otherwise.
        """
        if port:
            self.port = port
        elif not self.port:
            self.port = self.find_arduino_port()
        
        if not self.port:
            return False
        
        try:
            self.connection = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=self.timeout
            )
            time.sleep(2)  # Wait for Arduino to reset
            
            # Clear any startup messages
            self.connection.reset_input_buffer()
            
            # Verify connection with ping
            if self.ping():
                return True
            else:
                self.disconnect()
                return False
                
        except serial.SerialException:
            self.connection = None
            return False
    
    def disconnect(self):
        """Close the serial connection."""
        if self.connection and self.connection.is_open:
            self.connection.close()
        self.connection = None
    
    def is_connected(self) -> bool:
        """Check if connection is active."""
        return self.connection is not None and self.connection.is_open
    
    def _send_command(self, command: str) -> Optional[str]:
        """Send a command and return the response."""
        if not self.is_connected():
            return None
        
        try:
            self.connection.reset_input_buffer()
            self.connection.write(f"{command}\n".encode())
            response = self.connection.readline().decode().strip()
            return response
        except serial.SerialException:
            return None
    
    def ping(self) -> bool:
        """Test if Arduino is responsive."""
        response = self._send_command("PING")
        return response == "PONG"
    
    def read(self) -> Optional[int]:
        """
        Read current value from load cells (with tare offset applied).
        
        Returns:
            Raw reading as integer, or None if error.
        """
        response = self._send_command("READ")
        if response and not response.startswith("ERROR"):
            try:
                return int(response)
            except ValueError:
                return None
        return None
    
    def read_raw(self) -> Optional[int]:
        """
        Read raw value from load cells (without tare offset).
        
        Returns:
            Raw reading as integer, or None if error.
        """
        response = self._send_command("RAW")
        if response and not response.startswith("ERROR"):
            try:
                return int(response)
            except ValueError:
                return None
        return None
    
    def read_average(self, num_readings: int = 10) -> Optional[int]:
        """
        Read average of multiple readings.
        
        Args:
            num_readings: Number of readings to average (1-100).
            
        Returns:
            Average reading as integer, or None if error.
        """
        num_readings = max(1, min(100, num_readings))
        response = self._send_command(f"AVG:{num_readings}")
        if response and not response.startswith("ERROR"):
            try:
                return int(response)
            except ValueError:
                return None
        return None
    
    def tare(self) -> bool:
        """
        Zero the scale at current load.
        
        Returns:
            True if successful, False otherwise.
        """
        response = self._send_command("TARE")
        return response == "OK:TARED"


def get_arduino_connection() -> ArduinoConnection:
    """Get or create the Arduino connection instance from session state."""
    import streamlit as st
    
    if 'arduino_instance' not in st.session_state:
        st.session_state.arduino_instance = ArduinoConnection()
    return st.session_state.arduino_instance
