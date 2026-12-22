"""Project Gallore: Windows host for the iPad task-offloading prototype."""

from __future__ import annotations

import hashlib
import json
import socket
import time
from typing import Any

HOST = "0.0.0.0"
PORT = 47821
HASH_COUNT = 50_000
MAX_LINE = 64 * 1024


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
        newline = chunk.find(b"\n")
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


def main() -> None:
    print("\nProject Gallore — Windows host")
    print("Prototype task test. This does not accelerate games.\n")
    addresses = local_addresses()
    if addresses:
        print("Enter this PC address in the iPad app:")
        for address in addresses:
            print(f"  {address}")
    else:
        print("Couldn't detect a local IP. Check Windows network settings.")

    print(f"\nWaiting on port {PORT}... (Ctrl+C to stop)")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((HOST, PORT))
        server.listen(1)

        while True:
            connection, address = server.accept()
            with connection:
                connection.settimeout(60)
                print(f"\nConnected: {address[0]}")
                task = {"type": "hash_batch", "count": HASH_COUNT}
                connection.sendall((json.dumps(task) + "\n").encode())

                started = time.perf_counter()
                try:
                    reply = receive_json_line(connection)
                except (ConnectionError, OSError, ValueError, json.JSONDecodeError) as error:
                    print(f"Task failed: {error}")
                    continue

                elapsed = time.perf_counter() - started
                if reply.get("type") != "hash_batch_result" or reply.get("count") != HASH_COUNT:
                    print("The iPad sent an unexpected result.")
                    continue

                checksum = reply.get("checksum")
                if not isinstance(checksum, str) or len(checksum) != 64:
                    print("The iPad returned an invalid checksum.")
                    continue

                print(f"Received {HASH_COUNT:,} hashes in {elapsed:.3f} seconds.")
                print("Checking the result on the PC...")
                if checksum == expected_checksum(HASH_COUNT):
                    print("Result verified: the iPad's checksum matches.")
                else:
                    print("Result check failed: the checksums do not match.")
                print(f"Checksum: {checksum}")
                print("Waiting for another connection...")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nGallore host stopped.")
