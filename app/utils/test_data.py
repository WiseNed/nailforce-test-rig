"""
Test Data Management

Handles loading, saving, and managing test data for the load cell test rig.
"""

import os
import pandas as pd
from pathlib import Path
from typing import Optional, Set
from queue import Queue
from datetime import datetime


DATA_DIR = Path(__file__).parent.parent / "data"
TEST_RESULTS_FILE = DATA_DIR / "test_results.csv"

CSV_COLUMNS = ["test_id", "elapsed_seconds", "raw_reading", "timestamp"]


def ensure_data_dir():
    """Ensure the data directory exists."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_existing_test_ids() -> Set[str]:
    """
    Load all existing test IDs from the CSV file.
    
    Returns:
        Set of existing test ID strings.
    """
    if not TEST_RESULTS_FILE.exists():
        return set()
    
    try:
        df = pd.read_csv(TEST_RESULTS_FILE)
        if 'test_id' in df.columns:
            return set(df['test_id'].unique())
    except Exception:
        pass
    
    return set()


def is_test_id_unique(test_id: str) -> bool:
    """
    Check if a test ID is unique (doesn't already exist).
    
    Args:
        test_id: The test ID to check.
        
    Returns:
        True if the ID is unique, False if it already exists.
    """
    if not test_id or not test_id.strip():
        return False
    
    existing_ids = load_existing_test_ids()
    return test_id.strip() not in existing_ids


def save_test_data(test_id: str, data_queue: Queue) -> int:
    """
    Save test data from queue to CSV file.
    
    Args:
        test_id: Unique identifier for this test.
        data_queue: Queue containing (elapsed_seconds, raw_reading, timestamp) tuples.
        
    Returns:
        Number of data points saved.
    """
    ensure_data_dir()
    
    rows = []
    while not data_queue.empty():
        elapsed_seconds, raw_reading, timestamp = data_queue.get()
        rows.append({
            'test_id': test_id,
            'elapsed_seconds': round(elapsed_seconds, 3),
            'raw_reading': raw_reading,
            'timestamp': timestamp.isoformat()
        })
    
    if not rows:
        return 0
    
    new_df = pd.DataFrame(rows, columns=CSV_COLUMNS)
    
    if TEST_RESULTS_FILE.exists():
        existing_df = pd.read_csv(TEST_RESULTS_FILE)
        combined_df = pd.concat([existing_df, new_df], ignore_index=True)
    else:
        combined_df = new_df
    
    combined_df.to_csv(TEST_RESULTS_FILE, index=False)
    
    return len(rows)


def load_test_data(test_id: Optional[str] = None) -> Optional[pd.DataFrame]:
    """
    Load test data from CSV file.
    
    Args:
        test_id: If provided, filter to only this test. If None, return all data.
        
    Returns:
        DataFrame with test data, or None if no data exists.
    """
    if not TEST_RESULTS_FILE.exists():
        return None
    
    try:
        df = pd.read_csv(TEST_RESULTS_FILE)
        if test_id and 'test_id' in df.columns:
            df = df[df['test_id'] == test_id]
        return df if len(df) > 0 else None
    except Exception:
        return None


def get_test_summary() -> Optional[pd.DataFrame]:
    """
    Get a summary of all tests (count of readings, duration per test).
    
    Returns:
        DataFrame with test_id, reading_count, duration_seconds, or None if no data.
    """
    if not TEST_RESULTS_FILE.exists():
        return None
    
    try:
        df = pd.read_csv(TEST_RESULTS_FILE)
        if len(df) == 0:
            return None
        
        summary = df.groupby('test_id').agg(
            reading_count=('raw_reading', 'count'),
            duration_seconds=('elapsed_seconds', 'max'),
            timestamp=('timestamp', 'min')
        ).reset_index()
        
        return summary
    except Exception:
        return None
