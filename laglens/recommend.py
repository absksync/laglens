"""Choose the highest tested TCP cap that passes every block."""

import argparse
import json
import math
from pathlib import Path
from statistics import median

from .calibration import LOAD_PCTS
from .export import flatten


DEFAULTS = {
    "delta_p95_ms": 10.0,
    "delta_p99_ms": 25.0,
    "delta_jitter_ms": 3.0,
    "loaded_missed_pct": 1.0,
}


def finite(x):
    """Check whether a measurement is a valid finite number."""

    return type(x) in (int, float) and math.isfinite(x)


def evaluate(rows, **overrides):
    """Evaluate all experimental traffic levels."""

    limits = {
        **DEFAULTS,
        **overrides,
    }

    if (
        limits.keys() != DEFAULTS.keys()
        or any(
            not finite(x) or x < 0
            for x in limits.values()
        )
        or limits["loaded_missed_pct"] > 100
    ):
        raise ValueError("Invalid performance limits.")

    levels = (*LOAD_PCTS, None)

    if len(rows) != 3 * len(levels):
        raise ValueError(
            "Expected one complete batch of 21 trials."
        )

    results = []

    for level in levels:

        group = [
            r for r in rows
            if r["load_pct"] == level
        ]

        if sorted(
            r["block"] for r in group
        ) != [1, 2, 3]:

            raise ValueError(
                f"Missing or duplicate block at {level}."
            )

        cap = group[0]["target_mbps"]

        if any(
            r["target_mbps"] != cap
            for r in group
        ):
            raise ValueError(
                "Inconsistent target within a level."
            )

        if level is None:

            if cap is not None:
                raise ValueError(
                    "Unexpected cap on unrestricted trial."
                )

        elif not finite(cap) or cap <= 0:

            raise ValueError("Invalid TCP target.")

        failures = {}

        for row in group:

            reasons = []

            for key, limit in limits.items():

                x = row.get(key)

                if (
                    not finite(x)
                    or (
                        key == "loaded_missed_pct"
                        and not 0 <= x <= 100
                    )
                ):

                    reasons.append(
                        f"{key} unavailable"
                    )

                elif x > limit:

                    reasons.append(
                        f"{key} {x:.4g} > {limit:g}"
                    )

            if reasons:
                failures[row["block"]] = reasons

        results.append({
            "load_pct": level,
            "target_mbps": cap,
            "received_mbps": median(
                r["received_mbps"] for r in group
            ),
            "passed": 3 - len(failures),
            "failures": failures,
        })

    eligible = [
        r for r in results
        if r["target_mbps"] is not None
        and r["passed"] == 3
    ]

    best = max(
        eligible,
        key=lambda r: r["target_mbps"],
        default=None,
    )

    return {
        "limits": limits,
        "levels": results,
        "recommendation": best,
    }


def main():

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "folder",
        type=Path,
    )

    parser.add_argument(
        "--json",
        action="store_true",
    )

    for key, default in DEFAULTS.items():

        parser.add_argument(
            "--" + key.replace("_", "-"),
            type=float,
            default=default,
        )

    args = parser.parse_args()

    try:

        plan = json.loads(
            (args.folder / "plan.json").read_text()
        )

        rows = []

        for item in plan["schedule"]:

            file = (
                args.folder
                / f"trial_{item['trial']:02d}.json"
            )

            rows.append(
                flatten(
                    item,
                    json.loads(file.read_text()),
                )
            )

        report = evaluate(
            rows,
            **{
                k: getattr(args, k)
                for k in DEFAULTS
            },
        )

    except (
        OSError,
        KeyError,
        TypeError,
        ValueError,
        AttributeError,
    ) as exc:

        parser.error(str(exc))

    if args.json:

        print(
            json.dumps(
                report,
                indent=2,
                allow_nan=False,
            )
        )

        return

    for row in report["levels"]:

        label = (
            "Uncapped"
            if row["load_pct"] is None
            else f"{row['load_pct']}%"
        )

        print(
            f"{label:9} "
            f"{row['passed']}/3 | "
            f"Median Rx {row['received_mbps']:.2f} Mbps"
        )

        for block, reasons in row["failures"].items():

            print(
                f"  Block {block} | {', '.join(reasons)}"
            )

    best = report["recommendation"]

    if best is None:

        print("No tested cap passed all three blocks.")

    else:

        print(
            f"Recommended cap: "
            f"{best['target_mbps']:.2f} Mbps "
            f"({best['load_pct']}%)"
        )


if __name__ == "__main__":
    main()
