import unittest

from laglens.recommend import evaluate


class RecommendationTests(unittest.TestCase):

    def setUp(self):

        self.rows = [
            dict(
                block=b,
                load_pct=p,
                target_mbps=8*p if p else None,
                received_mbps=7*p if p else 820,
                delta_p95_ms=10,
                delta_p99_ms=25,
                delta_jitter_ms=3,
                loaded_missed_pct=1,
            )
            for p in (10, 25, 50, 75, 90, 100, None)
            for b in (1, 2, 3)
        ]

    def test_boundaries_and_uncapped(self):

        best = evaluate(
            self.rows
        )["recommendation"]

        self.assertEqual(
            best["target_mbps"],
            800,
        )

        self.assertEqual(
            best["received_mbps"],
            700,
        )

    def test_one_failure_disqualifies(self):

        self.rows[15]["delta_p99_ms"] = 26

        self.assertEqual(
            evaluate(self.rows)["recommendation"]["load_pct"],
            90,
        )

    def test_missing_metric(self):

        self.rows[15]["delta_jitter_ms"] = None

        self.assertEqual(
            evaluate(self.rows)["levels"][5]["passed"],
            2,
        )

    def test_no_pass(self):

        self.assertIsNone(
            evaluate(
                self.rows,
                delta_p95_ms=9,
            )["recommendation"]
        )

    def test_duplicate_block(self):

        self.rows[0]["block"] = 2

        with self.assertRaises(ValueError):
            evaluate(self.rows)

    def test_incomplete(self):

        with self.assertRaises(ValueError):
            evaluate(self.rows[:-1])


if __name__ == "__main__":
    unittest.main()
