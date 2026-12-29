"""Build a repeatable load experiment schedule without sending traffic."""

import argparse
import json
from pathlib import Path
import random

from .calibration import calibrate


def build_plan(report, seed=42):
    """Generate three randomized blocks of traffic experiments."""

    rates = [
        row["received_mbps"]
        for row in report["trials"]
    ]

    stats = calibrate(rates)

    if stats["median_mbps"] != report["calibration"]["median_mbps"]:
        raise ValueError(
            "Saved median does not match the trial rates."
        )

    targets = stats["targets_mbps"]

    rng = random.Random(seed)

    schedule = []

    for block in range(1, 4):

        levels = [*targets, None]

        rng.shuffle(levels)

        for pct in levels:

            schedule.append({
                "trial": len(schedule) + 1,
                "block": block,
                "load_pct": pct,
                "target_mbps": targets.get(pct),
            })

    return {
        "seed": seed,
        "median_mbps": stats["median_mbps"],
        "schedule": schedule,
    }


def main():

    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "capacity",
        type=Path,
        help="Path to a capacity measurement JSON file",
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducible scheduling",
    )

    args = parser.parse_args()

    try:

        report = json.loads(
            args.capacity.read_text()
        )

        plan = build_plan(report, args.seed)

        plan["source"] = args.capacity.name

        name = f"plan_{args.capacity.stem}_{args.seed}.json"

        path = args.capacity.with_name(name)

        text = json.dumps(
            plan,
            indent=2,
            allow_nan=False,
        ) + "\n"

        if path.exists():

            if path.read_text() != text:
                raise ValueError(
                    "Different plan already exists at this path."
                )

        else:

            with path.open("x") as file:
                file.write(text)

    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
    ) as exc:

        parser.error(f"Cannot create plan: {exc}")

    print(f"Reference: {plan['median_mbps']:.2f} Mbps")

    for row in plan["schedule"]:

        pct = row["load_pct"]

        label = (
            "Uncapped"
            if pct is None
            else f"{pct}% | {row['target_mbps']:.2f} Mbps"
        )

        print(
            f"{row['trial']:02d} | "
            f"Block {row['block']} | {label}"
        )

    print("Plan:", path)


if __name__ == "__main__":
    main()
