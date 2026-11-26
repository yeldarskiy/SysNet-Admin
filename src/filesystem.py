import os
import stat
import pwd
import grp
from datetime import datetime


def get_file_type(mode):
    if stat.S_ISDIR(mode):
        return "Directory"
    elif stat.S_ISREG(mode):
        return "File"
    elif stat.S_ISLNK(mode):
        return "Symbolic link"
    else:
        return "Other"


def scan_directory(directory):
    results = []

    for root, dirs, files in os.walk(directory):
        for name in dirs + files:
            path = os.path.join(root, name)

            try:
                file_stat = os.lstat(path)

                owner = pwd.getpwuid(file_stat.st_uid).pw_name
                group = grp.getgrgid(file_stat.st_gid).gr_name

                item = {
                    "path": path,
                    "type": get_file_type(file_stat.st_mode),
                    "size": file_stat.st_size,
                    "owner": owner,
                    "group": group,
                    "permissions": stat.filemode(file_stat.st_mode),
                    "modified": datetime.fromtimestamp(
                        file_stat.st_mtime
                    ).strftime("%Y-%m-%d %H:%M:%S")
                }

                results.append(item)

            except (OSError, KeyError) as error:
                print(f"Cannot access {path}: {error}")

    return results


def save_report(results, filename):
    with open(filename, "w", encoding="utf-8") as file:
        file.write("LINUX FILE SYSTEM REPORT\n")
        file.write("=" * 70 + "\n\n")

        for item in results:
            file.write(f"Path: {item['path']}\n")
            file.write(f"Type: {item['type']}\n")
            file.write(f"Size: {item['size']} bytes\n")
            file.write(f"Owner: {item['owner']}\n")
            file.write(f"Group: {item['group']}\n")
            file.write(f"Permissions: {item['permissions']}\n")
            file.write(f"Last modified: {item['modified']}\n")
            file.write("-" * 70 + "\n")


def main():
    directory = input("Enter directory path: ")

    if not os.path.isdir(directory):
        print("Error: Directory does not exist.")
        return

    results = scan_directory(directory)

    print("\nFILESYSTEM SCAN RESULTS")
    print("=" * 70)

    for item in results:
        print(
            f"{item['type']:12} "
            f"{item['size']:8} bytes "
            f"{item['permissions']:10} "
            f"{item['owner']:12} "
            f"{item['path']}"
        )

    os.makedirs("logs", exist_ok=True)
    save_report(results, "logs/filesystem_report.txt")

    print("\nReport saved to logs/filesystem_report.txt")
    print(f"Total objects: {len(results)}")


if __name__ == "__main__":
    main()
