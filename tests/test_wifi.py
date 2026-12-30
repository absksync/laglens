"""Offline tests for the Wi-Fi collector."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import subprocess
import unittest
from unittest.mock import patch

from laglens import wifi


# Measurements from the MacBook hotspot diagnostic.
# Timestamp is a test fixture.

SAMPLE = {
    "captured_at_utc": "2026-12-29T00:00:00Z",
    "interface": "en0",
    "rssi_dbm": -38,
    "noise_dbm": -93,
    "tx_rate_mbps": 1200.0,
    "channel": 149,
    "band_ghz": 5,
    "width_mhz": 80,
    "phy": "802.11ax",
}


def snapshot(**changes):
    return wifi.parse_snapshot(json.dumps({**SAMPLE, **changes}))


class SnapshotTests(unittest.TestCase):

    def test_macbook_sample(self):
        self.assertEqual(snapshot(), {**SAMPLE, "snr_db": 55})

    def test_snr_is_calculated(self):
        result = snapshot(
            rssi_dbm=-66,
            noise_dbm=-90,
            snr_db=99,
        )

        self.assertEqual(result["snr_db"], 24)

    def test_unavailable_signal_or_noise(self):

        for key in ("noise_dbm", "rssi_dbm"):
            for value in (None, 0, True, -999, "missing"):

                with self.subTest(key=key, value=value):
                    row = snapshot(**{key: value})

                    self.assertIsNone(row[key])
                    self.assertIsNone(row["snr_db"])

    def test_partial_snapshot(self):

        row = wifi.parse_snapshot(json.dumps({
            "captured_at_utc": SAMPLE["captured_at_utc"],
            "channel": 149,
        }))

        self.assertEqual(row["channel"], 149)
        self.assertIsNone(row["phy"])
        self.assertIsNone(row["band_ghz"])
        self.assertIsNone(row["snr_db"])

    def test_unavailable_tx(self):

        for rate in (0, -1, float("nan"), float("inf"), True, "fast"):
            self.assertIsNone(
                snapshot(tx_rate_mbps=rate)["tx_rate_mbps"]
            )

    def test_identifiers_excluded(self):

        row = snapshot(
            ssid="private",
            bssid="private",
            ip="private",
        )

        self.assertEqual(set(row), set(SAMPLE) | {"snr_db"})

    def test_bad_output(self):

        for raw in (
            "",
            "bad",
            "[]",
            "null",
            "{}",
            '{"captured_at_utc":"bad"}',
        ):

            with self.subTest(raw=raw):
                with self.assertRaises(wifi.WifiError):
                    wifi.parse_snapshot(raw)

    def test_no_usable_link(self):

        with self.assertRaisesRegex(wifi.WifiError, "No usable"):
            snapshot(
                channel=0,
                rssi_dbm=0,
                tx_rate_mbps=0,
                phy=None,
            )

    def test_text_shows_unavailable(self):

        output = StringIO()

        with redirect_stdout(output):
            wifi.display(snapshot(noise_dbm=0))

        self.assertEqual(output.getvalue().count("Unavailable"), 2)
        self.assertIn("1200.0 Mbps", output.getvalue())


@patch.object(wifi.sys, "platform", "darwin")
@patch.object(wifi.subprocess, "run")
class HelperTests(unittest.TestCase):

    def test_json_command(self, run):

        run.return_value = subprocess.CompletedProcess(
            [], 0, json.dumps(SAMPLE), ""
        )

        output = StringIO()

        with patch.object(wifi.sys, "argv", ["wifi", "--json"]):
            with redirect_stdout(output):
                wifi.main()

        self.assertEqual(
            json.loads(output.getvalue()),
            snapshot(),
        )

        self.assertEqual(
            run.call_args.args[0],
            ["xcrun", "swift", str(wifi.HELPER)],
        )

        self.assertEqual(run.call_args.kwargs["timeout"], 30)

    def test_wifi_off(self, run):

        run.return_value = subprocess.CompletedProcess(
            [], 1, "", "Wi-Fi is off."
        )

        error = StringIO()

        with patch.object(wifi.sys, "argv", ["wifi"]):
            with redirect_stderr(error):
                with self.assertRaises(SystemExit) as exc:
                    wifi.main()

        self.assertEqual(exc.exception.code, 1)
        self.assertIn("Wi-Fi is off", error.getvalue())

    def test_missing_tools(self, run):

        run.side_effect = FileNotFoundError()

        with self.assertRaisesRegex(wifi.WifiError, "xcrun"):
            wifi.collect()

    def test_timeout(self, run):

        run.side_effect = subprocess.TimeoutExpired("swift", 30)

        with self.assertRaisesRegex(wifi.WifiError, "timed out"):
            wifi.collect()

    def test_unsupported_system(self, run):

        with patch.object(wifi.sys, "platform", "linux"):
            with self.assertRaisesRegex(wifi.WifiError, "macOS"):
                wifi.collect()

        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
