# Project Gallore — iPad Edition

Project Gallore is an experiment in sending selected computing tasks from a Windows PC to an iPad over the same Wi-Fi network.

An iPad cannot simply become an extra graphics card or CPU for every Windows game. Games need to be designed or modified to send specific work to another device. This prototype tests the connection and task hand-off first; it does **not** accelerate games.

## What's in this repo?

- `windows/gallore_host.py` — Windows host and local dashboard server.
- `windows/dashboard.html` — live dashboard for connection state, completed tasks, timing, and recent activity.
- `ipad/GalloreApp.swift` — starter SwiftUI client for the iPad.
- The PC sends a hash-batch task; the iPad calculates the hashes and sends back a summary.

## Run the Windows host

1. Install Python 3 on the Windows PC.
2. Download or clone this repository.
3. Open PowerShell in the repository folder.
4. Run:

   ```powershell
   py windows/gallore_host.py
   ```

5. The Gallore dashboard should open automatically in your browser at `http://127.0.0.1:47822`.
6. The terminal prints the PC's local IP address. Enter that address in the iPad app.
7. Keep both devices on the same trusted Wi-Fi network. If Windows Firewall asks, allow Python on your **private network** only.

The dashboard is hosted on the PC and is intended to be opened on that PC. It shows the iPad as connected while a task is being processed, not as a permanent background-online indicator.

## iPad app note

The Swift file is source code, not an installable iPad app. Building and signing the native app normally requires a Mac with Xcode. The Windows host and dashboard can be tested independently while the iPad app is being prepared.
