"""
core/project_manager.py
--------------------------
Handles creating, saving, loading, and listing projects. A "project" is a
JSON snapshot of everything generated for a topic (script, SEO, research,
asset paths) stored under /projects/<name>.json and tracked in the DB.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import config
from core.logger import log_error, log_success
from core.utils import safe_filename
from database import db


def create_project(
    name: str,
    topic: str,
    script: str = "",
    seo: dict | None = None,
    research: list | None = None,
    asset_paths: dict | None = None,
) -> dict[str, Any]:
    try:
        filename = safe_filename(name) + ".json"
        file_path = config.PROJECTS_DIR / filename

        data = {
            "name": name,
            "topic": topic,
            "script": script,
            "seo": seo or {},
            "research": research or [],
            "asset_paths": asset_paths or {},
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }

        file_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        db.upsert_project(name, topic, str(file_path), data)
        log_success(f"Project '{name}' saved to {file_path}")
        return {"success": True, "data": str(file_path), "error": None}
    except Exception as e:
        log_error("Failed to create/save project", e)
        return {"success": False, "data": None, "error": str(e)}


def load_project(file_path: str) -> dict[str, Any]:
    try:
        path = Path(file_path)
        if not path.exists():
            return {"success": False, "data": None, "error": "Project file not found."}
        data = json.loads(path.read_text(encoding="utf-8"))
        return {"success": True, "data": data, "error": None}
    except Exception as e:
        log_error(f"Failed to load project {file_path}", e)
        return {"success": False, "data": None, "error": str(e)}


def list_recent_projects(limit: int = 20) -> list[dict[str, Any]]:
    return db.get_recent_projects(limit)


def delete_project(file_path: str) -> dict[str, Any]:
    try:
        path = Path(file_path)
        if path.exists():
            path.unlink()
        db.delete_project(file_path)
        return {"success": True, "data": None, "error": None}
    except Exception as e:
        log_error(f"Failed to delete project {file_path}", e)
        return {"success": False, "data": None, "error": str(e)}
