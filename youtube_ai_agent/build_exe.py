"""
build_exe.py
--------------
Run this script (on Windows, with the project's virtualenv active) to
build the standalone Windows executable:

    python build_exe.py

It invokes PyInstaller with the correct options to produce:

    dist/YouTube AI Agent Pro/YouTube AI Agent Pro.exe   (onedir)

Onedir is used (not onefile) for three reasons:
    1. Faster startup than onefile's self-extracting overhead.
    2. It gives core/updater.py a real folder it can safely swap files
       in/out of for the auto-update feature.
    3. Easier to inspect/replace the bundled .env.example after building.

Note: this script must be run ON Windows to produce a Windows .exe;
PyInstaller is not a cross-compiler.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import config

APP_NAME = config.APP_NAME
APP_VERSION = config.APP_VERSION
ENTRY_POINT = "launcher.py"
ICON_PATH = "assets/icons/app_icon.ico"  # optional - place your own .ico here

BASE_DIR = Path(__file__).resolve().parent


def _sep() -> str:
    # PyInstaller --add-data separator: ';' on Windows, ':' elsewhere
    return ";" if sys.platform.startswith("win") else ":"


def _write_version_file() -> Path:
    """Embed the running APP_VERSION into the frozen build so the
    auto-updater and About page always report the correct version even
    if config.py's default was edited between builds."""
    version_file = BASE_DIR / "VERSION"
    version_file.write_text(APP_VERSION, encoding="utf-8")
    return version_file


def build() -> None:
    if not sys.platform.startswith("win"):
        print(
            "WARNING: PyInstaller is not a cross-compiler. Building here will "
            f"produce a {sys.platform} binary, not a Windows .exe. Run this "
            "script on a real Windows machine (or CI runner) to get a .exe.\n"
        )

    version_file = _write_version_file()

    icon_arg = []
    icon_file = BASE_DIR / ICON_PATH
    if icon_file.exists():
        icon_arg = ["--icon", str(icon_file)]

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--name", APP_NAME,
        "--windowed",              # no console window
        "--onedir",                # faster startup, updater-friendly
        "--collect-all", "customtkinter",  # bundles ctk's theme JSON/assets
        "--add-data", f"assets{_sep()}assets",
        "--add-data", f".env.example{_sep()}.",
        "--add-data", f"{version_file.name}{_sep()}.",
        "--hidden-import", "PIL._tkinter_finder",
        *icon_arg,
        ENTRY_POINT,
    ]

    print("Running PyInstaller with command:")
    print(" ".join(cmd))
    subprocess.run(cmd, check=True, cwd=str(BASE_DIR))

    dist_dir = BASE_DIR / "dist" / APP_NAME
    for folder in ("logs", "output", "videos", "images", "projects", "database", "backups"):
        (dist_dir / folder).mkdir(parents=True, exist_ok=True)

    print(f"\nBuild complete! Find your executable at:\n  {dist_dir / (APP_NAME + '.exe')}")
    print(
        "\nTo enable auto-updates, zip the contents of that folder and attach\n"
        "it to a GitHub Release whose tag matches the version (e.g. v2.0.0),\n"
        "after setting config.GITHUB_OWNER / config.GITHUB_REPO to your repo."
    )


if __name__ == "__main__":
    build()
