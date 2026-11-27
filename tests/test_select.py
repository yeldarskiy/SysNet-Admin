
import os
import sys
import time
import socket
import subprocess
import unittest

PORT = 5052


class TestSelectServer(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.server = subprocess.Popen(
            [sys.executable, "-u", "src/select_server.py", str(PORT)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE
        )

        for attempt in range(40):
            if cls.server.poll() is not None:
                raise RuntimeError("Server failed to start")

            try:
                with socket.create_connection(
                    ("127.0.0.1", PORT), timeout=0.2
                ):
                    break
            except OSError:
                time.sleep(0.1)
        else:
            cls.server.terminate()
            raise RuntimeError("Server startup timeout")

    @classmethod
    def tearDownClass(cls):
        cls.server.terminate()

        try:
            cls.server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            cls.server.kill()
            cls.server.wait()

        cls.server.stderr.close()

    def test_status(self):
        result = subprocess.run(
            [
                sys.executable,
                "src/multi_client.py",
                str(PORT)
            ],
            capture_output=True,
            text=True,
            timeout=15
        )

        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("MULTI-CLIENT TEST PASSED", result.stdout)
        self.assertIn("Completed clients: 4", result.stdout)

    def test_connection(self):
        with socket.create_connection(
            ("127.0.0.1", PORT), timeout=3
        ) as client:
            client.sendall(b"STATUS\n")
            response = client.recv(65536)

        self.assertIn(b"RUNNING", response)

    def test_invalid_command(self):
        with socket.create_connection(
            ("127.0.0.1", PORT), timeout=3
        ) as client:
            client.sendall(b"INVALID\n")
            response = client.recv(65536)

        self.assertIn(b"UNKNOWN COMMAND", response)

    def test_client_disconnect(self):
        client = socket.create_connection(
            ("127.0.0.1", PORT), timeout=3
        )
        client.close()

        with socket.create_connection(
            ("127.0.0.1", PORT), timeout=3
        ) as client:
            client.sendall(b"STATUS\n")
            response = client.recv(65536)

        self.assertIn(b"RUNNING", response)


if __name__ == "__main__":
    unittest.main()
