"""
LagLens statistical analysis engine.

Calculates network performance metrics
from UDP probe measurements.
"""

from math import ceil
from statistics import fmean, median, pstdev


def summarize(results):
    """Calculate statistical metrics from probe results."""

    samples = list(results.values())

    if not samples:
        raise ValueError("No probes were sent.")

    times = sorted(
        t for t in samples
        if t is not None
    )

    n = len(times)

    missed = len(samples) - n

    changes = [
        abs(b - a)
        for a, b in zip(samples, samples[1:])
        if a is not None and b is not None
    ]

    return {
        "sent": len(samples),

        "replies": n,

        "missed": missed,

        "missed_pct": (
            100 * missed / len(samples)
        ),

        "min_ms": (
            times[0] if n else None
        ),

        "mean_ms": (
            fmean(times) if n else None
        ),

        "median_ms": (
            median(times) if n else None
        ),

        "max_ms": (
            times[-1] if n else None
        ),

        "stddev_ms": (
            pstdev(times) if n else None
        ),

        "jitter_ms": (
            fmean(changes) if changes else None
        ),

        "p95_ms": (
            times[ceil(0.95 * n) - 1]
            if n >= 20 else None
        ),

        "p99_ms": (
            times[ceil(0.99 * n) - 1]
            if n >= 100 else None
        ),
    }