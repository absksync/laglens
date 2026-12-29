"""Validate TCP and UDP measurement window synchronization."""

import unittest

from laglens.load import check_window


class WindowTests(unittest.TestCase):

    def test_overlap(self):
        """Accept UDP measurements contained within TCP traffic."""

        check_window(45.01, 45.3, 5.0, 35.2)

    def test_slow_start(self):
        """Reject measurements when TCP may have started too late."""

        with self.assertRaises(ValueError):
            check_window(45, 51, 5, 35)

    def test_late_probes(self):
        """Reject UDP probes extending beyond the TCP window."""

        with self.assertRaises(ValueError):
            check_window(45, 47, 15, 46)

    def test_truncated_tcp(self):
        """Reject unexpectedly short TCP measurements."""

        with self.assertRaises(ValueError):
            check_window(37, 38, 5, 35)


if __name__ == "__main__":
    unittest.main()
