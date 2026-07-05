"""
launcher.py
------------
A friendly launcher that verifies core dependencies are installed before
starting the app, and gives clear guidance if something is missing.

Use this instead of main.py when double-clicking from Explorer or when
you want dependency checks. PyInstaller's onefile build is also created
from this script (see build_exe.py).
"""

from __future__ import annotations

import importlib
import sys

REQUIRED_MODULES = [
    ("customtkinter", "customtkinter"),
    ("groq", "groq"),
    ("googleapiclient", "google-api-python-client"),
    ("requests", "requests"),
    ("dotenv", "python-dotenv"),
    ("PIL", "Pillow"),
    ("packaging", "packaging"),
]


def check_dependencies() -> list[str]:
    missing = []
    for module_name, package_name in REQUIRED_MODULES:
        try:
            importlib.import_module(module_name)
        except ImportError:
            missing.append(package_name)
    return missing


def main() -> int:
    missing = check_dependencies()
    if missing:
        message = (
            "YouTube AI Agent Pro cannot start because the following "
            "required packages are missing:\n\n"
            + "\n".join(f"  - {m}" for m in missing)
            + "\n\nPlease run:\n  pip install -r requirements.txt\n"
        )
        print(message)
        try:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("Missing Dependencies", message)
            root.destroy()
        except Exception:
            pass
        return 1

    from main import main as run_app
    return run_app()


if __name__ == "__main__":
    sys.exit(main())
