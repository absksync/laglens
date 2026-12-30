import unittest

from laglens.calibration import calibrate


class CalibrationTests(unittest.TestCase):

    def test_hotspot_trials(self):
        result = calibrate([795, 826, 870])

        self.assertEqual(result["median_mbps"], 826)

        self.assertAlmostEqual(
            result["mean_mbps"], 830.333333, places=5
        )

        self.assertAlmostEqual(
            result["sample_sd_mbps"], 37.68731, places=5
        )

        self.assertAlmostEqual(
            result["cv_pct"], 4.53882, places=5
        )

        self.assertEqual(result["targets_mbps"], {
            10: 82.6,
            25: 206.5,
            50: 413,
            75: 619.5,
            90: 743.4,
            100: 826
        })

    def test_median_with_slow_trial(self):
        self.assertEqual(
            calibrate([800, 100, 820])["median_mbps"],
            800
        )

    def test_identical_rates(self):
        self.assertEqual(
            calibrate([500, 500, 500])["cv_pct"],
            0
        )

    def test_too_few_trials(self):
        with self.assertRaises(ValueError):
            calibrate([800, 810])

    def test_invalid_rate(self):
        for bad in (0, -1, None, True, "800", float("nan"), float("inf")):
            with self.subTest(rate=bad):
                with self.assertRaises(ValueError):
                    calibrate([800, 810, bad])
