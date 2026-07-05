"""
ui/script_page.py
--------------------
Script Generator page: generate full scripts, hooks, and edit/save them.
"""

from __future__ import annotations

import threading

import customtkinter as ctk

import config
from config import Theme
from core.script_generator import generate_and_save_script, generate_hook_only
from core.utils import read_text_file, write_text_file
from ui.components import Card, PageHeader, ProgressCard, show_toast
from ui.theme import font_body, font_mono


class ScriptPage(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, fg_color=Theme.BG_PRIMARY, **kwargs)
        self.app = app
        self._build_ui()

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=30, pady=24)

        PageHeader(
            container, "Script Generator",
            "Create a complete, ready-to-narrate YouTube script powered by Groq AI.",
        ).pack(fill="x", pady=(0, 16))

        controls = Card(container, title="Generate")
        controls.pack(fill="x", pady=(0, 14))

        row = ctk.CTkFrame(controls, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(6, 10))

        self.topic_entry = ctk.CTkEntry(
            row, placeholder_text="Video topic...", height=42, font=font_body(13),
            fg_color=Theme.BG_SECONDARY, border_color=Theme.BORDER,
        )
        self.topic_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.tone_menu = ctk.CTkOptionMenu(
            row, values=["engaging and energetic", "calm and educational",
                         "dramatic and cinematic", "funny and casual"],
            width=210, height=42, fg_color=Theme.BG_SECONDARY, button_color=Theme.ACCENT,
            button_hover_color=Theme.ACCENT_HOVER,
        )
        self.tone_menu.pack(side="left", padx=(0, 10))

        row2 = ctk.CTkFrame(controls, fg_color="transparent")
        row2.pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkButton(
            row2, text="📝 Generate Full Script", height=42, fg_color=Theme.ACCENT,
            hover_color=Theme.ACCENT_HOVER, font=font_body(13, "bold"),
            command=self._on_generate_script,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            row2, text="🎣 Generate Hook Ideas", height=42, fg_color=Theme.BG_SECONDARY,
            hover_color=Theme.BG_HOVER, font=font_body(13, "bold"),
            command=self._on_generate_hook,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            row2, text="💾 Save Edits", height=42, fg_color=Theme.SUCCESS,
            hover_color=Theme.BG_HOVER, font=font_body(13, "bold"),
            command=self._on_save_edits,
        ).pack(side="left")

        self.progress = ProgressCard(container)
        self.progress.pack(fill="x", pady=(0, 14))

        output_card = Card(container, title="Script")
        output_card.pack(fill="both", expand=True)

        self.script_box = ctk.CTkTextbox(
            output_card, font=font_mono(13), fg_color=Theme.BG_SECONDARY,
            text_color=Theme.TEXT_PRIMARY, corner_radius=Theme.RADIUS_SMALL, wrap="word",
        )
        self.script_box.pack(fill="both", expand=True, padx=20, pady=(6, 20))

    # ------------------------------------------------------------------
    def on_show(self) -> None:
        existing = read_text_file(config.OUTPUT_DIR / "script.txt")
        if existing and not self.script_box.get("1.0", "end").strip():
            self.display_script(existing)

    def display_script(self, text: str) -> None:
        self.script_box.delete("1.0", "end")
        self.script_box.insert("1.0", text)

    def _get_topic(self) -> str | None:
        topic = self.topic_entry.get().strip()
        if not topic:
            show_toast(self.app, "Enter a video topic first.", "warning")
            return None
        return topic

    # ------------------------------------------------------------------
    def _on_generate_script(self) -> None:
        topic = self._get_topic()
        if not topic:
            return
        tone = self.tone_menu.get()
        self.progress.update_progress(15, "Generating script with AI...")

        def task():
            result = generate_and_save_script(topic, tone=tone)
            if result["success"]:
                self.after(0, lambda: self.progress.update_progress(100, "Script ready."))
                self.after(0, lambda: self.display_script(result["data"]))
                self.after(0, lambda: show_toast(self.app, "Script generated!", "success"))
            else:
                self.after(0, lambda: self.progress.update_progress(0, "Failed."))
                self.after(0, lambda: show_toast(
                    self.app, f"Script generation failed: {result['error']}", "error"))

        threading.Thread(target=task, daemon=True).start()

    def _on_generate_hook(self) -> None:
        topic = self._get_topic()
        if not topic:
            return
        self.progress.update_progress(15, "Generating hook ideas...")

        def task():
            result = generate_hook_only(topic)
            if result["success"]:
                self.after(0, lambda: self.progress.update_progress(100, "Hooks ready."))
                current = self.script_box.get("1.0", "end").strip()
                new_text = f"=== HOOK IDEAS ===\n{result['data']}\n\n=== SCRIPT ===\n{current}"
                self.after(0, lambda: self.display_script(new_text))
                self.after(0, lambda: show_toast(self.app, "Hook ideas generated!", "success"))
            else:
                self.after(0, lambda: self.progress.update_progress(0, "Failed."))
                self.after(0, lambda: show_toast(
                    self.app, f"Hook generation failed: {result['error']}", "error"))

        threading.Thread(target=task, daemon=True).start()

    def _on_save_edits(self) -> None:
        text = self.script_box.get("1.0", "end").strip()
        write_text_file(config.OUTPUT_DIR / "script.txt", text)
        show_toast(self.app, "Script saved to output/script.txt", "success")
