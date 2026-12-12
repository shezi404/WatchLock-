# Builds the PC Guardian installer on Windows. Run from the repository root in PowerShell:
#   powershell -ExecutionPolicy Bypass -File installer\build.ps1
# Requires: Python 3.12 (64-bit) and Inno Setup 6 (https://jrsoftware.org/isinfo.php)
$ErrorActionPreference = "Stop"
python -m venv .venv-build
.\.venv-build\Scripts\python -m pip install --upgrade pip
.\.venv-build\Scripts\python -m pip install -r requirements.txt pyinstaller
.\.venv-build\Scripts\python -m pip install -e .
.\.venv-build\Scripts\python assets\make_icon.py
.\.venv-build\Scripts\python -m unittest discover -s tests -v
.\.venv-build\Scripts\pyinstaller packaging\pcguardian.spec --noconfirm --distpath dist --workpath build
$iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
if (-not (Test-Path $iscc)) { $iscc = "${env:ProgramFiles}\Inno Setup 6\ISCC.exe" }
if (-not (Test-Path $iscc)) { throw "Inno Setup 6 not found. Install it first." }
& $iscc installer\pcguardian.iss
Write-Host "Installer: dist-installer\PCGuardian-Setup.exe"
