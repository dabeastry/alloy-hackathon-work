"""Replay downloaded Antioch/PhysX returns in MuJoCo. No physics stepping or raycasting."""

import argparse
import json
import math
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from queue import Empty, SimpleQueue

import mujoco
import numpy as np

I = np.eye(3).ravel()
GEOM = mujoco.mjtGeom
RIM = (0.98, 0.43, 0.16, 1)
BOARD = (0.55, 0.62, 0.91, 1)
SENSOR = (0.12, 0.93, 0.83, 1)
BEAM = (0.12, 0.70, 0.74, 0.65)
POINT = (1.0, 0.88, 0.39, 1)


@dataclass
class Scan:
    name: str
    shard: str
    source: str
    boxes: list
    origin: np.ndarray
    ends: np.ndarray
    kinds: list

    @property
    def verdict(self):
        if "rim" in self.kinds:
            return "Rim visible"
        if "board" in self.kinds:
            return "Board only"
        return "Returns" if self.kinds else "No returns"


def read_scans(paths, source="physx"):
    files = []
    for path in paths:
        files.extend(sorted(path.rglob("scans.json")) if path.is_dir() else [path])
    scans = []
    seen = set()
    for path in dict.fromkeys(files):
        doc = json.loads(path.read_text())
        legacy = doc.get("source") == "Isaac PhysX planar raycast" and "range_mm" in doc
        if legacy:
            rows, boxes, shard = [doc], [], path.parent.name
        elif doc.get("schema_version") == 1:
            rows, boxes, shard = (
                doc["scans"],
                doc["geometry"]["boxes"],
                str(doc["shard"]),
            )
        else:
            raise ValueError(f"Unrecognized cloud scan file: {path}")
        for row in rows:
            name = str(row.get("case_id", "Archived stand scan"))
            if (shard, name) in seen:
                raise ValueError(f"Duplicate case {name} in shard {shard}")
            seen.add((shard, name))
            mm = row["range_mm"]
            kinds = (
                row.get("hit_kind")
                if not legacy
                else ["return" if r is not None else None for r in mm]
            )
            if len(mm) != 360 or kinds is None or len(kinds) != 360:
                raise ValueError(f"{name} needs exactly 360 ranges and hit labels")
            if source == "gpu":
                gpu = row.get("gpu_range_mm")
                if gpu is None or len(gpu) != 360:
                    raise ValueError(f"{name} has no recorded GPU scan")
                # A GPU distance has a known material only where the PhysX reference agrees.
                tolerance = doc.get("metrics", {}).get(
                    "physx_comparison_tolerance_mm", 0.5
                )
                kinds = [
                    None
                    if value is None
                    else (
                        label
                        if ref is not None and abs(ref - value) <= tolerance
                        else "unknown"
                    )
                    for value, ref, label in zip(gpu, mm, kinds, strict=True)
                ]
                mm = gpu
            origin = np.array(row["origin_m"], dtype=float)
            if origin.shape != (3,) or not np.isfinite(origin).all():
                raise ValueError(f"Invalid origin in {name}")
            ends, hits = [], []
            for index, (r, kind) in enumerate(zip(mm, kinds, strict=True)):
                if r is None and kind is None:
                    continue
                if (
                    r is None
                    or not math.isfinite(r)
                    or not 0 < r <= 1500.01
                    or kind not in ("rim", "board", "return", "unknown")
                ):
                    raise ValueError(f"Invalid return {index} in {name}")
                azimuth = math.radians(
                    row.get("first_angle_deg", 0) + index * row.get("angle_step_deg", 1)
                )
                ends.append(
                    origin
                    + (r / 1000) * np.array([math.cos(azimuth), math.sin(azimuth), 0])
                )
                hits.append(kind)
            scans.append(
                Scan(
                    name,
                    shard,
                    "Warp CUDA" if source == "gpu" else "PhysX",
                    boxes,
                    origin,
                    np.asarray(ends).reshape(-1, 3),
                    hits,
                )
            )
    if not scans:
        raise ValueError(
            "No downloaded scans found. Supply an Antioch scans.json file or a download folder."
        )
    return scans


def world():
    model = mujoco.MjModel.from_xml_string("""
    <mujoco><visual><global offwidth="720" offheight="480"/><headlight ambient=".55 .55 .55"/></visual>
    <statistic center="0 0 .08" extent="1"/>
    <asset><texture name="tile" type="2d" builtin="checker" width="256" height="256"
    rgb1=".16 .20 .23" rgb2=".19 .23 .26"/><material name="floor" texture="tile" texrepeat="8 8"/></asset>
    <worldbody><light pos="0 0 2" dir="0 0 -1"/><geom type="plane" size="2 2 .01" material="floor"/></worldbody>
    </mujoco>""")
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    return model, data


def add(scene, kind, size, pos, color, rotation=I):
    if scene.ngeom >= scene.maxgeom:
        raise RuntimeError(
            "MuJoCo scene has insufficient space for all recorded returns"
        )
    geom = scene.geoms[scene.ngeom]
    mujoco.mjv_initGeom(geom, kind, size, pos, rotation, color)
    scene.ngeom += 1
    return geom


def draw_scan(scene, scan):
    for box in scan.boxes:
        angle = box["yaw_rad"]
        c, s = math.cos(angle), math.sin(angle)
        rotation = [c, -s, 0, s, c, 0, 0, 0, 1]
        add(
            scene,
            GEOM.mjGEOM_BOX,
            np.array(box["size_m"]) / 2,
            box["center_m"],
            RIM if box["kind"] == "rim" else BOARD,
            rotation,
        )
    add(scene, GEOM.mjGEOM_CYLINDER, [0.012, 0.006, 0], scan.origin, SENSOR)
    for end in scan.ends:
        geom = add(scene, GEOM.mjGEOM_LINE, [0, 0, 0], scan.origin, BEAM)
        mujoco.mjv_connector(geom, GEOM.mjGEOM_LINE, 1.5, scan.origin, end)
        add(scene, GEOM.mjGEOM_SPHERE, [0.0028, 0, 0], end, POINT)


def camera_for(camera, scan):
    bounds = [scan.origin, *scan.ends]
    for box in scan.boxes:
        center = np.array(box["center_m"])
        radius = np.linalg.norm(box["size_m"]) / 2
        bounds.extend([center - radius, center + radius])
    lo, hi = np.min(bounds, axis=0), np.max(bounds, axis=0)
    camera.lookat[:] = (lo + hi) / 2
    camera.distance = max(0.32, 1.65 * np.linalg.norm(hi - lo))
    camera.azimuth, camera.elevation = 90, -50


def label(scan):
    return f"{scan.name}  |  {scan.verdict}  |  {len(scan.ends)}/360 rays returned"


def overview(model, data, scans, destination):
    from PIL import Image, ImageDraw, ImageFont

    # Prefer one example per outcome; each image corresponds to an actual cloud record.
    chosen = []
    for verdict in ("Rim visible", "Board only", "No returns", "Returns"):
        candidates = [s for s in scans if s.verdict == verdict]
        if candidates:
            chosen.append(max(candidates, key=lambda s: len(s.ends)))
    width, panel = 480, 315
    image = Image.new("RGB", (width * len(chosen), panel + 128), "#f1f5f4")
    pen = ImageDraw.Draw(image)
    try:
        title = ImageFont.truetype("DejaVuSans-Bold.ttf", 23)
        body = ImageFont.truetype("DejaVuSans.ttf", 15)
    except OSError:
        title = body = ImageFont.load_default()
    pen.text(
        (14, 8),
        f"Antioch lidar scans  /  {scans[0].source}",
        font=title,
        fill="#17353b",
    )
    counts = Counter(s.verdict for s in scans)
    pen.text(
        (14, 40),
        f"{len(scans)} {'scan' if len(scans) == 1 else 'scans'}   ·   "
        + "   ·   ".join(f"{n} {v.lower()}" for v, n in counts.items()),
        font=body,
        fill="#34585e",
    )
    with mujoco.Renderer(model, height=panel, width=width) as renderer:
        for i, scan in enumerate(chosen):
            camera = mujoco.MjvCamera()
            camera_for(camera, scan)
            renderer.update_scene(data, camera=camera)
            draw_scan(renderer.scene, scan)
            x = i * width
            image.paste(Image.fromarray(renderer.render()), (x, 70))
            pen.text(
                (x + 14, panel + 76),
                f"{scan.verdict}   ·   {len(scan.ends)} returns",
                font=body,
                fill="#17353b",
            )
            pen.text((x + 14, panel + 100), scan.name, font=body, fill="#34585e")
    destination.parent.mkdir(parents=True, exist_ok=True)
    image.save(destination)


def show(model, data, scans, index):
    import mujoco.viewer

    keys = SimpleQueue()
    playing = False
    refresh = True
    with mujoco.viewer.launch_passive(
        model, data, key_callback=keys.put, show_left_ui=False, show_right_ui=False
    ) as viewer:
        next_tick = time.monotonic() + 1.5
        while viewer.is_running():
            try:
                while True:
                    key = keys.get_nowait()
                    if key in (262, ord("N"), 263, ord("P")):
                        index = (index + (1 if key in (262, ord("N")) else -1)) % len(
                            scans
                        )
                        refresh = True
                    elif key == 32:
                        playing = not playing
                        next_tick = time.monotonic() + 1.5
            except Empty:
                pass
            if playing and time.monotonic() >= next_tick:
                index = (index + 1) % len(scans)
                next_tick = time.monotonic() + 1.5
                refresh = True
            if refresh:
                scan = scans[index]
                with viewer.lock():
                    viewer.user_scn.ngeom = 0
                    draw_scan(viewer.user_scn, scan)
                    camera_for(viewer.cam, scan)
                viewer.set_texts(
                    (
                        None,
                        None,
                        f"Antioch / {scan.source}   |   {index + 1} of {len(scans)}\n{label(scan)}",
                        "Left / Right  browse\nSpace  autoplay",
                    )
                )
                refresh = False
            viewer.sync()
            time.sleep(0.025)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "paths", nargs="+", type=Path, help="Cloud artifact files or download folders"
    )
    parser.add_argument(
        "--overview",
        type=Path,
        metavar="PNG",
        help="Save representative scans as a MuJoCo rendering",
    )
    parser.add_argument(
        "--index", type=int, default=1, help="First scan to display, counting from 1"
    )
    parser.add_argument(
        "--source",
        choices=("physx", "gpu"),
        default="physx",
        help="Display recorded PhysX reference or Warp CUDA GPU ranges",
    )
    args = parser.parse_args()
    scans = read_scans(args.paths, args.source)
    if not 1 <= args.index <= len(scans):
        parser.error(f"--index must be between 1 and {len(scans)}")
    model, data = world()
    if args.overview:
        overview(model, data, scans, args.overview)
    else:
        show(model, data, scans, args.index - 1)


if __name__ == "__main__":
    main()
