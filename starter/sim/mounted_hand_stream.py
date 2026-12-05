"""Stream the recorded mounted-hand MuJoCo trial through an Isaac USD viewport."""

from itertools import pairwise
from pathlib import Path
from time import monotonic, sleep

import antioch
import numpy as np


def add_geometry(stage, path, kind, size, vertices=None, faces=None):
    from pxr import Gf, UsdGeom, Vt

    scale = None
    if kind == "mesh":
        shape = UsdGeom.Mesh.Define(stage, path)
        points = Vt.Vec3fArray.FromNumpy(np.ascontiguousarray(vertices, dtype=np.float32))
        indices = Vt.IntArray.FromNumpy(np.ascontiguousarray(faces.ravel(), dtype=np.int32))
        counts = Vt.IntArray.FromNumpy(np.full(len(faces), 3, dtype=np.int32))
        shape.CreatePointsAttr(points)
        shape.CreateFaceVertexCountsAttr(counts)
        shape.CreateFaceVertexIndicesAttr(indices)
        shape.CreateSubdivisionSchemeAttr("none")
        shape.CreateDoubleSidedAttr(True)
    elif kind == "sphere":
        shape = UsdGeom.Sphere.Define(stage, path)
        shape.CreateRadiusAttr(float(size[0]))
    elif kind in ("capsule", "cylinder"):
        schema = UsdGeom.Capsule if kind == "capsule" else UsdGeom.Cylinder
        shape = schema.Define(stage, path)
        shape.CreateAxisAttr("Z")
        shape.CreateRadiusAttr(float(size[0]))
        shape.CreateHeightAttr(float(2 * size[1]))
    elif kind == "box":
        shape = UsdGeom.Cube.Define(stage, path)
        shape.CreateSizeAttr(1.0)
        scale = Gf.Vec3f(*(2 * size).tolist())
    elif kind == "plane":
        shape = UsdGeom.Mesh.Define(stage, path)
        x, y = max(float(size[0]), 1.0), max(float(size[1]), 1.0)
        shape.CreatePointsAttr([(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)])
        shape.CreateFaceVertexCountsAttr([4])
        shape.CreateFaceVertexIndicesAttr([0, 1, 2, 3])
        shape.CreateSubdivisionSchemeAttr("none")
    else:
        raise ValueError(f"Unsupported exported MuJoCo geometry {kind}")
    return shape, scale


@antioch.scenario(
    tags=["uhand", "viewer", "replay"],
    config=antioch.SimulationConfig(stream=True, viewport_updates=True, physics_dt=1 / 30, render_dt=1 / 30),
)
def mounted_hand_stream(
    run: antioch.ScenarioRun, view_seconds: int = antioch.param(600, ge=5, le=720)
) -> None:
    play_archive(run, view_seconds, "mounted_stream.npz")


def play_archive(run, view_seconds, filename):
    """Render world-space recordings at their declared playback pace."""
    from isaacsim.core.utils.viewports import set_camera_view
    from pxr import Gf, Sdf, UsdGeom, UsdLux

    world = antioch.world()
    stage = antioch.stage()
    asset = Path(__file__).resolve().parent / "assets" / filename
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    scene = "/World/MountedHand"
    UsdGeom.Xform.Define(stage, scene)
    sky = UsdLux.DomeLight.Define(stage, scene + "/Sky")
    sky.CreateIntensityAttr(650.0)
    sun = UsdLux.DistantLight.Define(stage, scene + "/Key")
    sun.CreateIntensityAttr(1600.0)
    sun.CreateAngleAttr(5.0)
    UsdGeom.Xformable(sun.GetPrim()).AddRotateXYZOp().Set(Gf.Vec3f(32.0, -28.0, -34.0))
    ops = []
    with np.load(asset, allow_pickle=False) as archive:
        names, kinds = archive["names"].tolist(), archive["types"].tolist()
        colors, sizes = archive["rgba"], archive["size"]
        pos, rot = archive["positions"], archive["quats"]
        fps = float(archive["fps"].item())
        goal_demo = "shot_starts" in archive
        if goal_demo:
            starts = archive["shot_starts"].tolist()
            yaws = np.asarray(archive["yaw_deg"], dtype=float)
            if len(starts) != len(yaws) or not np.isfinite(yaws).all() or np.any(np.abs(yaws) > 45.0001):
                raise ValueError("Invalid shot yaw metadata")
            speed = 1.0
            segments = [f"Shot {i + 1}/{len(starts)}" for i in range(len(starts))]
            details = {
                "seed": int(archive["seed"].item()),
                "shot_count": len(starts),
                "yaw_deg": yaws.tolist(),
                "yaw_range_deg": [float(yaws.min()), float(yaws.max())],
                "shot_starts": starts,
            }
        else:
            delays = (
                archive["preset_delays_s"].tolist()
                if "preset_delays_s" in archive
                else [float(archive["preset_delay_s"])]
            )
            starts = archive["preset_start_frames"].tolist() if "preset_start_frames" in archive else [0]
            bench_ranges = archive["bench_ranges_cm"].tolist() if "bench_ranges_cm" in archive else []
            if len(starts) != len(delays) or (bench_ranges and len(bench_ranges) != len(delays)):
                raise ValueError("Invalid stream segment metadata")
            speed = 0.5
            segments = [f"Playing recorded {delay:g} s preset" for delay in delays]
            details = {
                "preset_delays_s": delays,
                "preset_start_frames": starts,
                "bench_ranges_cm": bench_ranges,
            }
        provenance = {
            key: str(archive[key].item())
            for key in ("source", "cloud_run_id", "flight_sha256")
            if key in archive
        }
        if not starts or starts[0] != 0 or starts[-1] >= len(pos) or any(a >= b for a, b in pairwise(starts)):
            raise ValueError("Invalid stream segment boundaries")
        if (
            len(pos) < 2
            or pos.shape != (len(pos), len(names), 3)
            or rot.shape != (*pos.shape[:2], 4)
            or fps <= 0
        ):
            raise ValueError("Invalid mounted-hand replay dimensions or sample rate")
        for i, (name, kind) in enumerate(zip(names, kinds, strict=True)):
            path = f"{scene}/Geom_{i}"
            v, f = (archive[f"v_{i}"], archive[f"f_{i}"]) if kind == "mesh" else (None, None)
            shape, scale = add_geometry(stage, path, kind, sizes[i], v, f)
            shape.GetPrim().SetDisplayName(str(name))
            shape.CreateDisplayColorAttr([Gf.Vec3f(*colors[i, :3].tolist())])
            shape.CreateDisplayOpacityAttr([float(colors[i, 3])])
            xform = UsdGeom.Xformable(shape.GetPrim())
            translation = xform.AddTranslateOp()
            orientation = xform.AddOrientOp(UsdGeom.XformOp.PrecisionFloat)
            if scale is not None:
                xform.AddScaleOp().Set(scale)
            ops.append((translation, orientation))

    moving = np.any(np.abs(pos - pos[:1]) > 1e-7, axis=(0, 2)) | np.any(
        np.abs(rot - rot[:1]) > 1e-7, axis=(0, 2)
    )

    def apply(frame, indices):
        with Sdf.ChangeBlock():
            for i in indices:
                xyz, quat = pos[frame, i], rot[frame, i]
                translation, orientation = ops[i]
                translation.Set(Gf.Vec3d(*xyz.tolist()))
                orientation.Set(Gf.Quatf(float(quat[0]), Gf.Vec3f(*quat[1:].tolist())))

    apply(0, range(len(ops)))
    world.reset()
    visible = np.array(
        [k != "plane" and name not in ("table", "floor") for name, k in zip(names, kinds, strict=True)]
    )
    points = pos[:, visible, :].reshape(-1, 3)
    lo, hi = points.min(axis=0), points.max(axis=0)
    target = (lo + hi) / 2
    span = max(float(hi[0] - lo[0]), float(hi[1] - lo[1]), 1.5 * float(hi[2] - lo[2]), 0.38)
    eye = target + span * np.array([0.55, -1.55, 1.28] if goal_demo else [0.20, -1.65, 0.63])
    set_camera_view(eye=eye.tolist(), target=target.tolist())
    world.step(render=True)
    run.add_results(
        {
            "viewport_ready": True,
            **provenance,
            **details,
            "geoms": len(ops),
            "frames": len(pos),
            "fps": fps,
            "playback_speed": speed,
            "asset": asset.name,
        }
    )
    print(
        f"Mounted hand viewport ready: {len(ops)} geometries, {len(pos)} frames, {fps:g} Hz source",
        flush=True,
    )
    indices = np.flatnonzero(moving)
    start = monotonic()
    last_frame = -1
    last_segment = None
    while monotonic() - start < view_seconds:
        run.raise_if_cancelled()
        now = monotonic()
        frame = int((now - start) * fps * speed) % len(pos)
        segment = int(np.searchsorted(starts, frame, side="right") - 1)
        if segment != last_segment:
            print(segments[segment], flush=True)
            last_segment = segment
        if frame != last_frame:
            apply(frame, indices)
            last_frame = frame
        world.step(render=True)
        sleep(max(0.0, now + 1 / 30 - monotonic()))
    run.check("mounted hand replay contained moving geometry", bool(len(indices)))
