
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath("src"))

from network_diagnostic import (
    prefix_to_mask,
    get_interfaces,
    get_gateway,
    get_listening_ports,
    get_network_layers,
    check_tcp_port
)


class TestNetworkDiagnostic(unittest.TestCase):

    def test_mask_24(self):
        self.assertEqual(prefix_to_mask(24), "255.255.255.0")

    def test_mask_16(self):
        self.assertEqual(prefix_to_mask(16), "255.255.0.0")

    def test_mask_32(self):
        self.assertEqual(prefix_to_mask(32), "255.255.255.255")

    def test_invalid_prefix(self):
        self.assertIsNone(prefix_to_mask(33))

    def test_interfaces(self):
        result = get_interfaces()
        self.assertIsInstance(result, (list, dict))

    def test_gateway(self):
        result = get_gateway()
        self.assertIsInstance(result, dict)

    def test_ports(self):
        result = get_listening_ports()
        self.assertIsInstance(result, (list, dict))

    def test_layers(self):
        result = get_network_layers()
        self.assertEqual(len(result), 7)

    def test_tcp_status(self):
        result = check_tcp_port()
        self.assertIn(result, ("OPEN", "CLOSED_OR_UNREACHABLE"))


if __name__ == "__main__":
    unittest.main()
