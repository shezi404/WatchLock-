# Security and privacy design

PC Guardian is a **transparent, owner-controlled** tool.

## Transparency
- The process is a normal, visible `PCGuardian.exe` in Task Manager and Startup apps.
- Every event shows a visible security notice. The camera is used only when an event happens, then released.
- No approval dialog allows a person to cancel the owner's configured capture, and the notice is informational only.

## What is stored, and where
| Data | Location |
|---|---|
| Photographs | The folder you choose (restricted to your account, SYSTEM and Administrators where Windows allows) |
| Event records, hashes | `%LOCALAPPDATA%\PCGuardian\events.db` (SQLite) |
| Settings | `%LOCALAPPDATA%\PCGuardian\config.json` |
| Logs | `%LOCALAPPDATA%\PCGuardian\logs\` |

Nothing is sent over the network. There is no telemetry and no cloud upload.

## Owner password
Stored only as a salted scrypt hash (never in plain text). Five wrong attempts lock the prompt for 60 seconds (persisted across restarts). Wrong attempts are logged as events.

## Integrity
Each photo's SHA-256 is recorded at capture time. The photo list shows *Verified*, *File missing* or *Changed after capture*. This detects accidental or casual changes; someone with administrator rights could also edit the database, so it is **not** forensic-grade proof.

## Shortcut
Registered with Windows `RegisterHotKey` for one exact key combination. No keyboard hook is installed and no keystrokes are read.

## Windows pre-login warning (optional)
Writes the standard Windows policy values `legalnoticecaption` and `legalnoticetext` (machine-wide) after a UAC approval. Previous values are saved and restored on removal. If someone else changed the text later, removal leaves it alone.

## What it does not protect against
An administrator, or anyone with unrestricted physical access (booting another OS, removing the disk, uninstalling the app), can delete evidence or the application. PC Guardian is a deterrent and a record-keeper, **not** an unhackable or tamper-proof system, and it cannot capture images in every Windows state.

## Legal
Use it only on computers you own or are authorized to manage. Photographing people may be regulated where you live (consent, notice, retention). The visible notice helps, but you are responsible for compliance.
