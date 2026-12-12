"""The visible security notice. Informational only: closing it never affects capture."""
from __future__ import annotations

from . import theme

TITLE = "SECURITY NOTICE"
MESSAGE = ("This device is protected by PC Guardian.\n\n"
           "Camera-based security evidence may be recorded during device access "
           "and stored locally for security purposes.")


def show_notice(seconds: int = 8) -> None:
    import tkinter as tk
    root = tk.Tk()
    root.title("PC Guardian")
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    root.configure(bg=theme.BAD)
    w, h = 560, 280
    x = (root.winfo_screenwidth() - w) // 2
    y = (root.winfo_screenheight() - h) // 3
    root.geometry(f"{w}x{h}+{x}+{y}")
    inner = tk.Frame(root, bg=theme.BG)
    inner.pack(fill="both", expand=True, padx=3, pady=3)
    tk.Label(inner, text="\u26A0  " + TITLE, bg=theme.BG, fg=theme.WARN,
             font=(theme.FONT, 22, "bold")).pack(pady=(24, 10))
    tk.Label(inner, text=MESSAGE, bg=theme.BG, fg=theme.TEXT, font=(theme.FONT, 13),
             wraplength=500, justify="center").pack(padx=24)
    tk.Button(inner, text="OK", command=root.destroy, font=(theme.FONT, 12, "bold"),
              bg=theme.ACCENT, fg="white", relief="flat", padx=28, pady=6).pack(pady=18)
    root.after(max(3, int(seconds)) * 1000, root.destroy)
    root.mainloop()
