
import os
import sys
import json
import time
import socket
import select
import getpass
from datetime import datetime

from tcp_server import process_command

HOST = "127.0.0.1"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5051
TIMEOUT = 5
MAX_REQUEST = 4096

clients = {}


def write_log(action, result):
    os.makedirs("logs", exist_ok=True)

    with open("logs/admin.log", "a", encoding="utf-8") as file:
        file.write(
            f"{datetime.now().isoformat(timespec='seconds')} | "
            f"user={getpass.getuser()} | "
            f"action={action} | result={result}\n"
        )


def disconnect(connection, reason):
    state = clients.pop(connection, None)

    if state is not None:
        print(
            f"DISCONNECTED {state['address']} | {reason}",
            flush=True
        )
        write_log("SELECT_DISCONNECT", reason)

    try:
        connection.close()
    except OSError:
        pass


def main():
    os.makedirs("logs", exist_ok=True)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((HOST, PORT))
        server.listen(20)
        server.setblocking(False)

        print("=== WEEK 14: SELECT TCP SERVER ===")
        print("System time:", datetime.now())
        print(f"Server listening on {HOST}:{PORT}")
        print("Maximum idle time:", TIMEOUT, "seconds")
        print("Press Ctrl+C to stop", flush=True)

        write_log("SELECT_START", f"port={PORT}")

        try:
            while True:
                now = time.monotonic()

                for connection, state in list(clients.items()):
                    if now - state["last_activity"] > TIMEOUT:
                        disconnect(connection, "TIMEOUT")

                readers = [server] + list(clients)
                writers = [
                    connection
                    for connection, state in clients.items()
                    if state["output"]
                ]

                readable, writable, exceptional = select.select(
                    readers,
                    writers,
                    list(clients),
                    0.2
                )

                for connection in readable:
                    if connection is server:
                        while True:
                            try:
                                client, address = server.accept()
                            except BlockingIOError:
                                break

                            client.setblocking(False)

                            clients[client] = {
                                "address": address,
                                "input": b"",
                                "output": b"",
                                "last_activity": time.monotonic(),
                                "done": False
                            }

                            print(
                                f"CONNECTED {address} | "
                                f"active={len(clients)}",
                                flush=True
                            )
                            write_log(
                                "SELECT_CONNECT",
                                f"active={len(clients)}"
                            )

                    elif connection in clients:
                        try:
                            data = connection.recv(4096)
                        except (OSError, ConnectionError):
                            disconnect(connection, "READ_ERROR")
                            continue

                        if not data:
                            disconnect(connection, "CLIENT_CLOSED")
                            continue

                        state = clients[connection]
                        state["last_activity"] = time.monotonic()
                        state["input"] += data

                        if len(state["input"]) > MAX_REQUEST:
                            disconnect(connection, "REQUEST_TOO_LARGE")
                            continue

                        if b"\n" not in state["input"]:
                            continue

                        raw_command = state["input"].split(b"\n", 1)[0]

                        try:
                            command = raw_command.decode("utf-8").strip()
                            response = process_command(command)
                        except (UnicodeError, OSError) as error:
                            response = {
                                "status": "ERROR",
                                "message": str(error)
                            }
                            command = "INVALID_ENCODING"

                        state["output"] = (
                            json.dumps(response, ensure_ascii=False) + "\n"
                        ).encode("utf-8")

                        state["done"] = True

                        print(
                            f"REQUEST {state['address']} | {command}",
                            flush=True
                        )

                        write_log(
                            "SELECT_REQUEST",
                            f"{command} -> {response.get('status', 'SUCCESS')}"
                        )

                for connection in writable:
                    if connection not in clients:
                        continue

                    state = clients[connection]

                    try:
                        sent = connection.send(state["output"])
                        state["output"] = state["output"][sent:]
                        state["last_activity"] = time.monotonic()
                    except (OSError, ConnectionError):
                        disconnect(connection, "WRITE_ERROR")
                        continue

                    if not state["output"] and state["done"]:
                        disconnect(connection, "COMPLETED")

                for connection in exceptional:
                    if connection in clients:
                        disconnect(connection, "SOCKET_ERROR")

        except KeyboardInterrupt:
            print("\nServer stopped", flush=True)

        finally:
            for connection in list(clients):
                disconnect(connection, "SERVER_SHUTDOWN")

            write_log("SELECT_STOP", "SUCCESS")


if __name__ == "__main__":
    main()
