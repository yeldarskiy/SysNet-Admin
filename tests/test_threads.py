
import os
import unittest
import subprocess


class TestThreadMonitor(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.result = subprocess.run(
            ["python3", "src/thread_monitor.py"],
            capture_output=True,
            text=True,
            timeout=20
        )

    def test_program_success(self):
        self.assertEqual(self.result.returncode, 0)

    def test_threads_completed(self):
        self.assertIn(
            "Both threads completed successfully",
            self.result.stdout
        )

    def test_log_exists(self):
        self.assertTrue(
            os.path.isfile("logs/thread_monitor.log")
        )

    def test_log_entries(self):
        with open("logs/thread_monitor.log", encoding="utf-8") as file:
            lines = file.readlines()

        self.assertEqual(len(lines), 10)

        self.assertEqual(
            sum("CPU-Thread" in line for line in lines),
            5
        )

        self.assertEqual(
            sum("Memory-Thread" in line for line in lines),
            5
        )


if __name__ == "__main__":
    unittest.main()
