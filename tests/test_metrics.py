"""
Automated tests for LagLens statistical analysis
and CSV dataset generation.
"""

import csv
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from laglens.baseline import save_run
from laglens.metrics import summarize


class MetricsTests(unittest.TestCase):

    def test_measured_three_probe_sample(self):
        """Validate actual experimental measurements."""

        results = {
            "001": 6.203,
            "002": 5.842,
            "003": 6.445
        }

        stats = summarize(results)

        self.assertAlmostEqual(
            stats["mean_ms"],
            6.1633333333
        )

        self.assertAlmostEqual(
            stats["jitter_ms"],
            0.482
        )

        self.assertEqual(
            stats["median_ms"],
            6.203
        )

        self.assertEqual(stats["sent"], 3)
        self.assertEqual(stats["replies"], 3)
        self.assertEqual(stats["missed"], 0)

        self.assertIsNone(stats["p95_ms"])
        self.assertIsNone(stats["p99_ms"])

    def test_missing_responses(self):
        """Ensure missing responses do not distort statistics."""

        results = {
            "001": 5,
            "002": None,
            "003": 20,
            "004": 23
        }

        stats = summarize(results)

        self.assertEqual(stats["missed_pct"], 25)
        self.assertEqual(stats["mean_ms"], 16)
        self.assertEqual(stats["jitter_ms"], 3)

    def test_no_timely_replies(self):
        """Verify behaviour during complete response failure."""

        results = {
            "001": None,
            "002": None
        }

        stats = summarize(results)

        self.assertEqual(stats["missed_pct"], 100)
        self.assertEqual(stats["replies"], 0)

        self.assertIsNone(stats["mean_ms"])
        self.assertIsNone(stats["jitter_ms"])

    def test_percentile_calculation(self):
        """Verify nearest-rank percentile calculations."""

        results = dict(
            enumerate(range(100, 0, -1))
        )

        stats = summarize(results)

        self.assertEqual(stats["p95_ms"], 95)
        self.assertEqual(stats["p99_ms"], 99)

    def test_single_response(self):
        """Verify statistics with one valid response."""

        results = {
            "001": 4.5
        }

        stats = summarize(results)

        self.assertEqual(stats["stddev_ms"], 0)
        self.assertEqual(stats["mean_ms"], 4.5)
        self.assertIsNone(stats["jitter_ms"])

    def test_empty_run(self):
        """Reject experiments without transmitted probes."""

        with self.assertRaises(ValueError):
            summarize({})

    def test_csv_export(self):
        """Verify CSV generation and overwrite protection."""

        with TemporaryDirectory() as folder:

            path = Path(folder) / "raw" / "run.csv"

            results = {
                "A": 6.203,
                "B": None
            }

            save_run(results, path)

            with path.open(newline="") as file:
                rows = list(csv.reader(file))

            self.assertEqual(
                rows[0],
                ["probe", "status", "rtt_ms"]
            )

            self.assertEqual(
                rows[1],
                ["A", "received", "6.203"]
            )

            self.assertEqual(
                rows[2],
                ["B", "missed", ""]
            )

            with self.assertRaises(FileExistsError):
                save_run({"C": 1}, path)


if __name__ == "__main__":
    unittest.main()