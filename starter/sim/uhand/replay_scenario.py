"""Replay one six-channel command trace against the fixed-base uHand."""

import json
import math
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

import antioch
import numpy as np

from sim.uhand.faults import (
    CAMERA_AXES,
    CONTROL_DT,
    FINGERS,
    LINKS,
    PHYSICS_DT,
    Controller,
    hand_config,
    normalize_fault,
    numeric,
)

CONTROL_TICKS = round(CONTROL_DT / PHYSICS_DT)
CAMERA_PATH = "/World/uHandCamera"
ASSET = Path(__file__).with_name("uhand.usd")
OPEN = [0] * 6
LIFT = [45, 55, 50, 0, 0, 0]
LIFT_TRACE = [
    {"t": 0, "angles": OPEN},
    {"t": 0.2, "angles": LIFT},
    {"t": 1.2, "angles": LIFT},
]
DEFAULT = {
    "run_name": "three-finger-lift",
    "command_trace": LIFT_TRACE,
    "fault": {"name": "none", "params": {}},
    "hand_params_override": {},
    "seed": 1,
    "record_video": False,
}


def validate_replay(request):
    if not isinstance(request, dict) or request.keys() - DEFAULT.keys():
        raise ValueError("invalid replay object")
    payload = {**DEFAULT, **request}
    if not isinstance(payload["run_name"], str) or not payload["run_name"].strip():
        raise ValueError("run_name must be nonempty")
    if type(payload["seed"]) is not int or type(payload["record_video"]) is not bool:
        raise ValueError("seed must be an integer and record_video must be a boolean")
    payload["fault"] = normalize_fault(payload["fault"])
    validate_trace(payload["command_trace"])
    return payload


def validate_trace(trace):
    if not isinstance(trace, list) or len(trace) < 2:
        raise ValueError("command_trace needs at least two rows")
    last = -1
    for row in trace:
        t = numeric(row["t"], 0, 600)
        angles = row["angles"]
        if (
            t <= last
            or not isinstance(angles, list)
            or len(angles) != 6
            or any(type(angle) is not int or not 0 <= angle <= 180 for angle in angles)
        ):
            raise ValueError("trace times must increase and angles must be six integers in 0..180")
        last = t
    return trace


def finger_geometry():
    """Read the same local marker offset and joint origins used in conversion."""
    root = ElementTree.parse(ASSET.with_suffix(".urdf")).getroot()
    geometry = []
    for finger in FINGERS:
        marker = root.find(f"./link[@name='{finger}_distal']/visual[@name='{finger}_marker']/origin")
        tip = np.fromstring(marker.attrib["xyz"], sep=" ")
        joints = [root.find(f"./joint[@name='{finger}_{link}_joint']/origin") for link in LINKS]
        origins = [np.fromstring(joint.attrib["xyz"], sep=" ") for joint in joints]
        yaw = float(joints[0].attrib["rpy"].split()[2])
        geometry.append((origins, yaw, tip))
    return geometry


class CameraProjection:
    def __init__(self, config, offsets):
        from scipy.spatial.transform import Rotation

        dx, dy, dz, roll, pitch, yaw = (offsets.get(key, 0) for key in CAMERA_AXES)
        self.eye = np.asarray(config["position"]) + [dx, dy, dz]
        forward = np.asarray(config["target"]) - config["position"]
        magnitude = np.linalg.norm(forward)
        if magnitude < 1e-8:
            raise ValueError("camera position and target must differ")
        forward /= magnitude
        up_hint = [0, 1, 0] if abs(forward[2]) > 0.999 else [0, 0, 1]
        right = np.cross(forward, up_hint)
        right /= np.linalg.norm(right)
        up = np.cross(right, forward)
        # Positive Euler offsets are rotations about the camera's local +X, +Y and +Z.
        base = Rotation.from_matrix(np.column_stack((right, up, -forward)))
        self.rotation = base * Rotation.from_euler("xyz", [roll, pitch, yaw], degrees=True)
        self.width, self.height = config["resolution"]
        self.focal_pixels = config["focal_length_m"] / config["horizontal_aperture_m"] * self.width

    def project(self, xyz):
        camera_xyz = self.rotation.inv().apply(np.asarray(xyz) - self.eye)
        pixels = []
        for x, y, z in camera_xyz:
            if z >= -0.005:
                pixels.append([None, None])
                continue
            u = self.width / 2 + self.focal_pixels * x / -z
            v = self.height / 2 - self.focal_pixels * y / -z
            pixels.append(
                [float(u), float(v)] if 0 <= u < self.width and 0 <= v < self.height else [None, None]
            )
        return pixels


class HandRig:
    def __init__(self, run, config, fault, seed, capture_rgb=False):
        from isaacsim.core.experimental.prims import Articulation, RigidPrim
        from isaacsim.core.experimental.utils.stage import add_reference_to_stage
        from isaacsim.sensors.experimental.rtx import CameraSensor, RtxCamera
        from pxr import Usd, UsdLux, UsdPhysics

        self.run = run
        self.world = antioch.world()
        self.control = Controller(config, fault, seed)
        self.geometry = finger_geometry()
        self.fault = fault
        self.seed = seed
        stage = antioch.stage()
        light = UsdLux.DomeLight.Define(stage, "/World/Light")
        light.CreateIntensityAttr(1300)
        hand = add_reference_to_stage(usd_path=str(ASSET), path="/World/Hand")
        prims = list(Usd.PrimRange(hand))
        roots = [p for p in prims if p.HasAPI(UsdPhysics.ArticulationRootAPI)]
        if len(roots) != 1:
            raise ValueError(f"expected one articulation root, found {[p.GetPath() for p in roots]}")
        rigid = {p.GetName(): str(p.GetPath()) for p in prims if p.HasAPI(UsdPhysics.RigidBodyAPI)}
        joints = {p.GetName(): p for p in prims if p.IsA(UsdPhysics.RevoluteJoint)}
        self.names = [f"{f}_{link}_joint" for f in FINGERS for link in LINKS]
        for i, name in enumerate(self.names):
            finger, segment = divmod(i, 3)
            actuator = self.control.actuators[FINGERS[finger]]
            drive = UsdPhysics.DriveAPI.Apply(joints[name], "angular")
            drive.CreateTypeAttr().Set("force")
            drive.CreateStiffnessAttr().Set(actuator["stiffness"] * math.pi / 180)
            drive.CreateDampingAttr().Set(actuator["damping"] * math.pi / 180)
            drive.CreateMaxForceAttr().Set(actuator["effort_limit"])
            limit = self.control.limits[finger] * self.control.linkage[segment]
            UsdPhysics.RevoluteJoint(joints[name]).CreateUpperLimitAttr().Set(limit)
        self.nominal_projection = CameraProjection(config["camera"], {})
        shift = fault["params"] if fault["name"] == "camera_shift" else {}
        self.projection = CameraProjection(config["camera"], shift)
        camera = config["camera"]
        q_xyzw = self.projection.rotation.as_quat()
        cam = RtxCamera(
            CAMERA_PATH,
            positions=[self.projection.eye.tolist()],
            orientations=[q_xyzw[[3, 0, 1, 2]].tolist()],
            tick_rate=0,
        )
        cam.camera.set_focal_lengths(camera["focal_length_m"])
        cam.camera.set_apertures(
            horizontal_apertures=camera["horizontal_aperture_m"],
            vertical_apertures=camera["horizontal_aperture_m"]
            * self.projection.height
            / self.projection.width,
        )
        cam.camera.set_clipping_ranges(0.005, 10.0)
        self.sensor = (
            CameraSensor(cam, resolution=(self.projection.height, self.projection.width), annotators=["rgb"])
            if capture_rgb
            else None
        )
        self.world.reset()
        self.robot = Articulation(str(roots[0].GetPath()))
        self.indices = [list(self.robot.dof_names).index(name) for name in self.names]
        self.distal = [RigidPrim(rigid[f"{f}_distal"]) for f in FINGERS]
        self.robot.set_dof_positions(np.zeros((1, 15)), dof_indices=self.indices)
        self.robot.set_dof_velocities(np.zeros((1, 15)), dof_indices=self.indices)
        self.robot.set_dof_position_targets(np.zeros((1, 15)), dof_indices=self.indices)
        self.ticks = 0

    def world_tips(self):
        from scipy.spatial.transform import Rotation

        tips = []
        for link, (_, _, tip) in zip(self.distal, self.geometry, strict=True):
            pos, orientation = link.get_world_poses()
            position = pos.numpy()[0]
            q = orientation.numpy()[0]
            tips.append((position + Rotation.from_quat(q[[1, 2, 3, 0]]).apply(tip)).tolist())
        return tips

    def nominal_pixels(self, angles):
        from scipy.spatial.transform import Rotation

        tips = []
        for finger, (origins, yaw, tip) in enumerate(self.geometry):
            rotation = Rotation.from_rotvec([0, 0, yaw])
            point = origins[0].copy()
            proximal = min(angles[finger], 75)
            for i, multiplier in enumerate(self.control.linkage):
                rotation *= Rotation.from_rotvec([0, -math.radians(proximal * multiplier), 0])
                point += rotation.apply(origins[i + 1] if i < 2 else tip)
            tips.append(point)
        return self.nominal_projection.project(tips)

    def read_rgb(self):
        data, _ = self.sensor.get_data("rgb")
        if data is None:
            return None
        rgb = np.asarray(data.numpy() if hasattr(data, "numpy") else data)
        return rgb[..., :3].astype(np.uint8) if rgb.ndim == 3 and rgb.shape[-1] >= 3 else None

    def apply_springs(self):
        if self.control.springs:
            handles = [self.indices[i * 3] for i in self.control.springs]
            q = self.robot.get_dof_positions().numpy()[0, handles]
            qd = self.robot.get_dof_velocities().numpy()[0, handles]
            torques = [
                -k * angle - damping * speed
                for (k, damping), angle, speed in zip(self.control.springs.values(), q, qd, strict=True)
            ]
            self.robot.set_dof_efforts([torques], dof_indices=handles)

    def replay(self, trace, name, frame_dir=None):
        from PIL import Image

        output = {
            "run_name": name,
            "backend": "antioch",
            "fault": self.fault["name"],
            "params": self.fault["params"],
            "seed": self.seed,
            "t": [],
            "commanded_deg": [],
            "joint_deg": [],
            "fingertip_xyz": [],
            "camera_marker_px": [],
        }
        last_angles = OPEN
        next_command = 0
        steps = math.ceil(trace[-1]["t"] / PHYSICS_DT - 1e-9)
        frames = 0
        held_angles = OPEN
        for tick in range(steps + 1):
            self.run.raise_if_cancelled()
            t = round(tick * PHYSICS_DT, 9)
            if self.ticks % CONTROL_TICKS == 0 and tick < steps:
                while next_command < len(trace) and trace[next_command]["t"] <= t + 1e-9:
                    held_angles = trace[next_command]["angles"]
                    next_command += 1
                last_angles = held_angles
                targets = self.control.update(self.ticks * PHYSICS_DT, last_angles)
                self.robot.set_dof_position_targets([targets], dof_indices=self.indices)
            if tick % CONTROL_TICKS == 0 or tick == steps:
                q = self.robot.get_dof_positions().numpy()[0, self.indices[::3]]
                tips = self.world_tips()
                output["t"].append(t)
                output["commanded_deg"].append(last_angles)
                output["joint_deg"].append(np.degrees(q).tolist())
                output["fingertip_xyz"].append(tips)
                output["camera_marker_px"].append(self.projection.project(tips))
            if tick == steps:
                break
            self.apply_springs()
            render = self.sensor is not None and tick % (2 * CONTROL_TICKS) == 0
            self.world.step(render=render)
            self.ticks += 1
            if render and frame_dir is not None:
                rgb = self.read_rgb()
                if rgb is not None:
                    Image.fromarray(rgb).save(frame_dir / f"{frames:06d}.png")
                    frames += 1
        return output


def simulation_config():
    return antioch.SimulationConfig(
        physics_dt=PHYSICS_DT,
        render_dt=PHYSICS_DT,
        extensions=["isaacsim.sensors.experimental.rtx"],
    )


def encode_frames(folder):
    from PIL import Image

    frames = sorted(folder.glob("[0-9]*.png"))
    if not frames:
        return None
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        video = folder / "replay.mp4"
        completed = subprocess.run(
            [
                ffmpeg,
                "-loglevel",
                "error",
                "-framerate",
                "25",
                "-i",
                str(folder / "%06d.png"),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(video),
            ],
            check=False,
        )
        if completed.returncode == 0 and video.is_file():
            return video

    def images(paths):
        for path in paths:
            with Image.open(path) as frame:
                yield frame.convert("P", palette=Image.Palette.ADAPTIVE)

    animation = folder / "replay.gif"
    first, *remaining = frames
    with Image.open(first) as frame:
        frame.save(animation, save_all=True, append_images=images(remaining), duration=40, loop=0)
    return animation


@antioch.scenario(tags=["uhand", "replay"], config=simulation_config(), capture=False)
def uhand_replay(
    run: antioch.ScenarioRun,
    replay_json: str = json.dumps(DEFAULT, separators=(",", ":")),
    check_lift: bool = False,
) -> None:
    payload = validate_replay(json.loads(replay_json))
    config = hand_config(payload["hand_params_override"])
    rig = HandRig(run, config, payload["fault"], payload["seed"], payload["record_video"])
    with TemporaryDirectory() as folder:
        output_dir = Path(folder)
        result = rig.replay(
            payload["command_trace"], payload["run_name"], output_dir if payload["record_video"] else None
        )
        if payload["record_video"]:
            video = encode_frames(output_dir)
            if video is not None:
                result["video_path"] = video.name
                run.add_artifact(video)
            run.check("camera produced video frames", video is not None)
        artifact = output_dir / "replay.json"
        artifact.write_text(json.dumps(result, allow_nan=False))
        run.add_artifact(artifact)
        run.check("finite five-finger trajectory", bool(np.isfinite(result["joint_deg"]).all()))
        run.add_result("samples", len(result["t"]))
        if check_lift:
            error = np.abs(np.asarray(result["joint_deg"][-1]) - LIFT[:5])
            run.add_result("settled_error_deg", error.tolist())
            run.check("three-finger lift within five degrees", bool(np.max(error) <= 5))
