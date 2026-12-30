import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from dashboard import app


class DashboardTests(unittest.TestCase):

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)

        self.raw = Path(tmp.name)

        self.batch = self.raw / "batch_test"
        self.batch.mkdir()

        self.plan = self.batch / "plan.json"
        self.plan.write_text('{"schedule": []}')

    def test_no_batches(self):
        """Handle missing experiment datasets."""

        self.plan.unlink()

        result = app.model(self.raw, {})

        self.assertIn("No batch", result["error"])

    def test_missing_trial(self):
        """Reject incomplete experimental batches."""

        self.plan.write_text(
            '{"schedule": [{"trial": 1}]}'
        )

        result = app.model(self.raw, {})

        self.assertIn("trial_01.json", result["error"])
        self.assertEqual(result["reports"], {})

    def test_duplicate_trial(self):
        """Reject duplicate experiment identifiers."""

        self.plan.write_text(
            json.dumps({
                "schedule": [{"trial": 1}] * 2
            })
        )

        (self.batch / "trial_01.json").write_text("{}")

        with patch("laglens.dataset.flatten", return_value={}):

            with self.assertRaisesRegex(
                ValueError,
                "trial numbers"
            ):
                app.read_batch(self.batch)

    def test_invalid_limits(self):
        """Reject invalid performance thresholds."""

        for bad in (-1, 101, float("nan"), True):

            state = {}

            app.update(
                state,
                {
                    "profile": "bulk",
                    "values": {
                        "loaded_missed_pct": bad
                    }
                }
            )

            self.assertIn("notice", state)
            self.assertNotIn("custom", state)

    def test_profile_comparison(self):
        """Verify profile rankings and threshold isolation."""

        rows = [
            dict(
                block=b,
                load_pct=p,
                target_mbps=8*p if p else None,
                received_mbps=7*p if p else 730,
                delta_p95_ms=8,
                delta_p99_ms=20,
                delta_jitter_ms=2.5,
                loaded_missed_pct=0
            )
            for p in (10, 25, 50, 75, 90, 100, None)
            for b in (1, 2, 3)
        ]

        state = {}

        with patch.object(
            app,
            "read_batch",
            return_value=rows
        ):

            reports = app.model(
                self.raw,
                state
            )["reports"]

            self.assertIsNone(
                reports["gaming"]["recommendation"]
            )

            self.assertEqual(
                reports["balanced"]["recommendation"]["load_pct"],
                100
            )

            self.assertIsNone(
                reports["bulk"]["recommendation"]["target_mbps"]
            )

            limits = dict(
                app.PROFILES["balanced"],
                delta_p95_ms=0
            )

            app.update(
                state,
                {
                    "profile": "balanced",
                    "values": limits
                }
            )

            changed = app.model(
                self.raw,
                state
            )["reports"]

            self.assertIsNone(
                changed["balanced"]["recommendation"]
            )

            self.assertEqual(
                changed["video"],
                reports["video"]
            )


if __name__ == "__main__":
    unittest.main()
