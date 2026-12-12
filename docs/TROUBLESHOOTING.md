# Troubleshooting

Logs: `%LOCALAPPDATA%\PCGuardian\logs\pcguardian.log`. Event records are shown in **Settings > Status**.

| Problem | What to try |
|---|---|
| No photos are taken | Settings > Status: is the agent running and monitoring not paused? Click **Check camera**. In Windows go to **Settings > Privacy & security > Camera** and allow *Let desktop apps access your camera*. Close apps that use the camera (video calls). |
| Events show "failed: camera returned only black images" | Lens cover or privacy shutter closed, or Windows camera privacy blocking access. |
| Events show "failed" right after wake or unlock | Some cameras are not ready immediately. PC Guardian retries for about 45 seconds. Persistent failures mean the camera is not available while locked. This is a hardware/driver limit. |
| Shortcut does nothing | Another program may use the same shortcut (the agent logs a warning in Status). Pick another in Settings. Make sure the agent is running. |
| Settings says "Agent is NOT running" | Click **Start agent now**. If it stops after sign-in, check that the scheduled task `PCGuardian Agent` exists in Task Scheduler (or the Run entry in Startup apps). |
| Forgot the owner password | It cannot be recovered. Uninstall (Windows Settings > Apps) and reinstall; old photos in your folder are kept. |
| "Folder is not writable" | Choose a folder in your own user area (e.g. Documents). |
| Installer blocked by SmartScreen | Not code-signed (see INSTALL.md). |
| Pre-login warning not shown | You must tick the option and approve the administrator (UAC) prompt. Enable/remove it in Settings. |
| Antivirus flags the app | PyInstaller apps are sometimes flagged. PC Guardian does not hide itself or evade security software; you can build from source and review it. |

If something else fails, open the log and report the lines around the error.
