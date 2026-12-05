"""Mount the printed finger bucket with an open, passive contact surface."""

import itertools
import math
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco
import numpy as np

CUP_CONTACT_PREFIX = "bucket_contact_"
HORIZONTAL_PIVOT_DISTANCE_M = 0.092


def numbers(values):
    return " ".join(f"{v:.9g}" for v in values)


def _inner_profile(path):
    # The CAD cup opens along +Y. Extract the inner-wall meridian in (radius, height).
    record = np.dtype([("normal", "<f4", 3), ("v", "<f4", (3, 3)), ("attr", "<u2")])
    facets = np.fromfile(path, dtype=record, offset=84)
    points = facets["v"]
    centroid = points.mean(axis=1)
    normal = facets["normal"]
    inward = centroid[:, 0] * normal[:, 0] + centroid[:, 2] * normal[:, 2] < 0
    inside = points[(centroid[:, 1] > 10.1) & inward & (normal[:, 1] > 0)].reshape(
        -1, 3
    )
    meridian = inside[(abs(inside[:, 0]) < 0.001) & (inside[:, 2] >= 0)]
    profile = sorted({(round(float(z), 3), round(float(y), 3)) for _, y, z in meridian})
    floor_y = float(inside[:, 1].min())
    # Keep the native curved side sampled at alternate CAD rings and keep the lip endpoint.
    rings = profile[::2]
    if rings[-1] != profile[-1]:
        rings.append(profile[-1])
    return np.array([(0.0, floor_y), *rings]) * 0.001


def _open_frame(scene, body):
    """World origin and orientation of a body with all joints at their reference pose."""
    parents = {child: parent for parent in scene.iter() for child in parent}
    origin = np.zeros(3)
    rotation = np.eye(3)
    node = body
    while node.tag == "body":
        quat = np.fromstring(node.get("quat", "1 0 0 0"), sep=" ")
        matrix = np.empty(9)
        mujoco.mju_quat2Mat(matrix, quat)
        parent_rotation = matrix.reshape(3, 3)
        origin = parent_rotation @ origin + np.fromstring(
            node.get("pos", "0 0 0"), sep=" "
        )
        rotation = parent_rotation @ rotation
        node = parents[node]
    return origin, rotation


def _colliders(asset, bucket, profile):
    # A single STL collision mesh would use its convex hull and seal the opening.
    # Each band is tiled into convex wedges, following the concave inner-wall profile.
    sectors = 24
    half = math.pi / sectors
    for band, ((r0, z0), (r1, z1)) in enumerate(itertools.pairwise(profile)):
        vertices = []
        for r, z in ((r0, z0), (r1, z1)):
            for sign in (-1, 1):
                xy = (r * math.cos(half), sign * r * math.sin(half))
                vertices.extend([(*xy, z), (*xy, z - 0.001)])
        mesh_name = f"bucket_band_{band}"
        vertices = np.unique(vertices, axis=0)
        ET.SubElement(asset, "mesh", name=mesh_name, vertex=numbers(vertices.ravel()))
        for sector in range(sectors):
            angle = sector * half
            ET.SubElement(
                bucket,
                "geom",
                name=f"{CUP_CONTACT_PREFIX}{band}_{sector}",
                type="mesh",
                mesh=mesh_name,
                mass="0",
                group="3",
                rgba="0 0 0 0",
                quat=numbers([math.cos(angle), 0, 0, math.sin(angle)]),
            )


def add_bucket(scene, distal_body, cad_dir, ball_radius):
    """Attach the CAD at the middle distal link and return the free ball's open-pose centre."""
    path = Path(cad_dir).resolve() / "robot-finger-attachment.stl"
    profile = _inner_profile(path)
    asset = scene.find("asset")
    if asset is None:
        asset = ET.SubElement(scene, "asset")
    ET.SubElement(
        asset, "mesh", name="finger_bucket_stl", file=str(path), scale=".001 .001 .001"
    )
    # The socket entrance (+Z in the print) faces the proximal joint (-X on the hand).
    # Ball centre above the bottom is one radius for an upright, unloaded cup.
    seat_z = float(profile[0, 1] + ball_radius)
    pivot, _ = _open_frame(scene, scene.find('.//body[@name="middle_proximal"]'))
    distal_origin, distal_rotation = _open_frame(scene, distal_body)
    # Calibrate the socket in the finger frame so it stays bolted to the
    # same spot when the whole rig is stood up.
    along = math.sqrt(HORIZONTAL_PIVOT_DISTANCE_M**2 - seat_z**2)
    socket_origin = pivot + along * distal_rotation[:, 0]
    ball_center = socket_origin - seat_z * distal_rotation[:, 2]
    mount = distal_rotation.T @ (socket_origin - distal_origin)
    bucket = ET.SubElement(
        distal_body, "body", name="finger_bucket", pos=numbers(mount), quat="0 1 0 0"
    )
    # Printed-part mass and inertia are provisional until weighed on the real finger.
    ET.SubElement(
        bucket, "inertial", pos="0 0 .009", mass=".012", diaginertia="3e-6 3e-6 2e-6"
    )
    ET.SubElement(
        bucket,
        "geom",
        name="bucket_visual",
        type="mesh",
        mesh="finger_bucket_stl",
        xyaxes="0 -1 0 0 0 1",
        contype="0",
        conaffinity="0",
        mass="0",
        rgba=".21 .235 .255 1",
    )
    ET.SubElement(
        bucket,
        "site",
        name="bucket_seat",
        pos=numbers([0, 0, seat_z]),
        size=".001",
        rgba="0 0 0 0",
    )
    # Ball-centre reference just beyond the printed lip for the empirical range replay.
    ET.SubElement(
        bucket,
        "site",
        name="bucket_exit",
        pos=numbers([0, 0, profile[-1, 1] + ball_radius + 0.001]),
        size=".001",
        rgba="0 0 0 0",
    )
    _colliders(asset, bucket, profile)
    return ball_center
