# Contributing

Thanks for helping. Please keep PC Guardian **simple, transparent and honest**.

## Rules of the project
- No covert behaviour: no hidden camera use, process disguising, antivirus evasion, keylogging, remote upload or anti-uninstall features. Pull requests adding these will be declined.
- Keep dependencies few. Justify any new library.
- Never claim something works unless it was tested; document limits in `docs/LIMITATIONS.md`.

## Development setup (Windows 10/11 64-bit, Python 3.12)
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
python -m unittest discover -s tests -v
python -m pcguardian --wizard      # first-time setup
python -m pcguardian --agent       # background agent
```
Tests that do not need Windows also run on Linux/macOS. Set `PCGUARDIAN_HOME` to use a throwaway data folder.

## Pull requests
Include tests for logic changes and say how you tested Windows-only behaviour (camera, hotkey, unlock/resume, Task Scheduler, installer).
