"""
core/updater.py
------------------
GitHub Releases based update checker for YouTube AI Agent Pro.

This module implements the real, working half of an auto-update system:
    - check_for_update(): compares the running APP_VERSION against the
      latest GitHub Release tag for config.GITHUB_OWNER/GITHUB_REPO.
    - download_update(): downloads a release asset (a zip of the onedir
      build) to a temp folder with progress reporting.
    - apply_update(): swaps the current install folder for the new one,
      keeping a timestamped backup so a failed update can be rolled back.

What this module intentionally does NOT do:
    - It does not silently run with elevated/admin privileges.
    - It does not touch the user's .env, database/, projects/, output/,
      logs/, or settings.json — those live outside the swapped folder
      structure (see apply_update()) so user data always survives an
      update.

For this to do anything useful you must:
    1. Set config.GITHUB_OWNER / config.GITHUB_REPO to your real repo.
    2. Publish GitHub Releases whose tag is a semantic version (e.g. "v2.1.0")
       and attach a onedir build zip named like "YouTube-AI-Agent-Pro-win64.zip".
    3. Ship the app as a onedir PyInstaller build (see build_exe.py) so
       apply_update() has a folder it can swap safely.
"""

from __future__ import annotations

import shutil
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional

import requests
from packaging.version import InvalidVersion, Version

import config
from core.logger import log_error, log_info, log_success, log_warning

GITHUB_API_BASE = "https://api.github.com"
REQUEST_TIMEOUT = 15
DOWNLOAD_TIMEOUT = 120

ProgressCallback = Callable[[int, int], None]  # (bytes_downloaded, total_bytes)


@dataclass
class UpdateInfo:
    available: bool
    current_version: str
    latest_version: str
    release_notes: str = ""
    download_url: Optional[str] = None
    release_url: Optional[str] = None
    asset_name: Optional[str] = None


def _parse_version(text: str) -> Version:
    cleaned = (text or "").strip().lstrip("vV")
    return Version(cleaned)


def _repo_configured() -> bool:
    return bool(
        config.GITHUB_OWNER
        and config.GITHUB_REPO
        and config.GITHUB_OWNER != "your-github-username"
    )


def check_for_update() -> dict[str, Any]:
    """
    Query GitHub Releases for the latest published release and compare it
    to the currently running APP_VERSION.

    Returns {"success": bool, "data": UpdateInfo | None, "error": str | None}
    """
    if not _repo_configured():
        return {
            "success": False,
            "data": None,
            "error": (
                "Update checking is not configured yet. Set config.GITHUB_OWNER "
                "and config.GITHUB_REPO to your real GitHub repository."
            ),
        }

    url = f"{GITHUB_API_BASE}/repos/{config.GITHUB_OWNER}/{config.GITHUB_REPO}/releases/latest"
    try:
        resp = requests.get(
            url,
            headers={"Accept": "application/vnd.github+json"},
            timeout=REQUEST_TIMEOUT,
        )
        if resp.status_code == 404:
            return {"success": False, "data": None, "error": "No releases have been published yet."}
        resp.raise_for_status()
        release = resp.json()

        latest_tag = release.get("tag_name", "")
        try:
            latest_v = _parse_version(latest_tag)
            current_v = _parse_version(config.APP_VERSION)
        except InvalidVersion as e:
            return {"success": False, "data": None, "error": f"Could not parse version: {e}"}

        asset = _pick_asset(release.get("assets", []))

        info = UpdateInfo(
            available=latest_v > current_v,
            current_version=config.APP_VERSION,
            latest_version=str(latest_v),
            release_notes=(release.get("body") or "").strip(),
            download_url=asset.get("browser_download_url") if asset else None,
            release_url=release.get("html_url"),
            asset_name=asset.get("name") if asset else None,
        )

        config.set_setting("last_update_check", release.get("published_at"))

        if info.available:
            log_info(f"Update available: {config.APP_VERSION} -> {info.latest_version}")
        else:
            log_info(f"No update available. Running latest version {config.APP_VERSION}.")

        return {"success": True, "data": info, "error": None}

    except requests.RequestException as e:
        log_warning(f"Update check failed (network): {e}")
        return {"success": False, "data": None, "error": str(e)}
    except Exception as e:
        log_error("Update check failed", e)
        return {"success": False, "data": None, "error": str(e)}


def _pick_asset(assets: list[dict]) -> Optional[dict]:
    """Prefer a zip asset whose name hints at the current platform."""
    if not assets:
        return None
    platform_hint = "win" if sys.platform.startswith("win") else (
        "mac" if sys.platform == "darwin" else "linux"
    )
    zips = [a for a in assets if str(a.get("name", "")).lower().endswith(".zip")]
    for a in zips:
        if platform_hint in str(a.get("name", "")).lower():
            return a
    return zips[0] if zips else assets[0]


def download_update(
    download_url: str,
    progress_callback: Optional[ProgressCallback] = None,
) -> dict[str, Any]:
    """Download the update zip into config.UPDATE_TMP_DIR."""
    try:
        config.UPDATE_TMP_DIR.mkdir(parents=True, exist_ok=True)
        dest = config.UPDATE_TMP_DIR / "update_package.zip"

        with requests.get(download_url, stream=True, timeout=DOWNLOAD_TIMEOUT) as r:
            r.raise_for_status()
            total = int(r.headers.get("content-length", 0))
            downloaded = 0
            with open(dest, "wb") as f:
                for chunk in r.iter_content(chunk_size=65536):
                    if not chunk:
                        continue
                    f.write(chunk)
                    downloaded += len(chunk)
                    if progress_callback:
                        progress_callback(downloaded, total)

        log_success(f"Update package downloaded to {dest}")
        return {"success": True, "data": str(dest), "error": None}
    except Exception as e:
        log_error("Update download failed", e)
        return {"success": False, "data": None, "error": str(e)}


# Folders/files that belong to the USER, never the release build.
# These are preserved untouched across an update.
USER_DATA_PATHS = [
    ".env", "settings.json", "database", "projects", "output",
    "videos", "images", "logs", "backups",
]


def apply_update(zip_path: str) -> dict[str, Any]:
    """
    Extract the downloaded release zip and swap it in for the current
    install, preserving user data and keeping a backup for rollback.

    This is designed for a onedir PyInstaller build layout where BASE_DIR
    is the application folder. It does NOT restart the process for you;
    the caller (UI) should prompt the user to relaunch after this returns.
    """
    try:
        extract_dir = config.UPDATE_TMP_DIR / "extracted"
        if extract_dir.exists():
            shutil.rmtree(extract_dir)
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(extract_dir)

        # A release zip may contain a single top-level folder; descend into it.
        entries = list(extract_dir.iterdir())
        source_root = entries[0] if len(entries) == 1 and entries[0].is_dir() else extract_dir

        backup_dir = config.BACKUPS_DIR / f"pre_update_backup_{config.APP_VERSION}"
        if backup_dir.exists():
            shutil.rmtree(backup_dir)
        backup_dir.mkdir(parents=True, exist_ok=True)

        base = config.BASE_DIR
        for item in base.iterdir():
            if item.name in USER_DATA_PATHS or item.name == config.UPDATE_TMP_DIR.name:
                continue
            backup_target = backup_dir / item.name
            if item.is_dir():
                shutil.copytree(item, backup_target)
            else:
                shutil.copy2(item, backup_target)

        # Copy new files over the old install, skipping user-data paths.
        for item in source_root.iterdir():
            if item.name in USER_DATA_PATHS:
                continue
            dest = base / item.name
            if item.is_dir():
                if dest.exists():
                    shutil.rmtree(dest)
                shutil.copytree(item, dest)
            else:
                shutil.copy2(item, dest)

        shutil.rmtree(config.UPDATE_TMP_DIR, ignore_errors=True)
        log_success(f"Update applied successfully. Backup kept at {backup_dir}")
        return {"success": True, "data": str(backup_dir), "error": None}

    except Exception as e:
        log_error("Failed to apply update", e)
        return {"success": False, "data": None, "error": str(e)}


def rollback_update(backup_dir: str) -> dict[str, Any]:
    """Restore the application folder from a backup created by apply_update()."""
    try:
        backup = Path(backup_dir)
        if not backup.exists():
            return {"success": False, "data": None, "error": "Backup folder not found."}

        base = config.BASE_DIR
        for item in backup.iterdir():
            dest = base / item.name
            if item.is_dir():
                if dest.exists():
                    shutil.rmtree(dest)
                shutil.copytree(item, dest)
            else:
                shutil.copy2(item, dest)

        log_success(f"Rolled back to backup at {backup}")
        return {"success": True, "data": None, "error": None}
    except Exception as e:
        log_error("Rollback failed", e)
        return {"success": False, "data": None, "error": str(e)}
