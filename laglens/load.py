"""Compare 600 idle probes with 600 probes during a reverse TCP transfer."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import tempfile
import time

from .check import hotspot_ip, receiver_mbps
from .metrics import summarize
from .udp_client import measure
from .wifi import collect


def check_window(seconds, total, first, last):

    latest_start = total - seconds

    if not (
        44 <= seconds <= 46
        and 0 <= first < last <= total
        and latest_start + 0.25 <= first
        and last + 0.25 <= seconds
    ):
        raise ValueError(
            "Cannot confirm TCP coverage. Discard this pair."
        )


def bitrate_args(mbps):
    """Generate optional iPerf3 bitrate arguments."""

    if mbps is None:
        return []

    if not 0.001 <= mbps <= 10000:
        raise ValueError("Invalid TCP target.")

    return ["-b", str(round(mbps * 1_000_000))]


def loaded(phone, mbps):

    cmd = [
        "iperf3",
        "-4",
        "-c", phone,
        "-R",
        "-P", "1",
        *bitrate_args(mbps),
        "-t", "45",
        "-i", "1",
        "--connect-timeout", "3000",
        "-J",
    ]

    with tempfile.TemporaryFile(mode="w+") as out:

        start = time.monotonic()

        proc = subprocess.Popen(
            cmd,
            stdout=out,
            stderr=subprocess.PIPE,
            text=True,
        )

        try:
            time.sleep(5)

            if proc.poll() is None:

                first = time.monotonic() - start
                probes = measure(phone, 600)
                last = time.monotonic() - start

            else:
                probes = None

            _, error = proc.communicate(timeout=20)
            total = time.monotonic() - start

        finally:

            if proc.poll() is None:
                proc.kill()

            proc.wait()
            proc.stderr.close()

        out.seek(0)
        raw = out.read()

    if proc.returncode or probes is None:

        try:
            detail = json.loads(raw).get("error")
        except (ValueError, AttributeError):
            detail = None

        raise ValueError(
            detail or error.strip() or "TCP ended early."
        )

    rate = receiver_mbps(raw)
    report = json.loads(raw)

    seconds = report["end"]["sum_received"]["seconds"]

    check_window(seconds, total, first, last)

    intervals = [
        i["sum"]["bits_per_second"] / 1e6
        for i in report["intervals"]
    ]

    if not intervals:
        raise ValueError("Missing TCP intervals.")

    return probes, {
        "target_mbps": mbps,
        "received_mbps": rate,
        "tcp_s": seconds,
        "process_s": total,
        "udp_start_s": first,
        "udp_end_s": last,
        "interval_mbps": intervals,
    }


def phase(probes):

    stats = summarize(probes)

    if stats["sent"] != 600 or stats["p95_ms"] is None:
        raise ValueError(
            "Insufficient UDP data. Check the echo server."
        )

    return {
        "summary": stats,
        "probes_ms": probes,
    }


def main():

    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument("phone", type=hotspot_ip)
    parser.add_argument("--mbps", type=float, default=405)

    args = parser.parse_args()

    if not 0.001 <= args.mbps <= 10000:
        parser.error(
            "Choose a target between 0.001 and 10000 Mbps."
        )

    stamp = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%S_%fZ"
    )

    try:

        before = collect()

        print("Idle: keep other traffic quiet.", flush=True)

        idle = phase(measure(args.phone, 600))

        print("Loaded: starting TCP and UDP.", flush=True)

        probes, tcp = loaded(args.phone, args.mbps)

        busy = phase(probes)

        a = idle["summary"]["p95_ms"]
        b = busy["summary"]["p95_ms"]

        data = {
            "start_utc": stamp,
            "wifi_before": before,
            "wifi_after": collect(),
            "tcp": tcp,
            "idle": idle,
            "loaded": busy,
            "delta_p95_ms": b - a,
        }

        path = Path("data/raw") / f"load_{stamp}.json"

        path.parent.mkdir(parents=True, exist_ok=True)

        text = json.dumps(data, indent=2, allow_nan=False)

        with path.open("x") as file:
            file.write(text + "\n")

    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        RuntimeError,
        subprocess.TimeoutExpired,
    ) as exc:

        parser.exit(1, f"Experiment failed: {exc}\n")

    print(f"TCP receiver: {tcp['received_mbps']:.2f} Mbps")

    print(
        f"Idle p95: {a:.3f} ms | "
        f"Loaded p95: {b:.3f} ms | "
        f"Change: {b-a:+.3f} ms"
    )

    print(
        "Missed (idle, loaded):",
        idle["summary"]["missed"],
        busy["summary"]["missed"],
    )

    if 0 in tcp["interval_mbps"]:
        print("Warning: a TCP interval reported zero throughput.")

    print("Saved", path)


if __name__ == "__main__":
    main()
