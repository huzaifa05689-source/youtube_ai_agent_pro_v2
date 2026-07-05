"""
core/logger.py
---------------
Centralized professional logging for YouTube AI Agent Pro.

Provides:
    - Rotating file logs stored in /logs
    - Console logs (visible when run from PyCharm / terminal)
    - An in-memory ring buffer that the Logs page in the UI can poll
    - Convenience functions: log_info, log_success, log_warning, log_error
"""

from __future__ import annotations

import logging
import queue
from datetime import datetime
from logging.handlers import RotatingFileHandler

from config import LOGS_DIR

# A thread-safe queue the UI's Logs page reads from to display live logs.
UI_LOG_QUEUE: "queue.Queue[str]" = queue.Queue()

# Custom "SUCCESS" level between INFO and WARNING
SUCCESS_LEVEL = 25
logging.addLevelName(SUCCESS_LEVEL, "SUCCESS")


class _QueueHandler(logging.Handler):
    """Pushes formatted log records into the UI queue for live display."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            msg = self.format(record)
            UI_LOG_QUEUE.put_nowait(msg)
        except Exception:
            pass


def _build_logger() -> logging.Logger:
    logger = logging.getLogger("youtube_ai_agent")
    logger.setLevel(logging.DEBUG)

    if logger.handlers:
        return logger  # Already configured (avoid duplicate handlers)

    fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    log_file = LOGS_DIR / f"app_{datetime.now().strftime('%Y%m%d')}.log"
    file_handler = RotatingFileHandler(
        log_file, maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    file_handler.setFormatter(fmt)
    file_handler.setLevel(logging.DEBUG)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(fmt)
    console_handler.setLevel(logging.DEBUG)

    queue_handler = _QueueHandler()
    queue_handler.setFormatter(fmt)
    queue_handler.setLevel(logging.DEBUG)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    logger.addHandler(queue_handler)

    return logger


_logger = _build_logger()


def log_debug(msg: str) -> None:
    _logger.debug(msg)


def log_info(msg: str) -> None:
    _logger.info(msg)


def log_success(msg: str) -> None:
    _logger.log(SUCCESS_LEVEL, msg)


def log_warning(msg: str) -> None:
    _logger.warning(msg)


def log_error(msg: str, exc: Exception | None = None) -> None:
    if exc is not None:
        _logger.error(f"{msg} | Exception: {exc}", exc_info=True)
    else:
        _logger.error(msg)


def get_recent_logs(max_items: int = 500) -> list[str]:
    """Drain whatever is currently queued (non-blocking) for the UI."""
    items = []
    while not UI_LOG_QUEUE.empty() and len(items) < max_items:
        try:
            items.append(UI_LOG_QUEUE.get_nowait())
        except queue.Empty:
            break
    return items


def read_log_file_tail(lines: int = 300) -> str:
    """Read the tail of today's log file for full-history display."""
    log_file = LOGS_DIR / f"app_{datetime.now().strftime('%Y%m%d')}.log"
    if not log_file.exists():
        return "No logs yet for today."
    try:
        with open(log_file, "r", encoding="utf-8", errors="ignore") as f:
            all_lines = f.readlines()
        return "".join(all_lines[-lines:])
    except Exception as e:
        return f"Failed to read log file: {e}"
