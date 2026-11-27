
import os
import sys
import json
import unittest

sys.path.insert(0, os.path.abspath("src"))

from tcp_server import process_command


class TestTCP(unittest.TestCase):

    def test_status(self):
        response = process_command("STATUS")
        self.assertEqual(response["status"], "RUNNING")
        self.assertIn("server_pid", response)
        self.assertIn("timestamp", response)

    def test_files(self):
        response = process_command("FILES")
        self.assertEqual(response["command"], "FILES")
        self.assertIsInstance(response["files"], list)
        self.assertEqual(response["count"], len(response["files"]))

    def test_users(self):
        response = process_command("USERS")
        self.assertEqual(response["command"], "USERS")
        self.assertIn("current_user", response)

    def test_invalid(self):
        response = process_command("INVALID")
        self.assertEqual(response["status"], "ERROR")

    def test_json_response(self):
        response = process_command("STATUS")
        encoded = json.dumps(response)
        decoded = json.loads(encoded)
        self.assertEqual(decoded["command"], "STATUS")


if __name__ == "__main__":
    unittest.main()
