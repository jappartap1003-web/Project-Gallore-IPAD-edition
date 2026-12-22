""""Project Gallore: Windows Wi-Fi host and live dashboard."""

from __future__ import annotations

import hashlib
import json
import socket
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

HOST = "0.0.0.0"
PORT = 47821
DASHBOARD_PORT = 47822
HASH_COUNT = 50_000
MAX_LINE = 64 * 1024
ROOT = Path(__file__).resolve().parent

STATE: dict[str, Any] = {
    "connected": False,
    "tasks": 0,
    "last_seconds": None,
    "last_result": "Not tested",
    "activity": ["Gallore host started.", "Waiting for the iPad to connect..."],
}
STATE_LOCK = threading.Lock()


def log(message: str) -> None:
    print(message, flush=True)
    with STATE_LOCK:
        STATE["activity"].append(message)
        STATE["activity"] = STATE["activity"][-8:]


def local_addresses() -> list[str]:
    addresses: set[str] = set()
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(("8.8.8.8", 80))
            addresses.add(probe.getsockname()[0])
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            addresses.add(info[4][0])
    except OSError:
        pass
    return sorted(ip for ip in addresses if not ip.startswith("127."))


def receive_json_line(connection: socket.socket) -> dict[str, Any]:
    data = bytearray()
    while len(data) < MAX_LINE:
        chunk = connection.recv(4096)
        if not chunk:
            raise ConnectionError("The iPad disconnected before replying.")
        newline = chunk.find(b"\\n")
        data.extend(chunk if newline < 0 else chunk[:newline])
        if newline >= 0:
            break
    else:
        raise ValueError("Reply was too large.")

    value = json.loads(data.decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("The iPad reply was not a JSON object.")
    return value


def expected_checksum(count: int) -> str:
    combined = bytearray()
    for number in range(count):
        combined.extend(hashlib.sha256(f"ProjectGallore-{number}".encode()).digest())
    return hashlib.sha256(combined).hexdigest()


class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path == "/api/status":
            with STATE_LOCK:
                payload = json.dumps(STATE).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        if self.path in ("/", "/dashboard.html"):
            try:
                payload = (ROOT / "dashboard.html").read_bytes()
            except OSError:
                self.send_error(500, "dashboard.html is missing")
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        self.send_error(404)

    def log_message(self, _format: str, *_args: object) -> None:
        pass


def start_dashboard() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", DASHBOARD_PORT), DashboardHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{DASHBOARD_PORT}"
    print(f"Dashboard: {url}", flush=True)
    webbrowser.open(url)


def main() -> None:
    print("\\nProject Gallore — Windows host")
    print("Wi-Fi prototype task test. This does not accelerate games.\\n")
    start_dashboard()

    addresses = local_addresses()
    if addresses:
        print("Enter one of these PC addresses in the iPad app:")
        for address in addresses:
            print(f"  {address}")
    else:
        print("Couldn't detect a local IP. Check Windows network settings.")

    print(f"\\nWaiting for the iPad on port {PORT}... (Ctrl+C to stop)", flush=True)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((HOST, PORT))
        server.listen(1)

        while True:
            connection, address = server.accept()
            with connection:
                connection.settimeout(60)
                with STATE_LOCK:
                    STATE["connected"] = True
                log(f"iPad connected: {address[0]}")
                task = {"type": "hash_batch", "count": HASH_COUNT}
                connection.sendall((json.dumps(task) + "\\n").encode())

                started = time.perf_counter()
                try:
                    reply = receive_json_line(connection)
                except (ConnectionError, OSError, ValueError, json.JSONDecodeError) as error:
                    with STATE_LOCK:
                        STATE["connected"] = False
                        STATE["last_result"] = "Task failed"
                    log(f"Task failed: {error}")
                    continue

                elapsed = time.perf_counter() - started
                with STATE_LOCK:
                    STATE["connected"] = False
                    STATE["last_seconds"] = elapsed

                if reply.get("type") != "hash_batch_result" or reply.get("count") != HASH_COUNT:
                    with STATE_LOCK:
                        STATE["last_result"] = "Invalid reply"
                    log("The iPad sent an unexpected result.")
                    continue

                checksum = reply.get("checksum")
                if not isinstance(checksum, str) or len(checksum) != 64:
                    with STATE_LOCK:
                        STATE["last_result"] = "Invalid checksum"
                    log("The iPad returned an invalid checksum.")
                    continue

                log(f"Received {HASH_COUNT:,} hashes in {elapsed:.3f} seconds.")
                log("Checking the result on the PC...")
                if checksum == expected_checksum(HASH_COUNT):
                    with STATE_LOCK:
                        STATE["tasks"] += 1
                        STATE["last_result"] = "Verified"
                    log("Result verified: the iPad's checksum matches.")
                else:
                    with STATE_LOCK:
                        STATE["last_result"] = "Mismatch"
                    log("Result check failed: the checksums do not match.")
                log(f"Checksum: {checksum[:16]}…")
                log("Waiting for another connection...")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\\nGallore host stopped.")
"