"""Read one Wi-Fi snapshot on macOS for a LagLens experiment."""

import argparse
from datetime import datetime
import json
import math
from pathlib import Path
import subprocess
import sys

HELPER = Path(__file__).with_name("wifi_snapshot.swift")


class WifiError(RuntimeError):
    """The Mac could not provide a usable Wi-Fi snapshot."""


def _number(value):
    return type(value) is int or (
        type(value) is float and math.isfinite(value)
    )


def parse_snapshot(raw):
    """Validate measurements and calculate SNR."""

    try:
        data = json.loads(raw)
    except (ValueError, TypeError) as exc:
        raise WifiError("Invalid JSON from the Wi-Fi helper.") from exc

    if not isinstance(data, dict):
        raise WifiError("Expected a Wi-Fi snapshot object.")

    timestamp = data.get("captured_at_utc")

    try:
        datetime.strptime(timestamp, "%Y-%m-%dT%H:%M:%SZ")
    except (ValueError, TypeError) as exc:
        raise WifiError("Missing or invalid UTC capture time.") from exc

    def dbm(key):
        value = data.get(key)

        # Zero can indicate an unavailable measurement.
        return value if type(value) is int and -127 <= value < 0 else None

    rssi = dbm("rssi_dbm")
    noise = dbm("noise_dbm")

    snr = (
        rssi - noise
        if rssi is not None and noise is not None
        else None
    )

    rate = data.get("tx_rate_mbps")
    channel = data.get("channel")
    band = data.get("band_ghz")
    width = data.get("width_mhz")
    phy = data.get("phy")
    name = data.get("interface")

    result = {
        "captured_at_utc": timestamp,
        "interface": name if isinstance(name, str) and name else None,
        "rssi_dbm": rssi,
        "noise_dbm": noise,
        "snr_db": snr,
        "tx_rate_mbps": rate if _number(rate) and 0 < rate < math.inf else None,
        "channel": channel if type(channel) is int and channel > 0 else None,
        "band_ghz": band if band in (2.4, 5, 6) else None,
        "width_mhz": width if width in (20, 40, 80, 160, 320) else None,
        "phy": phy if isinstance(phy, str) and phy.startswith("802.11") else None,
    }

    if all(
        result[key] is None
        for key in ("rssi_dbm", "tx_rate_mbps", "channel", "phy")
    ):
        raise WifiError(
            "No usable Wi-Fi link measurements. Check the hotspot."
        )

    return result


def collect():
    """Collect a Wi-Fi snapshot using the native Swift helper."""

    if sys.platform != "darwin":
        raise WifiError(
            "Live Wi-Fi collection requires macOS and CoreWLAN."
        )

    if not HELPER.is_file():
        raise WifiError(f"Missing Swift helper at {HELPER}")

    try:
        run = subprocess.run(
            ["xcrun", "swift", str(HELPER)],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )

    except FileNotFoundError as exc:
        raise WifiError(
            "xcrun is missing. Check the Apple Command Line Tools."
        ) from exc

    except subprocess.TimeoutExpired as exc:
        raise WifiError(
            "Wi-Fi collection timed out after 30 seconds."
        ) from exc

    except OSError as exc:
        raise WifiError(
            f"Could not start the Wi-Fi helper: {exc}"
        ) from exc

    if run.returncode:
        raise WifiError(
            run.stderr.strip() or "The Wi-Fi helper failed."
        )

    return parse_snapshot(run.stdout)


def display(snapshot):
    """Display measurements in a readable format."""

    fields = [
        ("captured_at_utc", "Captured", ""),
        ("interface", "Interface", ""),
        ("rssi_dbm", "RSSI", " dBm"),
        ("noise_dbm", "Noise", " dBm"),
        ("snr_db", "SNR", " dB"),
        ("tx_rate_mbps", "Mac Tx rate", " Mbps"),
        ("channel", "Channel", ""),
        ("band_ghz", "Band", " GHz"),
        ("width_mhz", "Width", " MHz"),
        ("phy", "PHY mode", ""),
    ]

    for key, label, unit in fields:

        value = snapshot[key]

        text = (
            "Unavailable"
            if value is None
            else f"{value}{unit}"
        )

        print(f"{label:12} {text}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--json",
        action="store_true",
        help="print a JSON snapshot",
    )

    args = parser.parse_args()

    try:
        snapshot = collect()

    except WifiError as exc:
        parser.exit(1, f"Wi-Fi check failed: {exc}\n")

    if args.json:
        print(json.dumps(snapshot, indent=2, allow_nan=False))
    else:
        display(snapshot)


if __name__ == "__main__":
    main()
