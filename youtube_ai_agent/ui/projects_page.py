"""
ui/projects_page.py
----------------------
Project Manager page: create new projects from current output, browse and
open recent projects, and delete old ones.
"""

from __future__ import annotations

import customtkinter as ctk

import config
from config import Theme
from core.project_manager import create_project, delete_project, list_recent_projects, load_project
from core.utils import read_text_file
from ui.components import Card, PageHeader, show_toast
from ui.theme import font_body, font_title


class ProjectsPage(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, fg_color=Theme.BG_PRIMARY, **kwargs)
        self.app = app
        self._build_ui()

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=30, pady=24)

        PageHeader(
            container, "Project Manager",
            "Save your generated work as a project and revisit it anytime.",
        ).pack(fill="x", pady=(0, 16))

        new_card = Card(container, title="New Project")
        new_card.pack(fill="x", pady=(0, 14))

        row = ctk.CTkFrame(new_card, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(6, 20))

        self.name_entry = ctk.CTkEntry(
            row, placeholder_text="Project name...", height=42, font=font_body(13),
            fg_color=Theme.BG_SECONDARY, border_color=Theme.BORDER,
        )
        self.name_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        ctk.CTkButton(
            row, text="💾 Save Current Output as Project", height=42, fg_color=Theme.ACCENT,
            hover_color=Theme.ACCENT_HOVER, font=font_body(13, "bold"),
            command=self._on_save_project,
        ).pack(side="left")

        list_card = Card(container, title="Recent Projects")
        list_card.pack(fill="both", expand=True)

        self.list_scroll = ctk.CTkScrollableFrame(list_card, fg_color="transparent")
        self.list_scroll.pack(fill="both", expand=True, padx=20, pady=(6, 20))

        self._render_projects()

    def on_show(self) -> None:
        self._render_projects()

    def _render_projects(self) -> None:
        for widget in self.list_scroll.winfo_children():
            widget.destroy()

        projects = list_recent_projects()
        if not projects:
            ctk.CTkLabel(
                self.list_scroll, text="No projects saved yet.",
                font=font_body(13), text_color=Theme.TEXT_MUTED,
            ).pack(pady=30)
            return

        for project in projects:
            self._build_project_row(project)

    def _build_project_row(self, project: dict) -> None:
        row = ctk.CTkFrame(
            self.list_scroll, fg_color=Theme.BG_SECONDARY, corner_radius=Theme.RADIUS_SMALL,
        )
        row.pack(fill="x", pady=5)

        inner = ctk.CTkFrame(row, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=12)
        inner.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            inner, text=project["name"], font=font_title(14, "bold"),
            text_color=Theme.TEXT_PRIMARY, anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            inner, text=f"Topic: {project.get('topic', '')}  •  Updated: {project.get('updated_at', '')}",
            font=font_body(12), text_color=Theme.TEXT_SECONDARY, anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        btn_frame = ctk.CTkFrame(inner, fg_color="transparent")
        btn_frame.grid(row=0, column=1, rowspan=2, sticky="e")

        ctk.CTkButton(
            btn_frame, text="Open", width=80, height=32, fg_color=Theme.ACCENT,
            hover_color=Theme.ACCENT_HOVER, font=font_body(12),
            command=lambda p=project: self._on_open_project(p),
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            btn_frame, text="Delete", width=80, height=32, fg_color=Theme.ERROR,
            hover_color=Theme.BG_HOVER, font=font_body(12),
            command=lambda p=project: self._on_delete_project(p),
        ).pack(side="left", padx=4)

    # ------------------------------------------------------------------
    def _on_save_project(self) -> None:
        name = self.name_entry.get().strip()
        if not name:
            show_toast(self.app, "Enter a project name first.", "warning")
            return

        script = read_text_file(config.OUTPUT_DIR / "script.txt")
        seo = {
            "title": read_text_file(config.OUTPUT_DIR / "title.txt"),
            "description": read_text_file(config.OUTPUT_DIR / "description.txt"),
            "keywords": read_text_file(config.OUTPUT_DIR / "keywords.txt"),
            "hashtags": read_text_file(config.OUTPUT_DIR / "hashtags.txt"),
        }
        asset_paths = {
            "images": [str(p) for p in config.OUTPUT_IMAGES_DIR.glob("*")],
            "videos": [str(p) for p in config.OUTPUT_VIDEOS_DIR.glob("*")],
        }

        result = create_project(name, name, script=script, seo=seo, asset_paths=asset_paths)
        if result["success"]:
            show_toast(self.app, f"Project '{name}' saved!", "success")
            self.name_entry.delete(0, "end")
            self._render_projects()
        else:
            show_toast(self.app, f"Failed to save project: {result['error']}", "error")

    def _on_open_project(self, project: dict) -> None:
        result = load_project(project["file_path"])
        if not result["success"]:
            show_toast(self.app, f"Failed to open project: {result['error']}", "error")
            return

        data = result["data"]
        script_page = self.app.get_page("Script Generator")
        if script_page:
            script_page.display_script(data.get("script", ""))

        seo_page = self.app.get_page("SEO Generator")
        if seo_page:
            seo_page.display_seo(data.get("seo", {}))

        research_page = self.app.get_page("YouTube Research")
        if research_page and data.get("research"):
            research_page.display_results(data.get("topic", ""), data.get("research", []))

        show_toast(self.app, f"Project '{data.get('name')}' loaded.", "success")
        self.app.show_page("Script Generator")

    def _on_delete_project(self, project: dict) -> None:
        result = delete_project(project["file_path"])
        if result["success"]:
            show_toast(self.app, "Project deleted.", "info")
            self._render_projects()
        else:
            show_toast(self.app, f"Failed to delete project: {result['error']}", "error")
