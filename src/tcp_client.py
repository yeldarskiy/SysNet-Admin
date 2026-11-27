
import json
import socket
import sys
from datetime import datetime

HOST = "127.0.0.1"
PORT = 5050


def send_command(command):
    with socket.create_connection((HOST, PORT), timeout=5) as client:
        client.settimeout(5)
        client.sendall((command + "\n").encode("utf-8"))

        with client.makefile("r", encoding="utf-8") as reader:
            response = reader.readline(65536)

        if not response:
            raise ConnectionError("Server closed connection")

        return json.loads(response)


def main():
    commands = sys.argv[1:] or ["STATUS", "FILES", "USERS"]

    print("=== WEEK 12: TCP CLIENT ===")
    print("System time:", datetime.now())
    print("Server:", f"{HOST}:{PORT}")

    for command in commands:
        print()
        print("Request:", command)

        try:
            result = send_command(command)
            print(json.dumps(result, indent=2, ensure_ascii=False))

        except (OSError, ValueError, ConnectionError) as error:
            print("Connection error:", error)
            sys.exit(1)


if __name__ == "__main__":
    main()
