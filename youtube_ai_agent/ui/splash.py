"""
ui/splash.py
--------------
A branded startup splash screen shown while the main window (and its
pages/services) are constructed. CustomTkinter windows are not free to
build (9 full pages get instantiated), so on slower machines this avoids
a blank-screen moment between double-click and usable UI.

Usage (see main.py):

    splash = SplashScreen()
    splash.set_status("Loading...")
    splash.update()
    ... do slow setup ...
    splash.destroy()
"""

from __future__ import annotations

import customtkinter as ctk

import config
from config import Theme


class SplashScreen(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.overrideredirect(True)  # borderless
        width, height = 460, 280
        self.geometry(f"{width}x{height}")
        self._center(width, height)
        self.configure(fg_color=Theme.BG_PRIMARY)
        try:
            self.attributes("-topmost", True)
        except Exception:
            pass

        container = ctk.CTkFrame(
            self, fg_color=Theme.BG_CARD, corner_radius=Theme.RADIUS,
            border_width=1, border_color=Theme.BORDER,
        )
        container.pack(fill="both", expand=True, padx=2, pady=2)

        ctk.CTkLabel(
            container, text="▶", font=ctk.CTkFont(size=40, weight="bold"),
            text_color=Theme.ACCENT,
        ).pack(pady=(36, 6))

        ctk.CTkLabel(
            container, text=config.APP_NAME,
            font=ctk.CTkFont(size=20, weight="bold"), text_color=Theme.TEXT_PRIMARY,
        ).pack()

        ctk.CTkLabel(
            container, text=f"v{config.APP_VERSION}",
            font=ctk.CTkFont(size=12), text_color=Theme.TEXT_MUTED,
        ).pack(pady=(2, 20))

        self.progress = ctk.CTkProgressBar(
            container, width=320, height=8, corner_radius=4,
            progress_color=Theme.ACCENT, fg_color=Theme.BG_SECONDARY,
            mode="indeterminate",
        )
        self.progress.pack(pady=(0, 14))
        self.progress.start()

        self.status_label = ctk.CTkLabel(
            container, text="Starting up...", font=ctk.CTkFont(size=12),
            text_color=Theme.TEXT_SECONDARY,
        )
        self.status_label.pack()

    def _center(self, width: int, height: int) -> None:
        self.update_idletasks()
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        x = (screen_w - width) // 2
        y = (screen_h - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")

    def set_status(self, text: str) -> None:
        self.status_label.configure(text=text)
        self.update_idletasks()
