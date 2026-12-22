"""Project Gallore: Windows host for the iPad task-offloading prototype.

This is a learning prototype, not a game accelerator. It sends a small,
well-defined hash task to an iPad client and prints the result.
"""

from __future__ import annotations

import json
import socket
import time
from typing import Any

HOST = "0.0.0.0"
PORT = 47821
HASH_COUNT = 50_000
MAX_LINE = 64 * 1024


def local_addresses() -> list[str]:
    """Return likely local IPv4 addresses for the user to try on the iPad."""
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

    return sorted(address for address in addresses if not address.startswith("127."))


def receive_json_line(connection: socket.socket) -> dict[str, Any]:
    """Read one newline-terminated JSON message, with a modest size limit."""
    data = bytearray()
    while len(data) < MAX_LINE:
        chunk = connection.recv(1)
        if not chunk:
            raise ConnectionError("The iPad disconnected before replying.")
        if chunk == b"\n":
            break
        data.extend(chunk)
    else:
        raise ValueError("Reply was too large.")

    value = json.loads(data.decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("The iPad reply was not a JSON object.")
    return value


def main() -> None:
    print("\nProject Gallore — Windows host")
    print("This test sends a batch of work to the iPad. It does not accelerate games.\n")

    addresses = local_addresses()
    if addresses:
        print("Try one of these PC addresses in the iPad app:")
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
                connection.settimeout(30)
                print(f"\nConnected: {address[0]}")

                task = {"type": "hash_batch", "count": HASH_COUNT}
                connection.sendall((json.dumps(task) + "\n").encode("utf-8"))

                started = time.perf_counter()
                try:
                    reply = receive_json_line(connection)
                except (ConnectionError, OSError, ValueError, json.JSONDecodeError) as error:
                    print(f"Task failed: {error}")
                    continue

                elapsed = time.perf_counter() - started
                if reply.get("type") != "hash_batch_result":
                    print("The iPad sent an unexpected reply.")
                    continue
                if reply.get("count") != HASH_COUNT:
                    print("The iPad returned a different task size.")
                    continue
                checksum = reply.get("checksum")
                if not isinstance(checksum, str) or len(checksum) != 64:
                    print("The iPad returned an invalid checksum.")
                    continue

                print(f"iPad completed {HASH_COUNT:,} hashes.")
                print(f"Round-trip time: {elapsed:.3f} seconds")
                print(f"Result checksum: {checksum}")
                print("Waiting for another connection...")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nGallore host stopped.")
