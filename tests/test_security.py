
import os
import sys
import stat
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.abspath("src"))

from security_audit import (
    get_user_info,
    get_local_users,
    get_file_permissions,
    audit_directory,
    get_sudo_status
)


class TestSecurityAudit(unittest.TestCase):

    def test_user_info(self):
        user = get_user_info()
        self.assertEqual(user["uid"], os.getuid())
        self.assertIn("username", user)

    def test_local_users(self):
        users = get_local_users()
        self.assertIsInstance(users, list)

    def test_sudo_status(self):
        result = get_sudo_status()
        self.assertIn("sudo_group_member", result)
        self.assertIn("passwordless_check_succeeded", result)

    def test_file_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.txt"
            path.write_text("test", encoding="utf-8")
            path.chmod(0o644)

            info = get_file_permissions(path)

            self.assertEqual(info["octal"], "0o644")
            self.assertFalse(info["world_writable"])

    def test_world_writable_detection(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "public.txt"
            path.write_text("test", encoding="utf-8")
            path.chmod(0o666)

            result = audit_directory(directory)

            self.assertEqual(result["warning_count"], 1)
            self.assertEqual(
                result["warnings"][0]["severity"],
                "HIGH"
            )

    def test_secure_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "private.txt"
            path.write_text("test", encoding="utf-8")
            path.chmod(0o600)

            result = audit_directory(directory)

            self.assertEqual(result["warning_count"], 0)
            self.assertEqual(result["error_count"], 0)

    def test_missing_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing"

            with self.assertRaises(NotADirectoryError):
                audit_directory(missing)


if __name__ == "__main__":
    unittest.main()
