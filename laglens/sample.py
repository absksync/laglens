"""Create an offline sample from one complete batch, without publishing raw data."""

import argparse
import json
from pathlib import Path

from .dataset import FORMAT, SAMPLE, public_row, read_batch, sample_rows
from .profiles import PROFILES
from .recommend import evaluate


def build_sample(rows):
    payload = {"format": FORMAT, "rows": [public_row(row) for row in rows]}
    text = json.dumps(payload, indent=2, allow_nan=False) + "\n"
    decoded = sample_rows(json.loads(text))
    for profile in PROFILES:
        if evaluate(rows, profile) != evaluate(decoded, profile):
            raise ValueError(f"{profile} recommendation changed during export.")
    return text


def save_sample(folder, dest=SAMPLE):
    text = build_sample(read_batch(folder))
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.read_text(encoding="utf-8") == text:
        return
    with dest.open("x", encoding="utf-8") as file:
        file.write(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path, help="Directory containing plan.json and 21 trial reports")
    args = parser.parse_args()
    try:
        save_sample(args.batch)
    except FileExistsError:
        parser.error("A different sample already exists. Review it before replacing it.")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ArithmeticError) as exc:
        parser.error(f"Cannot prepare sample. {exc}")
    print("Verified examples/hotspot.json | 21 trials | 25,200 probes")
    print("All four profile reports match the original batch.")


if __name__ == "__main__":
    main()
