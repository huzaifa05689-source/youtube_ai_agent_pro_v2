"""
ui/components.py
-------------------
Reusable, premium-styled CustomTkinter widgets shared across all pages:
    - Card: glass-style rounded container
    - SidebarButton: animated nav button with active state + icon
    - ToastNotification: slide-in popup notification (success/error/info)
    - ProgressCard: labeled progress bar with percentage + status text
    - PageHeader: consistent page title + subtitle block
    - StatCard: dashboard-style metric display
    - StatusBar: bottom app status bar with connection indicators
"""

from __future__ import annotations

from typing import Callable, Optional

import customtkinter as ctk

from config import Theme
from ui.theme import font_body, font_title


# --------------------------------------------------------------------------
class Card(ctk.CTkFrame):
    """A rounded glass-style container used to group content on every page."""

    def __init__(self, master, title: str = "", **kwargs):
        super().__init__(
            master,
            fg_color=Theme.BG_CARD,
            corner_radius=Theme.RADIUS,
            border_width=1,
            border_color=Theme.BORDER,
            **kwargs,
        )
        if title:
            header = ctk.CTkLabel(
                self, text=title, font=font_title(16, "bold"), text_color=Theme.TEXT_PRIMARY
            )
            header.pack(anchor="w", padx=20, pady=(18, 4))


# --------------------------------------------------------------------------
class SidebarButton(ctk.CTkButton):
    """Sidebar nav item with hover animation and active-state highlighting."""

    def __init__(self, master, text: str, icon: str, command: Callable, **kwargs):
        super().__init__(
            master,
            text=f"  {icon}   {text}",
            anchor="w",
            font=font_body(14, "normal"),
            fg_color="transparent",
            hover_color=Theme.BG_HOVER,
            text_color=Theme.TEXT_SECONDARY,
            corner_radius=Theme.RADIUS_SMALL,
            height=44,
            command=command,
            **kwargs,
        )
        self.is_active = False

    def set_active(self, active: bool) -> None:
        self.is_active = active
        if active:
            self.configure(
                fg_color=Theme.ACCENT,
                text_color="white",
                font=font_body(14, "bold"),
            )
        else:
            self.configure(
                fg_color="transparent",
                text_color=Theme.TEXT_SECONDARY,
                font=font_body(14, "normal"),
            )


# --------------------------------------------------------------------------
class ToastNotification(ctk.CTkFrame):
    """A self-dismissing popup notification anchored to the bottom-right."""

    COLORS = {
        "success": Theme.SUCCESS,
        "error": Theme.ERROR,
        "warning": Theme.WARNING,
        "info": Theme.INFO,
    }
    ICONS = {"success": "✓", "error": "✕", "warning": "⚠", "info": "ℹ"}

    def __init__(self, master, message: str, kind: str = "info", duration_ms: int = 3500):
        color = self.COLORS.get(kind, Theme.INFO)
        icon = self.ICONS.get(kind, "ℹ")
        super().__init__(
            master,
            fg_color=Theme.BG_CARD,
            corner_radius=Theme.RADIUS_SMALL,
            border_width=2,
            border_color=color,
        )
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(padx=14, pady=12)

        ctk.CTkLabel(
            row, text=icon, text_color=color, font=font_title(16, "bold")
        ).pack(side="left", padx=(0, 10))
        ctk.CTkLabel(
            row, text=message, text_color=Theme.TEXT_PRIMARY, font=font_body(13),
            wraplength=320, justify="left",
        ).pack(side="left")

        self.place(relx=0.99, rely=0.97, anchor="se")
        self.after(duration_ms, self.destroy)


def show_toast(master, message: str, kind: str = "info") -> None:
    ToastNotification(master, message, kind)


# --------------------------------------------------------------------------
class ProgressCard(ctk.CTkFrame):
    """Progress bar + status label, used for long running operations."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)

        self.status_label = ctk.CTkLabel(
            self, text="Idle", font=font_body(13), text_color=Theme.TEXT_SECONDARY
        )
        self.status_label.pack(anchor="w", pady=(0, 6))

        self.progress_bar = ctk.CTkProgressBar(
            self, height=14, corner_radius=7, progress_color=Theme.ACCENT,
            fg_color=Theme.BG_SECONDARY,
        )
        self.progress_bar.pack(fill="x")
        self.progress_bar.set(0)

        self.percent_label = ctk.CTkLabel(
            self, text="0%", font=font_body(11), text_color=Theme.TEXT_MUTED
        )
        self.percent_label.pack(anchor="e", pady=(4, 0))

    def update_progress(self, percent: int, message: str = "") -> None:
        self.progress_bar.set(max(0.0, min(1.0, percent / 100)))
        self.percent_label.configure(text=f"{percent}%")
        if message:
            self.status_label.configure(text=message)

    def reset(self) -> None:
        self.update_progress(0, "Idle")


# --------------------------------------------------------------------------
class PageHeader(ctk.CTkFrame):
    def __init__(self, master, title: str, subtitle: str = "", **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        ctk.CTkLabel(
            self, text=title, font=font_title(26, "bold"), text_color=Theme.TEXT_PRIMARY
        ).pack(anchor="w")
        if subtitle:
            ctk.CTkLabel(
                self, text=subtitle, font=font_body(14), text_color=Theme.TEXT_SECONDARY
            ).pack(anchor="w", pady=(4, 0))


# --------------------------------------------------------------------------
class StatCard(ctk.CTkFrame):
    def __init__(self, master, label: str, value: str, icon: str = "📊", accent: Optional[str] = None, **kwargs):
        super().__init__(
            master, fg_color=Theme.BG_CARD, corner_radius=Theme.RADIUS,
            border_width=1, border_color=Theme.BORDER, **kwargs,
        )
        accent = accent or Theme.ACCENT
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=18, pady=(16, 4))

        ctk.CTkLabel(top, text=icon, font=font_title(22)).pack(side="left")

        self.value_label = ctk.CTkLabel(
            self, text=value, font=font_title(24, "bold"), text_color=accent
        )
        self.value_label.pack(anchor="w", padx=18, pady=(0, 2))

        ctk.CTkLabel(
            self, text=label, font=font_body(12), text_color=Theme.TEXT_SECONDARY
        ).pack(anchor="w", padx=18, pady=(0, 16))

    def set_value(self, value: str) -> None:
        self.value_label.configure(text=value)


# --------------------------------------------------------------------------
class StatusBar(ctk.CTkFrame):
    """Bottom status bar showing app state and API connection indicators."""

    def __init__(self, master, **kwargs):
        super().__init__(
            master, fg_color=Theme.BG_SIDEBAR, height=32, corner_radius=0, **kwargs
        )
        self.pack_propagate(False)

        self.status_text = ctk.CTkLabel(
            self, text="Ready", font=font_body(11), text_color=Theme.TEXT_MUTED
        )
        self.status_text.pack(side="left", padx=16)

        self.indicators_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.indicators_frame.pack(side="right", padx=16)

        self.indicators: dict[str, ctk.CTkLabel] = {}
        for name in ("Groq", "YouTube", "Pexels"):
            dot = ctk.CTkLabel(
                self.indicators_frame, text=f"● {name}",
                font=font_body(11), text_color=Theme.TEXT_MUTED,
            )
            dot.pack(side="left", padx=8)
            self.indicators[name] = dot

    def set_status(self, text: str) -> None:
        self.status_text.configure(text=text)

    def set_indicator(self, name: str, connected: bool) -> None:
        if name in self.indicators:
            color = Theme.SUCCESS if connected else Theme.ERROR
            self.indicators[name].configure(text=f"● {name}", text_color=color)
