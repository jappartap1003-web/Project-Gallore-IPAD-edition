# Project Gallore — iPad Edition

Okay so... this is Project Gallore. The idea is to make my iPad help my Windows PC do some work over Wi-Fi.

Wait, can an iPad just become a second GPU? Not really. Windows games dont automatically know how to use an iPad like that. The game or app has to be made to send certain jobs to another device. So we gotta build this up step by step.

**The plan:** get the PC and iPad talking first. Then test sending work over the network. After that, look into ways this could help apps or games that we can actually modify.

## Whats in here?

- `windows/gallore_host.py` — the Windows host. This is the part that waits for the iPad.
- `windows/dashboard.html` — the dashboard that shows whats going on.
- `ipad/GalloreApp.swift` — starter code for the iPad app.
- The PC sends a hash task, the iPad works on it, and then sends a result back.

## Lets run the PC part

1. Make sure Python 3 is installed.
2. Download this repo and unzip it.
3. Open PowerShell inside the project folder.
4. Run this:

   ```powershell
   py windows/gallore_host.py
   ```

5. The dashboard should pop up in your browser at `http://127.0.0.1:47822`.
6. The terminal will show the PC's local IP adress. The iPad app needs that adress to connect.
7. Keep both devices on the same Wi-Fi.

If Windows asks about the firewall, only allow Python on your private network. Dont expose this test server to the public internet.

## What the dashboard does

It shows if the iPad is connected, how many tasks got verified, how long the last task took, and recent activity.

If it says waiting... thats normal until the iPad app connects. The dashboard is not magic lol, it can only show info the host knows about.

## A note to future me

Okay, future me, dont claim this makes Roblox or Minecraft run faster yet. It DOES NOT do that right now. We are only proving that the iPad can recieve a task from the PC, process it, and send the answer back.

Also, the Swift file is just source code. To build and install the native iPad app, we normally need a Mac with Xcode. The Windows dashboard can still be tested seperately.

Next thing to figure out: make the iPad connection work smoothly, then start testing real workloads that an app could actually offload. One step at a time. We got this.
