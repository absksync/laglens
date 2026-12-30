import unittest

from laglens.plan import build_plan


class PlanTests(unittest.TestCase):

    def setUp(self):

        self.report = {
            "trials": [
                {"received_mbps": x}
                for x in (795, 826, 870)
            ],
            "calibration": {
                "median_mbps": 826
            },
        }

    def test_each_block_contains_every_level(self):

        rows = build_plan(self.report)["schedule"]

        self.assertEqual(len(rows), 21)

        for block in (1, 2, 3):

            levels = [
                r["load_pct"]
                for r in rows
                if r["block"] == block
            ]

            self.assertCountEqual(
                levels,
                [10, 25, 50, 75, 90, 100, None],
            )

    def test_reproducible_order(self):

        a = build_plan(self.report, 42)["schedule"]

        self.assertEqual(
            a,
            build_plan(self.report, 42)["schedule"],
        )

        self.assertNotEqual(
            a,
            build_plan(self.report, 43)["schedule"],
        )

    def test_targets(self):

        rows = build_plan(self.report)["schedule"]

        caps = {
            r["load_pct"]: r["target_mbps"]
            for r in rows
        }

        self.assertEqual(caps[50], 413)
        self.assertEqual(caps[100], 826)
        self.assertIsNone(caps[None])

    def test_inconsistent_median(self):

        self.report["calibration"]["median_mbps"] = 900

        with self.assertRaises(ValueError):
            build_plan(self.report)

    def test_incomplete_calibration(self):

        self.report["trials"].pop()

        with self.assertRaises(ValueError):
            build_plan(self.report)


if __name__ == "__main__":
    unittest.main()
