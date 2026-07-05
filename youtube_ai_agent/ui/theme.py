"""
ui/theme.py
------------
Applies the global CustomTkinter appearance settings and exposes small
helper constructors for consistently styled widgets (fonts, etc.)
"""

from __future__ import annotations

import customtkinter as ctk

from config import Theme


def apply_theme() -> None:
    ctk.set_appearance_mode(Theme.MODE)
    ctk.set_default_color_theme("dark-blue" if Theme.MODE == "dark" else "blue")


def font_title(size: int = 24, weight: str = "bold") -> ctk.CTkFont:
    return ctk.CTkFont(family=Theme.FONT_FAMILY, size=size, weight=weight)


def font_body(size: int = 14, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(family=Theme.FONT_FAMILY, size=size, weight=weight)


def font_mono(size: int = 13) -> ctk.CTkFont:
    return ctk.CTkFont(family="Consolas", size=size)
