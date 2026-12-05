# Raspberry Pi bench handoff

## Observe the hoop

From the repository root on the Pi, run the read-only observer for ten complete lidar revolutions. It uses the existing frozen scan model and prints one JSON line per turn. The Pi needs Python 3, NumPy and pyserial.

```bash
/usr/bin/python3 rpi/ring_watch.py --port /dev/ttyAMA0 --revolutions 10
```

`rim_like_arc` means the scan contains an arc consistent with the rim. Similar round objects can also produce this result. `no_rim_evidence` means the check evaluated the scan and found no match. `insufficient_scan` means it lacked enough adjacent returns. A quick comparison is ten turns with the hoop present and ten after removing it from the same scene.

To save the raw data and rerun exactly the same observation offline, use a fresh capture filename.

```bash
/usr/bin/python3 rpi/lidar.py --capture hoop-present.jsonl --revolutions 10
/usr/bin/python3 rpi/ring_watch.py --replay hoop-present.jsonl --revolutions 10
```

For a read-only deterministic check with fewer single-scan alerts, add `--confirm-turns 3`. The extra field `confirmed_rim_like_evidence` stays null until three consecutive observations agree. Missing data resets the counter. An unchanged round object can still produce repeated false positives. Use `--bench-presets` to print the current tape measurements without opening the serial port.

## Fixed bench presets

The team's latest reported distances are measured horizontally from below release to first floor touch.

| Command delay | Measured distance |
|---|---:|
| 0 s | 52 cm |
| 0.15 s | 49 cm |
| 0.30 s | 29 cm |

Use the canonical simulation inputs when reproducing a preset. [Bench calibration](../prep/bench_range_world.json)

The team’s standalone bench script drives both servo channels together from a fixed preset and begins its repeating hardware loop immediately when executed or imported. The observer reads only the lidar. [Servo script](servos.py) · [Observer](ring_watch.py)
