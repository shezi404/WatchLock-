"""Shared look: dark, calm, large readable controls."""
BG = "#0f1b2d"
PANEL = "#16263d"
ACCENT = "#2f81f7"
ACCENT_HOVER = "#1f6feb"
OK = "#3fb950"
WARN = "#d29922"
BAD = "#f85149"
TEXT = "#e6edf3"
MUTED = "#9fb0c3"
FONT = "Segoe UI"


def apply() -> None:
    import customtkinter as ctk
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
