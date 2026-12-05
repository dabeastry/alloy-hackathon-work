"""Verify Antioch artifacts and independently intersect their reported world geometry."""

import argparse
import hashlib
import json
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

UTC = timezone.utc  # noqa: UP017 -- support the host's Python 3.10

ANGLES = np.deg2rad(np.arange(360))
DIRECTIONS = np.column_stack((np.cos(ANGLES), np.sin(ANGLES)))
MAX_RANGE_M = 1.5


def require(condition, message):
    if not condition:
        raise ValueError(message)


def box_distances(origin, box):
    """Independent ray/box slab intersection in the oriented box's local frame."""
    center = np.asarray(box["center_m"], dtype=float)
    size = np.asarray(box["size_m"], dtype=float)
    yaw = float(box["yaw_rad"])
    require(
        center.shape == size.shape == (3,)
        and np.all(np.isfinite(center))
        and np.all(np.isfinite(size))
        and np.all(size > 0)
        and math.isfinite(yaw),
        "Invalid box",
    )
    if abs(origin[2] - center[2]) > size[2] / 2:
        return np.full(360, np.inf)
    c, s = math.cos(yaw), math.sin(yaw)
    rotation = np.array([[c, -s], [s, c]])
    p = (origin[:2] - center[:2]) @ rotation
    directions = DIRECTIONS @ rotation
    lower, upper = np.zeros(360), np.full(360, MAX_RANGE_M)
    for i in range(2):
        d, h = directions[:, i], size[i] / 2
        parallel = abs(d) < 1e-12
        if abs(p[i]) > h:
            upper[parallel] = -np.inf
        moving = ~parallel
        a, b = (-h - p[i]) / d[moving], (h - p[i]) / d[moving]
        lower[moving] = np.maximum(lower[moving], np.minimum(a, b))
        upper[moving] = np.minimum(upper[moving], np.maximum(a, b))
    return np.where(lower <= upper + 1e-12, lower, np.inf)


def audit_scan(scan, boxes):
    origin = np.array(scan["origin_m"], dtype=float)
    require(origin.shape == (3,) and np.isfinite(origin).all(), "Invalid lidar origin")
    ranges = scan["range_mm"]
    labels = scan["hit_kind"]
    require(len(ranges) == len(labels) == 360, "Missing beams")
    require(
        all(
            (d is None and k is None)
            or (
                isinstance(d, (int, float))
                and math.isfinite(d)
                and 0 < d <= 1500
                and k in ("board", "rim")
            )
            for d, k in zip(ranges, labels, strict=True)
        ),
        "Invalid range / label pair",
    )
    expected = {
        k: np.min([box_distances(origin, b) for b in boxes if b["kind"] == k], axis=0)
        for k in ("rim", "board")
    }
    nearest = np.minimum(expected["rim"], expected["board"])
    actual = np.array(ranges, dtype=float)
    finite = np.isfinite(nearest)
    require(np.array_equal(np.isfinite(actual), finite), "Wrong return/miss mask")
    # Float32 scene queries and serialized rounded millimetres both contribute to error.
    err = np.abs(actual[finite] - 1000 * nearest[finite]).max(initial=0)
    require(err <= 0.2, f"First-hit distance differs by {err:.4f} mm")
    for kind, distances in expected.items():
        mask = np.array([k == kind for k in labels])
        require(
            np.all(distances[mask] <= nearest[mask] + 0.0002),
            f"Incorrect first-hit {kind} label",
        )
    gpu = np.array(scan["gpu_range_mm"], dtype=float)
    require(
        gpu.shape == (360,) and np.array_equal(np.isfinite(gpu), finite),
        "Wrong GPU ray mask",
    )
    gpu_error = np.abs(gpu[finite] - 1000 * nearest[finite]).max(initial=0)
    require(
        gpu_error <= 0.2,
        f"GPU distance differs from geometric raycast by {gpu_error:.4f} mm",
    )
    return float(err), float(gpu_error)


def audit(root, run_id=None):
    records = json.loads((root / "submit.json").read_text())
    require(isinstance(records, list) and records, "Missing submission records")
    if run_id is not None:
        records = [record for record in records if record["scenario_run_id"] == run_id]
        require(len(records) == 1, f"Unknown run {run_id}")
    require(
        len({r["scenario_run_id"] for r in records}) == len(records),
        "Duplicate run record",
    )
    require(len({r["invocation_id"] for r in records}) == 1, "Mixed submission IDs")
    ids, shards, runs, events = set(), set(), [], []
    errors = []
    types = Counter()
    for submitted in records:
        run_id = submitted["scenario_run_id"]
        folder = root / run_id
        result = json.loads((folder / "result.json").read_text())
        require(
            result["scenario_run_id"] == run_id
            and result["invocation_id"] == submitted["invocation_id"]
            and result["params"] == submitted["params"],
            "Run identity/params mismatch",
        )
        require(
            result["outcome"] == "passed" and result["phase"] == "completed",
            f"{run_id} did not pass",
        )
        checks = result["results"]["checks"]
        require(
            checks and all(c["passed"] for c in checks),
            f"{run_id} missing or failing checks",
        )
        queued, started, ended = (
            result[k] for k in ("queued_at", "started_at", "completed_at")
        )
        require(0 < queued <= started < ended, f"{run_id} invalid cloud timestamps")
        events.extend([(started, 1), (ended, -1)])
        raw = (folder / "scans.json").read_bytes()
        artifact = result["artifacts"]["scans.json"]
        digest = hashlib.sha256(raw).hexdigest()
        require(
            digest == artifact["sha256"] and len(raw) == artifact["size_bytes"],
            f"{run_id} artifact mismatch",
        )
        batch = json.loads(raw)
        shard = batch["shard"]
        require(
            batch["schema_version"] == 1
            and shard == submitted["params"]["shard"]
            and shard not in shards,
            f"{run_id} invalid or repeated shard",
        )
        shards.add(shard)
        require(
            batch["metrics"]["backend"] == "NVIDIA Warp CUDA"
            and batch["metrics"]["rays"] == 32 * 360
            and batch["metrics"]["viewpoints"] == 32,
            "Unexpected backend or batch size",
        )
        boxes = batch["geometry"]["boxes"]
        require({b["kind"] for b in boxes} == {"rim", "board"}, "Wrong world geometry")
        scans = batch["scans"]
        require(len(scans) == 32, f"{run_id} incomplete shard")
        for i, scan in enumerate(scans):
            case = scan["case_id"]
            require(case not in ids, f"Duplicate case {case}")
            ids.add(case)
            try:
                errors.append(audit_scan(scan, boxes))
                hits = {k for k in scan["hit_kind"] if k}
                group = "rim" if "rim" in hits else "board_only" if hits else "miss"
                require(
                    i % 4 == 3 or group == ("rim", "board_only", "miss")[i % 4],
                    f"Unexpected control {group}",
                )
                types[group] += 1
            except ValueError as e:
                raise ValueError(f"{run_id} {case}: {e}") from e
        runs.append(
            {
                "run_id": run_id,
                "shard": shard,
                "sha256": digest,
                "started_utc": datetime.fromtimestamp(
                    started / 1e6, tz=UTC
                ).isoformat(),
                "completed_utc": datetime.fromtimestamp(
                    ended / 1e6, tz=UTC
                ).isoformat(),
            }
        )
    peak = active = 0
    for _, delta in sorted(events):
        active += delta
        peak = max(active, peak)
    return {
        "passed": True,
        "invocation_id": records[0]["invocation_id"],
        "runs": runs,
        "scans": len(ids),
        "checked_beams": 360 * len(ids),
        "max_physx_distance_error_mm": max(e[0] for e in errors),
        "max_warp_distance_error_mm": max(e[1] for e in errors),
        "scan_classes": dict(types),
        "peak_overlapping_cloud_runs": peak,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "directory", nargs="?", type=Path, default=Path("results/antioch-scan")
    )
    parser.add_argument(
        "--run-id", help="Verify one completed run while others are queued"
    )
    args = parser.parse_args()
    print(json.dumps(audit(args.directory, args.run_id), indent=2))


if __name__ == "__main__":
    main()
