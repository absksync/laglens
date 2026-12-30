"""Measure single-stream TCP downloads from an Android hotspot."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import time

from . import wifi
from .calibration import calibrate
from .check import hotspot_ip, receiver_mbps


def measure(phone, seconds, omit):
    """Execute one unrestricted reverse TCP experiment."""

    cmd = [
        "iperf3",
        "-4",
        "-c", phone,
        "-R",
        "-P", "1",
        "-t", str(seconds),
        "-O", str(omit),
        "--connect-timeout", "3000",
        "-J",
    ]

    try:
        proc = subprocess.run(
            cmd,
            text=True,
            capture_output=True,
            timeout=seconds + omit + 15,
        )

    except FileNotFoundError as exc:
        raise ValueError(
            "iperf3 is missing from PATH."
        ) from exc

    except subprocess.TimeoutExpired as exc:
        raise ValueError(
            "Trial timed out. Check the Termux server."
        ) from exc

    if proc.returncode:

        try:
            detail = json.loads(proc.stdout).get("error")
        except (ValueError, AttributeError):
            detail = None

        raise ValueError(
            detail or proc.stderr.strip() or "iperf3 failed."
        )

    rate = receiver_mbps(proc.stdout)

    end = json.loads(proc.stdout)["end"]

    elapsed = end["sum_received"].get("seconds")

    if (
        type(elapsed) not in (int, float)
        or not 0.95 * seconds <= elapsed <= 1.05 * seconds
    ):
        raise ValueError(
            f"Unexpected measurement duration: {elapsed} s."
        )

    return {
        "received_mbps": rate,
        "measured_s": elapsed,
        "tcp_retransmits": (
            end.get("sum_sent") or {}
        ).get("retransmits"),
    }


def snapshot():
    """Collect available Wi-Fi information."""

    try:
        return wifi.collect()

    except wifi.WifiError as exc:
        print(f"Wi-Fi snapshot unavailable: {exc}")
        return None


def experiment(phone, trials=3, seconds=15, omit=3, gap=10):
    """Run repeated TCP capacity measurements."""

    if trials < 3 or seconds < 1 or omit < 0 or gap < 0:
        raise ValueError(
            "Use at least 3 trials, positive seconds "
            "and nonnegative omit/gap."
        )

    before = snapshot()

    rows = []

    for n in range(1, trials + 1):

        print(
            f"Trial {n}/{trials} running...",
            flush=True,
        )

        start = datetime.now(timezone.utc).isoformat()

        row = measure(phone, seconds, omit)

        rows.append({
            "trial": n,
            "started_utc": start,
            **row,
        })

        print(
            f"Received {row['received_mbps']:.2f} Mbps",
            flush=True,
        )

        if n < trials:
            time.sleep(gap)

    return {
        "mode": "TCP phone to Mac, one uncapped stream",
        "seconds": seconds,
        "omit_s": omit,
        "gap_s": gap,
        "wifi_before": before,
        "wifi_after": snapshot(),
        "trials": rows,
        "calibration": calibrate(
            row["received_mbps"] for row in rows
        ),
    }


def save(report, folder=Path("data/raw")):
    """Export the completed experiment without overwriting files."""

    folder.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%S_%fZ"
    )

    path = folder / f"capacity_{stamp}.json"

    text = json.dumps(
        report,
        indent=2,
        allow_nan=False,
    )

    with path.open("x", encoding="utf-8") as file:
        file.write(text + "\n")

    return path


def main():

    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument("phone", type=hotspot_ip)
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--seconds", type=int, default=15)
    parser.add_argument("--omit", type=int, default=3)
    parser.add_argument("--gap", type=int, default=10)

    args = parser.parse_args()

    try:
        report = experiment(**vars(args))
        path = save(report)

    except (ValueError, OSError) as exc:
        parser.exit(
            1,
            f"Capacity run failed: {exc}\n",
        )

    print(json.dumps(report["calibration"], indent=2))

    print(f"Saved {path}")


if __name__ == "__main__":
    main()
