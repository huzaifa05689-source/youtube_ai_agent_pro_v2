"""
ui/dashboard_page.py
-----------------------
The main Dashboard page: topic input, voice input, quick action buttons,
full pipeline runner, and at-a-glance stats.

All background work runs on worker threads; every UI mutation triggered
from a worker thread is marshaled back onto the Tk main thread via
`self.after(0, ...)` to keep CustomTkinter thread-safe and crash-free.
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading

import customtkinter as ctk

import config
from config import Theme
from core.asset_downloader import download_assets_for_topic
from core.logger import log_error, log_info
from core.pipeline import run_full_pipeline
from core.script_generator import generate_and_save_script
from core.seo_generator import generate_and_save_seo
from core.session import load_session, save_session
from core.youtube_client import youtube_client
from ui.components import Card, PageHeader, ProgressCard, StatCard, show_toast
from ui.theme import font_body, font_title


class DashboardPage(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, fg_color=Theme.BG_PRIMARY, **kwargs)
        self.app = app
        self._build_ui()

    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=30, pady=24)

        PageHeader(
            scroll, "Dashboard",
            "Generate a complete, SEO-optimized YouTube video package in one click.",
        ).pack(fill="x", pady=(0, 20))

        # --- Stat cards row -------------------------------------------------
        stats_row = ctk.CTkFrame(scroll, fg_color="transparent")
        stats_row.pack(fill="x", pady=(0, 20))
        for i in range(4):
            stats_row.grid_columnconfigure(i, weight=1, uniform="stats")

        self.stat_projects = StatCard(stats_row, "Saved Projects", "0", "📁", Theme.ACCENT)
        self.stat_projects.grid(row=0, column=0, sticky="ew", padx=(0, 10))

        self.stat_scripts = StatCard(stats_row, "Scripts Generated", "0", "📝", Theme.INFO)
        self.stat_scripts.grid(row=0, column=1, sticky="ew", padx=10)

        self.stat_assets = StatCard(stats_row, "Assets Downloaded", "0", "🎬", Theme.SUCCESS)
        self.stat_assets.grid(row=0, column=2, sticky="ew", padx=10)

        self.stat_status = StatCard(stats_row, "Pipeline Status", "Idle", "⚡", Theme.WARNING)
        self.stat_status.grid(row=0, column=3, sticky="ew", padx=(10, 0))

        # --- Topic input card -------------------------------------------------
        input_card = Card(scroll, title="Video Topic")
        input_card.pack(fill="x", pady=(0, 20))

        input_row = ctk.CTkFrame(input_card, fg_color="transparent")
        input_row.pack(fill="x", padx=20, pady=(6, 20))

        self.topic_entry = ctk.CTkEntry(
            input_row, placeholder_text="e.g. 'How black holes actually work'",
            height=46, font=font_body(14), corner_radius=Theme.RADIUS_SMALL,
            fg_color=Theme.BG_SECONDARY, border_color=Theme.BORDER,
        )
        self.topic_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        # Session recovery: restore whatever topic was typed last time,
        # in case the app closed unexpectedly mid-task.
        session = load_session()
        if session.get("last_topic"):
            self.topic_entry.insert(0, session["last_topic"])
        self.topic_entry.bind("<KeyRelease>", self._on_topic_changed)

        self.voice_btn = ctk.CTkButton(
            input_row, text="🎙", width=46, height=46, corner_radius=Theme.RADIUS_SMALL,
            fg_color=Theme.BG_SECONDARY, hover_color=Theme.BG_HOVER,
            command=self._on_voice_input,
        )
        self.voice_btn.pack(side="left")

        # --- Action buttons grid ----------------------------------------------
        actions_card = Card(scroll, title="Quick Actions")
        actions_card.pack(fill="x", pady=(0, 20))

        grid = ctk.CTkFrame(actions_card, fg_color="transparent")
        grid.pack(fill="x", padx=20, pady=(6, 20))
        for i in range(3):
            grid.grid_columnconfigure(i, weight=1, uniform="actions")

        buttons = [
            ("🔎  Research", self._on_research, Theme.INFO),
            ("📝  Generate Script", self._on_generate_script, Theme.ACCENT),
            ("🚀  Generate SEO", self._on_generate_seo, Theme.ACCENT_SECONDARY),
            ("🎬  Download Assets", self._on_download_assets, Theme.SUCCESS),
            ("⚡  Run Full Pipeline", self._on_run_pipeline, Theme.WARNING),
            ("📂  Open Output Folder", self._on_open_output, Theme.TEXT_SECONDARY),
        ]
        for idx, (label, cmd, color) in enumerate(buttons):
            btn = ctk.CTkButton(
                grid, text=label, height=52, font=font_body(14, "bold"),
                corner_radius=Theme.RADIUS_SMALL, fg_color=color,
                hover_color=Theme.BG_HOVER, command=cmd,
            )
            btn.grid(row=idx // 3, column=idx % 3, sticky="ew", padx=8, pady=8)

        # --- Progress card -------------------------------------------------
        progress_card = Card(scroll, title="Activity")
        progress_card.pack(fill="x")
        self.progress = ProgressCard(progress_card)
        self.progress.pack(fill="x", padx=20, pady=(6, 20))

    # ------------------------------------------------------------------
    # Thread-safety helpers: anything called from a worker thread routes
    # through these so Tk widgets are only ever touched on the main thread.
    # ------------------------------------------------------------------
    def _ui_progress(self, percent: int, message: str = "") -> None:
        self.after(0, lambda: self.progress.update_progress(percent, message))

    def _ui_toast(self, message: str, kind: str = "info") -> None:
        self.after(0, lambda: show_toast(self.app, message, kind))

    def _ui_status(self, text: str) -> None:
        self.after(0, lambda: self.app.status_bar.set_status(text))

    def _ui_call(self, func) -> None:
        self.after(0, func)

    # ------------------------------------------------------------------
    def on_show(self) -> None:
        self._refresh_stats()

    def _refresh_stats(self) -> None:
        from core.project_manager import list_recent_projects
        projects = list_recent_projects()
        self.stat_projects.set_value(str(len(projects)))
        self.stat_scripts.set_value(
            "1" if (config.OUTPUT_DIR / "script.txt").exists() else "0"
        )
        image_count = len(list(config.OUTPUT_IMAGES_DIR.glob("*")))
        video_count = len(list(config.OUTPUT_VIDEOS_DIR.glob("*")))
        self.stat_assets.set_value(str(image_count + video_count))

    def _on_topic_changed(self, _event=None) -> None:
        # Cheap debounce: cancel any pending save and schedule a new one.
        if getattr(self, "_save_after_id", None):
            self.after_cancel(self._save_after_id)
        self._save_after_id = self.after(
            800, lambda: save_session(last_topic=self.topic_entry.get().strip())
        )

    def _get_topic(self) -> str | None:
        topic = self.topic_entry.get().strip()
        if not topic:
            show_toast(self.app, "Please enter a video topic first.", "warning")
            return None
        return topic

    def _run_in_thread(self, target, *args) -> None:
        thread = threading.Thread(target=target, args=args, daemon=True)
        thread.start()

    # ------------------------------------------------------------------
    def _on_voice_input(self) -> None:
        try:
            import speech_recognition as sr
        except ImportError:
            show_toast(
                self.app,
                "Voice input requires 'SpeechRecognition' and 'PyAudio'. "
                "Install them via requirements.txt.",
                "warning",
            )
            return

        def listen():
            recognizer = sr.Recognizer()
            try:
                self._ui_status("Listening for voice input...")
                with sr.Microphone() as source:
                    recognizer.adjust_for_ambient_noise(source, duration=0.5)
                    audio = recognizer.listen(source, timeout=6, phrase_time_limit=10)
                text = recognizer.recognize_google(audio)

                def apply_text():
                    self.topic_entry.delete(0, "end")
                    self.topic_entry.insert(0, text)

                self._ui_call(apply_text)
                self._ui_toast(f"Recognized: {text}", "success")
            except Exception as e:
                log_error("Voice input failed", e)
                self._ui_toast(f"Voice input failed: {e}", "error")
            finally:
                self._ui_status("Ready")

        self._run_in_thread(listen)

    # ------------------------------------------------------------------
    def _on_research(self) -> None:
        topic = self._get_topic()
        if not topic:
            return
        self._ui_progress(10, "Searching YouTube...")

        def task():
            result = youtube_client.search_videos(topic)
            if result["success"]:
                self._ui_progress(100, f"Found {len(result['data'])} videos.")
                self._ui_toast(f"Research complete: {len(result['data'])} videos found.", "success")
                research_page = self.app.get_page("YouTube Research")
                if research_page:
                    self._ui_call(lambda: research_page.display_results(topic, result["data"]))
            else:
                self._ui_progress(0, "Research failed.")
                self._ui_toast(f"Research failed: {result['error']}", "error")

        self._run_in_thread(task)

    def _on_generate_script(self) -> None:
        topic = self._get_topic()
        if not topic:
            return
        self._ui_progress(10, "Generating script with AI...")

        def task():
            result = generate_and_save_script(topic)
            if result["success"]:
                self._ui_progress(100, "Script generated.")
                self._ui_toast("Script generated and saved to output/script.txt", "success")
                script_page = self.app.get_page("Script Generator")
                if script_page:
                    self._ui_call(lambda: script_page.display_script(result["data"]))
                self._ui_call(self._refresh_stats)
            else:
                self._ui_progress(0, "Script generation failed.")
                self._ui_toast(f"Script generation failed: {result['error']}", "error")

        self._run_in_thread(task)

    def _on_generate_seo(self) -> None:
        topic = self._get_topic()
        if not topic:
            return
        self._ui_progress(10, "Generating SEO metadata with AI...")

        def task():
            result = generate_and_save_seo(topic)
            if result["success"]:
                self._ui_progress(100, "SEO metadata generated.")
                self._ui_toast("SEO metadata generated and saved to output/", "success")
                seo_page = self.app.get_page("SEO Generator")
                if seo_page:
                    self._ui_call(lambda: seo_page.display_seo(result["data"]))
            else:
                self._ui_progress(0, "SEO generation failed.")
                self._ui_toast(f"SEO generation failed: {result['error']}", "error")

        self._run_in_thread(task)

    def _on_download_assets(self) -> None:
        topic = self._get_topic()
        if not topic:
            return
        self._ui_progress(5, "Starting asset download...")

        def on_progress(kind, idx, total, filename):
            pct = int((idx / max(total, 1)) * 100)
            self._ui_progress(pct, f"Downloading {kind}: {filename}")

        def task():
            result = download_assets_for_topic(topic, progress_callback=on_progress)
            if result["success"]:
                self._ui_progress(100, "Assets downloaded.")
                total = len(result["data"]["images"]) + len(result["data"]["videos"])
                self._ui_toast(f"Downloaded {total} assets.", "success")
                self._ui_call(self._refresh_stats)
            else:
                self._ui_progress(0, "Asset download failed.")
                self._ui_toast(f"Asset download failed: {result['error']}", "error")

        self._run_in_thread(task)

    def _on_run_pipeline(self) -> None:
        topic = self._get_topic()
        if not topic:
            return
        self.after(0, lambda: self.stat_status.set_value("Running..."))
        self._ui_progress(1, "Starting full pipeline...")

        def on_progress(stage, percent, message):
            self._ui_progress(percent, f"[{stage}] {message}")

        def task():
            result = run_full_pipeline(topic, progress_callback=on_progress)
            if result["success"]:
                self.after(0, lambda: self.stat_status.set_value("Complete"))
                self._ui_toast("Full pipeline completed successfully!", "success")
                self._ui_call(self._refresh_stats)

                script_page = self.app.get_page("Script Generator")
                if script_page:
                    self._ui_call(lambda: script_page.display_script(result["data"]["script"]))

                seo_page = self.app.get_page("SEO Generator")
                if seo_page:
                    self._ui_call(lambda: seo_page.display_seo(result["data"]["seo"]))

                research_page = self.app.get_page("YouTube Research")
                if research_page:
                    self._ui_call(
                        lambda: research_page.display_results(topic, result["data"]["research"])
                    )
            else:
                self.after(0, lambda: self.stat_status.set_value("Failed"))
                self._ui_toast(f"Pipeline failed: {result['error']}", "error")

        self._run_in_thread(task)

    def _on_open_output(self) -> None:
        try:
            path = str(config.OUTPUT_DIR)
            if sys.platform == "win32":
                os.startfile(path)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception as e:
            log_error("Failed to open output folder", e)
            show_toast(self.app, f"Could not open output folder: {e}", "error")
