# Proctored / remote skills assessments

## Verify the device before blaming the app
Confirm a physical capture device exists before troubleshooting permissions — from WSL:

```powershell
powershell.exe -NoProfile -Command "Get-PnpDevice -PresentOnly | Where-Object { $_.Class -eq 'Camera' or $_.FriendlyName -match 'camera|webcam' } | Select-Object FriendlyName,Class,Status"
```

Entries that are `SoftwareComponent` / `SoftwareDevice` (Windows Studio Effects Camera, Windows Virtual Camera Device) are NOT cameras — they are virtual sinks that need a real source. If only software devices appear, no browser permission can succeed, and the correct conclusion is hardware absence, not a permission problem. Check the Linux side too (`ls /dev/video*`) — WSL exposes nothing even when Windows has a real camera.

## Phone and PC paths are separate
Vendor platforms commonly route identity verification to the phone (QR or copy-link, e.g. Veriff) while recording/proctoring still requires a device on the machine. Solving the phone path does not solve the assessment path. Ask for a format that does not need camera, or an extension while arranging a real webcam — and state that identity verification on the phone is not being skipped, which is what makes the ask reasonable.

A second physical machine with a real built-in camera is the clean fix — a genuine device on a different computer is fine, only substituted/virtual devices are suspect. Run the practice test on that machine first: practice is unscored but one-per-invite and is lost once the real assessment starts, so equipment verification must happen there, not after the timer begins. Keep one machine for the whole session and put the phone down after identity verification (phone usage during a proctored session is itself a flagged signal).

Check the OS against the named skills before starting on non-Windows hardware: if the scenario tests Windows-specific tooling (PowerShell, Active Directory, Exchange), confirm whether the environment is hosted in-browser or expects a local shell — a macOS machine cannot satisfy the second case.

Do not route a phone-camera app as a virtual camera on a fraud-detection platform without declaring it first. These platforms score proxies, invisible overlays, and phone usage, so a substituted device can read as anomalous even when the work is honest, and the result gets tainted. If the format is verbal/recorded-answer rather than hands-on, running the whole assessment in the phone browser is the clean path — the phone has its own camera.

## Read the actual stage structure
The invite email is often thinner than the assessment page. Load the assessment page read-only (never interact or start the timer) and read the stages: a practice stage plus a live presentation stage means camera and mic are required by design, so a no-camera exception is unlikely to be grantable — the realistic asks are an extension or a live interview instead. Deadlines are computed from the send timestamp, not from the day, so quote the exact deadline the platform shows.

## Gate before investing time
A skills screen is not an application; it proves nothing about the role until the requisition and hiring entity are named. Ask for the requisition number, hiring entity (own hiring vs client engagement), and how the candidate was sourced, and do not submit an ID photo or live selfie until that is answered — that is the part with consequences.
