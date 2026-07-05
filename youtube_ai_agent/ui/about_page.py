"""
ui/about_page.py
-------------------
About page: application info, credits, and tech stack summary.
"""

from __future__ import annotations

import webbrowser

import customtkinter as ctk

import config
from config import Theme
from ui.components import Card, PageHeader
from ui.theme import font_body, font_title


class AboutPage(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, fg_color=Theme.BG_PRIMARY, **kwargs)
        self.app = app
        self._build_ui()

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=30, pady=24)

        PageHeader(container, "About", f"{config.APP_NAME} — Version {config.APP_VERSION}").pack(
            fill="x", pady=(0, 20)
        )

        card = Card(container, title="Overview")
        card.pack(fill="x", pady=(0, 14))
        ctk.CTkLabel(
            card,
            text=(
                f"{config.APP_NAME} is an all-in-one desktop assistant for YouTube creators. "
                "It researches competitor videos, writes complete scripts, generates SEO "
                "metadata, and downloads royalty-free HD assets — all in a single click, "
                "powered by Groq AI, the YouTube Data API, and the Pexels API."
            ),
            font=font_body(13), text_color=Theme.TEXT_SECONDARY, wraplength=1000, justify="left",
        ).pack(anchor="w", padx=20, pady=(0, 20))

        stack_card = Card(container, title="Technology Stack")
        stack_card.pack(fill="x", pady=(0, 14))
        stack_items = [
            "Python 3.12+", "CustomTkinter 6", "Groq API", "YouTube Data API v3",
            "Pexels API", "Pillow", "SQLite", "PyInstaller", "GitHub Releases Auto-Update",
        ]
        chip_row = ctk.CTkFrame(stack_card, fg_color="transparent")
        chip_row.pack(fill="x", padx=20, pady=(0, 20))
        for i, item in enumerate(stack_items):
            chip = ctk.CTkLabel(
                chip_row, text=item, font=font_body(12, "bold"), text_color=Theme.TEXT_PRIMARY,
                fg_color=Theme.BG_SECONDARY, corner_radius=8, padx=12, pady=6,
            )
            chip.grid(row=i // 5, column=i % 5, padx=5, pady=5, sticky="w")

        credits_card = Card(container, title="Credits")
        credits_card.pack(fill="x", pady=(0, 14))
        ctk.CTkLabel(
            credits_card, text=f"Developed by {config.APP_AUTHOR}",
            font=font_body(13), text_color=Theme.TEXT_SECONDARY,
        ).pack(anchor="w", padx=20, pady=(0, 20))

        actions_card = Card(container, title="Updates & Support")
        actions_card.pack(fill="x")
        actions_row = ctk.CTkFrame(actions_card, fg_color="transparent")
        actions_row.pack(fill="x", padx=20, pady=(0, 20))
        ctk.CTkButton(
            actions_row, text="⚙️  Go to Settings to Check for Updates", height=40,
            fg_color=Theme.ACCENT, hover_color=Theme.ACCENT_HOVER, font=font_body(13, "bold"),
            command=lambda: self.app.show_page("Settings"),
        ).pack(side="left", padx=(0, 10))
        ctk.CTkButton(
            actions_row, text="🔗 View on GitHub", height=40,
            fg_color=Theme.BG_SECONDARY, hover_color=Theme.BG_HOVER, font=font_body(13),
            command=lambda: webbrowser.open(
                f"https://github.com/{config.GITHUB_OWNER}/{config.GITHUB_REPO}"
            ),
        ).pack(side="left")
