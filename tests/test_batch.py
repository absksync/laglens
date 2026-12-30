from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from laglens import batch, load


class BatchTests(unittest.TestCase):

    def setUp(self):

        self.folder = Path(
            self.enterContext(TemporaryDirectory())
        ) / "batch"

        self.row = {
            "trial": 1,
            "load_pct": 50,
            "target_mbps": 405,
        }

        self.plan = {
            "schedule": [self.row]
        }

    def test_rate_modes(self):

        self.assertEqual(
            load.bitrate_args(405),
            ["-b", "405000000"],
        )

        self.assertEqual(
            load.bitrate_args(None),
            [],
        )

        with self.assertRaises(ValueError):
            load.bitrate_args(0)

    @patch.object(batch, "pair")
    def test_preview(self, pair):

        batch.run(
            self.plan,
            self.folder,
            None,
            0,
        )

        pair.assert_not_called()

        self.assertFalse(self.folder.exists())

    @patch.object(batch, "pair")
    def test_resume(self, pair):

        phase = {
            "probes_ms": [5.0] * 600
        }

        pair.return_value = {
            "trial": self.row,
            "idle": phase,
            "loaded": phase,
            "tcp": {
                "target_mbps": 405,
                "received_mbps": 404.97,
            },
            "delta_p95_ms": 2.858,
        }

        for _ in range(2):

            batch.run(
                self.plan,
                self.folder,
                "192.168.1.1",
                1,
            )

        pair.assert_called_once()

    @patch.object(
        batch,
        "pair",
        side_effect=OSError("Server stopped"),
    )
    def test_failure(self, pair):

        with self.assertRaises(OSError):

            batch.run(
                self.plan,
                self.folder,
                "192.168.1.1",
                1,
            )

        self.assertFalse(
            (self.folder / "trial_01.json").exists()
        )


if __name__ == "__main__":
    unittest.main()
