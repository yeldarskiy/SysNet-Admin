
import os
import re
import json
import socket
import shutil
import getpass
import subprocess
from datetime import datetime

LOG_FILE = "logs/admin.log"
REPORT_FILE = "logs/network_diagnostic.json"


def run_command(command):
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=10,
            check=False
        )

        return result.stdout.strip(), result.stderr.strip()

    except (OSError, subprocess.TimeoutExpired) as error:
        return "", str(error)


def get_interfaces():
    output, error = run_command(["ip", "-j", "addr", "show"])

    if not output:
        return {"error": error or "Unable to read interfaces"}

    interfaces = []

    try:
        data = json.loads(output)
    except json.JSONDecodeError:
        return {"error": "Invalid interface data"}

    for interface in data:
        addresses = []

        for address in interface.get("addr_info", []):
            if address.get("family") == "inet":
                prefix = address.get("prefixlen")

                addresses.append({
                    "ip": address.get("local"),
                    "prefix": prefix,
                    "mask": prefix_to_mask(prefix)
                })

        interfaces.append({
            "name": interface.get("ifname"),
            "state": interface.get("operstate"),
            "mac": interface.get("address"),
            "ipv4": addresses
        })

    return interfaces


def prefix_to_mask(prefix):
    if not isinstance(prefix, int) or not 0 <= prefix <= 32:
        return None

    value = (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF

    return socket.inet_ntoa(value.to_bytes(4, "big"))


def get_gateway():
    output, error = run_command(
        ["ip", "-j", "route", "show", "default"]
    )

    if not output:
        return {"gateway": None, "error": error or "No default route"}

    try:
        routes = json.loads(output)
    except json.JSONDecodeError:
        return {"gateway": None, "error": "Invalid route data"}

    if not routes:
        return {"gateway": None, "error": "No default route"}

    return {
        "gateway": routes[0].get("gateway"),
        "interface": routes[0].get("dev")
    }


def get_listening_ports():
    output, error = run_command(["ss", "-ltn"])

    if not output:
        return {"error": error or "No listening sockets found"}

    ports = set()

    for line in output.splitlines()[1:]:
        parts = line.split()

        if len(parts) < 4:
            continue

        local_address = parts[3]
        match = re.search(r":(\d+)$", local_address)

        if match:
            ports.add(int(match.group(1)))

    return sorted(ports)


def check_tcp_port(host="127.0.0.1", port=5050):
    try:
        with socket.create_connection((host, port), timeout=2):
            return "OPEN"
    except (OSError, TimeoutError):
        return "CLOSED_OR_UNREACHABLE"


def get_network_layers():
    return [
        {
            "osi": "7 - Application",
            "tcp_ip": "Application",
            "example": "STATUS, FILES, USERS, JSON"
        },
        {
            "osi": "6 - Presentation",
            "tcp_ip": "Application",
            "example": "UTF-8, JSON encoding"
        },
        {
            "osi": "5 - Session",
            "tcp_ip": "Application",
            "example": "TCP connection handling"
        },
        {
            "osi": "4 - Transport",
            "tcp_ip": "Transport",
            "example": "TCP port 5050"
        },
        {
            "osi": "3 - Network",
            "tcp_ip": "Internet",
            "example": "IPv4, routing"
        },
        {
            "osi": "2 - Data Link",
            "tcp_ip": "Network Access",
            "example": "Network interface"
        },
        {
            "osi": "1 - Physical",
            "tcp_ip": "Network Access",
            "example": "Virtual network adapter"
        }
    ]


def write_log(result):
    os.makedirs("logs", exist_ok=True)

    with open(LOG_FILE, "a", encoding="utf-8") as file:
        file.write(
            f"{datetime.now().isoformat(timespec='seconds')} | "
            f"user={getpass.getuser()} | "
            f"action=NETWORK_DIAGNOSTIC | result={result}\n"
        )


def main():
    os.makedirs("logs", exist_ok=True)

    interfaces = get_interfaces()
    gateway = get_gateway()
    ports = get_listening_ports()
    tcp_status = check_tcp_port()

    report = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "hostname": socket.gethostname(),
        "interfaces": interfaces,
        "default_gateway": gateway,
        "listening_tcp_ports": ports,
        "sysnet_tcp_5050": tcp_status,
        "osi_tcp_ip_layers": get_network_layers()
    }

    with open(REPORT_FILE, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    print("=== WEEK 13: NETWORK DIAGNOSTICS ===")
    print("System time:", report["timestamp"])
    print("Hostname:", report["hostname"])

    print("\nNETWORK INTERFACES")
    print(json.dumps(interfaces, indent=2))

    print("\nDEFAULT GATEWAY")
    print(json.dumps(gateway, indent=2))

    print("\nLISTENING TCP PORTS")
    print(ports)

    print("\nSYSNET TCP SERVER")
    print(f"127.0.0.1:5050 = {tcp_status}")

    print("\nOSI / TCP-IP LAYERS")

    for layer in get_network_layers():
        print(
            f'{layer["osi"]} | '
            f'{layer["tcp_ip"]} | '
            f'{layer["example"]}'
        )

    print("\nReport saved:", REPORT_FILE)

    write_log("SUCCESS")


if __name__ == "__main__":
    main()
