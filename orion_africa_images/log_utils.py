"""
Logging utilities for capturing and aggregating worker logs.
"""
import io
import sys
import threading
from contextlib import contextmanager
from typing import List, Dict, Any
from datetime import datetime

class LogCapture:
    """Thread-safe log capture utility."""
    
    def __init__(self):
        self.logs = []
        self.lock = threading.Lock()
    
    def add_log(self, level: str, message: str, task_id: str = None, image_path: str = None):
        """Add a log entry."""
        with self.lock:
            log_entry = {
                "timestamp": datetime.utcnow().isoformat(),
                "level": level,
                "message": message,
                "task_id": task_id,
                "image_path": image_path
            }
            self.logs.append(log_entry)
    
    def get_logs(self) -> List[Dict[str, Any]]:
        """Get all captured logs."""
        with self.lock:
            return self.logs.copy()
    
    def clear_logs(self):
        """Clear all captured logs."""
        with self.lock:
            self.logs.clear()

# Global log capture instance
log_capture = LogCapture()

def log_info(message: str, task_id: str = None, image_path: str = None):
    """Log an info message."""
    print(f"ℹ️ {message}")
    log_capture.add_log("INFO", message, task_id, image_path)

def log_warning(message: str, task_id: str = None, image_path: str = None):
    """Log a warning message."""
    print(f"⚠️ {message}")
    log_capture.add_log("WARNING", message, task_id, image_path)

def log_error(message: str, task_id: str = None, image_path: str = None):
    """Log an error message."""
    print(f"❌ {message}")
    log_capture.add_log("ERROR", message, task_id, image_path)

def log_success(message: str, task_id: str = None, image_path: str = None):
    """Log a success message."""
    print(f"✅ {message}")
    log_capture.add_log("SUCCESS", message, task_id, image_path)

def log_debug(message: str, task_id: str = None, image_path: str = None):
    """Log a debug message."""
    print(f"🔍 {message}")
    log_capture.add_log("DEBUG", message, task_id, image_path)

def get_batch_logs() -> List[Dict[str, Any]]:
    """Get all logs for the current batch."""
    return log_capture.get_logs()

def clear_batch_logs():
    """Clear logs for the current batch."""
    log_capture.clear_logs()
