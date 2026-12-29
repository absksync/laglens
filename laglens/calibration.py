"""Calibrate load targets from repeated TCP receiver rates in Mbps."""

from math import isfinite
from statistics import mean, median, stdev

LOAD_PCTS = (10, 25, 50, 75, 90, 100)


def calibrate(rates_mbps):
    rates = list(rates_mbps)

    if len(rates) < 3:
        raise ValueError("Provide at least three receiver rates.")

    for rate in rates:
        if type(rate) not in (int, float) or not isfinite(rate) or rate <= 0:
            raise ValueError(
                "Each receiver rate must be a positive finite number."
            )

    reference = median(rates)
    average = mean(rates)
    spread = stdev(rates)

    return {
        "trials": len(rates),
        "min_mbps": min(rates),
        "max_mbps": max(rates),
        "mean_mbps": average,
        "median_mbps": reference,
        "sample_sd_mbps": spread,
        "cv_pct": 100 * spread / average,
        "targets_mbps": {
            p: reference * p / 100
            for p in LOAD_PCTS
        },
    }
