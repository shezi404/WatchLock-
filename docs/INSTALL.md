# Installation

## Option A: Get the installer from GitHub Actions (recommended)

The installer `.exe` is built automatically on a Windows runner. It does not exist until the workflow has run successfully.

1. Create a new repository on GitHub (private is fine while testing).
2. Unzip the project and push it:
   ```
   cd pc-guardian
   git init
   git add .
   git commit -m "PC Guardian 1.0.0"
   git branch -M main
   git remote add origin https://github.com/<you>/pc-guardian.git
   git push -u origin main
   ```
3. Open the repository on GitHub, then the **Actions** tab, then **Build Windows installer**. The run starts automatically on push (or click **Run workflow**).
4. Wait for the run to finish (green tick). If it is red, open it, read the failing step and send me the log; I will fix it and give you a corrected complete ZIP.
5. Open the finished run, scroll to **Artifacts**, and download **PCGuardian-Setup**. Unzip the download to get `PCGuardian-Setup.exe`.

## Option B: Build it yourself on Windows
Install Python 3.12 (64-bit) and [Inno Setup 6](https://jrsoftware.org/isinfo.php), then in PowerShell from the project folder:
```
powershell -ExecutionPolicy Bypass -File installer\build.ps1
```
The installer appears in `dist-installer\PCGuardian-Setup.exe`.

## Running the installer
1. Double-click `PCGuardian-Setup.exe`. It installs for your user only; no administrator rights are needed.
2. Windows SmartScreen may warn about an unrecognized publisher, because the installer is not code-signed. Choose **More info > Run anyway** only if you built it yourself or got it from your own GitHub Actions run.
3. The setup wizard opens: choose a folder, click **INSTALL NOW**, set the shortcut and password, confirm authorization, click Finish.

## Uninstall
Use the settings window (**Settings tab > Uninstall**) or Windows **Settings > Apps > PC Guardian**. The uninstaller removes the background task, offers to remove the Windows pre-login warning (if you enabled it) and offers to delete settings and logs. Your photographs are never deleted automatically.
