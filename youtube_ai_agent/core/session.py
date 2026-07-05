"""
core/session.py
------------------
Lightweight session persistence used for:
    - Auto-save of in-progress work (last topic typed, last active page)
    - Crash recovery: if the app didn't exit cleanly last time, the
      Dashboard can offer to restore the last topic on next launch.

Deliberately dependency-free JSON on disk (database/session.json) rather
than SQLite, since it's small, single-record, and read/written on every
keystroke debounce.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

import config
from core.logger import log_error

_DEFAULTS: dict[str, Any] = {
    "clean_exit": True,
    "last_topic": "",
    "last_page": "Dashboard",
    "updated_at": None,
}


def load_session() -> dict[str, Any]:
    if not config.SESSION_PATH.exists():
        return dict(_DEFAULTS)
    try:
        data = json.loads(config.SESSION_PATH.read_text(encoding="utf-8"))
        merged = dict(_DEFAULTS)
        merged.update(data or {})
        return merged
    except Exception as e:
        log_error("Failed to read session file", e)
        return dict(_DEFAULTS)


def save_session(**fields: Any) -> None:
    try:
        current = load_session()
        current.update(fields)
        current["updated_at"] = datetime.now().isoformat(timespec="seconds")
        config.SESSION_PATH.parent.mkdir(parents=True, exist_ok=True)
        config.SESSION_PATH.write_text(json.dumps(current, indent=2), encoding="utf-8")
    except Exception as e:
        log_error("Failed to write session file", e)


def mark_running() -> None:
    """Call at startup: flips clean_exit False until mark_clean_exit() runs."""
    save_session(clean_exit=False)


def mark_clean_exit() -> None:
    """Call when the main window closes normally."""
    save_session(clean_exit=True)


def had_unclean_exit() -> bool:
    return not load_session().get("clean_exit", True)
