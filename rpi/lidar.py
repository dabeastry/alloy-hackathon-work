"""Display RPLIDAR samples or record complete raw revolutions to a new JSONL file."""

import argparse
import json
from contextlib import ExitStack
from pathlib import Path
from time import monotonic, sleep, time

PORT = "/dev/ttyAMA0"
BAUD_RATE = 460800
STOP = b"\xa5\x25"
START_SCAN = b"\xa5\x20"
SCAN_HEADER = bytes.fromhex("a5 5a 05 00 00 40 81")


def scan(port, capture=None, revolutions=None, *, on_revolution=None, show_points=True):
    try:
        port.write(STOP)
        sleep(0.1)
        port.reset_input_buffer()
        port.write(START_SCAN)
        reply = port.read(7)
        if reply != SCAN_HEADER:
            raise SystemExit(
                f"No valid scan header: {reply.hex(' ') or '(no bytes received)'}"
            )

        if show_points:
            print("Scanning. Press Ctrl+C to stop.", flush=True)
        next_print = 0.0
        completed = 0
        sweep = None

        while True:
            point = port.read(5)
            if len(point) != 5:
                raise SystemExit("Scan timed out.")

            flags, a0, a1, d0, d1 = point
            if (flags & 3) not in (1, 2) or not (a0 & 1):
                raise SystemExit(f"Lost packet sync: {point.hex(' ')}")

            angle_deg = ((a0 | (a1 << 8)) >> 1) / 64
            distance_mm = (d0 | (d1 << 8)) / 4
            now = monotonic()

            if capture is not None or on_revolution is not None:
                if flags & 1:
                    # A new start bit closes the previous turn and belongs to the next one.
                    marker_unix = time()
                    if sweep is not None:
                        if capture is not None:
                            capture.write(
                                json.dumps(sweep, separators=(",", ":")) + "\n"
                            )
                            capture.flush()
                        if on_revolution is not None:
                            on_revolution(sweep)
                        completed += 1
                        if completed == revolutions:
                            return
                    sweep = {
                        "revolution": completed + 1,
                        "started_monotonic_s": now,
                        "started_unix_s": marker_unix,
                        "samples": [],
                    }
                if sweep is not None:
                    sweep["samples"].append(
                        {
                            "angle_deg": angle_deg,
                            "distance_mm": distance_mm,
                            "quality": flags >> 2,
                        }
                    )

            if show_points and distance_mm > 0 and now >= next_print:
                print(f"{angle_deg:6.1f} deg  {distance_mm:7.1f} mm", flush=True)
                next_print = now + 0.2

    except KeyboardInterrupt:
        if show_points:
            print("\nScan stopped.")
    finally:
        port.write(STOP)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--capture", type=Path, help="Create a new JSONL file for full revolutions"
    )
    parser.add_argument(
        "--revolutions", type=int, help="Stop after saving this many complete turns"
    )
    args = parser.parse_args()
    if args.revolutions is not None and (args.capture is None or args.revolutions < 1):
        parser.error("--revolutions needs --capture and a positive count")

    import serial

    with ExitStack() as stack:
        capture = None
        if args.capture is not None:
            try:
                capture = stack.enter_context(args.capture.open("x", encoding="utf-8"))
            except OSError as exc:
                parser.exit(1, f"Cannot create capture file: {exc}\n")
        port = stack.enter_context(serial.Serial(PORT, BAUD_RATE, timeout=3))
        scan(port, capture, args.revolutions)


if __name__ == "__main__":
    main()
