"""
main.py
--------
Entry point for YouTube AI Agent Pro.

Run this file directly (or via launcher.py / the built .exe) to start
the desktop application.

Startup sequence:
    1. Ensure directories / load .env
    2. Initialize the database
    3. Mark the session as "running" (for crash detection on next launch)
    4. Take a lightweight backup snapshot of the database + projects
    5. Show a splash screen while the main window is constructed
    6. Run the app; on clean exit, mark the session clean
"""

from __future__ import annotations

import sys
import traceback
from datetime import datetime

import config
from core.logger import log_error, log_info


def _write_crash_report(exc: Exception) -> None:
    try:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        crash_file = config.LOGS_DIR / f"crash_{stamp}.log"
        crash_file.write_text(
            f"{config.APP_NAME} v{config.APP_VERSION} crashed at {datetime.now().isoformat()}\n\n"
            f"{traceback.format_exc()}",
            encoding="utf-8",
        )
    except Exception:
        pass  # Never let crash reporting itself crash the app.


def main() -> int:
    try:
        log_info(f"Starting {config.APP_NAME} v{config.APP_VERSION}")
        config.ensure_directories()

        from database.db import init_db
        init_db()

        from core import session
        if session.had_unclean_exit():
            log_info("Previous session did not exit cleanly; recovery data is available.")
        session.mark_running()

        from core.backup import create_backup
        create_backup()

        # Import UI only after directories/env/services are guaranteed ready.
        from ui.splash import SplashScreen
        from ui.app import App

        splash = SplashScreen()
        splash.set_status("Loading interface...")
        splash.update()

        app = App()
        app.withdraw()  # keep main window hidden until splash finishes
        splash.set_status("Ready.")
        splash.update()
        splash.destroy()
        app.deiconify()

        app.mainloop()

        session.mark_clean_exit()
        log_info("Application closed normally.")
        return 0

    except Exception as e:  # noqa: BLE001 - top-level catch-all, never crash silently
        log_error("Fatal error during application startup", e)
        _write_crash_report(e)
        traceback.print_exc()
        try:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror(
                "YouTube AI Agent Pro - Fatal Error",
                f"The application failed to start:\n\n{e}\n\n"
                "A crash report has been saved to the logs folder.",
            )
            root.destroy()
        except Exception:
            pass
        return 1


if __name__ == "__main__":
    sys.exit(main())
