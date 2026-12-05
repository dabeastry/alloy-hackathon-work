"""Fixed CAD hoop assembly and a read-only planar range scan of the tabletop scene."""

import math
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco
import numpy as np


def xyz(values):
    return " ".join(f"{v:.9g}" for v in values)


def add_hoop_and_lidar(
    scene,
    world,
    cad_dir,
    *,
    hoop_size=80,
    scan_height_m=0.035,
    rim_center=(-0.09, -0.009, 0.035),
    sensor_xy_m=(0.0, 0.05),
):
    """Add a fixed hoop, backboard and floor sensor. Return the clear rim radius in metres."""
    if hoop_size not in (60, 80):
        raise ValueError("Use the 60 or 80 mm hoop STL.")
    if scan_height_m <= 0:
        raise ValueError("The optical scan height must be positive.")
    asset = scene.find("asset")
    if asset is None:
        asset = ET.SubElement(scene, "asset")
    # Local +Y points from the board toward the arm. Local +Z is vertical.
    assembly = ET.SubElement(
        world,
        "body",
        name="hoop_assembly",
        pos=xyz(rim_center),
        quat="0.7071067812 0 0 -0.7071067812",
    )
    inner = hoop_size / 2000
    outer = inner + 0.005
    # From the STL coordinates: tongue ends 24 mm behind the outer rim.
    # Socket is at board-local (0, 0..25, -15) mm. Seat the tongue at its rear face.
    board_y = -(outer + 0.024)
    board_z = 0.015
    filenames = {"rim": f"hoop_{hoop_size}.stl", "backboard": "Backboard.stl"}
    for name, file in filenames.items():
        ET.SubElement(
            asset,
            "mesh",
            name=f"{name}_mesh",
            file=str((Path(cad_dir) / file).resolve()),
            scale=".001 .001 .001",
        )
        ET.SubElement(
            assembly,
            "geom",
            name=f"cad_{name}",
            type="mesh",
            mesh=f"{name}_mesh",
            pos=xyz((0, board_y, board_z) if name == "backboard" else (0, 0, 0)),
            group="2",
            contype="0",
            conaffinity="0",
            rgba=".81 .86 .89 1" if name == "backboard" else ".96 .35 .11 1",
        )

    # The visual mesh is the measured scan surface. For ball contacts, retain an
    # open hoop with small boxes and approximate the board plate and broad foot.
    def proxy(name, pos, size, quat="1 0 0 0"):
        ET.SubElement(
            assembly,
            "geom",
            name=name,
            type="box",
            pos=xyz(pos),
            size=xyz(size),
            quat=quat,
            group="3",
            rgba="0 0 0 0",
        )

    mid = (inner + outer) / 2
    for i in range(48):
        theta = i * math.tau / 48
        proxy(
            f"rim_contact_{i}",
            (mid * math.cos(theta), mid * math.sin(theta), 0),
            ((outer - inner) / 2, outer * math.tan(math.pi / 48), 0.004),
            xyz((math.cos(theta / 2), 0, 0, math.sin(theta / 2))),
        )
    proxy("rim_tongue", (0, -outer - 0.012, 0), (0.00825, 0.012, 0.00325))
    proxy("board_face", (0, board_y - 0.002, board_z), (0.060, 0.002, 0.045))
    proxy("board_foot", (0, board_y - 0.002, board_z - 0.0475), (0.060, 0.035, 0.0025))
    proxy("board_socket", (0, board_y + 0.0125, 0), (0.0125, 0.0125, 0.0075))

    sensor = ET.SubElement(world, "body", name="lidar", pos=xyz((*sensor_xy_m, 0)))
    # Visual footprint is schematic. Only the lateral offset is measured.
    for name, radius, height, z, rgba in (
        ("case", 0.017, scan_height_m * 0.36, scan_height_m * 0.36, ".19 .20 .22 1"),
        ("head", 0.012, scan_height_m * 0.14, scan_height_m * 0.86, ".25 .49 .62 1"),
    ):
        ET.SubElement(
            sensor,
            "geom",
            name="lidar_" + name,
            type="cylinder",
            pos=xyz((0, 0, z)),
            size=xyz((radius, height)),
            group="4",
            contype="0",
            conaffinity="0",
            rgba=rgba,
        )
    ET.SubElement(
        sensor,
        "site",
        name="lidar_optical_center",
        pos=xyz((0, 0, scan_height_m)),
        size=".001",
        rgba="0 0 0 0",
    )
    return inner


def rim_like_arc(ranges_mm, outer_radius_m):
    """Test for a curved edge matching the selected rim radius using range data alone.

    Assumes a horizontal scan through the rim. Similar circular clutter may
    also pass this presence test.
    """
    n = len(ranges_mm)
    angles = np.arange(n) * (math.tau / n)
    distances = np.array([np.nan if r is None else r / 1000 for r in ranges_mm])
    points = np.column_stack((np.cos(angles), np.sin(angles))) * distances[:, None]
    points = np.vstack((points, points[:14]))
    for i in range(n):
        arc = points[i : i + 15]
        if (
            not np.isfinite(arc).all()
            or np.linalg.norm(np.diff(arc, axis=0), axis=1).max() > 0.012
        ):
            continue
        xy = arc - arc.mean(axis=0)
        if np.linalg.svd(xy, compute_uv=False)[-1] < 0.0007:
            continue
        center_x, center_y, _ = np.linalg.lstsq(
            np.column_stack((2 * xy, np.ones(len(arc)))),
            (xy * xy).sum(axis=1),
            rcond=None,
        )[0]
        radii = np.linalg.norm(xy - [center_x, center_y], axis=1)
        if abs(radii.mean() - outer_radius_m) < 0.003 and np.ptp(radii) < 0.0006:
            return True
    return False


def scan_scene(model, data, min_range_m=0.0):
    """Raycast the rendered geometry, returning sensor ranges and separate sim-only hit labels."""
    origin = data.site("lidar_optical_center").xpos.copy()
    # Ignore invisible contact proxies and optical head. Include visible hand, cup and ball.
    groups = np.array([1, 1, 1, 0, 0, 1], dtype=np.uint8)
    hit_id = np.empty(1, dtype=np.int32)
    ranges, labels = [], []
    for angle in range(360):
        rad = math.radians(angle)
        distance = mujoco.mj_ray(
            model,
            data,
            origin,
            [math.cos(rad), math.sin(rad), 0],
            groups,
            True,
            model.body("lidar").id,
            hit_id,
        )
        if min_range_m <= distance <= 1.5:
            ranges.append(round(distance * 1000, 3))
            labels.append(model.geom(hit_id[0]).name or "unnamed")
        else:
            ranges.append(None)
            labels.append(None)
    nominal_outer_radius = (
        model.geom("rim_contact_0").pos[0] + model.geom("rim_contact_0").size[0]
    )
    observed_arc = rim_like_arc(ranges, nominal_outer_radius)
    counts = {label: labels.count(label) for label in ("cad_rim", "cad_backboard")}
    return {
        "source": "MuJoCo simulated planar scan",
        "origin_m": origin.tolist(),
        "first_angle_deg": 0,
        "angle_step_deg": 1,
        "min_range_m": min_range_m,
        "max_range_m": 1.5,
        "range_mm": ranges,
        "simulation_hit_labels": labels,
        "simulation_target_hit_counts": counts,
        "target_visible": bool(sum(counts.values())),
        "observed_rim_like_arc": observed_arc,
    }
