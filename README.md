# Project Gallore — iPad Edition

Project Gallore is an experiment to see whether an iPad can take on small computing jobs from a Windows PC.

The bigger idea is to explore whether a second device can help with parts of a gaming or performance workload. This first version is a smaller, testable step: the PC sends a batch of SHA-256 work to the iPad, the iPad processes it, and the PC reports the result.

That gives us a real connection and a way to measure task offloading before we try anything more complicated.

## Quick reality check

An iPad can't simply plug into Windows and become an extra graphics card or CPU for every game. A game would need to be designed or modified to send specific work to another device. iPadOS also has limits on background work and accessory connections.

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

## Set up the iPad app

You'll need access to a Mac with Xcode to build a native iPad app.

1. Create a new iOS app project in Xcode using SwiftUI. Call it **Gallore**.
2. Replace the generated app code with `ipad/GalloreApp.swift`.
3. Add this key to the app's Info settings:
   - **Privacy - Local Network Usage Description**
   - `Gallore connects to your Windows PC on your local network.`
4. Run the app on the iPad.
5. Put the PC and iPad on the same trusted Wi-Fi network, enter the PC's local IP address, and tap **Run test**.

The Swift file is starter code to copy into an Xcode project. It is not a ready-to-install app package.

## What this version does not do

- It does not speed up Roblox, Minecraft, or other games yet.
- It does not turn the iPad into an external GPU.
- It does not use USB-C for data transport yet; this first connection is over local Wi-Fi.
- It does not run jobs silently in the background.

## Next milestones

- [ ] Get the PC and iPad talking reliably.
- [ ] Measure how long the same test takes on each device.
- [ ] Add a dashboard with connection and task stats.
- [ ] Look into a USB-C data connection that iPadOS actually supports.
- [ ] Identify a game or app workload that can safely be split between devices.

## Safety note

Only run the host on a network you trust. This prototype has no login or encryption, so don't expose its port to the public internet or use it on public Wi-Fi.
