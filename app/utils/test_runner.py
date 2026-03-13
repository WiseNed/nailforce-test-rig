"""
Test Runner

Threaded test runner for continuous data collection from Arduino.
"""

import threading
import time
from collections import deque
from queue import Queue
from datetime import datetime
from typing import Optional, Tuple, List
import atexit

from .arduino_serial import get_arduino_connection


class TestRunner:
    """
    Thread-safe test runner for continuous Arduino data collection.
    
    Uses a background thread to read from Arduino at maximum rate,
    storing data in both a ring buffer (for live graph) and a queue
    (for guaranteed CSV storage).
    """
    
    def __init__(self, graph_buffer_size: int = 1000):
        """
        Initialize the test runner.
        
        Args:
            graph_buffer_size: Maximum number of points to keep in graph buffer.
        """
        self.graph_buffer: deque = deque(maxlen=graph_buffer_size)
        self.csv_queue: Queue = Queue()
        
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._start_time: Optional[float] = None
        self._lock = threading.Lock()
        self._arduino = None  # Store arduino reference for background thread
        
        self._latest_reading: Optional[int] = None
        self._latest_time: Optional[float] = None
        self._reading_count = 0
        
        atexit.register(self.stop)
    
    @property
    def is_running(self) -> bool:
        """Check if the test is currently running."""
        return self._running
    
    @property
    def latest_reading(self) -> Optional[int]:
        """Get the most recent reading value."""
        return self._latest_reading
    
    @property
    def elapsed_time(self) -> float:
        """Get elapsed time since test start in seconds."""
        if self._start_time is None:
            return 0.0
        return time.time() - self._start_time
    
    @property
    def reading_count(self) -> int:
        """Get total number of readings collected."""
        return self._reading_count
    
    def start(self, arduino=None) -> bool:
        """
        Start the test data collection.
        
        Args:
            arduino: ArduinoConnection instance to use. If None, tries to get from session.
        
        Returns:
            True if started successfully, False if already running or Arduino not connected.
        """
        if self._running:
            return False
        
        # Use provided arduino or try to get it (will only work from main thread)
        if arduino is None:
            arduino = get_arduino_connection()
        
        if not arduino.is_connected():
            return False
        
        # Store arduino reference for background thread to use
        self._arduino = arduino
        
        self.graph_buffer.clear()
        while not self.csv_queue.empty():
            self.csv_queue.get()
        
        self._reading_count = 0
        self._latest_reading = None
        self._latest_time = None
        self._start_time = time.time()
        self._running = True
        
        self._thread = threading.Thread(target=self._collection_loop, daemon=True)
        self._thread.start()
        
        return True
    
    def stop(self) -> Queue:
        """
        Stop the test data collection.
        
        Returns:
            Queue containing all collected data points.
        """
        self._running = False
        
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None
        
        return self.csv_queue
    
    def _collection_loop(self):
        """Background thread loop for continuous data collection."""
        # Use stored arduino reference (passed from main thread)
        arduino = self._arduino
        
        while self._running:
            if arduino is None or not arduino.is_connected():
                time.sleep(0.1)
                continue
            
            try:
                reading = arduino.read()
                
                if reading is not None:
                    now = time.time()
                    elapsed = now - self._start_time
                    timestamp = datetime.now()
                    
                    data_point = (elapsed, reading, timestamp)
                    self.graph_buffer.append((elapsed, reading))
                    self.csv_queue.put(data_point)
                    
                    with self._lock:
                        self._latest_reading = reading
                        self._latest_time = elapsed
                        self._reading_count += 1
                
                time.sleep(0.05)
                
            except Exception:
                time.sleep(0.1)
    
    def get_graph_data(self) -> List[Tuple[float, int]]:
        """
        Get current graph buffer data as a list.
        
        Returns:
            List of (elapsed_seconds, raw_reading) tuples.
        """
        return list(self.graph_buffer)


_test_runner_instance: Optional[TestRunner] = None


def get_test_runner() -> TestRunner:
    """Get or create the singleton TestRunner instance."""
    global _test_runner_instance
    if _test_runner_instance is None:
        _test_runner_instance = TestRunner()
    return _test_runner_instance
