"""Owner settings window: password prompt, then status, photos and settings tabs."""
from __future__ import annotations

import os
import subprocess
from tkinter import filedialog, messagebox

import customtkinter as ctk

from ..agent import hotkey
from ..core import auth, config, paths
from ..core.proc import SingleInstance, agent_running, spawn_detached
from ..core.shortcut import ShortcutError, parse
from ..setup import banner
from ..storage import acl, evidence
from ..storage.db import EventDB
from . import gallery, theme


class Settings(ctk.CTk):
    def __init__(self):
        theme.apply()
        super().__init__()
        self.title("PC Guardian")
        self.geometry("820x640")
        self.configure(fg_color=theme.BG)
        self.cfg = config.load()
        self.db = EventDB(paths.db_path())
        self.lock_label = None
        self.show_login()

    # ---------- login ----------
    def show_login(self):
        for w in self.winfo_children():
            w.destroy()
        box = ctk.CTkFrame(self, fg_color="transparent")
        box.pack(expand=True)
        ctk.CTkLabel(box, text="PC Guardian", font=(theme.FONT, 28, "bold")).pack(pady=(0, 4))
        ctk.CTkLabel(box, text="Enter the owner password or PIN", text_color=theme.MUTED).pack(pady=(0, 12))
        self.pw = ctk.CTkEntry(box, show="\u2022", width=280, height=42)
        self.pw.pack()
        self.pw.focus()
        self.pw.bind("<Return>", lambda e: self.try_login())
        self.msg = ctk.CTkLabel(box, text="", text_color=theme.BAD)
        self.msg.pack(pady=8)
        ctk.CTkButton(box, text="Open settings", height=42, command=self.try_login).pack()

    def try_login(self):
        state = paths.auth_state_path()
        remaining = auth.lock_remaining(state)
        if remaining:
            self.msg.configure(text=f"Too many attempts. Try again in {remaining} seconds.")
            return
        if auth.verify(self.pw.get(), self.cfg.get("owner_auth")):
            auth.record_success(state)
            self.show_main()
            return
        locked = auth.record_failure(state)
        self.db.add_event("settings", "warning", "Wrong owner password entered")
        self.msg.configure(text=f"Wrong password. Locked for {locked} seconds." if locked else "Wrong password.")
        self.pw.delete(0, "end")

    # ---------- main ----------
    def show_main(self):
        for w in self.winfo_children():
            w.destroy()
        self.cfg = config.load()
        tabs = ctk.CTkTabview(self)
        tabs.pack(fill="both", expand=True, padx=16, pady=16)
        for name in ("Status", "Photos", "Settings"):
            tabs.add(name)
        self.build_status(tabs.tab("Status"))
        self.build_photos(tabs.tab("Photos"))
        self.build_settings(tabs.tab("Settings"))

    def save(self, **changes):
        cfg = config.load()
        cfg.update(changes)
        config.save(cfg)
        self.cfg = cfg

    # ---------- status ----------
    def build_status(self, tab):
        for w in tab.winfo_children():
            w.destroy()
        cfg = self.cfg
        running = agent_running()
        paused = cfg.get("paused")
        if not running:
            state, color = "Agent is NOT running", theme.BAD
        elif paused:
            state, color = "Monitoring is PAUSED", theme.WARN
        else:
            state, color = "Monitoring is active", theme.OK
        ctk.CTkLabel(tab, text=state, font=(theme.FONT, 22, "bold"), text_color=color).pack(anchor="w", pady=(6, 2))
        ctk.CTkLabel(tab, text=f"Shortcut: {cfg.get('shortcut')}     Folder: {cfg.get('evidence_dir')}",
                     text_color=theme.MUTED, wraplength=720, justify="left").pack(anchor="w")
        row = ctk.CTkFrame(tab, fg_color="transparent")
        row.pack(anchor="w", pady=10)
        ctk.CTkButton(row, text="Resume monitoring" if paused else "Pause monitoring",
                      command=lambda: self.toggle_pause(tab)).pack(side="left", padx=(0, 8))
        if not running:
            ctk.CTkButton(row, text="Start agent now", command=lambda: self.start_agent(tab)).pack(side="left", padx=8)
        ctk.CTkButton(row, text="Check camera", command=self.check_camera).pack(side="left", padx=8)
        ctk.CTkButton(row, text="Refresh", fg_color=theme.PANEL, command=lambda: self.build_status(tab)).pack(side="left", padx=8)
        ctk.CTkLabel(tab, text="Recent events", font=(theme.FONT, 15, "bold")).pack(anchor="w", pady=(10, 2))
        box = ctk.CTkTextbox(tab, height=260)
        box.pack(fill="both", expand=True)
        lines = []
        for e in self.db.list_events(40):
            extra = f" - {e['reason']}" if e["reason"] else ""
            lines.append(f"{e['ts'].replace('T', ' ')}  {e['kind']:<8} {e['status']}{extra}")
        box.insert("1.0", "\n".join(lines) or "No events yet.")
        box.configure(state="disabled")

    def toggle_pause(self, tab):
        self.save(paused=not self.cfg.get("paused"))
        self.build_status(tab)

    def start_agent(self, tab):
        spawn_detached(paths.self_command("--agent", "--no-initial-capture"))
        self.after(1500, lambda: self.build_status(tab))

    def check_camera(self):
        from ..camera.detect import list_cameras
        try:
            cams = list_cameras()
        except Exception as exc:
            messagebox.showerror("Camera check", f"Camera library problem: {exc}")
            return
        if cams:
            messagebox.showinfo("Camera check", f"{len(cams)} camera(s) available.")
        else:
            messagebox.showwarning("Camera check", "No camera could be opened. It may be disconnected, disabled, "
                                   "blocked in Windows Settings > Privacy > Camera, or used by another app.")

    # ---------- photos ----------
    def build_photos(self, tab):
        bar = ctk.CTkFrame(tab, fg_color="transparent")
        bar.pack(fill="x")
        scroll = ctk.CTkScrollableFrame(tab, height=420)
        ctk.CTkButton(bar, text="Open evidence folder",
                      command=lambda: gallery.open_folder(self.cfg.get("evidence_dir", ""))).pack(side="left", padx=4)
        ctk.CTkButton(bar, text="Refresh", fg_color=theme.PANEL,
                      command=lambda: gallery.fill_photo_list(scroll, self, self.db)).pack(side="left", padx=4)
        scroll.pack(fill="both", expand=True, pady=8)
        gallery.fill_photo_list(scroll, self, self.db)

    # ---------- settings ----------
    def build_settings(self, tab):
        sc = ctk.CTkScrollableFrame(tab)
        sc.pack(fill="both", expand=True)
        cfg = self.cfg

        def section(title):
            ctk.CTkLabel(sc, text=title, font=(theme.FONT, 15, "bold")).pack(anchor="w", pady=(14, 4))

        self.note = ctk.CTkLabel(sc, text="", text_color=theme.WARN, wraplength=700, justify="left")
        self.note.pack(anchor="w")

        section("Evidence folder")
        self.folder_lbl = ctk.CTkLabel(sc, text=cfg.get("evidence_dir"), text_color=theme.MUTED, wraplength=700, justify="left")
        self.folder_lbl.pack(anchor="w")
        ctk.CTkButton(sc, text="Change folder...", command=self.change_folder).pack(anchor="w", pady=4)

        section("Keyboard shortcut")
        self.sc_entry = ctk.CTkEntry(sc, width=300)
        self.sc_entry.insert(0, cfg.get("shortcut"))
        self.sc_entry.pack(anchor="w")
        ctk.CTkButton(sc, text="Save shortcut", command=self.change_shortcut).pack(anchor="w", pady=4)

        section("When to take a photo")
        self.vars = {}
        for key, label in (("capture_on_logon", "When I sign in"), ("capture_on_unlock", "When the PC is unlocked"),
                           ("capture_on_resume", "When the PC wakes from sleep"), ("show_notice", "Show the security notice")):
            var = ctk.BooleanVar(value=bool(cfg.get(key)))
            self.vars[key] = var
            ctk.CTkCheckBox(sc, text=label, variable=var, command=lambda k=key: self.save(**{k: self.vars[k].get()})).pack(anchor="w", pady=2)

        section("Keep photographs for")
        self.ret_mode = ctk.CTkOptionMenu(sc, values=["Keep everything", "Delete after N days", "Keep newest N photos"])
        self.ret_mode.set({"off": "Keep everything", "days": "Delete after N days", "count": "Keep newest N photos"}[cfg.get("retention_mode", "off")])
        self.ret_mode.pack(anchor="w")
        self.ret_n = ctk.CTkEntry(sc, width=120)
        self.ret_n.insert(0, str(cfg.get("retention_days") if cfg.get("retention_mode") != "count" else cfg.get("retention_max_photos")))
        self.ret_n.pack(anchor="w", pady=4)
        ctk.CTkButton(sc, text="Save retention", command=self.save_retention).pack(anchor="w")

        section("Owner password")
        self.old_pw = ctk.CTkEntry(sc, width=300, show="\u2022", placeholder_text="Current password")
        self.new_pw = ctk.CTkEntry(sc, width=300, show="\u2022", placeholder_text="New password or PIN")
        self.old_pw.pack(anchor="w", pady=2)
        self.new_pw.pack(anchor="w", pady=2)
        ctk.CTkButton(sc, text="Change password", command=self.change_password).pack(anchor="w", pady=4)

        section("Windows pre-login warning (needs administrator approval)")
        ctk.CTkButton(sc, text="Enable", command=lambda: self.banner_action(True)).pack(anchor="w", pady=2)
        ctk.CTkButton(sc, text="Remove", fg_color=theme.PANEL, command=lambda: self.banner_action(False)).pack(anchor="w", pady=2)

        section("Uninstall")
        ctk.CTkButton(sc, text="Uninstall PC Guardian...", fg_color=theme.BAD, hover_color="#c93c37",
                      command=self.uninstall).pack(anchor="w", pady=4)

    def say(self, text):
        self.note.configure(text=text)

    def change_folder(self):
        chosen = filedialog.askdirectory(title="Choose the evidence folder")
        if not chosen:
            return
        ok, msg = evidence.validate_folder(chosen)
        if not ok:
            self.say(msg)
            return
        _, acl_msg = acl.restrict_to_owner(chosen)
        self.save(evidence_dir=chosen)
        self.folder_lbl.configure(text=chosen)
        self.say("Folder changed. Older photographs stay in the previous folder. " + acl_msg)

    def change_shortcut(self):
        try:
            sc = parse(self.sc_entry.get())
        except ShortcutError as exc:
            self.say(str(exc))
            return
        if sc.text != self.cfg.get("shortcut"):
            ok, msg = hotkey.check_available(sc)
            if not ok:
                self.say(msg)
                return
        self.save(shortcut=sc.text)
        self.sc_entry.delete(0, "end")
        self.sc_entry.insert(0, sc.text)
        self.say(f"Shortcut saved: {sc.text} (the background agent applies it within a few seconds).")

    def save_retention(self):
        mode = {"Keep everything": "off", "Delete after N days": "days", "Keep newest N photos": "count"}[self.ret_mode.get()]
        try:
            n = int(self.ret_n.get())
            if n < 1:
                raise ValueError
        except ValueError:
            self.say("Please enter a whole number of 1 or more.")
            return
        changes = {"retention_mode": mode}
        if mode == "days":
            changes["retention_days"] = n
        if mode == "count":
            changes["retention_max_photos"] = n
        self.save(**changes)
        self.say("Retention saved. It is applied after each new photo.")

    def change_password(self):
        if not auth.verify(self.old_pw.get(), self.cfg.get("owner_auth")):
            self.say("Current password is wrong.")
            return
        ok, msg = auth.validate_new_password(self.new_pw.get())
        if not ok:
            self.say(msg)
            return
        self.save(owner_auth=auth.make_record(self.new_pw.get()))
        self.old_pw.delete(0, "end")
        self.new_pw.delete(0, "end")
        self.say("Password changed.")

    def banner_action(self, enable: bool):
        ok, msg = banner.request_apply() if enable else banner.request_remove()
        if ok:
            self.save(banner_applied=enable)
            self.say("Pre-login warning enabled." if enable else "Pre-login warning removed.")
        else:
            self.say(msg)

    def uninstall(self):
        inst = paths.install_dir()
        unins = inst / "unins000.exe" if inst else None
        if not unins or not unins.exists():
            messagebox.showinfo("Uninstall", "Please uninstall PC Guardian from Windows Settings > Apps.")
            return
        if messagebox.askyesno("Uninstall PC Guardian", "Remove PC Guardian from this computer?\n\n"
                               "Your saved photographs are never deleted automatically."):
            subprocess.Popen([str(unins)])
            self.destroy()


def run() -> int:
    guard = SingleInstance("Local\\PCGuardianSettings")
    if not guard.acquire():
        return 0
    cfg = config.load()
    if not cfg.get("setup_complete"):
        from . import wizard
        return wizard.run()
    Settings().mainloop()
    return 0
