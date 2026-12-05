"""Report rim-like evidence once per complete lidar turn."""

import argparse
import json
import math
import pkgutil
import sys
from itertools import islice
from pathlib import Path

if __package__:
    from . import lidar
else:
    import lidar

ROOT = Path(__file__).resolve().parents[1]
if (ROOT / "prep" / "train_rim_visibility.py").is_file():
    sys.path.insert(0, str(ROOT / "prep"))


def read_profile(relative_path):
    path = ROOT / relative_path
    if path.is_file():
        return json.loads(path.read_bytes())
    raw = pkgutil.get_data("ring_watch", path.name)
    if raw is None:
        raise FileNotFoundError(f"Missing bundled {path.name}")
    return json.loads(raw)


def load_model(override):
    model = (
        json.loads(override.read_bytes())
        if override
        else read_profile("results/scan-visibility/detector.json")
    )
    return model["pi_resolution_fit"]


def classify(sweep, model):
    from train_rim_visibility import scan_features

    bins = [None] * 360
    for point in sweep["samples"]:
        angle, distance = point["angle_deg"], point["distance_mm"]
        if math.isfinite(angle) and 0 < distance <= 1500:
            index = round(angle) % 360
            if bins[index] is None or distance < bins[index]:
                bins[index] = distance
    window = int(model["feature"].split("_")[1])
    doubled = bins + bins[: window - 1]
    enough = any(
        all(v is not None for v in doubled[i : i + window]) for i in range(360)
    )
    present = scan_features(bins)[model["feature"]] <= model["threshold_mm"]
    return {
        "revolution": sweep["revolution"],
        "valid_bins": sum(value is not None for value in bins),
        "rim_like_evidence": present if enough else None,
        "status": (
            "insufficient_scan"
            if not enough
            else "rim_like_arc"
            if present
            else "no_rim_evidence"
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revolutions", type=int, default=10)
    parser.add_argument("--model", type=Path, help="Override the bundled fitted model")
    parser.add_argument(
        "--bench-presets",
        action="store_true",
        help="Print the reported fixed bench measurements and exit",
    )
    parser.add_argument(
        "--confirm-turns",
        type=int,
        default=1,
        help="Also report when this many consecutive turns agree",
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--port", default=lidar.PORT, help="Pi lidar serial device")
    source.add_argument(
        "--replay", type=Path, help="Read complete turns from a saved capture"
    )
    args = parser.parse_args()
    if args.revolutions < 1:
        parser.error("--revolutions must be positive")
    if args.bench_presets:
        profile = read_profile("prep/bench_range_world.json")
        print(
            json.dumps(
                {
                    "reference": profile["distance_reference"],
                    "endpoint": profile["distance_endpoint"],
                    "observations": profile["observations"],
                },
                indent=2,
            )
        )
        return
    if not 1 <= args.confirm_turns <= args.revolutions:
        parser.error("--confirm-turns must be between 1 and --revolutions")
    model = load_model(args.model)
    previous, count = None, 0

    def emit(sweep):
        nonlocal previous, count
        result = classify(sweep, model)
        observed = result["rim_like_evidence"]
        if args.confirm_turns > 1:
            if observed is None:
                count = 0
            elif observed == previous:
                count += 1
            else:
                count = 1
            previous = observed
            result["confirmed_rim_like_evidence"] = (
                observed if count >= args.confirm_turns else None
            )
        print(json.dumps(result), flush=True)

    if args.replay:
        with args.replay.open() as stream:
            for line in islice(stream, args.revolutions):
                emit(json.loads(line))
        return

    import serial

    with serial.Serial(args.port, lidar.BAUD_RATE, timeout=3) as port:
        lidar.scan(
            port, revolutions=args.revolutions, on_revolution=emit, show_points=False
        )


if __name__ == "__main__":
    main()
