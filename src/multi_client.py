
import sys
import json
import time
import socket
import threading
from datetime import datetime

HOST = "127.0.0.1"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5051

COMMANDS = ["STATUS", "FILES", "USERS", "INVALID"]

barrier = threading.Barrier(len(COMMANDS))
results = []
lock = threading.Lock()


def run_client(client_id, command):
    start = time.perf_counter()

    try:
        with socket.create_connection((HOST, PORT), timeout=5) as client:
            client.settimeout(5)
            barrier.wait(timeout=5)

            client.sendall((command + "\n").encode("utf-8"))

            with client.makefile("r", encoding="utf-8") as reader:
                line = reader.readline(65536)

            if not line:
                raise ConnectionError("Empty response")

            response = json.loads(line)
            elapsed = time.perf_counter() - start

            result = {
                "client": client_id,
                "command": command,
                "result": "SUCCESS",
                "response": response,
                "time_sec": round(elapsed, 4)
            }

    except (OSError, ValueError, threading.BrokenBarrierError) as error:
        result = {
            "client": client_id,
            "command": command,
            "result": "ERROR",
            "message": str(error)
        }

    with lock:
        results.append(result)


def main():
    print("=== WEEK 14: MULTI-CLIENT TEST ===")
    print("System time:", datetime.now())
    print(f"Target server: {HOST}:{PORT}")
    print("Concurrent clients:", len(COMMANDS))
    print()

    start = time.perf_counter()
    threads = []

    for client_id, command in enumerate(COMMANDS, 1):
        thread = threading.Thread(
            target=run_client,
            args=(client_id, command)
        )
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()

    elapsed = time.perf_counter() - start

    for result in sorted(results, key=lambda item: item["client"]):
        print(json.dumps(result, indent=2, ensure_ascii=False))

    successful = sum(
        result["result"] == "SUCCESS"
        for result in results
    )

    print()
    print("Completed clients:", successful)
    print("Total clients:", len(COMMANDS))
    print(f"Total execution time: {elapsed:.4f} seconds")

    if successful == len(COMMANDS):
        print("MULTI-CLIENT TEST PASSED")
    else:
        print("MULTI-CLIENT TEST FAILED")
        sys.exit(1)


if __name__ == "__main__":
    main()
