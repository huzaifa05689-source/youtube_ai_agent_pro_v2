"""
config.py
---------
Central configuration module for YouTube AI Agent Pro.

Handles:
    - Path resolution (works both in dev and PyInstaller frozen mode)
    - Loading / saving the .env file
    - Global constants (colors, fonts, sizes)
    - API key getters/setters
    - Persisted app settings (theme, last session) stored in settings.json
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

from dotenv import load_dotenv, set_key


# --------------------------------------------------------------------------
# Base path resolution (dev vs PyInstaller frozen executable)
# --------------------------------------------------------------------------
def get_base_path() -> Path:
    """Return the base directory the app is running from."""
    if getattr(sys, "frozen", False):
        # Running as a PyInstaller bundle
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


BASE_DIR = get_base_path()

# --------------------------------------------------------------------------
# Application metadata (defined early so ensure_directories() can use it)
# --------------------------------------------------------------------------
APP_NAME = "YouTube AI Agent Pro"
APP_VERSION = "2.0.0"
APP_AUTHOR = "YouTube AI Agent Pro Team"
MIN_WIDTH = 1400
MIN_HEIGHT = 850

# GitHub repository used by the auto-update checker (core/updater.py).
# Update these to point at your real repository before shipping a build.
GITHUB_OWNER = "your-github-username"
GITHUB_REPO = "youtube-ai-agent-pro"

# Groq model selection. llama-3.3-70b-versatile was deprecated by Groq
# (announced 2026-06-17); openai/gpt-oss-120b is the recommended replacement
# and is now the default. Users can still override via Settings or .env.
DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
GROQ_MODEL_CHOICES = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.6-27b",
    "moonshotai/kimi-k2-instruct-0905",
]
# If the configured/default model is rejected by the API as deprecated or
# decommissioned, groq_client falls back to this model automatically.
FALLBACK_GROQ_MODEL = "openai/gpt-oss-20b"

# --------------------------------------------------------------------------
# Directory layout
# --------------------------------------------------------------------------
ENV_PATH = BASE_DIR / ".env"
SETTINGS_PATH = BASE_DIR / "settings.json"
SESSION_PATH = BASE_DIR / "database" / "session.json"
ASSETS_DIR = BASE_DIR / "assets"
ICONS_DIR = ASSETS_DIR / "icons"
LOGS_DIR = BASE_DIR / "logs"
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_VIDEOS_DIR = OUTPUT_DIR / "videos"
OUTPUT_IMAGES_DIR = OUTPUT_DIR / "images"
VIDEOS_DIR = BASE_DIR / "videos"
IMAGES_DIR = BASE_DIR / "images"
PROJECTS_DIR = BASE_DIR / "projects"
DATABASE_DIR = BASE_DIR / "database"
DB_PATH = DATABASE_DIR / "app_data.db"
BACKUPS_DIR = BASE_DIR / "backups"
UPDATE_TMP_DIR = BASE_DIR / "update_tmp"

REQUIRED_DIRS = [
    ASSETS_DIR, ICONS_DIR, LOGS_DIR, OUTPUT_DIR, OUTPUT_VIDEOS_DIR,
    OUTPUT_IMAGES_DIR, VIDEOS_DIR, IMAGES_DIR, PROJECTS_DIR, DATABASE_DIR,
    BACKUPS_DIR,
]


def ensure_directories() -> None:
    """Create every required directory if it does not already exist."""
    for directory in REQUIRED_DIRS:
        directory.mkdir(parents=True, exist_ok=True)

    if not ENV_PATH.exists():
        example_path = BASE_DIR / ".env.example"
        if example_path.exists():
            ENV_PATH.write_text(example_path.read_text(encoding="utf-8"), encoding="utf-8")
        else:
            ENV_PATH.write_text(
                "GROQ_API_KEY=\nYOUTUBE_API_KEY=\nPEXELS_API_KEY=\n"
                f"GROQ_MODEL={DEFAULT_GROQ_MODEL}\nAPP_ENV=production\n",
                encoding="utf-8",
            )


# --------------------------------------------------------------------------
# .env loading / saving
# --------------------------------------------------------------------------
def load_env() -> None:
    ensure_directories()
    load_dotenv(dotenv_path=str(ENV_PATH), override=True)


def get_env(key: str, default: str = "") -> str:
    return os.getenv(key, default) or default


def save_env_key(key: str, value: str) -> None:
    """Persist a single key/value pair into the .env file and current process."""
    ensure_directories()
    if not ENV_PATH.exists():
        ENV_PATH.touch()
    set_key(str(ENV_PATH), key, value)
    os.environ[key] = value


def get_groq_key() -> str:
    return get_env("GROQ_API_KEY")


def get_youtube_key() -> str:
    return get_env("YOUTUBE_API_KEY")


def get_pexels_key() -> str:
    return get_env("PEXELS_API_KEY")


def get_groq_model() -> str:
    return get_env("GROQ_MODEL", DEFAULT_GROQ_MODEL)


# --------------------------------------------------------------------------
# Persisted local settings (non-secret): theme, window prefs, etc.
# Stored separately from .env because these aren't credentials.
# --------------------------------------------------------------------------
_DEFAULT_SETTINGS: dict[str, Any] = {
    "appearance_mode": "dark",     # "dark" | "light"
    "check_updates_on_startup": True,
    "last_update_check": None,
}


def load_settings() -> dict[str, Any]:
    if not SETTINGS_PATH.exists():
        return dict(_DEFAULT_SETTINGS)
    try:
        data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        merged = dict(_DEFAULT_SETTINGS)
        merged.update(data or {})
        return merged
    except Exception:
        return dict(_DEFAULT_SETTINGS)


def save_settings(settings: dict[str, Any]) -> None:
    try:
        SETTINGS_PATH.write_text(json.dumps(settings, indent=2), encoding="utf-8")
    except Exception:
        pass


def get_setting(key: str, default: Any = None) -> Any:
    return load_settings().get(key, default)


def set_setting(key: str, value: Any) -> None:
    settings = load_settings()
    settings[key] = value
    save_settings(settings)


# --------------------------------------------------------------------------
# Theme / design tokens
# --------------------------------------------------------------------------
class Theme:
    """
    Mutable design-token container. Values are class attributes (not an
    instance) so every module that does `from config import Theme` sees
    live updates immediately after `Theme.apply_mode(...)` is called.
    """

    MODE = "dark"

    _DARK = dict(
        BG_PRIMARY="#0F1117", BG_SECONDARY="#161922", BG_CARD="#1B1F2A",
        BG_SIDEBAR="#12141C", BG_HOVER="#232838", BORDER="#2A2F3D",
        ACCENT="#7C5CFF", ACCENT_HOVER="#6A4BEF", ACCENT_SECONDARY="#FF3D71",
        SUCCESS="#2ED573", WARNING="#FFB020", ERROR="#FF4D4F", INFO="#3DA9FC",
        TEXT_PRIMARY="#F5F6FA", TEXT_SECONDARY="#9BA1AE", TEXT_MUTED="#6B7280",
    )

    _LIGHT = dict(
        BG_PRIMARY="#F4F5F9", BG_SECONDARY="#E9EBF2", BG_CARD="#FFFFFF",
        BG_SIDEBAR="#EDEFF6", BG_HOVER="#E1E4EE", BORDER="#D8DBE6",
        ACCENT="#6A4BEF", ACCENT_HOVER="#5A3BDD", ACCENT_SECONDARY="#E8305F",
        SUCCESS="#1E9E5A", WARNING="#B77500", ERROR="#D6393B", INFO="#1E7FCB",
        TEXT_PRIMARY="#161922", TEXT_SECONDARY="#4B5060", TEXT_MUTED="#7B8194",
    )

    # Populated by apply_mode() below.
    BG_PRIMARY = _DARK["BG_PRIMARY"]
    BG_SECONDARY = _DARK["BG_SECONDARY"]
    BG_CARD = _DARK["BG_CARD"]
    BG_SIDEBAR = _DARK["BG_SIDEBAR"]
    BG_HOVER = _DARK["BG_HOVER"]
    BORDER = _DARK["BORDER"]
    ACCENT = _DARK["ACCENT"]
    ACCENT_HOVER = _DARK["ACCENT_HOVER"]
    ACCENT_SECONDARY = _DARK["ACCENT_SECONDARY"]
    SUCCESS = _DARK["SUCCESS"]
    WARNING = _DARK["WARNING"]
    ERROR = _DARK["ERROR"]
    INFO = _DARK["INFO"]
    TEXT_PRIMARY = _DARK["TEXT_PRIMARY"]
    TEXT_SECONDARY = _DARK["TEXT_SECONDARY"]
    TEXT_MUTED = _DARK["TEXT_MUTED"]

    FONT_FAMILY = "Segoe UI"
    FONT_FAMILY_BOLD = "Segoe UI Semibold"

    RADIUS = 14
    RADIUS_SMALL = 8

    SIDEBAR_WIDTH = 260

    @classmethod
    def apply_mode(cls, mode: str) -> None:
        """Switch the active palette. Widgets already on screen keep their
        old colors (Tk doesn't support live re-theming of fixed hex colors);
        callers should prompt for an app restart after calling this."""
        palette = cls._LIGHT if mode == "light" else cls._DARK
        for key, value in palette.items():
            setattr(cls, key, value)
        cls.MODE = "light" if mode == "light" else "dark"


Theme.apply_mode(get_setting("appearance_mode", "dark") if SETTINGS_PATH.exists() else "dark")

load_env()
ensure_directories()
