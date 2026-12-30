# How LagLens measures latency under load

[Overview](../README.md) · [Experiment instructions](runbook.md)

## One paired trial

The Mac initiates the TCP connection. Reverse mode makes Android the bulk data sender. The UDP echo travels in both directions, so its round-trip time includes the loaded downlink.

```mermaid
sequenceDiagram
    participant M as Mac controller
    participant U as Android UDP echo
    participant T as Android iPerf3
    M->>M: Capture Wi-Fi state
    loop 600 idle probes
        M->>U: Numbered datagram
        U-->>M: Echo to source port
    end
    M->>T: Request reverse TCP transfer
    par 45 second transfer
        T-->>M: Single TCP stream
    and UDP measurement
        M->>M: Wait about 5 seconds
        loop 600 loaded probes
            M->>U: Numbered datagram
            U-->>M: Echo to source port
        end
    end
    M->>M: Check overlap and capture Wi-Fi state
    M->>M: Save paired report
```

### How timing is checked

- The Mac uses a monotonic clock for both send and receive times. The two devices need no clock synchronization.
- The client schedules probes at least 50 ms apart. It accepts the first matching response within one second, even if replies arrive out of order. A later duplicate cannot replace it.
- The controller compares the iPerf3 receiver duration with elapsed process time and UDP start and end offsets. It accepts a 44–46 second TCP duration and requires conservative 250 ms margins on either side of the UDP window.
- This check establishes timing overlap. Throughput can still fluctuate during that window. The report retains the interval rates for investigation.

## From calibration to recommendation

```mermaid
flowchart TD
    A["Three reverse TCP transfers"] --> B["Median receiver rate"]
    B --> C["Three randomized blocks"]
    C --> D["Batch controller"]
    E["CoreWLAN snapshots"] --> D
    F["Idle and loaded probes"] --> D
    D --> G["Plan and paired trial files"]
    G --> H["Validate and flatten trials"]
    H --> I["CSV export"]
    H --> J["Evaluate profile limits"]
    H --> M["Export trial summaries"]
    M --> N["Validate offline sample"]
    N --> J
    J --> K["Command line"]
    J --> L["Streamlit dashboard"]
```

| Responsibility | Implementation |
|:--|:--|
| Validate the destination and parse iPerf3 JSON | [check.py](../laglens/check.py) |
| Collect Wi-Fi state and calculate SNR | [wifi.py](../laglens/wifi.py), [wifi_snapshot.swift](../laglens/wifi_snapshot.swift) |
| Measure TCP capacity and compute targets | [capacity.py](../laglens/capacity.py), [calibration.py](../laglens/calibration.py) |
| Schedule trials and resume from disk | [plan.py](../laglens/plan.py), [batch.py](../laglens/batch.py) |
| Measure RTT and echo numbered probes | [udp_client.py](../laglens/udp_client.py), [udp_server.py](../laglens/udp_server.py) |
| Coordinate load and compute per-phase statistics | [load.py](../laglens/load.py), [metrics.py](../laglens/metrics.py) |
| Validate reports and produce CSV rows | [export.py](../laglens/export.py) |
| Export and validate offline summaries | [sample.py](../laglens/sample.py), [dataset.py](../laglens/dataset.py) |
| Apply budgets and rank eligible settings | [profiles.py](../laglens/profiles.py), [recommend.py](../laglens/recommend.py) |
| Display comparisons and inspect individual trials | [app.py](../dashboard/app.py) |

## Reading a report

**Receiver throughput** uses the iPerf3 receiver result divided by 1,000,000. A configured TCP target and a CoreWLAN Mac transmit rate represent different quantities. In this experiment most of the TCP payload flows toward the Mac.

**Round-trip percentiles** use the nearest rank on timely replies. With 600 replies, p95 is the 570th sorted RTT and p99 the 594th. The code requires at least 20 replies for p95 and 100 for p99. Missing replies stay out of the RTT distribution and count separately as misses.

**Jitter** is LagLens's mean absolute RTT change between adjacent probes in send order. A missing reply breaks the sequence. For RTTs of 5, missing, 20 and 23 ms, only the last pair contributes, giving 3 ms.

**Paired change** is the loaded value minus the idle value within the same trial. The chart takes the median of those three changes at each setting. Subtracting the two group medians can produce a different result. At 50%, the recorded group medians were 8.387 and 17.479 ms. Their difference is 9.092 ms, while the median paired change is 9.981 ms.

**Eligibility** requires one trial from each of blocks 1, 2 and 3 per setting. Every active metric must be available and within its limit for all three trials. Equality passes. When no setting qualifies, the evaluator returns no recommendation.

## Reproducibility and failure handling

The default seed of 42 fixes the shuffled sequence within each block. It does not reproduce the radio environment. The runner rebuilds the plan from the original calibration and seed, locks the plan during execution and checks existing checkpoints before resuming. A completed trial is written to a temporary file and renamed into place.

## Two ways to reproduce a recommendation

Both the CLI and dashboard pass trial summaries to the same `evaluate` function.

- **Local batch.** `read_batch` reads the schedule and calls `flatten` on each trial report. CSV export can include a partial batch. Recommendations require a complete batch. A standalone `load_*.json` report cannot replace a scheduled checkpoint.
- **Offline sample.** `read_sample` checks the format, allowed fields, probe counts, paired changes and coverage of all seven settings across three blocks. The exporter compares all four profile reports before and after serialization. The [recorded sample](../examples/hotspot.json) preserves the inputs to the ranking rules. It omits individual probe timings, so recalculating percentiles requires the original reports.
