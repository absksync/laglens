"""Load a full experiment or a shareable summary of the same trials."""

import json
from math import isclose, isfinite
from pathlib import Path

from .calibration import LOAD_PCTS
from .export import flatten

SAMPLE = Path(__file__).resolve().parents[1] / "examples" / "hotspot.json"
SAMPLE_LABEL = "Sample · Wi-Fi 6 hotspot"
FORMAT = "laglens-trials-v1"

# Select columns explicitly. Never forward arbitrary fields from the plan or radio.
STATS = ("sent", "replies", "missed", "missed_pct", "mean_ms", "median_ms",
         "p95_ms", "p99_ms", "jitter_ms")
RADIO = ("rssi_dbm", "snr_db", "channel", "band_ghz", "width_mhz", "phy")
DELTAS = ("p95_ms", "p99_ms", "jitter_ms")
COLUMNS = (
    "trial", "block", "load_pct", "target_mbps", "received_mbps",
    *(f"{phase}_{key}" for phase in ("idle", "loaded") for key in STATS),
    *(f"delta_{key}" for key in DELTAS),
    *(f"{side}_{key}" for side in ("before", "after") for key in RADIO),
)
PHY_MODES = {"802.11" + p for p in ("a", "b", "g", "n", "ac", "ax", "be")}


def read_batch(folder):
    """Validate probe-level reports against the saved schedule."""
    plan = json.loads((folder / "plan.json").read_text(encoding="utf-8"))
    rows = []
    seen = set()
    for item in plan["schedule"]:
        n = item["trial"]
        if type(n) is not int or n < 1 or n in seen:
            raise ValueError("Check the trial numbers in plan.json.")
        seen.add(n)
        file = folder / f"trial_{n:02d}.json"
        if not file.is_file():
            raise ValueError(f"Missing {file.name}. Select a completed batch.")
        rows.append(flatten(item, json.loads(file.read_text(encoding="utf-8"))))
    return rows


def public_row(row):
    """Strip identifiers, timestamps, paths, raw probes and unrecognized values."""
    clean = {k: row[k] for k in COLUMNS}
    for k, value in clean.items():
        if k.endswith("_phy"):
            if value is not None and value not in PHY_MODES:
                raise ValueError(f"Unexpected PHY value in {k}.")
        elif value is None and k.startswith(("before_", "after_")):
            continue
        elif value is None and k in ("target_mbps", "load_pct"):
            continue
        elif type(value) not in (int, float) or not isfinite(value):
            raise ValueError(f"Expected a finite number in {k}.")

    for field in ("trial", "block", "load_pct"):
        if clean[field] is not None and type(clean[field]) is not int:
            raise ValueError(f"Invalid {field}.")

    uncapped = clean["load_pct"] is None
    if uncapped != (clean["target_mbps"] is None) or clean["received_mbps"] <= 0:
        raise ValueError("Inconsistent TCP setting.")
    if not uncapped and clean["target_mbps"] <= 0:
        raise ValueError("Expected a positive cap.")

    for phase in ("idle", "loaded"):
        sent, replies, missed = (clean[f"{phase}_{k}"] for k in STATS[:3])
        if (any(type(x) is not int for x in (sent, replies, missed))
                or sent != 600 or not 100 <= replies <= sent
                or missed != sent - replies
                or not isclose(clean[f"{phase}_missed_pct"], 100 * missed / sent)):
            raise ValueError(f"Inconsistent {phase} counts.")

    for k in DELTAS:
        if not isclose(clean["delta_" + k], clean["loaded_" + k] - clean["idle_" + k],
                       abs_tol=1e-9):
            raise ValueError(f"Inconsistent {k} change.")
    clean["mode"] = "uncapped" if uncapped else "capped"
    return clean


def sample_rows(payload):
    """Only accept complete, versioned, summary-only samples."""
    if not isinstance(payload, dict) or set(payload) != {"format", "rows"} or payload["format"] != FORMAT:
        raise ValueError("Unknown sample format.")
    rows = payload["rows"]
    pairs = {(p, b) for p in (*LOAD_PCTS, None) for b in (1, 2, 3)}
    if not isinstance(rows, list) or len(rows) != len(pairs):
        raise ValueError("Expected 21 sample trials.")
    for row in rows:
        if not isinstance(row, dict) or row != public_row(row):
            raise ValueError("Unexpected sample fields or mode.")
    if ({r["trial"] for r in rows} != set(range(1, len(rows) + 1))
            or {(r["load_pct"], r["block"]) for r in rows} != pairs):
        raise ValueError("Missing or duplicate sample trials.")
    return rows


def read_sample(path):
    return sample_rows(json.loads(path.read_text(encoding="utf-8")))
