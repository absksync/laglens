# Run a two-device Wi-Fi experiment

[Results and installation](../README.md) · [How measurements work](architecture.md)

Use a Mac and an Android phone you control. The phone provides both the Wi-Fi hotspot and the two servers. All test traffic stays between these devices. Other apps may still use mobile data.

## 1. Prepare both devices while online

**Mac.** Complete the Python environment setup in the README. Install iPerf3 if needed and verify the Swift tools for the CoreWLAN helper.

```bash
brew install iperf3
iperf3 --version
xcrun swift --version
```

If Swift is unavailable, install Apple Command Line Tools with `xcode-select --install` and finish the installer. Run subsequent Mac commands in the same terminal, from the repository root with the virtual environment active.

**Android.** In Termux, install the dependencies. Copy [udp_server.py](../laglens/udp_server.py) from the same checkout to the phone's Downloads folder. This one file is sufficient for the echo service.

```bash
pkg update
pkg install python iperf3
termux-setup-storage
```

If prompted, grant access to the downloaded file. Then copy it into the Termux home directory.

```bash
cp ~/storage/downloads/udp_server.py ~/udp_server.py
python ~/udp_server.py --help
```

## 2. Connect and identify both endpoints

Enable a password-protected hotspot and connect only the test Mac. Keep the devices in fixed positions and pause unrelated transfers. On the Mac, open the connected Wi-Fi network's TCP/IP details. **Router** is the phone's IPv4 address. **IP address** is the Mac's IPv4 address. Use the current values after every reconnection.

**Termux session A.** Enter the Router address when prompted. Leave this server running for the whole batch.

```bash
printf 'Phone hotspot IPv4: '
read -r PHONE
iperf3 -s -B "$PHONE" -p 5201
```

**Mac.** Enter the same phone address.

```bash
printf 'Phone hotspot IPv4: '
read -r PHONE
python -m laglens.wifi
python -m laglens.check "$PHONE"
```

The connection check requests 5 Mbps for five seconds. Confirm that a positive receiver rate is printed. A 5 Mbps test verifies connectivity only.

## 3. Measure capacity and preview the schedule

Run on the Mac. The default calibration measures three 15-second reverse TCP transfers with three warm-up seconds omitted and ten seconds between transfers.

```bash
python -m laglens.capacity "$PHONE"
```

Copy just the relative path printed after `Saved` into the prompt below. Using that path explicitly avoids selecting an older calibration by accident.

```bash
printf 'Path to the saved capacity JSON: '
read -r CAPACITY
python -m laglens.plan "$CAPACITY" --seed 42
PLAN="$(dirname "$CAPACITY")/plan_$(basename "$CAPACITY" .json)_42.json"
BATCH="$(dirname "$PLAN")/batch_$(basename "$PLAN" .json)"
python -m laglens.batch "$PLAN"
```

Expect a preview with 21 scheduled trials. The preview generates no load. Keep the original capacity file beside the plan because the runner checks their consistency.

## 4. Start the UDP echo service

**Termux session B.** Open a second session without stopping iPerf3. Enter the phone address first, then the Mac address. The echo service accepts numbered probes from that Mac on UDP port 5202.

```bash
printf 'Phone hotspot IPv4: '
read -r PHONE
printf 'Mac Wi-Fi IPv4: '
read -r MAC_IP
python ~/udp_server.py "$PHONE" "$MAC_IP"
```

The UDP server exits after 120 seconds without an incoming datagram. Restart it if you pause. Keep Termux active and both devices awake.

**Mac.** Check for three replies before starting the batch. The printed Mac source IP should match the address supplied in Termux.

```bash
python -m laglens.udp_client "$PHONE" --count 3
```

## 5. Run and resume

Budget about 30–35 minutes, plus calibration and setup. The phone may send tens of gigabytes over the local Wi-Fi link. Monitor device temperature and keep placement stable.

Start with one paired trial. A first run should create `plan.json` and `trial_01.json` under the batch directory.

```bash
python -m laglens.batch "$PLAN" --phone "$PHONE" --limit 1
python -m laglens.batch "$PLAN"
```

After the checkpoint succeeds, wait at least ten seconds before resuming. The next command runs up to 21 **pending** trials. Repeating it skips completed checkpoints. Keep the same schedule and network conditions.

```bash
python -m laglens.batch "$PLAN" --phone "$PHONE" --limit 21
python -m laglens.batch "$PLAN"
```

Confirm `Completed: 21/21`. Stop the two Termux servers with Control+C. If the test was interrupted, restart both services as needed and resume with the same plan. If placement or channel conditions changed substantially, recalibrate and collect a separate batch.

## 6. Compare profiles and inspect the dataset

```bash
python -m laglens.export "$BATCH"
python -m laglens.recommend "$BATCH" --profile balanced
python -m laglens.recommend "$BATCH" --profile gaming --json
python -m streamlit run dashboard/app.py
```

Export writes `summary.csv` inside the batch. The dashboard reads the plan and trial JSON files directly. Open [the local dashboard](http://127.0.0.1:8501). Press Control+C in the Mac terminal when finished.

To compare the complete dashboard and CLI reports, use a new Python process with the same batch path and default profile settings. Run this in the same Mac terminal after stopping the dashboard.

```bash
python - "$BATCH" <<'PY'
import json
import subprocess
import sys
from pathlib import Path
from dashboard.app import model

folder = Path(sys.argv[1]).resolve()
data = model(folder.parent, {"batch": folder.name})
if data.get("error") or data["batch"] != folder.name:
    raise SystemExit(data.get("error") or "Check the batch path.")
for name in ("gaming", "balanced", "video", "bulk"):
    cmd = [sys.executable, "-m", "laglens.recommend", str(folder),
           "--profile", name, "--json"]
    cli = json.loads(subprocess.check_output(cmd))
    if cli != json.loads(json.dumps(data["reports"][name])):
        raise SystemExit(f"Mismatch for {name}")
    print(name, "matches")
PY
```

## Troubleshooting

| Symptom | Check |
|:--|:--|
| TCP connection refused | Confirm session A is listening on the current phone address and port 5201. A one-shot server stops after the first test. |
| UDP replies time out | Verify both addresses and restart session B. Make sure the source IP printed by the Mac matches the allowed IP on Android. |
| No usable Wi-Fi snapshot | Confirm the Mac is connected by Wi-Fi and run `python -m laglens.wifi --json` before starting another trial. |
| No batch in the dashboard | Run from the repository root. Verify that `data/raw/batch_*/plan.json` and all corresponding trial files exist. |
| Batch stopped on a checkpoint error | Preserve the original files. Verify the plan, its source calibration and the batch belong together before retrying. |
| No eligible setting | Inspect the individual failed trials. Keep the original profile limits when reporting the result. |
