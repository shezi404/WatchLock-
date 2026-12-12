# PC Guardian

**Lightweight, transparent PC security for Windows: a visible warning and a camera photo whenever someone signs in to, unlocks or wakes your computer.**

PC Guardian is built for the *legitimate owner* of a computer. It discourages unauthorized physical access and keeps local, camera-based evidence. It is deliberately simple, open source and honest about what it can and cannot do.

> **Status: version 1.0.0, awaiting owner testing.** The source, tests and installer build are complete, but the Windows installer and camera behaviour have **not yet been tested on a real Windows PC**. See [docs/TESTING.md](docs/TESTING.md) for exactly what has and has not been verified.

## What it does

1. At **sign-in, unlock and wake from sleep** it shows a clear security notice.
2. It briefly opens the camera, takes **one photo**, and releases the camera.
3. The photo is saved to **your chosen folder** as `PCGuardian_2026-12-12_16-30-45.jpg`, with a SHA-256 hash and an event record (success *or* failure with the reason).
4. It then sits idle in the background. No dashboard, no permanent window.
5. You open the **password-protected settings** with a keyboard shortcut (default `CTRL + SHIFT + ALT + V`).

Settings let you view photos (with a tamper check), open the folder, change folder/shortcut/password, pause or resume monitoring, set retention, optionally manage a Windows pre-login warning, and uninstall.

## What it will never do

- No hidden camera use, no camera-permission bypass, no disguised process, no antivirus evasion
- No keylogging (the shortcut uses Windows `RegisterHotKey`, not keyboard hooks)
- No uploads: nothing leaves your computer
- No anti-uninstall tricks: you can always remove it

## Install (Windows 10/11, 64-bit)

1. Get `PCGuardian-Setup.exe` (see [docs/INSTALL.md](docs/INSTALL.md): download it from the **Actions** tab of this repository after pushing it to GitHub).
2. Run it. No administrator rights are needed.
3. Follow the six setup screens: folder, **INSTALL NOW**, shortcut + password, authorization, done.

## Honest limitations

- It starts when you sign in. It **cannot** act before that, and it does **not** photograph failed sign-in attempts.
- Camera access while the PC is locked depends on hardware and drivers. If unavailable, PC Guardian retries and then logs a failure; it never pretends a photo was taken.
- Windows camera privacy settings are respected. If the camera is off or busy, capture fails and is logged.
- An administrator or anyone with unrestricted physical access can remove evidence or the app. It is **not tamper-proof**.

Full details: [docs/LIMITATIONS.md](docs/LIMITATIONS.md) and [docs/SECURITY.md](docs/SECURITY.md).

## Documentation

| Document | Purpose |
|---|---|
| [docs/INSTALL.md](docs/INSTALL.md) | Build the installer with GitHub Actions, install, uninstall |
| [docs/TESTING.md](docs/TESTING.md) | Test results (executed vs mocked vs needs Windows) and your Windows test checklist |
| [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | Common problems |
| [docs/SECURITY.md](docs/SECURITY.md) | Privacy and security design |
| [docs/LIMITATIONS.md](docs/LIMITATIONS.md) | Known limitations |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Development setup |

## Technology

Python 3.12, OpenCV (camera), CustomTkinter (interface), psutil, Pillow (photo viewer), JSON config, SQLite records, PyInstaller + Inno Setup (installer), GitHub Actions (build).

## Project layout

```
src/pcguardian/   agent/ core/ camera/ storage/ ui/ setup/
tests/            unit tests (python -m unittest discover -s tests)
installer/        Inno Setup script + local build script
packaging/        PyInstaller spec
.github/workflows build.yml (builds the Windows installer)
docs/             guides
```

## License

MIT. See [LICENSE](LICENSE). Use it only on computers you own or are authorized to manage, and follow the laws and workplace rules that apply to you.
