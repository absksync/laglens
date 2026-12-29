"""
LagLens baseline measurement engine.

Measures idle network latency, calculates statistics
and exports individual probe measurements to CSV.
"""

import argparse
import csv

from datetime import datetime, timezone
from pathlib import Path

from .metrics import summarize
from .udp_client import measure
from .udp_server import private_ip


def save_run(results, path):
    """Save individual probe measurements to CSV."""

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with path.open(
        "x",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "probe",
            "status",
            "rtt_ms"
        ])

        for probe, ms in results.items():

            status = (
                "missed"
                if ms is None
                else "received"
            )

            writer.writerow([
                probe,
                status,
                ms
            ])


def main():
    """Execute the baseline network experiment."""

    parser = argparse.ArgumentParser(
        description="LagLens baseline latency measurement"
    )

    parser.add_argument(
        "phone",
        type=private_ip,
        help="Android hotspot IPv4 address"
    )

    parser.add_argument(
        "--count",
        type=int,
        default=600,
        help="Number of UDP probes"
    )

    args = parser.parse_args()

    if not 1 <= args.count <= 1200:

        parser.error(
            "Choose 1 to 1200 probes."
        )

    stamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%dT%H%M%S_%fZ")

    path = Path("data/raw") / f"idle_{stamp}.csv"

    print("\nStarting baseline experiment...")
    print(f"Target IP: {args.phone}")
    print(f"Probe count: {args.count}")

    try:

        results = measure(
            args.phone,
            args.count
        )

        save_run(results, path)

    except OSError as error:

        parser.exit(
            1,
            f"Run failed: {error}\n"
        )

    stats = summarize(results)

    print("\n" + "=" * 45)
    print("LAGLENS BASELINE PERFORMANCE REPORT")
    print("=" * 45)

    for key, value in stats.items():

        if isinstance(value, float):
            value = f"{value:.3f}"

        print(
            f"{key:15} : "
            f"{value if value is not None else 'N/A'}"
        )

    print("=" * 45)
    print(f"Dataset saved: {path}")

    if not stats["replies"]:

        parser.exit(
            1,
            "No timely replies. Check the server and IPs.\n"
        )


if __name__ == "__main__":
    main()