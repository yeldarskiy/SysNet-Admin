
import os
import time
import shutil
import threading
import getpass
from datetime import datetime

LOG_FILE = "logs/thread_monitor.log"
ADMIN_LOG = "logs/admin.log"

log_lock = threading.Lock()


def get_memory():
    data = {}

    with open("/proc/meminfo", "r") as file:
        for line in file:
            key, value = line.split(":", 1)

            if key in ("MemTotal", "MemAvailable"):
                data[key] = int(value.strip().split()[0])

    total = data["MemTotal"]
    available = data["MemAvailable"]

    return round((total - available) / total * 100, 2)


def get_cpu():
    return round(os.getloadavg()[0], 2)


def get_disk():
    disk = shutil.disk_usage("/")
    return round(disk.used / disk.total * 100, 2)


def write_log(worker, message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    username = getpass.getuser()

    line = (
        f"{timestamp} | user={username} | "
        f"thread={worker} | result={message}\n"
    )

    with log_lock:
        with open(LOG_FILE, "a", encoding="utf-8") as file:
            file.write(line)

        with open(ADMIN_LOG, "a", encoding="utf-8") as file:
            file.write(line)

        print(line.strip(), flush=True)


def monitor_cpu():
    for i in range(5):
        cpu = get_cpu()
        write_log("CPU-Thread", f"CPU load={cpu}")
        time.sleep(1)


def monitor_memory():
    for i in range(5):
        ram = get_memory()
        disk = get_disk()
        write_log("Memory-Thread", f"RAM={ram}% DISK={disk}%")
        time.sleep(1)


def main():
    os.makedirs("logs", exist_ok=True)

    with open(LOG_FILE, "w", encoding="utf-8") as file:
        file.write("")

    print("=== WEEK 10: THREAD MONITOR ===")
    print("System time:", datetime.now())
    print("Main process PID:", os.getpid())
    print()

    start = time.perf_counter()

    thread1 = threading.Thread(
        target=monitor_cpu,
        name="CPU-Thread"
    )

    thread2 = threading.Thread(
        target=monitor_memory,
        name="Memory-Thread"
    )

    thread1.start()
    thread2.start()

    thread1.join()
    thread2.join()

    elapsed = time.perf_counter() - start

    print()
    print("Both threads completed successfully")
    print(f"Execution time: {elapsed:.3f} seconds")
    print("Log file:", LOG_FILE)


if __name__ == "__main__":
    main()

