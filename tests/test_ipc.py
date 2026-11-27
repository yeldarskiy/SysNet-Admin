
import os
import unittest
import subprocess
import sys

sys.path.insert(0, os.path.abspath("src"))

from ipc_module import process_command


class TestIPC(unittest.TestCase):

    def test_ping(self):
        self.assertEqual(process_command("PING"), "PONG")

    def test_status(self):
        result = process_command("STATUS")
        self.assertEqual(result["status"], "RUNNING")
        self.assertIn("pid", result)
        self.assertIn("time", result)

    def test_user(self):
        self.assertTrue(process_command("USER"))

    def test_invalid_command(self):
        self.assertEqual(
            process_command("INVALID"),
            "ERROR: UNKNOWN COMMAND"
        )

    def test_exit(self):
        self.assertEqual(process_command("EXIT"), "GOODBYE")

    def test_process_communication(self):
        result = subprocess.run(
            [sys.executable, "src/ipc_module.py"],
            capture_output=True,
            text=True,
            timeout=20
        )

        self.assertEqual(result.returncode, 0)
        self.assertIn("Parent -> Child: PING", result.stdout)
        self.assertIn("Child -> Parent: PONG", result.stdout)
        self.assertIn("IPC demonstration completed", result.stdout)


if __name__ == "__main__":
    unittest.main()
