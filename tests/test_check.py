"""
Automated unit tests for LagLens connectivity verification.
"""

import argparse
import io
import json
import subprocess
import unittest

from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from laglens.check import hotspot_ip, main, receiver_mbps


PHONE = "192.168.43.1"


def report(rate):
    """Generate a simulated iperf3 JSON report."""

    return json.dumps({
        "end": {
            "sum_sent": {
                "bits_per_second": 5_020_000
            },
            "sum_received": {
                "bits_per_second": rate
            },
        }
    })


class ReportTests(unittest.TestCase):

    def test_uses_receiver_in_decimal_mbps(self):

        self.assertAlmostEqual(
            receiver_mbps(report(5_030_000)),
            5.03
        )

    def test_accepts_private_addresses(self):

        for ip in ("10.1.2.3", "172.24.10.1", PHONE):

            self.assertEqual(
                hotspot_ip(ip),
                ip
            )

    def test_rejects_invalid_or_nonlocal_destinations(self):

        for ip in (
            "",
            "10.0.0.300",
            "127.0.0.1",
            "example.org",
            "203.0.113.1"
        ):

            with self.subTest(ip=ip):
                with self.assertRaises(
                    argparse.ArgumentTypeError
                ):
                    hotspot_ip(ip)

    def test_missing_or_malformed_report(self):

        for text in (
            "",
            "{",
            "null",
            "[]",
            "{}",
            '{"end":null}'
        ):

            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    receiver_mbps(text)

    def test_invalid_rate(self):

        for rate in (
            None,
            "fast",
            True,
            0,
            -5,
            float("nan"),
            float("inf")
        ):

            with self.subTest(rate=rate):
                with self.assertRaises(ValueError):
                    receiver_mbps(report(rate))

    def test_json_error_even_if_exit_status_is_zero(self):

        with self.assertRaisesRegex(ValueError, "busy"):
            receiver_mbps(
                '{"error":"server is busy"}'
            )


@patch("laglens.check.subprocess.run")
class CommandTests(unittest.TestCase):

    def test_download_command(self, run):

        run.return_value = subprocess.CompletedProcess(
            [],
            0,
            report(5_030_000),
            ""
        )

        with redirect_stdout(io.StringIO()) as out:

            self.assertEqual(
                main([PHONE]),
                0
            )

        self.assertIn(
            "5.03 Mbps received",
            out.getvalue()
        )

        run.assert_called_once_with(
            [
                "iperf3",
                "-4",
                "-c", PHONE,
                "-R",
                "-b", "5M",
                "-t", "5",
                "--connect-timeout", "3000",
                "-J"
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )

    def test_refused_connection(self, run):

        run.return_value = subprocess.CompletedProcess(
            [],
            1,
            '{"error":"refused"}',
            ""
        )

        with redirect_stderr(io.StringIO()) as err:

            self.assertEqual(
                main([PHONE]),
                1
            )

        self.assertIn(
            "refused",
            err.getvalue()
        )

    def test_stderr_failure(self, run):

        run.return_value = subprocess.CompletedProcess(
            [],
            1,
            "",
            "No route to host"
        )

        with redirect_stderr(io.StringIO()) as err:

            self.assertEqual(
                main([PHONE]),
                1
            )

        self.assertIn(
            "No route to host",
            err.getvalue()
        )

    def test_timeout(self, run):

        run.side_effect = subprocess.TimeoutExpired(
            "iperf3",
            15
        )

        with redirect_stderr(io.StringIO()) as err:

            self.assertEqual(
                main([PHONE]),
                1
            )

        self.assertIn(
            "Timed out",
            err.getvalue()
        )

    def test_missing_iperf3(self, run):

        run.side_effect = FileNotFoundError()

        with redirect_stderr(io.StringIO()) as err:

            self.assertEqual(
                main([PHONE]),
                1
            )

        self.assertIn(
            "brew install iperf3",
            err.getvalue()
        )


if __name__ == "__main__":
    unittest.main()