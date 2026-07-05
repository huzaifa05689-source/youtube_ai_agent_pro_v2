"""
ui/research_page.py
----------------------
YouTube Research page: search a topic, view top videos with full stats,
extract keywords, and generate an AI research report.
"""

from __future__ import annotations

import threading
import webbrowser

import customtkinter as ctk

import config
from config import Theme
from core.groq_client import groq_client
from core.utils import extract_keywords, format_count, truncate, write_text_file
from ui.components import Card, PageHeader, ProgressCard, show_toast
from ui.theme import font_body, font_title
from core.youtube_client import youtube_client


class ResearchPage(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, fg_color=Theme.BG_PRIMARY, **kwargs)
        self.app = app
        self.current_results: list[dict] = []
        self.current_topic: str = ""
        self._build_ui()

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=30, pady=24)

        PageHeader(
            container, "YouTube Research",
            "Discover what's already ranking for your topic before you create.",
        ).pack(fill="x", pady=(0, 16))

        search_row = ctk.CTkFrame(container, fg_color="transparent")
        search_row.pack(fill="x", pady=(0, 14))

        self.search_entry = ctk.CTkEntry(
            search_row, placeholder_text="Search a topic or keyword...",
            height=44, font=font_body(14), fg_color=Theme.BG_CARD,
            border_color=Theme.BORDER,
        )
        self.search_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        ctk.CTkButton(
            search_row, text="🔎 Search", height=44, width=130,
            fg_color=Theme.ACCENT, hover_color=Theme.ACCENT_HOVER,
            font=font_body(14, "bold"), command=self._on_search,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            search_row, text="📄 Generate Report", height=44, width=170,
            fg_color=Theme.INFO, hover_color=Theme.BG_HOVER,
            font=font_body(14, "bold"), command=self._on_generate_report,
        ).pack(side="left")

        self.progress = ProgressCard(container)
        self.progress.pack(fill="x", pady=(0, 14))

        self.results_scroll = ctk.CTkScrollableFrame(container, fg_color="transparent")
        self.results_scroll.pack(fill="both", expand=True)

        self.empty_label = ctk.CTkLabel(
            self.results_scroll,
            text="No results yet. Search a topic above to see top-performing videos.",
            font=font_body(13), text_color=Theme.TEXT_MUTED,
        )
        self.empty_label.pack(pady=40)

    # ------------------------------------------------------------------
    def _on_search(self) -> None:
        topic = self.search_entry.get().strip()
        if not topic:
            show_toast(self.app, "Enter a topic to search.", "warning")
            return
        self.progress.update_progress(15, "Searching YouTube...")

        def task():
            result = youtube_client.search_videos(topic)
            if result["success"]:
                self.after(0, lambda: self.progress.update_progress(100, "Done."))
                self.after(0, lambda: self.display_results(topic, result["data"]))
                self.after(0, lambda: show_toast(
                    self.app, f"Found {len(result['data'])} videos.", "success"))
            else:
                self.after(0, lambda: self.progress.update_progress(0, "Search failed."))
                self.after(0, lambda: show_toast(
                    self.app, f"Search failed: {result['error']}", "error"))

        threading.Thread(target=task, daemon=True).start()

    def display_results(self, topic: str, videos: list[dict]) -> None:
        self.current_topic = topic
        self.current_results = videos
        self.search_entry.delete(0, "end")
        self.search_entry.insert(0, topic)

        for widget in self.results_scroll.winfo_children():
            widget.destroy()

        if not videos:
            ctk.CTkLabel(
                self.results_scroll, text="No videos found for this topic.",
                font=font_body(13), text_color=Theme.TEXT_MUTED,
            ).pack(pady=40)
            return

        keywords = extract_keywords(" ".join(v["title"] + " " + v["description"] for v in videos))
        kw_card = Card(self.results_scroll, title="Extracted Keywords")
        kw_card.pack(fill="x", pady=(0, 14))
        ctk.CTkLabel(
            kw_card, text=", ".join(keywords) if keywords else "No keywords extracted.",
            font=font_body(13), text_color=Theme.TEXT_SECONDARY, wraplength=1000, justify="left",
        ).pack(anchor="w", padx=20, pady=(0, 16))

        for video in videos:
            self._build_video_row(video)

    def _build_video_row(self, video: dict) -> None:
        row = Card(self.results_scroll)
        row.pack(fill="x", pady=6)

        inner = ctk.CTkFrame(row, fg_color="transparent")
        inner.pack(fill="x", padx=18, pady=14)
        inner.grid_columnconfigure(0, weight=1)

        title_lbl = ctk.CTkLabel(
            inner, text=truncate(video["title"], 90), font=font_title(15, "bold"),
            text_color=Theme.TEXT_PRIMARY, anchor="w", justify="left",
        )
        title_lbl.grid(row=0, column=0, sticky="w")

        meta = (
            f"📺 {video['channel']}   •   👁 {format_count(video['views'])} views   •   "
            f"👍 {format_count(video['likes'])}   •   💬 {format_count(video['comments'])}   •   "
            f"👥 {format_count(video['subscribers'])} subs   •   ⏱ {video['duration']}"
        )
        ctk.CTkLabel(
            inner, text=meta, font=font_body(12), text_color=Theme.TEXT_SECONDARY, anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        ctk.CTkButton(
            inner, text="Open ↗", width=90, height=32, fg_color=Theme.BG_SECONDARY,
            hover_color=Theme.BG_HOVER, font=font_body(12),
            command=lambda url=video["url"]: webbrowser.open(url),
        ).grid(row=0, column=1, rowspan=2, sticky="e", padx=(10, 0))

    # ------------------------------------------------------------------
    def _on_generate_report(self) -> None:
        if not self.current_results:
            show_toast(self.app, "Run a search first to generate a report.", "warning")
            return
        self.progress.update_progress(20, "Analyzing videos with AI...")

        def task():
            result = groq_client.summarize_research(self.current_topic, self.current_results)
            if result["success"]:
                write_text_file(config.OUTPUT_DIR / "analysis.txt", result["data"])
                self.after(0, lambda: self.progress.update_progress(100, "Report saved."))
                self.after(0, lambda: show_toast(
                    self.app, "Research report saved to output/analysis.txt", "success"))
            else:
                self.after(0, lambda: self.progress.update_progress(0, "Report generation failed."))
                self.after(0, lambda: show_toast(
                    self.app, f"Report generation failed: {result['error']}", "error"))

        threading.Thread(target=task, daemon=True).start()
