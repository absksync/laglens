"""Project presets for the LagLens hotspot experiment."""


def budgets(p95, p99, jitter, missed):
    """Create a set of network performance requirements."""

    return {
        "delta_p95_ms": p95,
        "delta_p99_ms": p99,
        "delta_jitter_ms": jitter,
        "loaded_missed_pct": missed,
    }


PROFILES = {
    "gaming": budgets(5, 15, 2, 0.5),
    "balanced": budgets(10, 25, 3, 1),
    "video": budgets(20, 40, 5, 1),
    "bulk": {
        "loaded_missed_pct": 1,
    },
}
