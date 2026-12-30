"""
Offline UDP tests using simulated packet arrivals
and a virtual clock.
"""

import unittest
from unittest.mock import call, patch

from laglens import udp_client, udp_server


PHONE = "192.168.43.1"
MAC = "192.168.43.20"

A = b"LAGLENS-001"
B = b"LAGLENS-002"


def simulate(count, arrivals):
    """Simulate UDP packet arrivals in milliseconds."""

    pending = list(arrivals)
    now = 0

    with patch("socket.socket") as factory, \
            patch.object(udp_client, "time") as clock:

        sock = factory.return_value.__enter__.return_value

        sock.getsockname.return_value = (
            MAC,
            50000
        )

        clock.monotonic_ns.side_effect = lambda: now

        def receive(size):

            nonlocal now

            wait = sock.settimeout.call_args.args[0]

            deadline = now + round(
                wait * 1_000_000_000
            )

            if (
                not pending
                or pending[0][0] * 1_000_000 > deadline
            ):
                now = deadline
                raise TimeoutError

            ms, packet = pending.pop(0)

            now = ms * 1_000_000

            return packet[:size]

        sock.recv.side_effect = receive

        with patch("builtins.print"):

            results = udp_client.measure(
                PHONE,
                count
            )

        return results, sock


class ClientTests(unittest.TestCase):

    def test_sequence_and_rtt(self):

        results, sock = simulate(
            2,
            [(6, A), (57, B)]
        )

        self.assertEqual(
            sock.send.call_args_list,
            [call(A), call(B)]
        )

        self.assertEqual(
            results,
            {
                "LAGLENS-001": 6.0,
                "LAGLENS-002": 7.0
            }
        )

    def test_missing_first_reply(self):

        results, _ = simulate(
            2,
            [(55, B)]
        )

        self.assertEqual(
            list(results.values()),
            [None, 5.0]
        )

    def test_duplicate_keeps_first_rtt(self):

        results, _ = simulate(
            2,
            [(6, A), (9, A), (55, B)]
        )

        self.assertEqual(
            list(results.values()),
            [6.0, 5.0]
        )

    def test_out_of_order_replies(self):

        results, _ = simulate(
            2,
            [(54, B), (60, A)]
        )

        self.assertEqual(
            list(results.values()),
            [60.0, 4.0]
        )

    def test_unknown_reply(self):

        results, _ = simulate(
            1,
            [(2, b"wrong"), (8, A)]
        )

        self.assertEqual(
            list(results.values()),
            [8.0]
        )

    def test_individual_deadlines(self):

        results, _ = simulate(
            2,
            [(1001, A), (1002, B)]
        )

        self.assertEqual(
            list(results.values()),
            [None, 952.0]
        )


def run_server(packet, sender):
    """Simulate the UDP echo server."""

    with patch("socket.socket") as factory, \
            patch("builtins.print"):

        sock = factory.return_value.__enter__.return_value

        sock.recvfrom.side_effect = [
            (packet, (sender, 50000)),
            TimeoutError()
        ]

        udp_server.serve(
            PHONE,
            MAC
        )

        return sock


class ServerTests(unittest.TestCase):

    def test_echo_to_source_port(self):

        sock = run_server(A, MAC)

        sock.sendto.assert_called_once_with(
            A,
            (MAC, 50000)
        )

    def test_wrong_sender(self):

        sock = run_server(
            A,
            "192.168.43.21"
        )

        sock.sendto.assert_not_called()

    def test_malformed_packet(self):

        sock = run_server(
            b"LAGLENS-001-extra",
            MAC
        )

        sock.sendto.assert_not_called()


if __name__ == "__main__":
    unittest.main()