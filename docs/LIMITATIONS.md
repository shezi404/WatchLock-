# Known limitations (version 1.0.0)

1. **Starts at sign-in.** PC Guardian runs in your user session. It cannot monitor anything before the agent starts or when no user session exists (power-on, boot, the Windows sign-in screen).
2. **Failed sign-ins are not captured.** Wrong-password attempts happen before a session exists, and there is no Windows service in version 1.
3. **Camera while locked.** The agent can attempt capture when the PC wakes (before unlock). Whether Windows lets a desktop app use the camera at that point depends on hardware and drivers. Failed attempts are retried (about 45 s) and then logged as failed.
4. **Pre-login warning** comes only from the optional Windows legal notice, which Windows shows and which requires a click. PC Guardian's own notice appears after sign-in, unlock or wake.
5. **Camera privacy.** If Windows camera access for desktop apps is off, or another app is using the camera, capture fails and is logged.
6. **Black images.** If the camera returns only black frames (shutter closed), the attempt is logged as failed rather than saved.
7. **Administrators/physical access.** See SECURITY.md. Not tamper-proof.
8. **First photo after setup.** Clicking Finish starts the agent without a photo; a later sign-in produces the first photo.
9. **Multiple cameras.** Version 1 uses the first camera that delivers an image.
10. **Windows only**, 10 and 11, 64-bit. No Linux or macOS support.
11. **Unsigned installer.** Windows SmartScreen may show a warning.
12. **Camera hang protection.** If a camera driver hangs, the capture is abandoned after 12 seconds (the worker thread may linger until the driver returns).
