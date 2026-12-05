"""Fit a rotation-invariant, scan-level rim evidence check to simulated range data."""

import argparse
import json
import math
from pathlib import Path

import numpy as np


def scan_features(ranges):
    """Curvature evidence from short, contiguous visible arcs, independent of bearing."""
    if len(ranges) != 360:
        raise ValueError("Expected 360 one-degree range bins")
    distance = np.asarray(ranges, dtype=float)
    theta = np.deg2rad(np.arange(360))
    points = np.column_stack((np.cos(theta), np.sin(theta))) * distance[:, None]
    features = {}
    for width in (5, 9, 15):
        windows = np.take(
            points, np.arange(360)[:, None] + np.arange(width), axis=0, mode="wrap"
        )
        valid = np.isfinite(windows).all(axis=(1, 2))
        valid &= (np.linalg.norm(np.diff(windows, axis=1), axis=2) < 12).all(axis=1)
        traces = windows[valid]
        best = 1000.0  # no matching arc
        if len(traces):
            chord = traces[:, -1] - traces[:, 0]
            lengths = np.linalg.norm(chord, axis=1)
            # Test the far-side centre for a 45 mm outer-radius rim. This is the
            # outline seen by a scanner outside the ring. A matching cylinder can pass.
            feasible = (lengths > 5) & (lengths < 90)
            traces, chord, lengths = (
                traces[feasible],
                chord[feasible],
                lengths[feasible],
            )
            if len(traces):
                normal = np.column_stack((chord[:, 1], -chord[:, 0])) / lengths[:, None]
                midpoint = (traces[:, 0] + traces[:, -1]) / 2
                normal *= np.where((normal * midpoint).sum(axis=1) < 0, -1, 1)[:, None]
                centres = (
                    midpoint + normal * np.sqrt(45**2 - (lengths / 2) ** 2)[:, None]
                )
                residual = np.abs(
                    np.linalg.norm(traces - centres[:, None], axis=2) - 45
                )
                best = float(residual.max(axis=1).min())
        features[f"arc_{width}_residual_mm"] = best
    return features


def score(labels, predictions):
    tp = sum(real and pred for real, pred in zip(labels, predictions, strict=True))
    tn = sum(
        not real and not pred for real, pred in zip(labels, predictions, strict=True)
    )
    pos, neg = sum(labels), len(labels) - sum(labels)
    return {
        "tp": int(tp),
        "tn": int(tn),
        "fp": int(neg - tn),
        "fn": int(pos - tp),
        "balanced_accuracy": (tp / pos + tn / neg) / 2 if pos and neg else None,
    }


def quarter_mm(ranges):
    return [None if r is None else round(r * 4) / 4 for r in ranges]


def select_threshold(examples, labels):
    best = None
    for key in examples[0]:
        values = np.array([x[key] for x in examples])
        for cutoff in (0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0):
            metrics = score(labels, (values <= cutoff).tolist())
            if metrics["balanced_accuracy"] is None:
                raise ValueError("Both label classes are required in development")
            rank = (metrics["balanced_accuracy"], -metrics["fp"])
            if best is None or rank > best[0]:
                best = rank, key, cutoff, metrics
    _, key, cutoff, development = best
    return key, cutoff, development


def fit(cases_path, out):
    cases = [
        json.loads(line) for line in cases_path.read_text().splitlines() if line.strip()
    ]
    dev = [row for row in cases if row["split"] == "development"]
    test = [row for row in cases if row["split"] == "held_out"]
    if (
        not dev
        or not test
        or {row["seed"] for row in dev} & {row["seed"] for row in test}
    ):
        raise ValueError("Expected disjoint development and held-out seeds")
    examples = [scan_features(row["range_mm"]) for row in dev]
    labels = [r["rim_hits"] >= 3 for r in dev]
    key, cutoff, development = select_threshold(examples, labels)
    quantized_dev = [scan_features(quarter_mm(row["range_mm"])) for row in dev]
    pi_key, pi_cutoff, pi_dev = select_threshold(quantized_dev, labels)
    # Freeze the feature and threshold before examining the held-out scans.
    predictions = [
        {
            "case_id": row["case_id"],
            "split": row["split"],
            "actual_rim": row["rim_hits"] >= 3,
            "predicted_rim": scan_features(row["range_mm"])[key] <= cutoff,
        }
        for row in test
    ]
    actual = [p["actual_rim"] for p in predictions]
    # The Pi packet decoder reports distance in quarter millimetres. Keep the
    # fitted parameters frozen and measure this one sim-to-sensor difference.
    quantized_test = [scan_features(quarter_mm(row["range_mm"])) for row in test]
    summary = {
        "held_out_quarter_mm": score(
            actual, [r[key] <= cutoff for r in quantized_test]
        ),
        "pi_resolution_fit": {
            "feature": pi_key,
            "threshold_mm": pi_cutoff,
            "development": pi_dev,
            "held_out_quarter_mm": score(
                actual, [r[pi_key] <= pi_cutoff for r in quantized_test]
            ),
        },
        "label": "at least three simulated first returns on the CAD rim",
        "feature": key,
        "threshold_mm": cutoff,
        "candidate_count": len(examples[0]) * 7,
        "development": development,
        "held_out": score(actual, [p["predicted_rim"] for p in predictions]),
        "held_out_existing_arc": score(actual, [row["observed_arc"] for row in test]),
        "development_scans": len(dev),
        "held_out_scans": len(test),
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / "detector-predictions.jsonl").write_text(
        "".join(json.dumps(p) + "\n" for p in predictions)
    )
    (out / "detector.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


def replay(model_path, capture):
    config = json.loads(model_path.read_text())["pi_resolution_fit"]
    with capture.open() as stream:
        for i, line in enumerate(stream, 1):
            bins = [None] * 360
            for point in json.loads(line)["samples"]:
                angle, r = point["angle_deg"], point["distance_mm"]
                if math.isfinite(angle) and 0 < r <= 1500:
                    j = round(angle) % 360
                    if bins[j] is None or r < bins[j]:
                        bins[j] = r
            observed = scan_features(bins)[config["feature"]] <= config["threshold_mm"]
            print(
                json.dumps(
                    {
                        "revolution": i,
                        "valid_bins": sum(r is not None for r in bins),
                        "rim_like_evidence": observed,
                    }
                )
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    train = commands.add_parser("fit")
    train.add_argument("cases", type=Path)
    train.add_argument("out", type=Path)
    read = commands.add_parser("replay")
    read.add_argument("model", type=Path)
    read.add_argument("capture", type=Path)
    args = parser.parse_args()
    if args.command == "fit":
        fit(args.cases, args.out)
    else:
        replay(args.model, args.capture)
