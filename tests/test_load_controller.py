import json
import subprocess
import unittest
from unittest.mock import patch

from laglens import load


PHONE = "192.168.43.1"


class ControllerTests(unittest.TestCase):

    def setUp(self):

        self.clock = self.enterContext(
            patch.object(load, "time")
        )

        self.clock.monotonic.side_effect = [
            0, 5.005, 35.803, 45.09
        ]

        self.udp = self.enterContext(
            patch.object(load, "measure")
        )

        self.launch = self.enterContext(
            patch.object(load.subprocess, "Popen")
        )

        self.proc = self.launch.return_value

        self.proc.poll.return_value = None

    def test_success(self):

        self.proc.poll.side_effect = [None, 0]
        self.proc.returncode = 0

        self.proc.communicate.return_value = (None, "")

        self.udp.return_value = dict.fromkeys(
            range(600), 9.172
        )

        def write_report(phone, count):

            out = self.launch.call_args.kwargs["stdout"]

            rate = {
                "bits_per_second": 404966581
            }

            json.dump({
                "end": {
                    "sum_received": {
                        **rate,
                        "seconds": 45.004
                    }
                },
                "intervals": [
                    {"sum": rate}
                ] * 45,
            }, out)

            return self.udp.return_value

        self.udp.side_effect = write_report

        probes, tcp = load.loaded(PHONE, 405)

        self.udp.assert_called_once_with(PHONE, 600)

        self.assertEqual(len(probes), 600)

        self.assertAlmostEqual(
            tcp["received_mbps"],
            404.966581
        )

        self.assertEqual(
            len(tcp["interval_mbps"]),
            45
        )

        cmd = self.launch.call_args.args[0]

        self.assertIn("-R", cmd)

        self.assertEqual(
            cmd[cmd.index("-b") + 1],
            "405000000"
        )

        self.proc.kill.assert_not_called()

    def test_udp_failure_stops_tcp(self):

        self.udp.side_effect = OSError("UDP failed")

        with self.assertRaises(OSError):
            load.loaded(PHONE, 405)

        self.proc.kill.assert_called_once()
        self.proc.wait.assert_called_once()

    def test_timeout_stops_tcp(self):

        self.proc.communicate.side_effect = (
            subprocess.TimeoutExpired("iperf3", 20)
        )

        with self.assertRaises(subprocess.TimeoutExpired):
            load.loaded(PHONE, 405)

        self.proc.kill.assert_called_once()
        self.proc.wait.assert_called_once()


if __name__ == "__main__":
    unittest.main()
