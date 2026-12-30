"""Offline sample tests. No phone or private data required."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from dashboard import app
from laglens.dataset import SAMPLE, SAMPLE_LABEL, read_sample, sample_rows
from laglens.profiles import PROFILES
from laglens.recommend import evaluate
from laglens.sample import build_sample, save_sample


class SampleTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(SAMPLE.read_text(encoding="utf-8"))
        self.rows = self.data["rows"]

    def test_packaged_sample(self):
        rows = read_sample(SAMPLE)
        self.assertEqual(len(rows), 21)
        self.assertEqual(sum(r["idle_sent"] + r["loaded_sent"] for r in rows), 25200)
        for profile in PROFILES:
            self.assertEqual(len(evaluate(rows, profile)["levels"]), 7)

    def test_clean_checkout(self):
        with TemporaryDirectory() as temp:
            raw = Path(temp) / "missing"
            result = app.model(raw, {}, sample=SAMPLE)
            self.assertEqual(result["batch"], SAMPLE_LABEL)
            self.assertTrue(result["sample"])
            self.assertEqual(len(result["reports"]), 4)
            self.assertFalse(raw.exists())

    def test_local_batch_takes_priority(self):
        with TemporaryDirectory() as temp:
            raw = Path(temp)
            local = raw / "batch_local"
            local.mkdir()
            (local / "plan.json").write_text("{}")
            with patch.object(app, "read_batch", return_value=self.rows):
                self.assertEqual(app.model(raw, {}, sample=SAMPLE)["batch"], local.name)
            result = app.model(raw, {"batch": SAMPLE_LABEL}, sample=SAMPLE)
            self.assertTrue(result["sample"])

    def test_private_fields_removed_without_changing_reports(self):
        for row in self.rows:
            row.update(start_utc="private", ssid="private", mac="private",
                       phone="private", probes_ms={"private": 1})
        text = build_sample(self.rows)
        self.assertNotIn("private", text)
        cleaned = sample_rows(json.loads(text))
        for profile in PROFILES:
            self.assertEqual(evaluate(cleaned, profile), evaluate(self.rows, profile))

    def test_invalid_fields_and_inconsistent_counts(self):
        for key, value in (("before_phy", "private"), ("before_channel", "private"),
                           ("idle_sent", 601), ("loaded_missed_pct", -1),
                           ("delta_p95_ms", float("nan"))):
            with self.subTest(key=key), patch.dict(self.rows[0], {key: value}):
                with self.assertRaises(ValueError):
                    build_sample(self.rows)

    def test_rejects_unknown_fields_on_read(self):
        self.rows[0]["ssid"] = "private"
        with self.assertRaises(ValueError):
            sample_rows(self.data)

    def test_incomplete_and_duplicate_samples(self):
        with self.assertRaises(ValueError):
            build_sample(self.rows[:-1])
        self.rows[-1] = self.rows[0]
        with self.assertRaises(ValueError):
            build_sample(self.rows)

    def test_export_repeats_safely(self):
        with TemporaryDirectory() as temp, patch("laglens.sample.read_batch", return_value=self.rows):
            dest = Path(temp) / "sample.json"
            save_sample(Path(temp), dest)
            save_sample(Path(temp), dest)
            dest.write_text("existing file")
            with self.assertRaises(FileExistsError):
                save_sample(Path(temp), dest)
            self.assertEqual(dest.read_text(), "existing file")
