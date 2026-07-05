"""
ui/settings_page.py
----------------------
Settings page: enter/save API keys into .env, and validate each API
connection with a live status indicator (Connected / Failed).
"""

from __future__ import annotations

import os
import sys
import threading

import customtkinter as ctk
from tkinter import messagebox

import config
from config import Theme
from core.groq_client import groq_client
from core.logger import log_info
from core.pexels_client import pexels_client
from core.updater import check_for_update, download_update
from core.youtube_client import youtube_client
from ui.components import Card, PageHeader, show_toast
from ui.theme import font_body


class SettingsPage(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, fg_color=Theme.BG_PRIMARY, **kwargs)
        self.app = app
        self.status_labels: dict[str, ctk.CTkLabel] = {}
        self.entries: dict[str, ctk.CTkEntry] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=30, pady=24)

        PageHeader(
            container, "Settings",
            "Configure your API keys. Everything is saved automatically to your local .env file.",
        ).pack(fill="x", pady=(0, 16))

        api_configs = [
            ("GROQ_API_KEY", "Groq API Key", "Groq", config.get_groq_key()),
            ("YOUTUBE_API_KEY", "YouTube Data API v3 Key", "YouTube", config.get_youtube_key()),
            ("PEXELS_API_KEY", "Pexels API Key", "Pexels", config.get_pexels_key()),
        ]

        for env_key, label, service, current_value in api_configs:
            self._build_api_card(container, env_key, label, service, current_value)

        ctk.CTkButton(
            container, text="🔄 Validate All Connections", height=44, fg_color=Theme.ACCENT,
            hover_color=Theme.ACCENT_HOVER, font=font_body(14, "bold"),
            command=self._on_validate_all,
        ).pack(anchor="w", pady=(6, 16))

        self._build_model_card(container)
        self._build_appearance_card(container)
        self._build_updates_card(container)

    # ------------------------------------------------------------------
    def _build_model_card(self, parent) -> None:
        card = Card(parent, title="AI Model")
        card.pack(fill="x", pady=8)

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(6, 18))

        ctk.CTkLabel(
            row, text="Groq model used for scripts, SEO, and research analysis:",
            font=font_body(13), text_color=Theme.TEXT_SECONDARY,
        ).pack(side="left", padx=(0, 12))

        self.model_menu = ctk.CTkOptionMenu(
            row, values=config.GROQ_MODEL_CHOICES, width=260, height=38,
            fg_color=Theme.BG_SECONDARY, button_color=Theme.ACCENT,
            button_hover_color=Theme.ACCENT_HOVER,
            command=self._on_model_change,
        )
        current_model = config.get_groq_model()
        if current_model not in config.GROQ_MODEL_CHOICES:
            self.model_menu.configure(
                values=[current_model] + config.GROQ_MODEL_CHOICES
            )
        self.model_menu.set(current_model)
        self.model_menu.pack(side="left")

    def _on_model_change(self, model: str) -> None:
        config.save_env_key("GROQ_MODEL", model)
        groq_client.refresh()
        log_info(f"Groq model changed to {model}.")
        show_toast(self.app, f"AI model set to {model}.", "success")

    # ------------------------------------------------------------------
    def _build_appearance_card(self, parent) -> None:
        card = Card(parent, title="Appearance")
        card.pack(fill="x", pady=8)

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(6, 18))

        ctk.CTkLabel(
            row, text="Theme:", font=font_body(13), text_color=Theme.TEXT_SECONDARY,
        ).pack(side="left", padx=(0, 12))

        self.theme_switch = ctk.CTkSegmentedButton(
            row, values=["Dark", "Light"], command=self._on_theme_change,
        )
        self.theme_switch.set("Light" if config.Theme.MODE == "light" else "Dark")
        self.theme_switch.pack(side="left")

    def _on_theme_change(self, value: str) -> None:
        mode = "light" if value == "Light" else "dark"
        config.set_setting("appearance_mode", mode)
        config.Theme.apply_mode(mode)
        restart = messagebox.askyesno(
            "Restart Required",
            "The new theme will take full effect after a restart.\n\n"
            "Restart YouTube AI Agent Pro now?",
        )
        if restart:
            self._restart_app()
        else:
            show_toast(self.app, "Theme saved. Restart to apply everywhere.", "info")

    @staticmethod
    def _restart_app() -> None:
        python = sys.executable
        script = sys.argv[0]
        os.execv(python, [python, script] + sys.argv[1:])

    # ------------------------------------------------------------------
    def _build_updates_card(self, parent) -> None:
        card = Card(parent, title="Updates")
        card.pack(fill="x", pady=8)

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(6, 12))

        self.update_status_label = ctk.CTkLabel(
            row, text=f"Current version: v{config.APP_VERSION}",
            font=font_body(13), text_color=Theme.TEXT_SECONDARY,
        )
        self.update_status_label.pack(side="left", padx=(0, 14))

        ctk.CTkButton(
            row, text="🔎 Check for Updates", height=38, fg_color=Theme.INFO,
            hover_color=Theme.BG_HOVER, font=font_body(13, "bold"),
            command=self._on_check_updates,
        ).pack(side="left")

        self.update_action_row = ctk.CTkFrame(card, fg_color="transparent")
        self.update_action_row.pack(fill="x", padx=20, pady=(0, 18))
        self._pending_update = None

    def _on_check_updates(self) -> None:
        self.update_status_label.configure(text="Checking for updates...")

        def task():
            result = check_for_update()
            self.after(0, lambda: self._handle_update_result(result))

        threading.Thread(target=task, daemon=True).start()

    def _handle_update_result(self, result: dict) -> None:
        for widget in self.update_action_row.winfo_children():
            widget.destroy()

        if not result["success"]:
            self.update_status_label.configure(
                text=f"Current version: v{config.APP_VERSION}  •  Check failed: {result['error']}"
            )
            return

        info = result["data"]
        if not info.available:
            self.update_status_label.configure(
                text=f"Current version: v{config.APP_VERSION}  •  You're up to date."
            )
            return

        self._pending_update = info
        self.update_status_label.configure(
            text=f"Current version: v{config.APP_VERSION}  •  New version available: v{info.latest_version}"
        )
        if info.download_url:
            ctk.CTkButton(
                self.update_action_row, text=f"⬇ Download & Install v{info.latest_version}",
                height=38, fg_color=Theme.SUCCESS, hover_color=Theme.BG_HOVER,
                font=font_body(13, "bold"), command=self._on_download_update,
            ).pack(side="left", padx=(0, 10))
        if info.release_url:
            import webbrowser
            ctk.CTkButton(
                self.update_action_row, text="View Release Notes", height=38,
                fg_color=Theme.BG_SECONDARY, hover_color=Theme.BG_HOVER,
                font=font_body(13), command=lambda: webbrowser.open(info.release_url),
            ).pack(side="left")

    def _on_download_update(self) -> None:
        info = self._pending_update
        if not info or not info.download_url:
            return

        for widget in self.update_action_row.winfo_children():
            widget.configure(state="disabled")

        def on_progress(downloaded: int, total: int) -> None:
            if total:
                pct = int((downloaded / total) * 100)
                self.after(0, lambda: self.update_status_label.configure(
                    text=f"Downloading update... {pct}%"
                ))

        def task():
            result = download_update(info.download_url, progress_callback=on_progress)
            self.after(0, lambda: self._handle_download_result(result))

        threading.Thread(target=task, daemon=True).start()

    def _handle_download_result(self, result: dict) -> None:
        if not result["success"]:
            show_toast(self.app, f"Update download failed: {result['error']}", "error")
            return

        from core.updater import apply_update
        apply_result = apply_update(result["data"])
        if apply_result["success"]:
            messagebox.showinfo(
                "Update Ready",
                "The update has been installed. YouTube AI Agent Pro will now restart.",
            )
            self._restart_app()
        else:
            show_toast(self.app, f"Failed to apply update: {apply_result['error']}", "error")

    def _build_api_card(self, parent, env_key: str, label: str, service: str, current_value: str) -> None:
        card = Card(parent, title=label)
        card.pack(fill="x", pady=8)

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(6, 18))

        entry = ctk.CTkEntry(
            row, placeholder_text=f"Enter your {label}...", show="•", height=42,
            font=font_body(13), fg_color=Theme.BG_SECONDARY, border_color=Theme.BORDER,
        )
        entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        if current_value:
            entry.insert(0, current_value)
        self.entries[env_key] = entry

        ctk.CTkButton(
            row, text="👁", width=42, height=42, fg_color=Theme.BG_SECONDARY,
            hover_color=Theme.BG_HOVER,
            command=lambda e=entry: e.configure(show="" if e.cget("show") == "•" else "•"),
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            row, text="💾 Save", width=90, height=42, fg_color=Theme.SUCCESS,
            hover_color=Theme.BG_HOVER, font=font_body(13, "bold"),
            command=lambda k=env_key, e=entry, s=service: self._on_save_key(k, e, s),
        ).pack(side="left", padx=(0, 10))

        status_label = ctk.CTkLabel(
            row, text="● Not tested", font=font_body(12), text_color=Theme.TEXT_MUTED, width=120,
        )
        status_label.pack(side="left")
        self.status_labels[service] = status_label

    # ------------------------------------------------------------------
    def _on_save_key(self, env_key: str, entry: ctk.CTkEntry, service: str) -> None:
        value = entry.get().strip()
        if not value:
            show_toast(self.app, "Please enter a value before saving.", "warning")
            return
        config.save_env_key(env_key, value)
        groq_client.refresh()
        youtube_client.refresh()
        log_info(f"Saved API key for {service}.")
        show_toast(self.app, f"{service} API key saved.", "success")
        self._validate_service(service)

    def _on_validate_all(self) -> None:
        for service in ("Groq", "YouTube", "Pexels"):
            self._validate_service(service)

    def _validate_service(self, service: str) -> None:
        label = self.status_labels.get(service)
        if label:
            label.configure(text="● Checking...", text_color=Theme.WARNING)

        def task():
            if service == "Groq":
                result = groq_client.validate_key()
            elif service == "YouTube":
                result = youtube_client.validate_key()
            else:
                result = pexels_client.validate_key()

            connected = result["success"]
            text = "● Connected" if connected else "● Failed"
            color = Theme.SUCCESS if connected else Theme.ERROR

            def update():
                if label:
                    label.configure(text=text, text_color=color)
                self.app.status_bar.set_indicator(service, connected)
                if not connected:
                    show_toast(self.app, f"{service} validation failed: {result['error']}", "error")

            self.after(0, update)

        threading.Thread(target=task, daemon=True).start()
