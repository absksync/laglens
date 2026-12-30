"""Run a saved LagLens schedule, resuming from completed trials."""

import argparse
from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path
import subprocess
import time

from . import load
from .plan import build_plan


def pair(phone, row):
    """Execute one paired idle and loaded experiment."""

    start = datetime.now(timezone.utc).isoformat()

    before = load.collect()

    print("Idle probes...", flush=True)

    idle = load.phase(
        load.measure(phone, 600)
    )

    print("Loaded probes...", flush=True)

    probes, tcp = load.loaded(
        phone,
        row["target_mbps"],
    )

    busy = load.phase(probes)

    return {
        "trial": row,
        "start_utc": start,
        "wifi_before": before,
        "wifi_after": load.collect(),
        "tcp": tcp,
        "idle": idle,
        "loaded": busy,
        "delta_p95_ms": (
            busy["summary"]["p95_ms"]
            - idle["summary"]["p95_ms"]
        ),
    }


def save(path, data):
    """Publish a completed report using a temporary file."""

    text = json.dumps(
        data,
        indent=2,
        allow_nan=False,
    ) + "\n"

    temp = path.with_suffix(".tmp")

    temp.write_text(text)

    temp.replace(path)


def run(plan, folder, phone, limit):
    """Resume the schedule and run pending experiments."""

    rows = plan["schedule"]

    manifest = folder / "plan.json"

    if manifest.exists():

        if json.loads(manifest.read_text()) != plan:

            raise ValueError(
                "Existing batch uses another plan."
            )

    elif limit:

        folder.mkdir(
            parents=True,
            exist_ok=True,
        )

        save(manifest, plan)

    pending = []

    for row in rows:

        path = folder / f"trial_{row['trial']:02d}.json"

        if not path.exists():

            pending.append((row, path))

            continue

        prior = json.loads(path.read_text())

        if (
            prior["trial"] != row
            or prior["tcp"]["target_mbps"] != row["target_mbps"]
            or any(
                len(prior[k]["probes_ms"]) != 600
                for k in ("idle", "loaded")
            )
        ):
            raise ValueError(
                f"Invalid checkpoint: {path}"
            )

    print(
        f"Completed: {len(rows)-len(pending)}/{len(rows)}"
    )

    if pending:
        print("Next:", pending[0][0])

    for index, (row, path) in enumerate(pending[:limit]):

        if index:
            time.sleep(10)

        print(
            f"Trial {row['trial']}: {row['target_mbps']} Mbps"
            if row["load_pct"]
            else f"Trial {row['trial']}: uncapped",
            flush=True,
        )

        data = pair(phone, row)

        save(path, data)

        print(
            f"Received {data['tcp']['received_mbps']:.2f} Mbps | "
            f"p95 change {data['delta_p95_ms']:+.3f} ms | "
            f"{path}",
            flush=True,
        )


def main():

    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "plan",
        type=Path,
    )

    parser.add_argument(
        "--phone",
        type=load.hotspot_ip,
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="New trials, 0 for preview",
    )

    args = parser.parse_args()

    if not 0 <= args.limit <= 21 or (
        args.limit and not args.phone
    ):
        parser.error(
            "Use --limit 0 to 21 and provide --phone for live trials."
        )

    try:

        with args.plan.open() as file:

            fcntl.flock(
                file,
                fcntl.LOCK_EX | fcntl.LOCK_NB,
            )

            plan = json.load(file)

            source = args.plan.with_name(plan["source"])

            expected = build_plan(
                json.loads(source.read_text()),
                plan["seed"],
            )

            if plan != {
                **expected,
                "source": source.name,
            }:
                raise ValueError(
                    "Schedule differs from the calibration or seed."
                )

            folder = args.plan.with_name(
                "batch_" + args.plan.stem
            )

            run(plan, folder, args.phone, args.limit)

    except BlockingIOError:

        parser.exit(
            1,
            "Another run has locked this plan.\n",
        )

    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        RuntimeError,
        subprocess.TimeoutExpired,
    ) as exc:

        parser.exit(
            1,
            f"Batch stopped: {exc}\n",
        )


if __name__ == "__main__":
    main()
