"""
LagLens - Network Connectivity Verification

Performs a controlled TCP throughput test
between a client and an Android hotspot server.
"""

import argparse
import ipaddress
import json
import math
import subprocess
import sys


def hotspot_ip(value: str) -> str:
    """Validate the private IPv4 address."""

    try:
        address = ipaddress.IPv4Address(value)

    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "Enter a valid IPv4 address."
        ) from exc

    private_networks = (
        "10.0.0.0/8",
        "172.16.0.0/12",
        "192.168.0.0/16",
    )

    if not any(
        address in ipaddress.ip_network(network)
        for network in private_networks
    ):
        raise argparse.ArgumentTypeError(
            "Use your hotspot's private IPv4 address."
        )

    return str(address)


def receiver_mbps(output: str) -> float:
    """Extract receiver throughput from iperf3 JSON."""

    try:
        report = json.loads(output)

    except json.JSONDecodeError as exc:
        raise ValueError(
            "iperf3 returned invalid JSON."
        ) from exc

    if not isinstance(report, dict):
        raise ValueError("Unexpected iperf3 report format.")

    if report.get("error"):
        raise ValueError(report["error"])

    try:
        rate = report["end"]["sum_received"]["bits_per_second"]

    except (KeyError, TypeError) as exc:
        raise ValueError(
            "Receiver throughput is missing."
        ) from exc

    if (
        type(rate) not in (int, float)
        or not math.isfinite(rate)
        or rate <= 0
    ):
        raise ValueError("Invalid receiver throughput.")

    return rate / 1_000_000


def download(phone: str) -> float:
    """Run a five-second TCP download test."""

    command = [
        "iperf3",
        "-4",
        "-c", phone,
        "-R",
        "-b", "5M",
        "-t", "5",
        "--connect-timeout", "3000",
        "-J",
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=15,
    )

    if result.returncode != 0:
        try:
            report = json.loads(result.stdout)

        except json.JSONDecodeError:
            report = {}

        detail = (
            report.get("error")
            if isinstance(report, dict)
            else None
        )

        raise ValueError(
            detail
            or result.stderr.strip()
            or "iperf3 failed."
        )

    return receiver_mbps(result.stdout)


def main(argv: list[str] | None = None) -> int:
    """Handle command-line arguments and display results."""

    parser = argparse.ArgumentParser(
        description="LagLens TCP connectivity verification"
    )

    parser.add_argument(
        "phone",
        type=hotspot_ip,
        help="Android hotspot IPv4 address",
    )

    args = parser.parse_args(argv)

    try:
        speed = download(args.phone)

    except FileNotFoundError:
        print(
            "iperf3 is missing. Run brew install iperf3.",
            file=sys.stderr,
        )

    except subprocess.TimeoutExpired:
        print(
            "Timed out. Check the hotspot connection.",
            file=sys.stderr,
        )

    except (ValueError, OSError) as exc:
        print(f"Check failed: {exc}", file=sys.stderr)
        print(
            "Verify the Router address and restart the Termux server.",
            file=sys.stderr,
        )

    else:
        print(
            f"TCP connected | Phone to Mac | "
            f"{speed:.2f} Mbps received | 5 Mbps target"
        )

        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())