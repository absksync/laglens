"""LagLens UDP echo server for a two-device Wi-Fi experiment."""

import argparse
import ipaddress
import re
import socket


PORT = 5202
PROBE = re.compile(rb"LAGLENS-[0-9]{3,9}")


def private_ip(value):
    address = ipaddress.IPv4Address(value)

    ranges = (
        "10.0.0.0/8",
        "172.16.0.0/12",
        "192.168.0.0/16",
    )

    if not any(
        address in ipaddress.ip_network(net)
        for net in ranges
    ):
        raise argparse.ArgumentTypeError(
            "Use a private IPv4 address."
        )

    return str(address)


def serve(phone, mac):
    echoed = 0

    with socket.socket(
        socket.AF_INET,
        socket.SOCK_DGRAM
    ) as sock:

        sock.bind((phone, PORT))
        sock.settimeout(120)

        print(
            f"Listening on {phone}:{PORT} for {mac}",
            flush=True
        )

        while True:

            try:
                data, peer = sock.recvfrom(64)

            except (TimeoutError, KeyboardInterrupt):
                break

            if peer[0] != mac or not PROBE.fullmatch(data):
                continue

            sock.sendto(data, peer)

            echoed += 1

    print(f"Echoes sent: {echoed}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "phone",
        type=private_ip,
        help="Android hotspot IP"
    )

    parser.add_argument(
        "mac",
        type=private_ip,
        help="MacBook Wi-Fi IP"
    )

    args = parser.parse_args()

    try:
        serve(args.phone, args.mac)

    except OSError as error:
        parser.exit(
            1,
            f"UDP server error: {error}\n"
        )