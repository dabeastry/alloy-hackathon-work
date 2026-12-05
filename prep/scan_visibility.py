"""Measure 80 mm CAD hoop visibility in simulated 360-degree first-return scans."""

import argparse
import json
import math
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import mujoco
import numpy as np
from hoop_observation import rim_like_arc
from view_middle_finger import load_scene, reset_trial

RAYS = 360
ANGLES = np.arange(RAYS) * (math.tau / RAYS)
DIRECTIONS = np.column_stack((np.cos(ANGLES), np.sin(ANGLES), np.zeros(RAYS))).ravel()
GROUPS = np.array([1, 1, 1, 0, 0, 1], dtype=np.uint8)
MIN_RANGES_MM = (0, 150)
MAX_RANGE_M = 1.5
CLUTTER_RADIUS_M = 0.045
SPLIT_SEEDS = {"development": 230_001, "held_out": 924_001}


def placements(per_split):
    for split, split_seed in SPLIT_SEEDS.items():
        for index in range(per_split):
            seed = split_seed + index * 2
            rng = random.Random(seed)
            distance = rng.uniform(0.10, 0.65)
            angle = math.radians(rng.uniform(-80, 80))
            center = [
                -distance * math.cos(angle),
                distance * math.sin(angle),
                rng.uniform(0.035, 0.090),
            ]
            variant = rng.choice(
                (
                    "aligned",
                    "aligned",
                    "near_rim",
                    "below_rim",
                    "above_rim",
                    "above_board",
                    "fixed",
                )
            )
            height_mm = {
                "aligned": 1000 * center[2],
                "near_rim": 1000 * center[2] + rng.uniform(-3, 3),
                "below_rim": 1000 * center[2] - 12,
                "above_rim": 1000 * center[2] + 14,
                "above_board": 1000 * center[2] + 90,
                "fixed": 35,
            }[variant]
            clutter = None
            if rng.random() < 0.25:
                # Put a same-diameter cylinder on the sightline when there is room.
                sensor = np.array([0.0, 0.05])
                relative = np.array(center[:2]) - sensor
                if np.linalg.norm(relative) > 0.25:
                    clutter = (sensor + relative * 0.55).tolist()
                else:
                    clutter = (sensor + relative + [-0.13, 0.10]).tolist()
            yield {
                "split": split,
                "seed": seed,
                "scene_index": index,
                "rim_center_m": center,
                "scan_height_mm": height_mm,
                "height_case": variant,
                "board_yaw_deg": rng.uniform(-180, 180),
                "clutter_xy_m": clutter,
                "clutter_radius_m": CLUTTER_RADIUS_M if clutter else None,
            }


def cast(model, data, origin, bodyexclude=-1):
    ids = np.empty(RAYS, dtype=np.int32)
    distances = np.empty(RAYS)
    mujoco.mj_multiRay(
        model,
        data,
        origin,
        DIRECTIONS,
        GROUPS,
        True,
        bodyexclude,
        ids,
        distances,
        None,
        RAYS,
        MAX_RANGE_M,
    )
    return distances, ids


def measure_chunk(cases):
    model = load_scene()
    data = mujoco.MjData(model)
    reset_trial(model, data)
    assembly = model.body("hoop_assembly")
    sensor = model.site("lidar_optical_center")
    excluded = model.body("lidar").id
    rim_id = model.geom("cad_rim").id
    board_id = model.geom("cad_backboard").id
    obstacle = mujoco.MjModel.from_xml_string(
        '<mujoco><worldbody><body name="post"><geom type="cylinder" size=".045 .1" pos="0 0 .1"/></body></worldbody></mujoco>'
    )
    obs_data = mujoco.MjData(obstacle)
    rows = []
    for case in cases:
        assembly.pos[:] = case["rim_center_m"]
        half = math.radians(case["board_yaw_deg"]) / 2
        assembly.quat[:] = [math.cos(half), 0, 0, math.sin(half)]
        sensor.pos[2] = case["scan_height_mm"] / 1000
        mujoco.mj_forward(model, data)
        origin = data.site("lidar_optical_center").xpos
        distances, ids = cast(model, data, origin, excluded)
        if case["clutter_xy_m"] is not None:
            obstacle.body("post").pos[:2] = case["clutter_xy_m"]
            mujoco.mj_forward(obstacle, obs_data)
            post_distances, _ = cast(obstacle, obs_data, origin)
            nearer = (post_distances >= 0) & (
                (distances < 0) | (post_distances < distances)
            )
            distances[nearer] = post_distances[nearer]
            ids[
                nearer
            ] = -2  # Synthetic circular clutter in separate scene, merged by nearest distance.
        for minimum in MIN_RANGES_MM:
            valid = (distances >= minimum / 1000) & (distances <= MAX_RANGE_M)
            ranges = np.where(valid, np.round(distances * 1000, 3), None).tolist()
            rim = np.flatnonzero(valid & (ids == rim_id)).tolist()
            board = np.flatnonzero(valid & (ids == board_id)).tolist()
            rows.append(
                {
                    **case,
                    "case_id": f"{case['split']}-{case['scene_index']:04d}-{minimum}",
                    "min_range_mm": minimum,
                    "rim_hits": len(rim),
                    "board_hits": len(board),
                    "rim_visible": bool(rim),
                    "board_visible": bool(board),
                    "rim_ray_deg": rim,
                    "board_ray_deg": board,
                    "clutter_hits": int(np.count_nonzero(valid & (ids == -2))),
                    "observed_arc": bool(rim_like_arc(ranges, CLUTTER_RADIUS_M)),
                    "range_mm": ranges,
                }
            )
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--per-split", type=int, default=1024)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--out", type=Path, default=Path("results/scan-visibility"))
    args = parser.parse_args()
    if min(args.per_split, args.workers) < 1:
        parser.error("Workers and placements per split must be positive.")
    cases = list(placements(args.per_split))
    workers = min(args.workers, len(cases))
    chunks = [
        cases[start * len(cases) // workers : (start + 1) * len(cases) // workers]
        for start in range(workers)
    ]
    args.out.mkdir(parents=True, exist_ok=True)
    summary = {
        "workers": workers,
        "per_split": args.per_split,
        "mujoco": mujoco.__version__,
        "visibility_criterion": "At least one first-return ray hits the named CAD geometry.",
        "scan_model": "360 ideal horizontal rays spaced one degree, 1.5 m maximum; out-of-range or missing first returns stored as null.",
        "board_yaw_convention": "Absolute world Z rotation in degrees.",
        "split_seed_bases": SPLIT_SEEDS,
        "metrics": {},
    }
    with (
        ProcessPoolExecutor(workers) as pool,
        (args.out / "bench-cases.jsonl").open("w") as output,
    ):
        for rows in pool.map(measure_chunk, chunks):
            for row in rows:
                output.write(
                    json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n"
                )
                key = f"{row['split']}_{row['min_range_mm']}mm"
                group = summary["metrics"].setdefault(
                    key,
                    {
                        "scans": 0,
                        "rim_visible": 0,
                        "board_only": 0,
                        "no_hoop_or_board": 0,
                        "three_or_more_rim_rays": 0,
                        "arc_detected": 0,
                        "arc_without_rim": 0,
                        "clutter_returned": 0,
                    },
                )
                group["scans"] += 1
                group["rim_visible"] += row["rim_visible"]
                group["three_or_more_rim_rays"] += row["rim_hits"] >= 3
                group["board_only"] += row["board_visible"] and not row["rim_visible"]
                group["no_hoop_or_board"] += not (
                    row["rim_visible"] or row["board_visible"]
                )
                group["arc_detected"] += row["observed_arc"]
                group["arc_without_rim"] += (
                    row["observed_arc"] and not row["rim_visible"]
                )
                group["clutter_returned"] += row["clutter_hits"] > 0
    report = json.dumps(summary, indent=2)
    (args.out / "bench-summary.json").write_text(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
