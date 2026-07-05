"""
ui/seo_page.py
------------------
SEO Generator page: generate title, description, keywords, tags, and
hashtags for the current topic/script.
"""

from __future__ import annotations

import threading

import customtkinter as ctk

import config
from config import Theme
from core.seo_generator import generate_and_save_seo
from core.utils import read_text_file, write_text_file
from ui.components import Card, PageHeader, ProgressCard, show_toast
from ui.theme import font_body, font_mono


class SEOPage(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, fg_color=Theme.BG_PRIMARY, **kwargs)
        self.app = app
        self.fields: dict[str, ctk.CTkTextbox] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=30, pady=24)

        PageHeader(
            container, "SEO Generator",
            "Generate a click-worthy title, description, keywords, tags, and hashtags.",
        ).pack(fill="x", pady=(0, 16))

        controls = Card(container, title="Generate")
        controls.pack(fill="x", pady=(0, 14))

        row = ctk.CTkFrame(controls, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(6, 16))

        self.topic_entry = ctk.CTkEntry(
            row, placeholder_text="Video topic...", height=42, font=font_body(13),
            fg_color=Theme.BG_SECONDARY, border_color=Theme.BORDER,
        )
        self.topic_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        ctk.CTkButton(
            row, text="🚀 Generate SEO", height=42, fg_color=Theme.ACCENT_SECONDARY,
            hover_color=Theme.BG_HOVER, font=font_body(13, "bold"),
            command=self._on_generate,
        ).pack(side="left")

        self.progress = ProgressCard(container)
        self.progress.pack(fill="x", pady=(0, 14))

        for key, label, height in [
            ("title", "SEO Title", 60),
            ("description", "Description", 160),
            ("keywords", "Keywords & Tags", 120),
            ("hashtags", "Hashtags", 60),
        ]:
            card = Card(container, title=label)
            card.pack(fill="x", pady=6)
            box = ctk.CTkTextbox(
                card, height=height, font=font_mono(13), fg_color=Theme.BG_SECONDARY,
                text_color=Theme.TEXT_PRIMARY, corner_radius=Theme.RADIUS_SMALL, wrap="word",
            )
            box.pack(fill="x", padx=20, pady=(6, 18))
            self.fields[key] = box

        ctk.CTkButton(
            container, text="💾 Save All Edits", height=42, fg_color=Theme.SUCCESS,
            hover_color=Theme.BG_HOVER, font=font_body(13, "bold"),
            command=self._on_save_edits,
        ).pack(anchor="w", pady=(4, 20))

    # ------------------------------------------------------------------
    def on_show(self) -> None:
        if not any(box.get("1.0", "end").strip() for box in self.fields.values()):
            self.display_seo({
                "title": read_text_file(config.OUTPUT_DIR / "title.txt"),
                "description": read_text_file(config.OUTPUT_DIR / "description.txt"),
                "keywords": read_text_file(config.OUTPUT_DIR / "keywords.txt"),
                "hashtags": read_text_file(config.OUTPUT_DIR / "hashtags.txt"),
            })

    def display_seo(self, data: dict) -> None:
        for key, box in self.fields.items():
            box.delete("1.0", "end")
            box.insert("1.0", data.get(key, "") or "")

    def _on_generate(self) -> None:
        topic = self.topic_entry.get().strip()
        if not topic:
            show_toast(self.app, "Enter a video topic first.", "warning")
            return
        script_excerpt = read_text_file(config.OUTPUT_DIR / "script.txt")
        self.progress.update_progress(15, "Generating SEO metadata with AI...")

        def task():
            result = generate_and_save_seo(topic, script_excerpt=script_excerpt)
            if result["success"]:
                self.after(0, lambda: self.progress.update_progress(100, "SEO ready."))
                self.after(0, lambda: self.display_seo(result["data"]))
                self.after(0, lambda: show_toast(self.app, "SEO metadata generated!", "success"))
            else:
                self.after(0, lambda: self.progress.update_progress(0, "Failed."))
                self.after(0, lambda: show_toast(
                    self.app, f"SEO generation failed: {result['error']}", "error"))

        threading.Thread(target=task, daemon=True).start()

    def _on_save_edits(self) -> None:
        write_text_file(config.OUTPUT_DIR / "title.txt", self.fields["title"].get("1.0", "end").strip())
        write_text_file(config.OUTPUT_DIR / "description.txt", self.fields["description"].get("1.0", "end").strip())
        write_text_file(config.OUTPUT_DIR / "keywords.txt", self.fields["keywords"].get("1.0", "end").strip())
        write_text_file(config.OUTPUT_DIR / "hashtags.txt", self.fields["hashtags"].get("1.0", "end").strip())
        show_toast(self.app, "SEO metadata saved to output/", "success")
