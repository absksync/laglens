# Changelog

## 1.0.0

LagLens measures how a local Wi-Fi download affects round-trip latency. You can [explore a recorded experiment](README.md#try-it) on macOS or Linux, or [collect a new batch](docs/runbook.md) with a Mac and an Android hotspot.

### Measurement and analysis

- Calibrate a single reverse TCP stream with iPerf3 and use the median receiver rate to set six download targets.
- Compare those targets with uncapped traffic in three randomized blocks. Resume interrupted batches from saved trials.
- Pair each loaded UDP measurement with an idle baseline. Record p95 and p99 round-trip times, jitter and missed replies alongside Wi-Fi radio snapshots.
- Compare Gaming, Balanced, Video and Bulk profiles. Inspect failed limits for each trial in the CLI or interactive dashboard.

### Recorded example

The bundled sample summarizes 21 paired trials and 25,200 probes. At a 202.48 Mbps target, the Mac received a median of 202.46 Mbps and all three trials met the Balanced limits. At the next tested target, 404.96 Mbps, only one trial passed.

The sample supports offline analysis without device addresses or individual probe records. Results describe this local link and the two endpoints. LagLens leaves network settings unchanged.
