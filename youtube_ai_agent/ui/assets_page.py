"""
ui/assets_page.py
--------------------
Assets Downloader page: download HD stock images and videos from Pexels
for the current topic, with a thumbnail gallery preview.
"""

from __future__ import annotations

import threading

import customtkinter as ctk
from PIL import Image

import config
from config import Theme
from core.asset_downloader import download_assets_for_topic
from ui.components import Card, PageHeader, ProgressCard, show_toast
from ui.theme import font_body


class AssetsPage(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, fg_color=Theme.BG_PRIMARY, **kwargs)
        self.app = app
        self._build_ui()

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=30, pady=24)

        PageHeader(
            container, "Assets Downloader",
            "Download royalty-free HD images and videos from Pexels for your project.",
        ).pack(fill="x", pady=(0, 16))

        controls = Card(container, title="Download")
        controls.pack(fill="x", pady=(0, 14))

        row = ctk.CTkFrame(controls, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(6, 10))

        self.topic_entry = ctk.CTkEntry(
            row, placeholder_text="Search query (e.g. 'ocean waves')...", height=42,
            font=font_body(13), fg_color=Theme.BG_SECONDARY, border_color=Theme.BORDER,
        )
        self.topic_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.image_count = ctk.CTkOptionMenu(
            row, values=["5", "10", "15", "20"], width=90, height=42,
            fg_color=Theme.BG_SECONDARY, button_color=Theme.ACCENT,
        )
        self.image_count.set("10")
        self.image_count.pack(side="left", padx=(0, 6))
        ctk.CTkLabel(row, text="images", font=font_body(12), text_color=Theme.TEXT_MUTED).pack(side="left", padx=(0, 14))

        self.video_count = ctk.CTkOptionMenu(
            row, values=["3", "5", "8", "10"], width=90, height=42,
            fg_color=Theme.BG_SECONDARY, button_color=Theme.ACCENT,
        )
        self.video_count.set("5")
        self.video_count.pack(side="left", padx=(0, 6))
        ctk.CTkLabel(row, text="videos", font=font_body(12), text_color=Theme.TEXT_MUTED).pack(side="left")

        row2 = ctk.CTkFrame(controls, fg_color="transparent")
        row2.pack(fill="x", padx=20, pady=(0, 16))

        ctk.CTkButton(
            row2, text="🎬 Download Assets", height=42, fg_color=Theme.SUCCESS,
            hover_color=Theme.BG_HOVER, font=font_body(13, "bold"),
            command=self._on_download,
        ).pack(side="left")

        self.progress = ProgressCard(container)
        self.progress.pack(fill="x", pady=(0, 14))

        self.gallery_card = Card(container, title="Downloaded Assets")
        self.gallery_card.pack(fill="both", expand=True)

        self.gallery_scroll = ctk.CTkScrollableFrame(self.gallery_card, fg_color="transparent")
        self.gallery_scroll.pack(fill="both", expand=True, padx=20, pady=(6, 20))

        self._thumb_refs: list[ctk.CTkImage] = []
        self._render_empty_gallery()

    def _render_empty_gallery(self) -> None:
        for widget in self.gallery_scroll.winfo_children():
            widget.destroy()
        ctk.CTkLabel(
            self.gallery_scroll, text="No assets downloaded yet for this session.",
            font=font_body(13), text_color=Theme.TEXT_MUTED,
        ).pack(pady=30)

    def on_show(self) -> None:
        self._refresh_gallery_from_disk()

    def _refresh_gallery_from_disk(self) -> None:
        images = sorted(config.OUTPUT_IMAGES_DIR.glob("*"))[-12:]
        if not images:
            return
        for widget in self.gallery_scroll.winfo_children():
            widget.destroy()
        self._thumb_refs.clear()

        grid = ctk.CTkFrame(self.gallery_scroll, fg_color="transparent")
        grid.pack(fill="x")
        for i in range(4):
            grid.grid_columnconfigure(i, weight=1, uniform="thumbs")

        for idx, img_path in enumerate(images):
            try:
                pil_img = Image.open(img_path)
                pil_img.thumbnail((220, 140))
                ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=pil_img.size)
                self._thumb_refs.append(ctk_img)
                label = ctk.CTkLabel(grid, image=ctk_img, text="")
                label.grid(row=idx // 4, column=idx % 4, padx=6, pady=6)
            except Exception:
                continue

    # ------------------------------------------------------------------
    def _on_download(self) -> None:
        topic = self.topic_entry.get().strip()
        if not topic:
            show_toast(self.app, "Enter a search query first.", "warning")
            return

        image_count = int(self.image_count.get())
        video_count = int(self.video_count.get())
        self.progress.update_progress(5, "Starting download...")

        def on_progress(kind, idx, total, filename):
            pct = int((idx / max(total, 1)) * 100)
            self.after(0, lambda: self.progress.update_progress(pct, f"Downloading {kind}: {filename}"))

        def task():
            result = download_assets_for_topic(
                topic, image_count=image_count, video_count=video_count,
                progress_callback=on_progress,
            )
            if result["success"]:
                total = len(result["data"]["images"]) + len(result["data"]["videos"])
                self.after(0, lambda: self.progress.update_progress(100, f"Downloaded {total} assets."))
                self.after(0, lambda: show_toast(self.app, f"Downloaded {total} assets!", "success"))
                self.after(0, self._refresh_gallery_from_disk)
            else:
                self.after(0, lambda: self.progress.update_progress(0, "Download failed."))
                self.after(0, lambda: show_toast(
                    self.app, f"Asset download failed: {result['error']}", "error"))

        threading.Thread(target=task, daemon=True).start()
