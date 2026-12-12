"""Photo list and viewer used by the settings window."""
from __future__ import annotations

import os

import customtkinter as ctk

from ..storage import evidence
from . import theme

STATUS_TEXT = {"ok": ("Verified", theme.OK), "missing": ("File missing", theme.BAD),
               "modified": ("Changed after capture!", theme.BAD), "unverified": ("No hash", theme.WARN)}


def view_photo(parent, path: str, title: str) -> None:
    from PIL import Image
    win = ctk.CTkToplevel(parent)
    win.title(title)
    win.geometry("860x680")
    win.after(100, win.lift)
    try:
        img = Image.open(path)
        img.thumbnail((820, 620))
        photo = ctk.CTkImage(light_image=img, dark_image=img, size=img.size)
        ctk.CTkLabel(win, image=photo, text="").pack(expand=True, padx=10, pady=10)
        win._photo = photo  # keep reference
    except Exception as exc:
        ctk.CTkLabel(win, text=f"Cannot open this photo:\n{exc}", text_color=theme.BAD).pack(expand=True)


def fill_photo_list(frame, parent, db) -> None:
    for child in frame.winfo_children():
        child.destroy()
    rows = db.list_images(300)
    if not rows:
        ctk.CTkLabel(frame, text="No photographs yet.", text_color=theme.MUTED).pack(pady=20)
        return
    for row in rows:
        state = evidence.verify(row["image_path"], row.get("sha256"))
        text, color = STATUS_TEXT[state]
        line = ctk.CTkFrame(frame, fg_color=theme.PANEL)
        line.pack(fill="x", padx=6, pady=3)
        when = row["ts"].replace("T", "  ")
        ctk.CTkLabel(line, text=f"{when}   ({row['kind']})", anchor="w").pack(side="left", padx=10, pady=8)
        ctk.CTkLabel(line, text=text, text_color=color).pack(side="left", padx=10)
        btn = ctk.CTkButton(line, text="View", width=70, state="normal" if state != "missing" else "disabled",
                            command=lambda p=row["image_path"], t=when: view_photo(parent, p, t))
        btn.pack(side="right", padx=8)


def open_folder(path: str) -> None:
    if os.name == "nt" and path and os.path.isdir(path):
        os.startfile(path)  # noqa: S606 - opens the owner's own folder in Explorer
