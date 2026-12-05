"""Parallel tabletop scan visibility queries with an Isaac PhysX reference."""

import math

import antioch


def scene_boxes():
    boxes = []
    segments = 32
    radius = 0.0425
    for i in range(segments):
        a = math.tau * i / segments
        boxes.append(
            {
                "name": f"Rim_{i}",
                "kind": "rim",
                "center_m": [radius * math.cos(a), radius * math.sin(a), 0.080],
                "size_m": [2 * 0.045 * math.tan(math.pi / segments), 0.005, 0.008],
                "yaw_rad": a + math.pi / 2,
            }
        )
    boxes.append(
        {
            "name": "Board",
            "kind": "board",
            "center_m": [0.075, 0, 0.075],
            "size_m": [0.006, 0.120, 0.130],
            "yaw_rad": 0.0,
        }
    )
    return boxes


def gpu_rays(origins, boxes, device_name="cuda:0"):
    """Warp executes one GPU thread per independent sensor ray."""
    import numpy as np
    import warp as wp

    @wp.kernel
    def scan_kernel(
        orig: wp.array(dtype=wp.vec3),
        centers: wp.array(dtype=wp.vec3),
        half: wp.array(dtype=wp.vec3),
        yaw: wp.array(dtype=wp.float32),
        box_count: int,
        result: wp.array(dtype=wp.float32),
    ):
        i = wp.tid()
        origin = orig[i // 360]
        phi = float(i % 360) * 0.017453292519943295
        dx = wp.cos(phi)
        dy = wp.sin(phi)
        nearest = wp.float32(2.0)
        for j in range(box_count):
            diff = origin - centers[j]
            c = wp.cos(yaw[j])
            s = wp.sin(yaw[j])
            p = wp.vec3(c * diff[0] + s * diff[1], -s * diff[0] + c * diff[1], diff[2])
            d = wp.vec3(c * dx + s * dy, -s * dx + c * dy, 0.0)
            size = half[j]
            lo = wp.float32(0.0)
            hi = wp.float32(1.5)
            for axis in range(3):
                if wp.abs(d[axis]) < 1.0e-7:
                    if wp.abs(p[axis]) > size[axis]:
                        hi = -1.0
                else:
                    t1 = (-size[axis] - p[axis]) / d[axis]
                    t2 = (size[axis] - p[axis]) / d[axis]
                    lo = wp.max(lo, wp.min(t1, t2))
                    hi = wp.min(hi, wp.max(t1, t2))
            if lo <= hi:
                nearest = wp.min(nearest, lo)
        result[i] = nearest

    device = wp.get_device(device_name)

    def arr(values, dtype):
        return wp.array(np.asarray(values, dtype=np.float32), dtype=dtype, device=device)

    distances = wp.empty(len(origins) * 360, dtype=wp.float32, device=device)
    wp.launch(
        scan_kernel,
        dim=len(distances),
        inputs=[
            arr(origins, wp.vec3),
            arr([b["center_m"] for b in boxes], wp.vec3),
            arr(np.asarray([b["size_m"] for b in boxes]) / 2, wp.vec3),
            arr([b["yaw_rad"] for b in boxes], wp.float32),
            len(boxes),
            distances,
        ],
        device=device,
    )
    return distances.numpy().reshape(len(origins), 360), str(device)


@antioch.scenario(tags=["lidar", "visibility"], config=antioch.SimulationConfig(physics_dt=1 / 60))
def scan_batch(run: antioch.ScenarioRun, shard: int = 0) -> None:
    import json
    import random
    from pathlib import Path

    import numpy as np
    from isaacsim.core.api.objects import FixedCuboid
    from omni.physx import get_physx_scene_query_interface

    world = antioch.world()
    boxes = scene_boxes()
    for box in boxes:
        yaw = box["yaw_rad"]
        world.scene.add(
            FixedCuboid(
                prim_path="/World/" + box["name"],
                name=box["name"],
                size=1.0,
                position=np.array(box["center_m"]),
                scale=np.array(box["size_m"]),
                orientation=np.array([math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)]),
            )
        )
    world.reset()
    world.step(render=False)
    query = get_physx_scene_query_interface()
    rng = random.Random(4197 + shard)
    origins = []
    for i in range(32):
        distance = rng.uniform(0.16, 0.44)
        theta = rng.uniform(-0.64, 0.64)
        origins.append(
            [-distance * math.cos(theta), distance * math.sin(theta), [0.080, 0.045, 0.160, 0.0815][i % 4]]
        )
    parallel, device = gpu_rays(origins, boxes)
    scans = []
    mismatches = 0
    for i, origin in enumerate(origins):
        run.raise_if_cancelled()
        ranges, labels, gpu_ranges = [], [], []
        for degree in range(360):
            theta = math.radians(degree)
            hit = query.raycast_closest(tuple(origin), (math.cos(theta), math.sin(theta), 0.0), 1.5)
            dist = float(hit["distance"]) if hit["hit"] else None
            path = str(hit.get("collision", "")) + str(hit.get("rigidBody", ""))
            label = (
                ("rim" if "Rim_" in path else "board" if "Board" in path else "unknown")
                if hit["hit"]
                else None
            )
            ranges.append(round(dist * 1000, 3) if dist is not None else None)
            labels.append(label)
            gpu = float(parallel[i, degree])
            gpu_ranges.append(round(gpu * 1000, 3) if gpu <= 1.5 else None)
            if (gpu <= 1.5) != (dist is not None) or (dist is not None and abs(gpu - dist) > 0.0005):
                mismatches += 1
        scans.append(
            {
                "case_id": f"shard-{shard}-case-{i:02d}",
                "origin_m": origin,
                "range_mm": ranges,
                "hit_kind": labels,
                "gpu_range_mm": gpu_ranges,
            }
        )
    metrics = {
        "viewpoints": len(scans),
        "rays": len(scans) * 360,
        "backend": "NVIDIA Warp CUDA",
        "device": device,
        "physx_comparison_mismatches": mismatches,
        "physx_comparison_tolerance_mm": 0.5,
    }
    artifact = Path("outputs/scan_batch/scans.json")
    artifact.parent.mkdir(parents=True, exist_ok=True)
    artifact.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "shard": shard,
                "geometry": {"boxes": boxes},
                "metrics": metrics,
                "scans": scans,
            },
            separators=(",", ":"),
        )
    )
    run.add_artifact(artifact)
    run.add_results(metrics)
    run.check(
        "GPU batch agrees with PhysX for at least 99.9 percent of rays", mismatches <= 0.001 * metrics["rays"]
    )
    run.check("all centered-height scans see the rim", all("rim" in s["hit_kind"] for s in scans[::4]))
    run.check(
        "lower scans see the board only", all(set(s["hit_kind"]) == {None, "board"} for s in scans[1::4])
    )
    run.check("all above-board scans have no returns", all(not any(s["hit_kind"]) for s in scans[2::4]))
