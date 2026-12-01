"""Shared look-and-feel constants for the app."""
import customtkinter as ctk

ACCENT = "#5B8DEF"
ACCENT_HOVER = "#4A78D1"
SUCCESS = "#2ECC71"
ERROR = "#E74C3C"
SIDEBAR_BG_DARK = "#171923"
SIDEBAR_BG_LIGHT = "#E7E9EE"

FONT_FAMILY = "Segoe UI" if ctk.CTk else "Helvetica"


def apply_appearance():
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")


def title_font(size=20, weight="bold"):
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


def body_font(size=13, weight="normal"):
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


def mono_font(size=12):
    return ctk.CTkFont(family="Consolas", size=size)
