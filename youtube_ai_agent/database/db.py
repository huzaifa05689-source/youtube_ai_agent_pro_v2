"""
database/db.py
----------------
Lightweight SQLite persistence layer for Project Manager (recent projects,
metadata) and app-wide key/value settings that aren't secrets (secrets live
in .env, handled by config.py).
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Iterator

import config
from core.logger import log_error, log_info


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(str(config.DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                topic TEXT,
                file_path TEXT NOT NULL UNIQUE,
                data_json TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
    log_info("Database initialized.")


def upsert_project(name: str, topic: str, file_path: str, data: dict[str, Any]) -> None:
    now = datetime.now().isoformat(timespec="seconds")
    data_json = json.dumps(data, ensure_ascii=False)
    try:
        with get_connection() as conn:
            existing = conn.execute(
                "SELECT id FROM projects WHERE file_path = ?", (file_path,)
            ).fetchone()
            if existing:
                conn.execute(
                    """UPDATE projects SET name=?, topic=?, data_json=?, updated_at=?
                       WHERE file_path=?""",
                    (name, topic, data_json, now, file_path),
                )
            else:
                conn.execute(
                    """INSERT INTO projects (name, topic, file_path, data_json, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (name, topic, file_path, data_json, now, now),
                )
    except Exception as e:
        log_error("Failed to save project to database", e)


def get_recent_projects(limit: int = 20) -> list[dict[str, Any]]:
    try:
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM projects ORDER BY updated_at DESC LIMIT ?", (limit,)
            ).fetchall()
            return [dict(row) for row in rows]
    except Exception as e:
        log_error("Failed to fetch recent projects", e)
        return []


def delete_project(file_path: str) -> None:
    try:
        with get_connection() as conn:
            conn.execute("DELETE FROM projects WHERE file_path = ?", (file_path,))
    except Exception as e:
        log_error("Failed to delete project from database", e)
