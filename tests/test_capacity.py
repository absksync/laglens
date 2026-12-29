import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import call, patch

from laglens import capacity as c


PHONE = "192.168.43.1"


def result(mbps, seconds=15):

    end = {
        "sum_received": {
            "bits_per_second": mbps * 1_000_000,
            "seconds": seconds,
        },
        "sum_sent": {
            "bits_per_second": 999_000_000,
            "retransmits": 0,
        },
    }

    return subprocess.CompletedProcess(
        [],
        0,
        json.dumps({"end": end}),
        "",
    )


class CapacityTests(unittest.TestCase):

    @patch.object(
        c.wifi,
        "collect",
        return_value={"channel": 149},
    )
    @patch.object(c.time, "sleep")
    @patch.object(c.subprocess, "run")
    def test_full_run(self, run, sleep, collect):

        run.side_effect = [
            result(x) for x in (795, 826, 870)
        ]

        with patch("builtins.print"):
            report = c.experiment(PHONE)

        self.assertEqual(
            report["calibration"]["median_mbps"],
            826,
        )

        self.assertEqual(
            sleep.call_args_list,
            [call(10), call(10)],
        )

        self.assertEqual(collect.call_count, 2)

        cmd = run.call_args.args[0]

        self.assertIn("-R", cmd)
        self.assertNotIn("-b", cmd)

        with TemporaryDirectory() as folder:

            data = c.save(
                report, Path(folder)
            ).read_text()

            self.assertNotIn(PHONE, data)

            self.assertEqual(
                len(json.loads(data)["trials"]),
                3,
            )

    @patch.object(c.subprocess, "run")
    def test_short_run(self, run):

        run.return_value = result(826, 4)

        with self.assertRaisesRegex(ValueError, "duration"):
            c.measure(PHONE, 15, 3)

    @patch.object(c.subprocess, "run")
    def test_server_error(self, run):

        run.return_value = subprocess.CompletedProcess(
            [],
            1,
            '{"error":"busy"}',
            "",
        )

        with self.assertRaisesRegex(ValueError, "busy"):
            c.measure(PHONE, 15, 3)

    @patch.object(c.subprocess, "run")
    def test_timeout(self, run):

        run.side_effect = subprocess.TimeoutExpired(
            "iperf3", 33
        )

        with self.assertRaisesRegex(ValueError, "timed out"):
            c.measure(PHONE, 15, 3)

    def test_invalid_settings(self):

        for options in (
            {"trials": 2},
            {"seconds": 0},
            {"omit": -1},
            {"gap": -1},
        ):

            with self.subTest(options=options):
                with self.assertRaises(ValueError):
                    c.experiment(PHONE, **options)
