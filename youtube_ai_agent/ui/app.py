"""
ui/app.py
----------
The main application window: sidebar navigation + page container +
status bar. This is the shell every page mounts into.
"""

from __future__ import annotations

import customtkinter as ctk

import config
from config import Theme
from core.logger import log_info
from ui.components import SidebarButton, StatusBar
from ui.theme import apply_theme, font_title

from ui.dashboard_page import DashboardPage
from ui.research_page import ResearchPage
from ui.script_page import ScriptPage
from ui.seo_page import SEOPage
from ui.assets_page import AssetsPage
from ui.projects_page import ProjectsPage
from ui.settings_page import SettingsPage
from ui.logs_page import LogsPage
from ui.about_page import AboutPage


NAV_ITEMS = [
    ("Dashboard", "🏠", DashboardPage),
    ("YouTube Research", "🔎", ResearchPage),
    ("Script Generator", "📝", ScriptPage),
    ("SEO Generator", "🚀", SEOPage),
    ("Assets Downloader", "🎬", AssetsPage),
    ("Project Manager", "📁", ProjectsPage),
    ("Settings", "⚙️", SettingsPage),
    ("Logs", "📊", LogsPage),
    ("About", "ℹ️", AboutPage),
]


class App(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        apply_theme()

        self.title(f"{config.APP_NAME} v{config.APP_VERSION}")
        self.geometry(f"{config.MIN_WIDTH}x{config.MIN_HEIGHT}")
        self.minsize(config.MIN_WIDTH, config.MIN_HEIGHT)
        self.configure(fg_color=Theme.BG_PRIMARY)
        self._set_window_icon()

        self._pages: dict[str, ctk.CTkFrame] = {}
        self._sidebar_buttons: dict[str, SidebarButton] = {}

        self._build_layout()
        self.show_page("Dashboard")

        log_info("Application window initialized.")

    # ------------------------------------------------------------------
    def _set_window_icon(self) -> None:
        """Apply the branded .ico as the window/taskbar icon (Windows)."""
        icon_path = config.ICONS_DIR / "app_icon.ico"
        if icon_path.exists():
            try:
                self.iconbitmap(str(icon_path))
            except Exception:
                pass  # Non-Windows platforms may not support .ico icons; fail silently.

    # ------------------------------------------------------------------
    def _build_layout(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()

        # Main content container
        self.content_container = ctk.CTkFrame(self, fg_color=Theme.BG_PRIMARY, corner_radius=0)
        self.content_container.grid(row=0, column=1, sticky="nsew")
        self.content_container.grid_rowconfigure(0, weight=1)
        self.content_container.grid_columnconfigure(0, weight=1)

        # Status bar spans full width
        self.status_bar = StatusBar(self)
        self.status_bar.grid(row=1, column=0, columnspan=2, sticky="ew")

        # Pre-build all pages (kept in memory, swapped via grid/raise)
        for name, _icon, page_cls in NAV_ITEMS:
            page = page_cls(self.content_container, app=self)
            page.grid(row=0, column=0, sticky="nsew")
            self._pages[name] = page

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(
            self, fg_color=Theme.BG_SIDEBAR, width=Theme.SIDEBAR_WIDTH, corner_radius=0
        )
        sidebar.grid(row=0, column=0, sticky="nsw")
        sidebar.grid_propagate(False)

        # Brand / logo header
        brand = ctk.CTkFrame(sidebar, fg_color="transparent", height=90)
        brand.pack(fill="x", pady=(20, 10), padx=20)
        ctk.CTkLabel(
            brand, text="▶ YouTube AI", font=font_title(20, "bold"), text_color=Theme.TEXT_PRIMARY
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand, text="AGENT PRO", font=font_title(13, "bold"), text_color=Theme.ACCENT
        ).pack(anchor="w")

        divider = ctk.CTkFrame(sidebar, fg_color=Theme.BORDER, height=1)
        divider.pack(fill="x", padx=20, pady=(0, 10))

        # Nav buttons
        nav_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        nav_frame.pack(fill="both", expand=True, padx=14)

        for name, icon, _page_cls in NAV_ITEMS:
            btn = SidebarButton(
                nav_frame, text=name, icon=icon,
                command=lambda n=name: self.show_page(n),
            )
            btn.pack(fill="x", pady=3)
            self._sidebar_buttons[name] = btn

        # Footer
        footer = ctk.CTkFrame(sidebar, fg_color="transparent")
        footer.pack(fill="x", side="bottom", pady=16, padx=20)
        ctk.CTkLabel(
            footer, text=f"v{config.APP_VERSION}", font=font_title(11, "normal"),
            text_color=Theme.TEXT_MUTED,
        ).pack(anchor="w")

    # ------------------------------------------------------------------
    def show_page(self, name: str) -> None:
        for page_name, btn in self._sidebar_buttons.items():
            btn.set_active(page_name == name)

        page = self._pages.get(name)
        if page is not None:
            page.tkraise()
            if hasattr(page, "on_show"):
                page.on_show()
            self.status_bar.set_status(f"Viewing: {name}")
            log_info(f"Navigated to page: {name}")

    def get_page(self, name: str):
        return self._pages.get(name)
