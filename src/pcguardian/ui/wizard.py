"""First-time setup wizard: exactly six screens."""
from __future__ import annotations

import threading
from tkinter import filedialog

import customtkinter as ctk

from ..core import auth, config, paths
from ..core.proc import spawn_detached
from ..core.shortcut import ShortcutError, parse
from ..agent import hotkey
from ..setup import banner, installer_steps
from ..storage import evidence
from . import theme

TOTAL = 6


class Wizard(ctk.CTk):
    def __init__(self):
        theme.apply()
        super().__init__()
        self.title("PC Guardian Setup")
        self.geometry("720x560")
        self.resizable(False, False)
        self.configure(fg_color=theme.BG)
        self.cfg = config.load()
        self.folder = self.cfg.get("evidence_dir", "")
        self.install_ok = False
        self._progress_msgs: list[str] = []
        self._install_state = {"i": 0, "n": 1, "label": "", "done": False, "results": []}
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=40, pady=30)
        self.show(1)

    # ---------- helpers ----------
    def clear(self, step: int, title: str):
        for w in self.body.winfo_children():
            w.destroy()
        ctk.CTkLabel(self.body, text=f"Step {step} of {TOTAL}", text_color=theme.MUTED).pack(anchor="w")
        ctk.CTkLabel(self.body, text=title, font=(theme.FONT, 26, "bold")).pack(anchor="w", pady=(2, 14))

    def button(self, text, command, **kw):
        return ctk.CTkButton(self.body, text=text, command=command, height=46,
                             font=(theme.FONT, 16, "bold"), **kw)

    def error(self, text):
        self.err.configure(text=text)

    def show(self, step: int):
        getattr(self, f"screen{step}")()

    # ---------- 1 Welcome ----------
    def screen1(self):
        self.clear(1, "Welcome to PC Guardian")
        ctk.CTkLabel(self.body, text="Protect your computer with simple camera-based security monitoring.",
                     font=(theme.FONT, 16), wraplength=620, justify="left").pack(anchor="w", pady=10)
        ctk.CTkLabel(self.body, text="Setup takes about a minute. Nothing is uploaded anywhere: photographs "
                     "stay in a folder on this computer.", text_color=theme.MUTED, wraplength=620,
                     justify="left").pack(anchor="w", pady=10)
        self.button("Start Setup", lambda: self.show(2)).pack(side="bottom", anchor="e")

    # ---------- 2 Folder ----------
    def screen2(self):
        self.clear(2, "Where should photographs be saved?")
        ctk.CTkLabel(self.body, text="Choose a folder on this computer.", font=(theme.FONT, 15)).pack(anchor="w")
        self.folder_label = ctk.CTkLabel(self.body, text=self.folder or "No folder selected",
                                         text_color=theme.MUTED, wraplength=620, justify="left")
        self.folder_label.pack(anchor="w", pady=12)
        self.button("Browse...", self.browse, fg_color=theme.PANEL, hover_color="#223653").pack(anchor="w")
        self.err = ctk.CTkLabel(self.body, text="", text_color=theme.BAD, wraplength=620, justify="left")
        self.err.pack(anchor="w", pady=10)
        self.button("Continue", self.folder_next).pack(side="bottom", anchor="e")

    def browse(self):
        chosen = filedialog.askdirectory(title="Choose the evidence folder")
        if chosen:
            self.folder = chosen
            self.folder_label.configure(text=chosen)
            self.error("")

    def folder_next(self):
        ok, msg = evidence.validate_folder(self.folder)
        if not ok:
            self.error(msg)
            return
        self.show(3)

    # ---------- 3 Install ----------
    def screen3(self):
        self.clear(3, "Install requirements")
        ctk.CTkLabel(self.body, justify="left", font=(theme.FONT, 14), text=(
            "PC Guardian will now:\n"
            "  \u2022 Check that this is Windows 10/11 (64-bit)\n"
            "  \u2022 Detect your camera\n"
            "  \u2022 Prepare and protect the evidence folder\n"
            "  \u2022 Register a small background task that starts when you sign in\n"
            "  \u2022 Run a self-check\n\n"
            "Everything needed is already included. No downloads and no typing commands.")
        ).pack(anchor="w")
        self.bar = ctk.CTkProgressBar(self.body, width=620)
        self.bar.set(0)
        self.bar.pack(anchor="w", pady=(16, 6))
        self.log = ctk.CTkTextbox(self.body, height=120, width=620, state="disabled")
        self.log.pack(anchor="w")
        self.install_btn = self.button("INSTALL NOW", self.start_install)
        self.install_btn.pack(side="bottom", anchor="e")

    def start_install(self):
        self.install_btn.configure(state="disabled", text="Installing...")
        self._install_state.update(done=False, results=[])
        self._progress_msgs = []
        self.set_log("")

        def progress(i, n, label, res):
            msg = f"{label}..." if res is None else f"{'OK' if res.ok else 'PROBLEM'}: {res.message}"
            self._progress_msgs.append(msg)
            self._install_state.update(i=i, n=n)

        def work():
            results = installer_steps.run_all(self.folder, progress)
            self._install_state.update(results=results, done=True)

        threading.Thread(target=work, daemon=True).start()
        self.after(150, self.poll_install)

    def set_log(self, text):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.insert("1.0", text)
        self.log.configure(state="disabled")

    def poll_install(self):
        st = self._install_state
        self.bar.set(st["i"] / max(1, st["n"]))
        self.set_log("\n".join(self._progress_msgs))
        if not st["done"]:
            self.after(150, self.poll_install)
            return
        fatal = [r for r in st["results"] if not r.ok and r.fatal]
        if fatal:
            self.install_btn.configure(state="normal", text="Try again")
            self._progress_msgs.append("\nInstallation stopped. Fix the problem above and click Try again.")
            self.set_log("\n".join(self._progress_msgs))
        else:
            self.install_ok = True
            self.bar.set(1)
            self.install_btn.configure(state="normal", text="Continue", command=lambda: self.show(4))

    # ---------- 4 Shortcut + password ----------
    def screen4(self):
        self.clear(4, "Shortcut and owner password")
        ctk.CTkLabel(self.body, text="This keyboard shortcut opens the owner's settings. Use at least two of "
                     "CTRL, SHIFT, ALT plus one key.", wraplength=620, justify="left").pack(anchor="w")
        self.sc_entry = ctk.CTkEntry(self.body, width=360, height=40)
        self.sc_entry.insert(0, self.cfg.get("shortcut", config.DEFAULT_SHORTCUT))
        self.sc_entry.pack(anchor="w", pady=(8, 14))
        ctk.CTkLabel(self.body, text="Owner password or PIN (protects the settings; at least 4 characters):",
                     wraplength=620, justify="left").pack(anchor="w")
        self.pw1 = ctk.CTkEntry(self.body, width=360, height=40, show="\u2022")
        self.pw1.pack(anchor="w", pady=4)
        self.pw2 = ctk.CTkEntry(self.body, width=360, height=40, show="\u2022", placeholder_text="Repeat it")
        self.pw2.pack(anchor="w", pady=4)
        self.err = ctk.CTkLabel(self.body, text="", text_color=theme.BAD, wraplength=620, justify="left")
        self.err.pack(anchor="w", pady=6)
        self.button("Continue", self.shortcut_next).pack(side="bottom", anchor="e")

    def shortcut_next(self):
        try:
            sc = parse(self.sc_entry.get())
        except ShortcutError as exc:
            self.error(str(exc))
            return
        ok, msg = hotkey.check_available(sc)
        if not ok:
            self.error(msg)
            return
        ok, msg = auth.validate_new_password(self.pw1.get())
        if not ok:
            self.error(msg)
            return
        if self.pw1.get() != self.pw2.get():
            self.error("The two passwords do not match.")
            return
        self.cfg["shortcut"] = sc.text
        self._pw = self.pw1.get()
        self.show(5)

    # ---------- 5 Security configuration ----------
    def screen5(self):
        self.clear(5, "Security configuration")
        ctk.CTkLabel(self.body, justify="left", wraplength=640, text=(
            "How PC Guardian works:\n"
            "  \u2022 When you sign in, unlock or wake this PC, a visible security notice appears and the "
            "camera takes one photo.\n"
            "  \u2022 Photos are stored only in your chosen folder, with a unique name and an integrity hash.\n"
            "  \u2022 Windows camera privacy settings are respected. If the camera is off, blocked or busy, "
            "the attempt is logged as failed.\n"
            "  \u2022 It cannot work before it starts, and it does not record failed sign-in attempts.\n"
            "  \u2022 You can pause or uninstall it at any time.")).pack(anchor="w")
        self.auth_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(self.body, variable=self.auth_var, wraplength=600,
                        text="I own or am authorized to manage this computer and I authorize camera-based "
                             "monitoring on it.").pack(anchor="w", pady=(14, 6))
        self.banner_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(self.body, variable=self.banner_var, wraplength=600,
                        text="Show a security warning before Windows sign-in (optional). This changes a Windows "
                             "system setting and needs administrator approval. It can be removed any time."
                        ).pack(anchor="w", pady=6)
        self.err = ctk.CTkLabel(self.body, text="", text_color=theme.BAD, wraplength=620, justify="left")
        self.err.pack(anchor="w")
        self.button("Finish setup", self.finish_setup).pack(side="bottom", anchor="e")

    def finish_setup(self):
        if not self.auth_var.get():
            self.error("Please tick the authorization box to continue.")
            return
        self.banner_note = ""
        if self.banner_var.get():
            ok, msg = banner.request_apply()
            self.cfg["banner_applied"] = ok
            self.banner_note = "Pre-login warning enabled." if ok else f"Pre-login warning not enabled: {msg}"
        self.cfg.update(evidence_dir=self.folder, owner_auth=auth.make_record(self._pw), setup_complete=True)
        try:
            config.save(self.cfg)
        except OSError as exc:
            self.error(f"Could not save settings: {exc}")
            return
        self.show(6)

    # ---------- 6 Complete ----------
    def screen6(self):
        self.clear(6, "Installation complete")
        ctk.CTkLabel(self.body, text="PC Guardian has been successfully configured.",
                     font=(theme.FONT, 18, "bold"), text_color=theme.OK).pack(anchor="w", pady=6)
        ctk.CTkLabel(self.body, justify="left", wraplength=640, text=(
            f"Open the owner's settings any time with:  {self.cfg['shortcut']}\n\n"
            "PC Guardian runs quietly in the background and starts when you sign in. Clicking Finish starts "
            "it now (without taking a photo). " + getattr(self, "banner_note", ""))).pack(anchor="w", pady=10)
        self.button("Finish", self.finish).pack(side="bottom", anchor="e")

    def finish(self):
        spawn_detached(paths.self_command("--agent", "--no-initial-capture"))
        self.destroy()


def run() -> int:
    Wizard().mainloop()
    return 0
