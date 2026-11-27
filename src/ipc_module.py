
import os
import json
import time
import getpass
import multiprocessing
from datetime import datetime

LOG_FILE = "logs/ipc.log"
ADMIN_LOG = "logs/admin.log"


def write_log(action, result):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    username = getpass.getuser()

    message = (
        f"{timestamp} | user={username} | "
        f"action={action} | result={result}\n"
    )

    with open(LOG_FILE, "a", encoding="utf-8") as file:
        file.write(message)

    with open(ADMIN_LOG, "a", encoding="utf-8") as file:
        file.write(message)


def process_command(command):
    if command == "PING":
        return "PONG"

    if command == "STATUS":
        return {
            "status": "RUNNING",
            "pid": os.getpid(),
            "time": datetime.now().isoformat(timespec="seconds")
        }

    if command == "USER":
        return getpass.getuser()

    if command == "EXIT":
        return "GOODBYE"

    return "ERROR: UNKNOWN COMMAND"


def child_process(connection):
    print(f"Child process started: PID={os.getpid()}", flush=True)

    try:
        while True:
            if not connection.poll(10):
                break

            command = connection.recv()
            response = process_command(command)

            connection.send(response)
            write_log(command, json.dumps(response))

            if command == "EXIT":
                break

    except (EOFError, BrokenPipeError, OSError) as error:
        write_log("IPC_ERROR", str(error))

    finally:
        connection.close()


def main():
    os.makedirs("logs", exist_ok=True)

    with open(LOG_FILE, "w", encoding="utf-8") as file:
        file.write("")

    print("=== WEEK 11: INTERPROCESS COMMUNICATION ===")
    print("System time:", datetime.now())
    print("Parent process PID:", os.getpid())

    parent_connection, child_connection = multiprocessing.Pipe()

    process = multiprocessing.Process(
        target=child_process,
        args=(child_connection,)
    )

    process.start()
    child_connection.close()

    print("Child process PID:", process.pid)
    print()

    commands = ["PING", "STATUS", "USER", "INVALID", "EXIT"]

    try:
        for command in commands:
            print(f"Parent -> Child: {command}")

            parent_connection.send(command)

            if parent_connection.poll(5):
                response = parent_connection.recv()
                print(f"Child -> Parent: {response}")
            else:
                print("ERROR: RESPONSE TIMEOUT")
                break

            print()
            time.sleep(0.3)

    except (EOFError, BrokenPipeError, OSError) as error:
        print("IPC ERROR:", error)

    finally:
        parent_connection.close()

        process.join(timeout=5)

        if process.is_alive():
            process.terminate()
            process.join()

    print("Child exit code:", process.exitcode)
    print("IPC demonstration completed")
    print("Log file:", LOG_FILE)


if __name__ == "__main__":
    main()
