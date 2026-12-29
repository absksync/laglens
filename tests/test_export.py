import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from laglens.export import export


def phase(ms):

    return {
        "probes_ms": dict.fromkeys(range(600), ms),
        "summary": dict(
            sent=600,
            replies=600,
            missed=0,
            missed_pct=0,
            mean_ms=ms,
            median_ms=ms,
            p95_ms=ms,
            p99_ms=ms,
            jitter_ms=0,
        ),
    }


class ExportTests(unittest.TestCase):

    def setUp(self):

        self.folder = Path(
            self.enterContext(TemporaryDirectory())
        )

        trial = dict(
            trial=1,
            block=1,
            load_pct=None,
            target_mbps=None,
        )

        schedule = [
            trial,
            {**trial, "trial": 2},
        ]

        (self.folder / "plan.json").write_text(
            json.dumps({"schedule": schedule})
        )

        self.path = self.folder / "trial_01.json"

        self.report = dict(
            trial=trial,
            start_utc="2026-12-29T06:00:00Z",
            tcp=dict(
                target_mbps=None,
                received_mbps=800,
                tcp_s=45,
                process_s=45.1,
                udp_start_s=5,
                udp_end_s=36,
            ),
            idle=phase(6),
            loaded=phase(9),
            delta_p95_ms=3,
            wifi_before={},
            wifi_after={},
        )

        self.path.write_text(
            json.dumps(self.report)
        )

    def test_partial_and_repeat(self):

        export(self.folder)

        rows, total = export(self.folder)

        self.assertEqual(
            (len(rows), total),
            (1, 2),
        )

        with (self.folder / "summary.csv").open() as file:

            self.assertEqual(
                len(list(csv.DictReader(file))),
                1,
            )

    def test_uncapped_and_delta(self):

        rows, _ = export(self.folder)

        self.assertEqual(
            rows[0]["mode"],
            "uncapped",
        )

        self.assertEqual(
            rows[0]["delta_p99_ms"],
            3,
        )

    def test_invalid_window(self):

        self.report["tcp"]["udp_end_s"] = 46

        self.path.write_text(
            json.dumps(self.report)
        )

        with self.assertRaises(ValueError):
            export(self.folder)

    def test_bad_report_preserves_previous_csv(self):

        export(self.folder)

        path = self.folder / "summary.csv"

        original = path.read_bytes()

        self.report["idle"]["summary"]["replies"] = 599

        self.path.write_text(
            json.dumps(self.report)
        )

        with self.assertRaises(ValueError):
            export(self.folder)

        self.assertEqual(
            path.read_bytes(),
            original,
        )


if __name__ == "__main__":
    unittest.main()
