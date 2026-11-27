
import os
import json
import socket
import pwd
import getpass
from datetime import datetime

HOST = "127.0.0.1"
PORT = 5050
LOG_FILE = "logs/admin.log"


def write_log(command, result):
    os.makedirs("logs", exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    username = getpass.getuser()

    with open(LOG_FILE, "a", encoding="utf-8") as file:
        file.write(
            f"{timestamp} | user={username} | "
            f"action=TCP_{command} | result={result}\n"
        )


def process_command(command):
    command = command.strip().upper()

    if command == "STATUS":
        return {
            "command": "STATUS",
            "status": "RUNNING",
            "server_pid": os.getpid(),
            "hostname": socket.gethostname(),
            "timestamp": datetime.now().isoformat(timespec="seconds")
        }

    if command == "FILES":
        directory = os.path.abspath("src")
        files = sorted(os.listdir(directory))

        return {
            "command": "FILES",
            "directory": directory,
            "files": files,
            "count": len(files)
        }

    if command == "USERS":
        users = sorted({
            entry.pw_name
            for entry in pwd.getpwall()
            if entry.pw_uid >= 1000 and entry.pw_uid < 65534
        })

        return {
            "command": "USERS",
            "current_user": getpass.getuser(),
            "users": users,
            "count": len(users)
        }

    return {
        "command": command,
        "status": "ERROR",
        "message": "UNKNOWN COMMAND"
    }


def handle_client(connection, address):
    print(f"Client connected: {address}", flush=True)

    connection.settimeout(10)

    try:
        with connection.makefile("r", encoding="utf-8") as reader:
            command = reader.readline(1024)

        if not command:
            return

        command = command.strip()
        print(f"Received command: {command}", flush=True)

        response = process_command(command)

        connection.sendall(
            (json.dumps(response, ensure_ascii=False) + "\n").encode("utf-8")
        )

        write_log(command, response.get("status", "SUCCESS"))

        print("Response sent successfully", flush=True)

    except (OSError, ValueError, UnicodeError) as error:
        print("Client error:", error, flush=True)
        write_log("ERROR", str(error))

    finally:
        print("Client disconnected", flush=True)


def main():
    os.makedirs("logs", exist_ok=True)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((HOST, PORT))
        server.listen(5)

        print("=== WEEK 12: TCP SERVER ===")
        print("System time:", datetime.now())
        print(f"Server listening on {HOST}:{PORT}", flush=True)
        print("Available commands: STATUS, FILES, USERS")
        print("Press Ctrl+C to stop")

        try:
            while True:
                connection, address = server.accept()

                with connection:
                    handle_client(connection, address)

        except KeyboardInterrupt:
            print("\nServer stopped")


if __name__ == "__main__":
    main()
