# Testing

This page separates what was **actually executed**, what was **mocked/simulated**, and what **requires a real Windows computer**. Nothing in the third group has been verified yet.

## How to run the automated tests
```
python -m unittest discover -s tests -v
```
They use the Python standard library only (no pytest needed) and run on Windows, Linux and macOS. GitHub Actions runs them on Windows before building.

## 1. Actually executed (Linux sandbox, Python 3.12, real OpenCV/SQLite/filesystem)
Result of the last run before delivery: **46 tests, all passed, 1 skipped** (an unwritable-folder test that cannot run as root).

- Configuration: defaults, save/load persistence, merging new defaults, corrupt-file recovery, atomic writes
- Owner password: scrypt hash/verify, unique salts, rules, persistent lockout
- Shortcut parsing/validation (default, case, separators, F-keys, rejections)
- Evidence storage: folder validation, filename format, no-overwrite on collision, low-disk and disk-full handling, SHA-256 integrity states (ok/modified/missing)
- SQLite event records and stale-pending recovery
- Retention by days and by count (and that unrecorded files are never deleted)
- Capture coordinator: success path, retries then success, failure logged honestly, duplicate suppression, pause/toggles, disk-full, background worker thread
- Camera module logic: real JPEG encoding, release of camera, no camera, blocked camera, black frames, timeout, camera listing, and the **real OpenCV with no camera present** failing gracefully
- Project structure: all required files exist, modules import, UI modules compile, versions consistent, Task Scheduler XML valid, event classification, non-Windows guards

## 2. Mocked or simulated
- Camera hardware: a fake `VideoCapture` returns scripted frames/failures (JPEG encoding itself is real)
- Windows-only APIs are **not** executed in tests; only their pure logic (event classification, XML building) is tested

## 3. Requires a real Windows computer (NOT yet tested)
Please run this checklist on your PC and report results.

| # | Check | Expected |
|---|---|---|
| 1 | GitHub Actions run succeeds; installer artifact downloads | `PCGuardian-Setup.exe` |
| 2 | Install without admin rights | Installs, wizard opens |
| 3 | Wizard: folder, INSTALL NOW | All five steps report OK (camera step warns only if no camera) |
| 4 | Shortcut conflict check | A taken shortcut is rejected |
| 5 | Optional pre-login warning | UAC prompt; banner shows before sign-in; can be removed |
| 6 | Sign out and in | Notice appears; photo saved with correct name; event shows success |
| 7 | Lock (Win+L) then unlock | Photo on unlock |
| 8 | Sleep and wake | Photo attempt on wake (may fail while locked; check Status) |
| 9 | Cover camera / disable camera privacy | Failure logged, no fake success |
| 10 | Use camera in another app, then trigger an event | Failure logged with reason |
| 11 | Hotkey opens password prompt; wrong password 5 times | Lockout for 60 s |
| 12 | Pause/resume, change shortcut (applies in a few seconds), change folder, retention | Works |
| 13 | Edit a photo then refresh Photos | Shows "Changed after capture" |
| 14 | Task Manager | `PCGuardian.exe` visible, near 0% CPU idle |
| 15 | Uninstall from Settings | Task removed, offer to remove banner and data; photos kept |

## Known untested risks
- The PyInstaller bundle (CustomTkinter data files, OpenCV DLLs) is built only by CI. The CI smoke test imports every module in the built exe, but does not open windows or the camera.
- Task Scheduler registration via XML and the HKCU Run fallback are untested on real Windows.
- Dependency versions are range-pinned and have not been resolved in this environment (no network). CI will resolve them.
