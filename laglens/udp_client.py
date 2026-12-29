"""Measure round-trip time to the LagLens UDP echo server."""

import argparse
import math
import socket
import time

from .udp_server import PORT, private_ip


GAP_NS = 50_000_000
TIMEOUT_NS = 1_000_000_000


def measure(phone, count):

    sent = {}
    replies = {}

    with socket.socket(
        socket.AF_INET,
        socket.SOCK_DGRAM
    ) as sock:

        sock.connect((phone, PORT))

        print("Mac source IP:", sock.getsockname()[0])

        next_send = time.monotonic_ns()
        last_deadline = next_send

        while len(replies) < count:

            now = time.monotonic_ns()

            if len(sent) < count and now >= next_send:

                packet = (
                    f"LAGLENS-{len(sent) + 1:03d}"
                ).encode()

                start = time.monotonic_ns()

                sock.send(packet)

                sent[packet] = start

                next_send = start + GAP_NS
                last_deadline = start + TIMEOUT_NS

            wake = (
                next_send
                if len(sent) < count
                else last_deadline
            )

            wait = wake - time.monotonic_ns()

            if wait <= 0:

                if len(sent) == count:
                    break

                continue

            sock.settimeout(wait / 1_000_000_000)

            try:
                reply = sock.recv(64)

            except TimeoutError:
                continue

            arrival = time.monotonic_ns()

            if reply in sent and reply not in replies:

                elapsed = arrival - sent[reply]

                if elapsed <= TIMEOUT_NS:

                    replies[reply] = elapsed / 1_000_000

    return {
        packet.decode(): replies.get(packet)
        for packet in sent
    }


def main():

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "phone",
        type=private_ip
    )

    parser.add_argument(
        "--count",
        type=int,
        default=3
    )

    args = parser.parse_args()

    if not 1 <= args.count <= 1200:

        parser.error(
            "Choose 1 to 1200 probes."
        )

    try:

        results = measure(
            args.phone,
            args.count
        )

    except OSError as error:

        parser.exit(
            1,
            f"UDP error: {error}. Check the phone server.\n"
        )

    if args.count <= 10:

        for name, ms in results.items():

            print(
                name,
                "timeout" if ms is None else f"{ms:.3f} ms"
            )

    times = sorted(
        ms for ms in results.values()
        if ms is not None
    )

    print(
        f"Sent: {len(results)} | "
        f"Replies: {len(times)} | "
        f"Missed: {len(results) - len(times)}"
    )

    if not times:

        parser.exit(
            1,
            "No timely replies. Check both IP addresses.\n"
        )

    if len(times) >= 20:

        p95 = times[
            math.ceil(0.95 * len(times)) - 1
        ]

        print(f"p95 RTT: {p95:.3f} ms")


if __name__ == "__main__":
    main()