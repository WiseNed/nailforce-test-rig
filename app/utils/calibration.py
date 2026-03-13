"""
Calibration Data Management

Handles loading, saving, and managing calibration data for the load cell system.
"""

import os
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional, Tuple
import tempfile


DATA_DIR = Path(__file__).parent.parent / "data"
CALIBRATION_FILE = DATA_DIR / "calibration.csv"
TEMP_CALIBRATION_FILE = Path(tempfile.gettempdir()) / "loadcell_calibration_temp.csv"


def ensure_data_dir():
    """Ensure the data directory exists."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_calibration_data() -> Optional[pd.DataFrame]:
    """
    Load calibration data from CSV file.
    
    Returns:
        DataFrame with columns ['raw_reading', 'weight_grams'], or None if no data.
    """
    if CALIBRATION_FILE.exists():
        try:
            df = pd.read_csv(CALIBRATION_FILE)
            if len(df) > 0 and 'raw_reading' in df.columns and 'weight_grams' in df.columns:
                return df
        except Exception:
            pass
    return None


def save_calibration_data(df: pd.DataFrame):
    """
    Save calibration data to CSV file.
    
    Args:
        df: DataFrame with columns ['raw_reading', 'weight_grams']
    """
    ensure_data_dir()
    df.to_csv(CALIBRATION_FILE, index=False)


def clear_calibration_data():
    """Delete existing calibration data."""
    if CALIBRATION_FILE.exists():
        CALIBRATION_FILE.unlink()
    if TEMP_CALIBRATION_FILE.exists():
        TEMP_CALIBRATION_FILE.unlink()


def save_temp_calibration(df: pd.DataFrame):
    """Save calibration data to temporary file (for recovery)."""
    df.to_csv(TEMP_CALIBRATION_FILE, index=False)


def load_temp_calibration() -> Optional[pd.DataFrame]:
    """Load calibration data from temporary file."""
    if TEMP_CALIBRATION_FILE.exists():
        try:
            return pd.read_csv(TEMP_CALIBRATION_FILE)
        except Exception:
            pass
    return None


def clear_temp_calibration():
    """Clear temporary calibration file."""
    if TEMP_CALIBRATION_FILE.exists():
        TEMP_CALIBRATION_FILE.unlink()


def add_calibration_point(df: Optional[pd.DataFrame], raw_reading: int, weight_grams: float) -> pd.DataFrame:
    """
    Add a calibration point to the dataframe.
    
    Args:
        df: Existing calibration DataFrame or None
        raw_reading: Raw reading from load cells
        weight_grams: Known weight in grams
        
    Returns:
        Updated DataFrame
    """
    new_point = pd.DataFrame({
        'raw_reading': [raw_reading],
        'weight_grams': [weight_grams]
    })
    
    if df is None or len(df) == 0:
        return new_point
    else:
        return pd.concat([df, new_point], ignore_index=True)


def calculate_calibration_factor(df: pd.DataFrame) -> Tuple[float, float, float]:
    """
    Calculate linear regression calibration factor.
    
    Args:
        df: Calibration DataFrame with raw_reading and weight_grams columns
        
    Returns:
        Tuple of (slope, intercept, r_squared)
    """
    if df is None or len(df) < 2:
        return 0.0, 0.0, 0.0
    
    x = df['raw_reading'].values
    y = df['weight_grams'].values
    
    # Linear regression: y = slope * x + intercept
    coefficients = np.polyfit(x, y, 1)
    slope = coefficients[0]
    intercept = coefficients[1]
    
    # Calculate R-squared
    y_pred = slope * x + intercept
    ss_res = np.sum((y - y_pred) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)
    r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0
    
    return slope, intercept, r_squared


def raw_to_grams(raw_reading: int, slope: float, intercept: float) -> float:
    """
    Convert raw reading to grams using calibration.
    
    Args:
        raw_reading: Raw reading from load cells
        slope: Calibration slope
        intercept: Calibration intercept
        
    Returns:
        Weight in grams
    """
    return slope * raw_reading + intercept


def has_calibration_data() -> bool:
    """Check if calibration data exists."""
    df = load_calibration_data()
    return df is not None and len(df) > 0
