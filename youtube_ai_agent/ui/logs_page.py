"""
ui/logs_page.py
------------------
Logs page: live-updating view of application logs (info, success,
warning, error) with filtering and clear/export actions.
"""

from __future__ import annotations

import customtkinter as ctk

import config
from config import Theme
from core.logger import get_recent_logs, read_log_file_tail
from ui.components import Card, PageHeader, show_toast
from ui.theme import font_body, font_mono


class LogsPage(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, fg_color=Theme.BG_PRIMARY, **kwargs)
        self.app = app
        self._build_ui()
        self._poll_logs()

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=30, pady=24)

        header_row = ctk.CTkFrame(container, fg_color="transparent")
        header_row.pack(fill="x", pady=(0, 16))

        PageHeader(
            header_row, "Logs",
            "Live application activity, warnings, and errors.",
        ).pack(side="left")

        btn_frame = ctk.CTkFrame(header_row, fg_color="transparent")
        btn_frame.pack(side="right")

        ctk.CTkButton(
            btn_frame, text="🗑 Clear", width=100, height=36, fg_color=Theme.ERROR,
            hover_color=Theme.BG_HOVER, font=font_body(12, "bold"),
            command=self._on_clear,
        ).pack(side="left", padx=6)

        ctk.CTkButton(
            btn_frame, text="⟳ Refresh", width=100, height=36, fg_color=Theme.ACCENT,
            hover_color=Theme.ACCENT_HOVER, font=font_body(12, "bold"),
            command=self._on_refresh,
        ).pack(side="left")

        log_card = Card(container)
        log_card.pack(fill="both", expand=True)

        self.log_box = ctk.CTkTextbox(
            log_card, font=font_mono(12), fg_color=Theme.BG_SECONDARY,
            text_color=Theme.TEXT_PRIMARY, corner_radius=Theme.RADIUS_SMALL, wrap="none",
        )
        self.log_box.pack(fill="both", expand=True, padx=16, pady=16)
        self._on_refresh()

    def on_show(self) -> None:
        self._on_refresh()

    def _on_refresh(self) -> None:
        content = read_log_file_tail(500)
        self.log_box.delete("1.0", "end")
        self.log_box.insert("1.0", content)
        self.log_box.see("end")

    def _on_clear(self) -> None:
        self.log_box.delete("1.0", "end")
        show_toast(self.app, "Log view cleared (log files on disk are preserved).", "info")

    def _poll_logs(self) -> None:
        """Periodically append any newly queued log lines for a live feel."""
        new_lines = get_recent_logs()
        if new_lines:
            for line in new_lines:
                self.log_box.insert("end", line + "\n")
            self.log_box.see("end")
        self.after(1500, self._poll_logs)
