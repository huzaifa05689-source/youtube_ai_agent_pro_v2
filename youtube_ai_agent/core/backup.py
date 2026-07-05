"""
core/backup.py
------------------
Simple local backup system: snapshots the SQLite database and the
projects/ folder into backups/ on a timestamped subfolder, rotating out
old backups beyond a configurable retention count.

Runs synchronously and cheaply (small files), intended to be called once
at startup and optionally after each successful pipeline run.
"""

from __future__ import annotations

import shutil
from datetime import datetime
from typing import Any

import config
from core.logger import log_error, log_info

MAX_BACKUPS = 10


def create_backup() -> dict[str, Any]:
    try:
        config.BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target = config.BACKUPS_DIR / f"snapshot_{stamp}"
        target.mkdir(parents=True, exist_ok=True)

        if config.DB_PATH.exists():
            shutil.copy2(config.DB_PATH, target / config.DB_PATH.name)

        if config.PROJECTS_DIR.exists() and any(config.PROJECTS_DIR.iterdir()):
            shutil.copytree(config.PROJECTS_DIR, target / "projects")

        _rotate_backups()
        log_info(f"Backup snapshot created at {target}")
        return {"success": True, "data": str(target), "error": None}
    except Exception as e:
        log_error("Backup creation failed", e)
        return {"success": False, "data": None, "error": str(e)}


def _rotate_backups() -> None:
    snapshots = sorted(
        (p for p in config.BACKUPS_DIR.iterdir() if p.is_dir() and p.name.startswith("snapshot_")),
        key=lambda p: p.name,
    )
    excess = len(snapshots) - MAX_BACKUPS
    for old in snapshots[:max(excess, 0)]:
        shutil.rmtree(old, ignore_errors=True)


def list_backups() -> list[str]:
    if not config.BACKUPS_DIR.exists():
        return []
    return sorted(
        str(p) for p in config.BACKUPS_DIR.iterdir()
        if p.is_dir() and p.name.startswith("snapshot_")
    )
