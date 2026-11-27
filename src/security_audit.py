
import os
import sys
import json
import stat
import pwd
import grp
import getpass
import subprocess
from pathlib import Path
from datetime import datetime

REPORT_FILE = "logs/security_report.json"
ADMIN_LOG = "logs/admin.log"


def run_command(command):
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=10
        )

        return {
            "returncode": result.returncode,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip()
        }

    except (OSError, subprocess.TimeoutExpired) as error:
        return {
            "returncode": -1,
            "stdout": "",
            "stderr": str(error)
        }


def get_user_info():
    username = getpass.getuser()
    user = pwd.getpwuid(os.getuid())

    groups = [
        grp.getgrgid(group_id).gr_name
        for group_id in os.getgroups()
    ]

    return {
        "username": username,
        "uid": os.getuid(),
        "gid": os.getgid(),
        "home": user.pw_dir,
        "shell": user.pw_shell,
        "groups": sorted(set(groups))
    }


def get_local_users():
    users = []

    for user in pwd.getpwall():
        if 1000 <= user.pw_uid < 65534:
            users.append({
                "username": user.pw_name,
                "uid": user.pw_uid,
                "home": user.pw_dir,
                "shell": user.pw_shell
            })

    return users


def get_sudo_status():
    user = get_user_info()
    group_names = set(user["groups"])

    result = run_command(["sudo", "-n", "-l"])

    return {
        "sudo_group_member": "sudo" in group_names,
        "passwordless_check_succeeded": result["returncode"] == 0,
        "note": (
            "A failed noninteractive check does not prove "
            "that sudo access is unavailable"
        )
    }


def get_file_permissions(path):
    info = os.lstat(path)
    mode = stat.S_IMODE(info.st_mode)

    try:
        owner = pwd.getpwuid(info.st_uid).pw_name
    except KeyError:
        owner = str(info.st_uid)

    try:
        group = grp.getgrgid(info.st_gid).gr_name
    except KeyError:
        group = str(info.st_gid)

    return {
        "path": str(path),
        "type": (
            "symlink" if stat.S_ISLNK(info.st_mode)
            else "directory" if stat.S_ISDIR(info.st_mode)
            else "file"
        ),
        "owner": owner,
        "group": group,
        "octal": oct(mode),
        "symbolic": stat.filemode(info.st_mode),
        "world_writable": bool(mode & stat.S_IWOTH),
        "group_writable": bool(mode & stat.S_IWGRP),
        "setuid": bool(mode & stat.S_ISUID),
        "setgid": bool(mode & stat.S_ISGID)
    }


def audit_directory(directory):
    root = Path(directory).resolve()

    if not root.is_dir():
        raise NotADirectoryError(str(root))

    scanned = []
    warnings = []
    errors = []

    for current_root, directory_names, file_names in os.walk(
        root,
        followlinks=False
    ):
        for name in directory_names + file_names:
            path = Path(current_root) / name

            try:
                info = get_file_permissions(path)
                scanned.append(info)

                if info["type"] == "symlink":
                    continue

                if info["world_writable"]:
                    warning = {
                        "path": str(path),
                        "severity": "HIGH",
                        "issue": "World-writable permissions"
                    }
                    warnings.append(warning)

                if info["setuid"] or info["setgid"]:
                    warning = {
                        "path": str(path),
                        "severity": "REVIEW",
                        "issue": "Special permission bit"
                    }
                    warnings.append(warning)

            except (OSError, PermissionError) as error:
                errors.append({
                    "path": str(path),
                    "error": str(error)
                })

    return {
        "directory": str(root),
        "scanned_count": len(scanned),
        "warning_count": len(warnings),
        "error_count": len(errors),
        "warnings": warnings,
        "errors": errors,
        "files": scanned
    }


def write_log(result):
    os.makedirs("logs", exist_ok=True)

    with open(ADMIN_LOG, "a", encoding="utf-8") as file:
        file.write(
            f"{datetime.now().isoformat(timespec='seconds')} | "
            f"user={getpass.getuser()} | "
            f"action=SECURITY_AUDIT | result={result}\n"
        )


def main():
    os.makedirs("logs", exist_ok=True)

    directory = sys.argv[1] if len(sys.argv) > 1 else "."

    print("=== WEEK 15: LINUX SECURITY AUDIT ===")
    print("System time:", datetime.now())
    print("Target directory:", os.path.abspath(directory))

    try:
        user = get_user_info()
        users = get_local_users()
        sudo = get_sudo_status()
        audit = audit_directory(directory)

        report = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "current_user": user,
            "local_users": users,
            "sudo": sudo,
            "file_audit": audit
        }

        with open(REPORT_FILE, "w", encoding="utf-8") as file:
            json.dump(report, file, indent=2, ensure_ascii=False)

        print("\nCURRENT USER")
        print(json.dumps(user, indent=2))

        print("\nLOCAL USERS")
        print(json.dumps(users, indent=2))

        print("\nSUDO STATUS")
        print(json.dumps(sudo, indent=2))

        print("\nFILE PERMISSION AUDIT")
        print("Scanned:", audit["scanned_count"])
        print("Warnings:", audit["warning_count"])
        print("Errors:", audit["error_count"])

        for warning in audit["warnings"][:20]:
            print(
                f'{warning["severity"]} | '
                f'{warning["issue"]} | '
                f'{warning["path"]}'
            )

        for error in audit["errors"][:10]:
            print(
                f'ACCESS ERROR | {error["path"]} | '
                f'{error["error"]}'
            )

        print("\nReport saved:", REPORT_FILE)
        write_log("SUCCESS")

    except (OSError, ValueError) as error:
        print("AUDIT ERROR:", error)
        write_log(f"ERROR: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
