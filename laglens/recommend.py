"""Select a tested traffic setting using three paired trials per level."""

import argparse
import json
import math
from pathlib import Path
from statistics import median

from .calibration import LOAD_PCTS
from .export import flatten
from .profiles import PROFILES


DEFAULTS = PROFILES["balanced"]


def finite(x):
    """Check whether a value is a valid finite number."""

    return type(x) in (int, float) and math.isfinite(x)


def evaluate(rows, profile="balanced", **overrides):
    """Evaluate experimental results using a selected profile."""

    if (
        profile not in PROFILES
        or overrides.keys() - DEFAULTS.keys()
    ):
        raise ValueError("Unknown profile or threshold.")

    limits = {
        **PROFILES[profile],
        **overrides,
    }

    if (
        any(
            not finite(x) or x < 0
            for x in limits.values()
        )
        or limits["loaded_missed_pct"] > 100
    ):
        raise ValueError("Invalid performance limits.")

    levels = (*LOAD_PCTS, None)

    if len(rows) != 3 * len(levels):
        raise ValueError(
            "Expected a complete batch."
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

        rates = [
            r["received_mbps"]
            for r in group
        ]

        if any(
            not finite(x) or x <= 0
            for x in rates
        ):
            raise ValueError(
                "Invalid receiver throughput."
            )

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
            "received_mbps": median(rates),
            "passed": 3 - len(failures),
            "failures": failures,
        })

    bulk = profile == "bulk"

    score = (
        "received_mbps"
        if bulk
        else "target_mbps"
    )

    eligible = [
        r for r in results
        if r["passed"] == 3
        and (
            bulk
            or r["target_mbps"] is not None
        )
    ]

    best = max(
        eligible,
        key=lambda r: r[score],
        default=None,
    )

    return {
        "profile": profile,
        "limits": limits,
        "rank_by": score,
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
        "--profile",
        choices=PROFILES,
        default="balanced",
    )

    parser.add_argument(
        "--json",
        action="store_true",
    )

    for key in DEFAULTS:

        parser.add_argument(
            "--" + key.replace("_", "-"),
            type=float,
        )

    args = parser.parse_args()

    overrides = {
        k: vars(args)[k]
        for k in DEFAULTS
        if vars(args)[k] is not None
    }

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
            args.profile,
            **overrides,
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

    print(
        "Profile:",
        args.profile,
        "| Limits:",
        report["limits"],
    )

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

        print(
            "No eligible setting passed all three blocks."
        )

    elif best["target_mbps"] is None:

        print(
            f"Recommended: uncapped | "
            f"Median Rx {best['received_mbps']:.2f} Mbps"
        )

    else:

        print(
            f"Recommended cap: "
            f"{best['target_mbps']:.2f} Mbps "
            f"({best['load_pct']}%)"
            f" | Median Rx {best['received_mbps']:.2f} Mbps"
        )


if __name__ == "__main__":
    main()
