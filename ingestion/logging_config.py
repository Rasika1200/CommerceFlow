"""
Structured Logging Configuration for CommerceFlow.
Provides JSON-formatted logs with execution context, run IDs, and metrics.
"""

import os
import sys
import json
import logging
import uuid
from datetime import datetime, timezone

_CURRENT_RUN_ID = None

def get_run_id() -> str:
    global _CURRENT_RUN_ID
    if _CURRENT_RUN_ID is None:
        _CURRENT_RUN_ID = f"run_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
    return _CURRENT_RUN_ID

def set_run_id(run_id: str):
    global _CURRENT_RUN_ID
    _CURRENT_RUN_ID = run_id

class JSONFormatter(logging.Formatter):
    """Formats log records as structured JSON lines."""
    def format(self, record: logging.LogRecord) -> str:
        log_obj = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "run_id": get_run_id(),
            "level": record.levelname,
            "module": record.module,
            "func": record.funcName,
            "line": record.lineno,
            "message": record.getMessage()
        }
        
        # Attach extra attributes if passed in extra={}
        if hasattr(record, "metrics"):
            log_obj["metrics"] = record.metrics
        if hasattr(record, "dataset"):
            log_obj["dataset"] = record.dataset
            
        return json.dumps(log_obj)

def setup_logger(name: str = "commerceflow", level: str = None) -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    log_level_str = level or os.getenv("LOG_LEVEL", "INFO").upper()
    log_level = getattr(logging, log_level_str, logging.INFO)
    logger.setLevel(log_level)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JSONFormatter())
    logger.addHandler(handler)

    return logger
