"""Replay the two fixed tabletop hoop trials with local MuJoCo rigid-body physics."""

import argparse
import json
import math
from pathlib import Path
from xml.etree import ElementTree as ET

import mujoco
from render_hoop_replay import render

RIM_Z = 0.23
RIM_RADIUS = 0.105
THICKNESS = 0.012
BALL_RADIUS = 0.025
INNER_RADIUS = RIM_RADIUS - THICKNESS / 2
TIMESTEP = 1 / 120
SEGMENTS = 32


def model():
    root = ET.Element("mujoco", model="tabletop hoop")
    ET.SubElement(root, "option", timestep=str(TIMESTEP), gravity="0 0 -9.81")
    world = ET.SubElement(root, "worldbody")
    ET.SubElement(world, "geom", name="ground", type="plane", size="1 1 0.01")
    half_length = (RIM_RADIUS + THICKNESS / 2) * math.tan(math.pi / SEGMENTS)
    for i in range(SEGMENTS):
        theta = i * math.tau / SEGMENTS
        x, y = RIM_RADIUS * math.cos(theta), RIM_RADIUS * math.sin(theta)
        ET.SubElement(world, "geom", name=f"rim_{i}", type="box", pos=f"{x} {y} {RIM_Z}",
                      size=f"{half_length} {THICKNESS / 2} {THICKNESS / 2}",
                      euler=f"0 0 {math.degrees(theta) + 90}")
    ET.SubElement(world, "geom", name="stand", type="box", pos=f"{RIM_RADIUS + THICKNESS} 0 {RIM_Z / 2}",
                  size=f"0.009 0.0175 {RIM_Z / 2}")
    ball = ET.SubElement(world, "body", name="ball", pos="-0.33 0 0.20")
    ET.SubElement(ball, "freejoint")
    ET.SubElement(ball, "geom", name="foam_ball", type="sphere", size=str(BALL_RADIUS), mass="0.008")
    return mujoco.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))


def planar_scan(scene):
    data = mujoco.MjData(scene)
    mujoco.mj_forward(scene, data)
    origin = [-0.40, 0.0, 0.10]
    ranges = []
    for angle in range(360):
        a = math.radians(angle)
        distance = mujoco.mj_ray(scene, data, origin, [math.cos(a), math.sin(a), 0], None, True, -1, None)
        ranges.append(round(distance * 1000, 2) if 0 <= distance <= 1.5 else None)
    return {"source": "Local MuJoCo planar raycast", "origin_m": origin, "first_angle_deg": 0,
            "angle_step_deg": 1, "max_range_m": 1.5, "range_mm": ranges}


def trial(scene, preset, velocity):
    data = mujoco.MjData(scene)
    data.qvel[:3] = velocity
    positions = [data.qpos[:3].tolist()]
    crossing = None
    cleared = False
    for _ in range(100):
        mujoco.mj_step(scene, data)
        previous = positions[-1]
        point = data.qpos[:3].tolist()
        positions.append(point)
        if crossing is None and previous[2] > RIM_Z >= point[2]:
            fraction = (previous[2] - RIM_Z) / (previous[2] - point[2])
            crossing = [p + fraction * (q - p) for p, q in zip(previous, point, strict=True)]
        if crossing is not None and point[2] + BALL_RADIUS < RIM_Z - THICKNESS / 2:
            cleared = True
    scored = bool(crossing and math.hypot(*crossing[:2]) + BALL_RADIUS <= INNER_RADIUS and cleared)
    return {"preset": preset, "positions_m": positions, "initial_velocity_m_s": velocity,
            "crossing_m": crossing, "scored": scored}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    scene = model()
    scan = planar_scan(scene)
    (args.output_dir / "scan.json").write_text(json.dumps(scan, indent=2) + "\n")
    traces = [trial(scene, "low", [0.52, 0.0, 1.10]), trial(scene, "high", [0.90, 0.0, 1.90])]
    recording = {"engine": "Local MuJoCo", "engine_version": mujoco.__version__, "physics_dt_s": TIMESTEP,
                 "rim_center_m": [0, 0, RIM_Z], "rim_inner_radius_m": INNER_RADIUS, "ball_radius_m": BALL_RADIUS,
                 "trials": traces}
    (args.output_dir / "trajectory.json").write_text(json.dumps(recording, indent=2) + "\n")
    display = [{**t, "preset": "Local MuJoCo   /   " + t["preset"].capitalize() + " preset"} for t in traces]
    render({**recording, "trials": display}, args.output_dir / "replay.gif")
    for item in traces:
        print(item["preset"], "scored" if item["scored"] else "missed", "crossing_m", item["crossing_m"])


if __name__ == "__main__":
    main()
