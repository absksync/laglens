"""Export one CSV row per completed LagLens trial."""

import argparse
import csv
import json
import math
from pathlib import Path
from tempfile import NamedTemporaryFile

from .load import check_window


def flatten(item, report):
    """Validate a completed experiment and extract its metrics."""

    tcp = report["tcp"]

    if (
        report["trial"] != item
        or tcp["target_mbps"] != item["target_mbps"]
    ):
        raise ValueError("Trial does not match the plan.")

    check_window(
        tcp["tcp_s"],
        tcp["process_s"],
        tcp["udp_start_s"],
        tcp["udp_end_s"],
    )

    rate = tcp["received_mbps"]

    if not math.isfinite(rate) or rate <= 0:
        raise ValueError("Invalid receiver throughput.")

    row = {
        **item,
        "start_utc": report["start_utc"],
        "mode": (
            "uncapped"
            if item["target_mbps"] is None
            else "capped"
        ),
        "received_mbps": rate,
    }

    for phase in ("idle", "loaded"):

        data = report[phase]

        stats = data["summary"]

        values = sorted(
            x for x in data["probes_ms"].values()
            if x is not None
        )

        n = len(values)

        if (
            len(data["probes_ms"]) != 600
            or stats["sent"] != 600
            or n < 20
            or stats["replies"] != n
            or stats["missed"] != 600 - n
            or not math.isclose(
                stats["p95_ms"],
                values[math.ceil(0.95 * n) - 1],
            )
        ):
            raise ValueError(
                f"Inconsistent {phase} probes or statistics."
            )

        for key in (
            "sent",
            "replies",
            "missed",
            "missed_pct",
            "mean_ms",
            "median_ms",
            "p95_ms",
            "p99_ms",
            "jitter_ms",
        ):
            row[f"{phase}_{key}"] = stats[key]

    for key in ("p95_ms", "p99_ms", "jitter_ms"):

        a = row["idle_" + key]
        b = row["loaded_" + key]

        row["delta_" + key] = (
            None if None in (a, b) else b - a
        )

    if not math.isclose(
        row["delta_p95_ms"],
        report["delta_p95_ms"],
        abs_tol=1e-6,
    ):
        raise ValueError("Inconsistent p95 change.")

    for side in ("before", "after"):

        for key in (
            "rssi_dbm",
            "snr_db",
            "channel",
            "band_ghz",
            "width_mhz",
            "phy",
        ):
            row[f"{side}_{key}"] = (
                report["wifi_" + side].get(key)
            )

    return row


def export(folder):
    """Generate a consolidated CSV from completed trials."""

    schedule = json.loads(
        (folder / "plan.json").read_text()
    )["schedule"]

    rows = []

    for item in schedule:

        path = folder / f"trial_{item['trial']:02d}.json"

        if path.exists():

            try:

                rows.append(
                    flatten(
                        item,
                        json.loads(path.read_text()),
                    )
                )

            except (
                KeyError,
                TypeError,
                ValueError,
                AttributeError,
            ) as exc:

                raise ValueError(
                    f"{path.name}: {exc}"
                ) from exc

    if not rows:
        raise ValueError("No completed trials found.")

    dest = folder / "summary.csv"

    with NamedTemporaryFile(
        mode="w",
        dir=folder,
        delete=False,
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0]),
        )

        writer.writeheader()
        writer.writerows(rows)

    Path(file.name).replace(dest)

    return rows, len(schedule)


def main():

    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument("folder", type=Path)

    args = parser.parse_args()

    try:
        rows, total = export(args.folder)

    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
    ) as exc:

        parser.exit(1, f"Export failed: {exc}\n")

    for r in rows:

        label = (
            "uncapped"
            if r["load_pct"] is None
            else f"{r['load_pct']}%"
        )

        print(
            f"Trial {r['trial']:02d} | "
            f"{label} | "
            f"{r['received_mbps']:.2f} Mbps | "
            f"p95 {r['idle_p95_ms']:.3f} -> "
            f"{r['loaded_p95_ms']:.3f} ms | "
            f"change {r['delta_p95_ms']:+.3f} ms | "
            f"missed {r['idle_missed']}/{r['loaded_missed']}"
        )

    print(
        f"Exported {len(rows)}/{total} to",
        args.folder / "summary.csv",
    )


if __name__ == "__main__":
    main()
