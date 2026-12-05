"""Independently audit the geometry, stored scans and passive held-out predictions."""

import argparse
import hashlib
import json
import math
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import mujoco
import numpy as np
from hoop_observation import add_hoop_and_lidar, scan_scene
from view_middle_finger import ROOT, load_scene, reset_trial


def read_rows(path):
    with path.open() as stream:
        return [json.loads(line) for line in stream if line.strip()]


def fixtures():
    results = []
    for case in ("centered", "raised", "occluded", "blind_zone", "round_decoy"):
        scene = ET.Element("mujoco")
        world = ET.SubElement(scene, "worldbody")
        height = 0.135 if case in ("raised", "round_decoy") else 0.035
        add_hoop_and_lidar(
            scene, world, ROOT / "cad", rim_center=(-0.2, 0, height), sensor_xy_m=(0, 0)
        )
        if case == "occluded":
            ET.SubElement(
                world,
                "geom",
                name="screen",
                type="box",
                pos="-.1 0 .04",
                size=".005 .12 .04",
            )
        if case == "round_decoy":
            ET.SubElement(
                world,
                "geom",
                name="round_can",
                type="cylinder",
                pos="-.2 0 .04",
                size=".045 .04",
            )
        model = mujoco.MjModel.from_xml_string(ET.tostring(scene, encoding="unicode"))
        data = mujoco.MjData(model)
        mujoco.mj_forward(model, data)
        scan = scan_scene(model, data, 0.27 if case == "blind_zone" else 0)
        labeled = scan["simulation_target_hit_counts"]
        expected = {
            "centered": ("cad_rim", 155.0),
            "occluded": ("screen", 95.0),
            "round_decoy": ("round_can", 155.0),
        }.get(case, (None, None))
        hit, distance = scan["simulation_hit_labels"][180], scan["range_mm"][180]
        # At 180 degrees the radial beam hits the near side of the 45 mm radius rim.
        correct = (hit, distance) == expected and (labeled["cad_rim"] > 0) == (
            case == "centered"
        )
        results.append(
            {
                "case": case,
                "center_beam_hit": hit,
                "center_beam_mm": distance,
                "rim_hits": labeled["cad_rim"],
                "observed_arc": scan["observed_rim_like_arc"],
                "passed": correct,
            }
        )
    return results


def reraycast(cases):
    # Recompile the world at the stored poses. Cross-check scalar benchmark rays with MuJoCo's vector API.
    with tempfile.TemporaryDirectory() as scratch:
        layout = Path(scratch) / "verify.xml"
        mujoco.mj_saveLastXML(str(layout), load_scene())
        scene = ET.parse(layout)
    hoop = scene.find(".//body[@name='hoop_assembly']")
    lidar = scene.find(".//site[@name='lidar_optical_center']")
    angles = np.deg2rad(np.arange(360))
    rays = np.column_stack((np.cos(angles), np.sin(angles), np.zeros(360))).ravel()
    groups = np.array([1, 1, 1, 0, 0, 1], dtype=np.uint8)
    checks = []
    for row in cases:
        hoop.set("pos", " ".join(map(str, row["rim_center_m"])))
        yaw = math.radians(row["board_yaw_deg"]) / 2
        hoop.set("quat", f"{math.cos(yaw)} 0 0 {math.sin(yaw)}")
        lidar.set("pos", f"0 0 {row['scan_height_mm'] / 1000}")
        # Compile clutter into the same world, so the physics engine decides first hits.
        world = scene.find("worldbody")
        clutter = None
        if row["clutter_xy_m"] is not None:
            x, y = row["clutter_xy_m"]
            clutter = ET.SubElement(
                world,
                "geom",
                name="round_decoy",
                type="cylinder",
                pos=f"{x} {y} .1",
                size=".045 .1",
            )
        model = mujoco.MjModel.from_xml_string(
            ET.tostring(scene.getroot(), encoding="unicode")
        )
        if clutter is not None:
            world.remove(clutter)
        data = mujoco.MjData(model)
        reset_trial(model, data)
        ids = np.empty(360, dtype=np.int32)
        distances = np.empty(360)
        mujoco.mj_multiRay(
            model,
            data,
            data.site("lidar_optical_center").xpos,
            rays,
            groups,
            True,
            model.body("lidar").id,
            ids,
            distances,
            None,
            360,
            2,
        )
        valid = (distances >= row["min_range_mm"] / 1000) & (distances <= 1.5)
        reported = np.array(row["range_mm"], dtype=float)
        rim = int(np.count_nonzero(valid & (ids == model.geom("cad_rim").id)))
        board = int(np.count_nonzero(valid & (ids == model.geom("cad_backboard").id)))
        common = valid & np.isfinite(reported)
        max_error = float(
            np.max(abs(distances[common] * 1000 - reported[common]), initial=0)
        )
        mismatches = int(np.count_nonzero(valid != np.isfinite(reported)))
        passed = (
            mismatches == 0
            and max_error < 0.1
            and rim == row["rim_hits"]
            and board == row["board_hits"]
            and np.flatnonzero(valid & (ids == model.geom("cad_rim").id)).tolist()
            == row["rim_ray_deg"]
            and np.flatnonzero(valid & (ids == model.geom("cad_backboard").id)).tolist()
            == row["board_ray_deg"]
        )
        checks.append(
            {
                "case_id": row["case_id"],
                "rim_hits": rim,
                "board_hits": board,
                "range_mask_mismatches": mismatches,
                "max_range_error_mm": max_error,
                "passed": passed,
            }
        )
    return checks


def audit(cases, predictions):
    records = {row["case_id"]: row for row in cases}
    held = {k for k, v in records.items() if v["split"] == "held_out"}
    ids = {row["case_id"] for row in predictions if row["split"] == "held_out"}
    if (
        len(records) != len(cases)
        or len({r["case_id"] for r in predictions}) != len(predictions)
        or ids != held
        or not held
    ):
        raise ValueError(
            "Missing or duplicate case IDs in benchmark or held-out predictions"
        )
    locations = {
        s: {tuple(r["rim_center_m"]) for r in cases if r["split"] == s}
        for s in ("development", "held_out")
    }
    if not locations["development"].isdisjoint(locations["held_out"]):
        raise ValueError("Development and held-out placements overlap")
    pairs = {}
    for row in cases:
        if (
            len(row["range_mm"]) != 360
            or row["rim_visible"] != bool(row["rim_hits"])
            or row["board_visible"] != bool(row["board_hits"])
        ):
            raise ValueError(f"Inconsistent beam count or labels in {row['case_id']}")
        key = row["split"], row["scene_index"]
        pair = pairs.setdefault(key, {})
        if row["min_range_mm"] in pair:
            raise ValueError(f"Duplicate blind-zone case in {key}")
        pair[row["min_range_mm"]] = row
    for key, pair in pairs.items():
        base, masked = pair[0], pair[150]
        if any(
            base[field] != masked[field]
            for field in (
                "rim_center_m",
                "board_yaw_deg",
                "clutter_xy_m",
                "scan_height_mm",
            )
        ):
            raise ValueError(f"Nonmatching paired scene {key}")
        for a, b in zip(base["range_mm"], masked["range_mm"], strict=True):
            if a is not None and abs(a - 150) < 0.001:
                continue  # Reported ranges are rounded after the physical censoring boundary.
            if b != (a if a is not None and a >= 150 else None):
                raise ValueError(f"Invalid minimum-range masking in {key}")
    counts = Counter(TP=0, TN=0, FP=0, FN=0)
    for row in predictions:
        recorded = records[row["case_id"]]
        actual = recorded["rim_hits"] >= 3
        predicted = row["predicted_rim"]
        if (
            row["split"] != recorded["split"]
            or row["actual_rim"] != actual
            or type(predicted) is not bool
        ):
            raise ValueError(f"Prediction label or split mismatch for {row['case_id']}")
        if row["split"] == "held_out":
            counts[
                ("T" if actual == predicted else "F") + ("P" if predicted else "N")
            ] += 1
    return {
        "held_out_cases": len(held),
        "confusion": counts,
        "distinct_held_out_centers": len(locations["held_out"]),
        "paired_blind_zone_checks": len(pairs),
    }


def fresh_placements():
    rng = np.random.default_rng(77_190_133)
    for index in range(640):
        theta = np.deg2rad(rng.uniform(-80, 80))
        distance = rng.uniform(0.10, 0.65)
        height = rng.uniform(0.035, 0.09)
        xy = distance * np.array([-np.cos(theta), np.sin(theta)])
        sensor = np.array([0, 0.05])
        offsets = [0, rng.uniform(-3, 3), -12, 14, 90]
        kind = index % len(offsets)
        decoy = None
        if index % 4 == 0:
            relative = xy - sensor
            decoy = (
                sensor + 0.55 * relative
                if np.linalg.norm(relative) > 0.25
                else xy + [-0.13, 0.1]
            ).tolist()
        yield {
            "split": "fresh",
            "scene_index": index,
            "seed": 77190133,
            "rim_center_m": [*xy, height],
            "scan_height_mm": 1000 * height + offsets[kind],
            "height_case": [
                "aligned",
                "near_rim",
                "below_rim",
                "above_rim",
                "above_board",
            ][kind],
            "clutter_xy_m": decoy,
            "clutter_radius_m": 0.045 if decoy else None,
            "board_yaw_deg": rng.uniform(-180, 180),
        }


def generate_fresh(results):
    from scan_visibility import measure_chunk

    previous = read_rows(results / "bench-cases.jsonl")
    locations = {tuple(c["rim_center_m"]) for c in previous}
    old_seeds = {c["seed"] for c in previous}
    scenes = list(fresh_placements())
    centers = {tuple(c["rim_center_m"]) for c in scenes}
    if (
        len(centers) != len(scenes)
        or centers & locations
        or old_seeds & {s["seed"] for s in scenes}
    ):
        raise ValueError("Fresh seed or placement overlap")
    with (
        ProcessPoolExecutor(4) as pool,
        (results / "fresh-cases.jsonl").open("w") as output,
    ):
        for rows in pool.map(
            measure_chunk, [scenes[i : i + 80] for i in range(0, len(scenes), 80)]
        ):
            for row in rows:
                row["range_mm"] = [
                    round(r * 4) / 4 if r is not None else None for r in row["range_mm"]
                ]
                output.write(
                    json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n"
                )


def score_fresh(results):
    from train_rim_visibility import scan_features

    model_bytes = (results / "detector.json").read_bytes()
    model = json.loads(model_bytes)
    cases = read_rows(results / "fresh-cases.jsonl")
    current_centers = {tuple(c["rim_center_m"]) for c in cases}
    earlier = read_rows(results / "bench-cases.jsonl")
    if (
        len(cases) != 1280
        or len(current_centers) != 640
        or ({tuple(c["rim_center_m"]) for c in earlier} & current_centers)
    ):
        raise ValueError("Expected 640 novel placements and two scans per placement")
    models = {"original": model, "pi_resolution_fit": model["pi_resolution_fit"]}
    counts = {n: Counter(TP=0, TN=0, FP=0, FN=0) for n in models}
    with (results / "fresh-predictions.jsonl").open("w") as output:
        for c in cases:
            f = scan_features(c["range_mm"])
            truth = c["rim_hits"] >= 3
            row = {
                "case_id": c["case_id"],
                "rim_hits": c["rim_hits"],
                "actual_rim": truth,
            }
            for name, config in models.items():
                predicted = f[config["feature"]] <= config["threshold_mm"]
                row[name] = bool(predicted)
                counts[name][
                    ("T" if predicted == truth else "F") + ("P" if predicted else "N")
                ] += 1
            output.write(json.dumps(row) + "\n")
    summary = {
        "seed": 77190133,
        "placements": len(current_centers),
        "scans": len(cases),
        "detector_sha256": hashlib.sha256(model_bytes).hexdigest(),
        "range_resolution_mm": 0.25,
        "results": {},
    }
    for name, cells in counts.items():
        summary["results"][name] = {
            "feature": models[name]["feature"],
            "threshold_mm": models[name]["threshold_mm"],
            "confusion": cells,
            "balanced_accuracy": 0.5
            * (
                cells["TP"] / (cells["TP"] + cells["FN"])
                + cells["TN"] / (cells["TN"] + cells["FP"])
            ),
        }
    report = json.dumps(summary, indent=2)
    (results / "fresh-summary.json").write_text(report + "\n")
    print(report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--results", type=Path, default=ROOT / "results/scan-visibility"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--fixtures-only", action="store_true")
    mode.add_argument("--fresh", choices=("generate", "score"))
    args = parser.parse_args()
    if args.fresh:
        if args.fresh == "generate":
            generate_fresh(args.results)
        else:
            score_fresh(args.results)
        return 0
    result = {"fixtures": fixtures()}
    if not args.fixtures_only:
        cases = read_rows(args.results / "bench-cases.jsonl")
        result["prediction_audit"] = audit(
            cases, read_rows(args.results / "detector-predictions.jsonl")
        )
        held_metrics = json.loads((args.results / "detector.json").read_text())[
            "held_out"
        ]
        counts = result["prediction_audit"]["confusion"]
        accuracy = (
            counts["TP"] / (counts["TP"] + counts["FN"])
            + counts["TN"] / (counts["TN"] + counts["FP"])
        ) / 2
        if any(
            held_metrics[k.lower()] != v for k, v in counts.items()
        ) or not math.isclose(
            accuracy, held_metrics["balanced_accuracy"], abs_tol=1e-12
        ):
            raise ValueError("Held-out model report disagrees with independent recount")
        result["prediction_audit"]["balanced_accuracy"] = accuracy
        held = [r for r in cases if r["split"] == "held_out"]
        samples = []
        for min_range in (0, 150):
            for is_cluttered in (False, True):
                for level in ("rim", "board_only", "neither"):
                    sample = next(
                        r
                        for r in held
                        if r["min_range_mm"] == min_range
                        and (r["clutter_xy_m"] is not None) == is_cluttered
                        and (
                            "rim"
                            if r["rim_hits"] >= 1
                            else ("board_only" if r["board_hits"] >= 1 else "neither")
                        )
                        == level
                    )
                    samples.append(sample)
        result["raycast_checks"] = reraycast(samples)
    passed = all(
        v["passed"] for v in result["fixtures"] + result.get("raycast_checks", [])
    )
    result["passed"] = passed
    print(json.dumps(result, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
