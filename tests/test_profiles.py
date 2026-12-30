import unittest

from laglens.recommend import evaluate


class ProfileTests(unittest.TestCase):

    def setUp(self):

        self.rows = [
            dict(
                block=b,
                load_pct=p,
                target_mbps=8*p if p else None,
                received_mbps=7*p if p else 730,
                delta_p95_ms=8,
                delta_p99_ms=20,
                delta_jitter_ms=2.5,
                loaded_missed_pct=0,
            )
            for p in (10, 25, 50, 75, 90, 100, None)
            for b in (1, 2, 3)
        ]

    def test_default(self):

        self.assertEqual(
            evaluate(self.rows),
            evaluate(self.rows, "balanced"),
        )

    def test_gaming(self):

        self.assertIsNone(
            evaluate(
                self.rows,
                "gaming",
            )["recommendation"]
        )

    def test_video(self):

        self.rows[15]["delta_p95_ms"] = 19

        self.assertEqual(
            evaluate(
                self.rows,
                "video",
            )["recommendation"]["load_pct"],
            100,
        )

        self.assertEqual(
            evaluate(
                self.rows
            )["recommendation"]["load_pct"],
            90,
        )

    def test_zero_override(self):

        report = evaluate(
            self.rows,
            "video",
            delta_p95_ms=0,
        )

        self.assertIsNone(
            report["recommendation"]
        )

    def test_uncapped_wins_bulk(self):

        best = evaluate(
            self.rows,
            "bulk",
        )["recommendation"]

        self.assertIsNone(
            best["target_mbps"]
        )

    def test_bulk_uses_actual_rate(self):

        for row in self.rows:

            if row["load_pct"] == 75:
                row["received_mbps"] = 750

        best = evaluate(
            self.rows,
            "bulk",
        )["recommendation"]

        self.assertEqual(
            best["load_pct"],
            75,
        )

    def test_bulk_rejects_missed_replies(self):

        self.rows[-1]["loaded_missed_pct"] = 2

        best = evaluate(
            self.rows,
            "bulk",
        )["recommendation"]

        self.assertEqual(
            best["load_pct"],
            100,
        )


if __name__ == "__main__":
    unittest.main()
