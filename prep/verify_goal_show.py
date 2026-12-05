"""Inspect finished goal-demo frames against independently reconstructed CAD landmarks."""

import argparse
import hashlib
import json
from pathlib import Path

import mujoco
import numpy as np
from view_middle_finger import load_scene, reset_trial


def landmark_local(model, reference, geom, site):
    rotation = reference.geom(geom).xmat.reshape(3, 3)
    return rotation.T @ (reference.site(site).xpos - reference.geom(geom).xpos)


def transformed_point(positions, rotations, offset):
    qvec = rotations[:, 1:]
    # Rotate the local vector by the recorded unit quaternion, then translate.
    t = 2 * np.cross(qvec, offset)
    return positions + offset + rotations[:, :1] * t + np.cross(qvec, t)


def transit(ball, center, radius, aperture, half_thickness):
    """Evaluate the whole sphere through the ring's thickness at subframe intervals."""
    path = ball - center
    z = path[:, 2]
    crossings = np.flatnonzero((z[:-1] > 0) & (z[1:] <= 0))
    if not len(crossings):
        return None
    i = int(crossings[0])
    frac = z[i] / (z[i] - z[i + 1])
    xy = path[i, :2] + frac * (path[i + 1, :2] - path[i, :2])
    before = np.flatnonzero(z[: i + 1] > radius + half_thickness)
    after = np.flatnonzero(z[i + 1 :] < -radius - half_thickness)
    margin = None
    if len(before) and len(after):
        start, stop = int(before[-1]), int(after[0]) + i + 1
        times = np.linspace(start, stop, 30 * (stop - start) + 1)
        dense = np.column_stack(
            [np.interp(times, np.arange(len(path)), axis) for axis in path.T]
        )
        dz = np.maximum(np.abs(dense[:, 2]) - half_thickness, 0)
        inside = dz <= radius
        section = np.sqrt(np.maximum(radius**2 - dz[inside] ** 2, 0))
        margin = float(
            np.min(aperture - np.linalg.norm(dense[inside, :2], axis=1) - section)
        )
    return {
        "crossing_frame_relative": i + float(frac),
        "centre_offset_mm": 1000 * float(np.linalg.norm(xy)),
        "full_sphere_clearance_mm": None if margin is None else 1000 * margin,
    }


def verify(path):
    model = load_scene(bench_range=True)
    ref = mujoco.MjData(model)
    reset_trial(model, ref)
    with np.load(path, allow_pickle=False) as stored:
        keys = (
            "positions",
            "quats",
            "names",
            "shot_starts",
            "shot_drop_end",
            "shot_turn_end",
            "shot_release",
            "shot_end",
            "yaw_deg",
            "hoop_centres",
            "seed",
        )
        a = {k: stored[k] for k in keys}
    names = list(a["names"])
    pos, rot = a["positions"], a["quats"]
    if not (
        np.isfinite(pos).all()
        and np.isfinite(rot).all()
        and np.allclose(np.linalg.norm(rot, axis=2), 1, atol=1e-5)
    ):
        raise ValueError("Invalid recorded poses")

    def landmark(geom, site):
        i = names.index(geom)
        return transformed_point(
            pos[:, i], rot[:, i], landmark_local(model, ref, geom, site)
        )

    rim = landmark("cad_rim", "opening")
    seat = landmark("bucket_visual", "bucket_seat")
    ball = pos[:, names.index("ball")]
    pedestal = pos[:, names.index("pedestal")]
    finger = "inspire_right_index_1"
    ref_xy = (ref.geom(finger).xpos - ref.geom("pedestal").xpos)[:2]
    arm_xy = (pos[:, names.index(finger)] - pedestal)[:, :2]
    arm_yaw = np.degrees(
        np.arctan2(ref_xy[0] * arm_xy[:, 1] - ref_xy[1] * arm_xy[:, 0], arm_xy @ ref_xy)
    )
    head = 1000 * np.linalg.norm(ball - seat, axis=1)
    radius = float(model.geom("ball").size[0])
    aperture = float(model.site("opening").size[0])
    thickness = float(model.geom("rim_contact_0").size[2])
    shots = []
    settled_centres = []
    starts = a["shot_starts"]
    if not len(starts) or starts[0] != 0 or np.any(np.diff(starts) <= 0):
        raise ValueError("Shot start frames must strictly increase from zero")
    for n, start in enumerate(a["shot_starts"]):
        drop, turn, rel, end = (
            int(a[k][n])
            for k in ("shot_drop_end", "shot_turn_end", "shot_release", "shot_end")
        )
        end = min(
            end + 1,
            int(a["shot_starts"][n + 1]) if n + 1 < len(a["shot_starts"]) else len(pos),
        )
        if not start < drop <= turn <= rel < end:
            raise ValueError("Invalid shot frame windows")
        hold = rim[drop:end]
        settled_centres.append(hold[0])
        previous_yaw = float(arm_yaw[start - 1])
        before = rim[start : drop + 1]
        metrics = transit(ball[rel:end], hold[0], radius, aperture, thickness)
        checks = {
            "goal_dropped": before[0, 2] - before[-1, 2] > 0.015
            and np.ptp(before[:, :2], axis=0).max() < 0.001,
            "goal_settled_before_turn": np.max(np.abs(hold - hold[0])) < 0.001,
            "aperture_matches_labeled_goal": np.linalg.norm(
                hold[0] - a["hoop_centres"][n]
            )
            < 0.001,
            "stationary_base": np.max(np.abs(pedestal[start:end] - pedestal[start]))
            < 0.001
            and np.ptp(np.linalg.norm(arm_xy[start:end], axis=1)) < 0.001,
            "yaw_continuous_at_cut": abs(float(arm_yaw[start]) - previous_yaw) < 0.1,
            "arm_waited_for_drop": np.ptp(arm_yaw[start : drop + 1]) < 1.0,
            "arm_turned_before_release": abs(arm_yaw[turn] - arm_yaw[drop]) > 1.0
            and np.ptp(arm_yaw[turn : rel + 1]) < 1.0,
            "yaw_within_range": np.max(np.abs(arm_yaw[start:end])) <= 45.01,
            "yaw_matches_recorded_pose": abs(arm_yaw[turn] - a["yaw_deg"][n]) < 0.2,
            "ball_seated_during_turn": np.max(head[start : turn + 1]) < 2.0,
            "ball_rises_after_release": np.max(ball[rel:end, 2]) - ball[rel, 2] > 0.005,
            "whole_ball_passed_down": metrics is not None
            and metrics["full_sphere_clearance_mm"] is not None
            and metrics["full_sphere_clearance_mm"] > 0,
        }
        shots.append(
            {
                "shot": n + 1,
                "turn_deg": round(float(arm_yaw[turn]), 3),
                "start_yaw_deg": round(float(arm_yaw[start]), 3),
                "yaw_change_deg": round(float(arm_yaw[turn] - arm_yaw[start]), 3),
                "reconstructed_goal_xy_m": hold[0, :2].tolist(),
                "descending_transit": metrics,
                "checks": {k: bool(v) for k, v in checks.items()},
                "passed": all(checks.values()),
            }
        )
    xy = np.asarray(settled_centres)[:, :2]
    separate = np.linalg.norm(xy[:, None] - xy[None, :], axis=2)
    np.fill_diagonal(separate, np.inf)
    distinct = len({tuple(np.round(row, 3)) for row in xy})
    min_gap_mm = 1000 * float(np.min(separate)) if len(xy) > 1 else 0.0
    return {
        "recording_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "seed": int(a["seed"]),
        "shots": shots,
        "distinct_goals": distinct,
        "minimum_pairwise_goal_gap_mm": min_gap_mm,
        "all_ten_crossings_clear": len(shots) == 10
        and all(s["checks"]["whole_ball_passed_down"] for s in shots),
        "passed": len(shots) == 10
        and min_gap_mm >= 1.0
        and distinct == len(shots)
        and all(s["passed"] for s in shots),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    args = cli.parse_args()
    result = verify(args.archive)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passed"] else 1)
