
import os
import csv
import time
import shutil
from datetime import datetime


DATA_DIR = "test_data/io"
LOG_DIR = "logs"

FILE_SIZE_MB = 8
CHUNK_SIZE = 4096


def get_system_info():
    with open("/proc/meminfo", "r") as file:
        memory = {}

        for line in file:
            parts = line.split()

            if parts[0] in ("MemTotal:", "MemAvailable:"):
                memory[parts[0]] = int(parts[1])

    disk = shutil.disk_usage("/")

    return {
        "timestamp": datetime.now().isoformat(),
        "cpu_load": os.getloadavg()[0],
        "ram_total_mb": memory["MemTotal:"] / 1024,
        "ram_available_mb": memory["MemAvailable:"] / 1024,
        "disk_total_mb": disk.total / (1024 * 1024),
        "disk_free_mb": disk.free / (1024 * 1024)
    }


def write_test(filename, buffered, data):
    start = time.perf_counter()

    if buffered:
        file = open(filename, "wb")
    else:
        file = open(filename, "wb", buffering=0)

    with file:
        for position in range(0, len(data), CHUNK_SIZE):
            chunk = data[position:position + CHUNK_SIZE]
            file.write(chunk)

        if buffered:
            file.flush()

        os.fsync(file.fileno())

    return time.perf_counter() - start


def read_test(filename, buffered):
    start = time.perf_counter()
    total_bytes = 0

    if buffered:
        file = open(filename, "rb")
    else:
        file = open(filename, "rb", buffering=0)

    with file:
        while True:
            chunk = file.read(CHUNK_SIZE)

            if not chunk:
                break

            total_bytes += len(chunk)

    elapsed = time.perf_counter() - start

    return elapsed, total_bytes


def test_file_modes(filename):
    with open(filename, "w") as file:
        file.write("Initial content\n")

    with open(filename, "r") as file:
        content = file.read()

    with open(filename, "a") as file:
        file.write("Appended content\n")

    print("\nFILE MODES TEST")
    print("Read result:", content.strip())

    with open(filename, "r") as file:
        print("Final content:", repr(file.read()))


def save_csv(filename, rows, columns):
    with open(filename, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(LOG_DIR, exist_ok=True)

    test_file = os.path.join(DATA_DIR, "mode_test.txt")
    test_file_modes(test_file)

    data = b"A" * (FILE_SIZE_MB * 1024 * 1024)

    results = []

    for mode in ("buffered", "unbuffered"):
        buffered = mode == "buffered"

        filename = os.path.join(DATA_DIR, f"{mode}.dat")

        write_time = write_test(filename, buffered, data)
        read_time, bytes_read = read_test(filename, buffered)

        results.append({
            "mode": mode,
            "write_time_sec": round(write_time, 6),
            "read_time_sec": round(read_time, 6),
            "bytes_written": len(data),
            "bytes_read": bytes_read
        })

        print(f"\n{mode.upper()} I/O")
        print(f"Write time: {write_time:.6f} seconds")
        print(f"Read time: {read_time:.6f} seconds")
        print(f"Bytes read: {bytes_read}")

    result_columns = [
        "mode", "write_time_sec", "read_time_sec",
        "bytes_written", "bytes_read"
    ]

    save_csv(
        os.path.join(LOG_DIR, "io_benchmark.csv"),
        results,
        result_columns
    )

    system_info = get_system_info()

    save_csv(
        os.path.join(LOG_DIR, "system_monitor.csv"),
        [system_info],
        list(system_info.keys())
    )

    print("\nSYSTEM MONITORING")
    for key, value in system_info.items():
        print(f"{key}: {value}")

    print("\nResults saved:")
    print("logs/io_benchmark.csv")
    print("logs/system_monitor.csv")


if __name__ == "__main__":
    main()
