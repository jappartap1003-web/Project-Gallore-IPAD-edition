# Project Gallore — iPad Edition


An iPad can't simply plug into Windows and become an extra graphics card or CPU for every game. A game would need to be designed or modified to send specific work to another device. iPadOS also has limits on background work and accessory connections. So like i was thinking we DESTORY THAT

So we're starting with a local-network prototype. Once that works, we can investigate a supported USB-C transport and game-specific integrations.

## What's in this repo?

- `windows/gallore_host.py` — a small Python server that runs on the Windows PC.
- `ipad/GalloreApp.swift` — a starter SwiftUI client for the iPad.
- The PC sends a hash-batch task; the iPad calculates the hashes and sends back a summary.

## Run the Windows host

1. Install Python 3 on the Windows PC.
2. Open PowerShell in this repository.
3. Run:

   ```powershell
   py windows/gallore_host.py
   ```

4. If Windows Firewall asks, allow Python on your **private network** only.
5. The program prints the PC's local IP addresses and waits for the iPad.
