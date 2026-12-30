# LagLens

[![CI · main](https://github.com/absksync/laglens/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/absksync/laglens/actions/workflows/ci.yml)

**How fast can a download run before it slows down interactive traffic?**

LagLens measures UDP round-trip time while an Android hotspot sends a TCP download to a Mac. It compares each loaded trial with its own idle baseline, then recommends a tested download setting for a selected application profile.

[Run an experiment](docs/runbook.md) · [Architecture and metrics](docs/architecture.md) · [Dashboard](dashboard/app.py) · [Tests](tests/) · [Changelog](CHANGELOG.md)

[Try the offline demo](#try-it) · [View the recorded sample](examples/hotspot.json)

![LagLens Bulk view showing the recommended 809.92 Mbps cap and 756.06 Mbps median received rate](docs/dashboard.webp)

## What happened on one Wi-Fi 6 hotspot

The Mac received **202.46 Mbps** at the 25% setting. All three trials met the Balanced limits, and the median increase in p95 round-trip time was **0.887 ms**. At 50%, throughput roughly doubled to **404.93 Mbps**, but only one trial passed.

![Median increase in p95 RTT by target, from 0.122 ms at 10% to 37.235 ms uncapped. Balanced passed all trials only at 10% and 25%.](docs/latency.svg)

**Why did 50% fail if the median was below 10 ms?** LagLens checks every trial against every active limit. One trial exceeded the p99 budget with a 27.31 ms increase. Another exceeded the p95, p99 and jitter budgets. A median alone would hide both failures.

### Recorded results

The 29 December 2026 batch used three randomized blocks, seven settings and 600 UDP probes per phase. That gives 21 paired trials and 25,200 probes. Each latency column reports the median of three trial-level changes from idle.

| Target | Median received (Mbps) | Δ p95 (ms) | Δ p99 (ms) | Δ jitter (ms) | Balanced passes |
|:--|--:|--:|--:|--:|--:|
| 10% | 80.988 | 0.122 | 0.687 | 0.194 | 3/3 |
| **25%** | **202.459** | **0.887** | **4.368** | **0.694** | **3/3** |
| 50% | 404.932 | 9.981 | 27.312 | 2.190 | 1/3 |
| 75% | 607.215 | 27.133 | 34.503 | 5.705 | 0/3 |
| 90% | 707.976 | 29.857 | 35.492 | 9.175 | 0/3 |
| 100% | 756.061 | 29.899 | 31.898 | 7.890 | 0/3 |
| Uncapped | 727.635 | 37.235 | 55.499 | 9.472 | 0/3 |

The median of three uncapped calibration runs was **809.92 Mbps**. The 100% setting asked iPerf3 to target that rate. The uncapped run omitted the rate target. Bulk selected 100% because its observed median throughput was the highest among eligible settings.

No loaded probes missed the one-second deadline in this batch. One uncapped trial still had a **631.8 ms increase in p99 RTT**. Counting missed replies alone would have hidden that delay.

## Try it

Use Python 3.13 on macOS or Linux. The dashboard includes a recorded sample from 21 paired trials. Once the dependencies are installed, you can explore the sample offline without a phone, iPerf3 or a Wi-Fi connection. Live collection requires a Mac and an Android hotspot.

```bash
git clone https://github.com/absksync/laglens.git
cd laglens
python3.13 -m venv .venv
source .venv/bin/activate
python -m laglens.recommend examples/hotspot.json --profile balanced
```

The command-line demo uses only the Python standard library. The final line should match the recorded result.

```text
Recommended cap: 202.48 Mbps (25%) | Median Rx 202.46 Mbps
```

Install the dashboard dependencies and run the full test suite in the same environment.

```bash
python -m pip install -r requirements-dashboard.txt
python -m pip check
python -m unittest discover -s tests
```

### Explore the sample

```bash
python -m streamlit run dashboard/app.py
```

Open [LagLens locally](http://127.0.0.1:8501). With no local batch, the dashboard automatically loads **Sample · Wi-Fi 6 hotspot**. If you already have local batches, select the sample in the sidebar.

1. Choose **Balanced**, select **50%** in the chart and inspect the two failed trials.
2. Switch to **Bulk**. The selection stays at 50% so you can compare the same three trials under different limits.
3. Select **P99** and **Uncapped**. Compare the largest increase with the three-trial median.

Press Control+C to stop the dashboard. Compare the two ranking rules from the same terminal.

```bash
python -m laglens.recommend examples/hotspot.json --profile balanced
python -m laglens.recommend examples/hotspot.json --profile bulk
```

The sample retains per-trial summaries, including radio readings. It omits device identifiers, addresses, timestamps and individual probe records. You can reproduce profile rankings from these summaries. Recomputing percentiles from individual replies requires the original private reports.

### Inspect your own batch

Follow the [two-device guide](docs/runbook.md) to collect a new batch. LagLens lists local batches first and keeps them under the Git-ignored `data/raw/` directory.

To use the CLI, enter the path of a completed batch directory when prompted.

```bash
printf 'Batch directory under data/raw, including the data/raw/ prefix: '
read -r BATCH
python -m laglens.recommend "$BATCH" --profile balanced
python -m laglens.recommend "$BATCH" --profile bulk --json
```

## How LagLens chooses a setting

The following budgets are configurable project presets. They describe tolerances for this experiment. Actual games and video services can have different requirements.

| Profile | Max Δ p95 | Max Δ p99 | Max Δ jitter | Max loaded misses | Selection among passing settings |
|:--|--:|--:|--:|--:|:--|
| Gaming | 5 ms | 15 ms | 2 ms | 0.5% | Highest tested cap |
| Balanced | 10 ms | 25 ms | 3 ms | 1% | Highest tested cap |
| Video | 20 ms | 40 ms | 5 ms | 1% | Highest tested cap |
| Bulk | — | — | — | 1% | Highest median received Mbps, including uncapped |

For the recorded Balanced profile, **202.48 Mbps** was the highest tested cap that passed all three trials. Values between 25% and 50% were untested. LagLens reports a recommendation and leaves device settings unchanged.

## Scope

This experiment measures the local Wi-Fi path and processing on both endpoints. It cannot isolate queueing, interference or CPU scheduling as the cause of a delay. It also cannot predict latency to an internet game server. Recalibrate after changing the hardware, placement or radio conditions.

**Author** · Abhishek Kumar Singh
