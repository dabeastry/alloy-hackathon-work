"""Open the repository's uHand URDF in a local MuJoCo tabletop contact demo."""

import argparse
import hashlib
import json
import math
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from threading import Event

import mujoco
import numpy as np
from bench_range_world import PROFILE, RANGES_CM, BenchRangeTrial
from cup_geometry import CUP_CONTACT_PREFIX, add_bucket
from hoop_observation import add_hoop_and_lidar, scan_scene
from inspire_visual import apply_inspire_visual

ROOT = Path(__file__).resolve().parents[1]
BALL_RADIUS = 0.020
BALL_MASS_KG = 0.0027
RIM_CENTER = np.array([-0.09, -0.009, 0.035])
LIDAR_XY = {
    "left": (0, 0.05),
    "right": (0, -0.05),
    "front": (0.05, 0),
    "back": (-0.05, 0),
}
REST_END = 0.35
BENT_ANGLES = np.radians([48.0, 30.0, 16.0])
RETURN_END = REST_END + 0.70
TRIAL_TIME = 2.05
MID = ("middle_proximal", "middle_middle", "middle_distal")


def load_scene(
    hoop_size=80,
    scan_height_mm=35.0,
    lidar_side="left",
    hoop_lift_mm=0.0,
    bench_range=False,
    hand_only=False,
):
    rel = Path("starter/sim/uhand/uhand.urdf")
    path = next(
        (p for p in (ROOT / rel, ROOT / ".checkouts/team-main" / rel) if p.exists()),
        None,
    )
    if not path:
        raise FileNotFoundError(f"Pull the team checkout containing {rel}.")
    # Retain the URDF collision geometries and inertial properties in MuJoCo's native scene.
    with tempfile.TemporaryDirectory() as tmp:
        imported = mujoco.MjModel.from_xml_path(str(path))
        xml = Path(tmp) / "hand.xml"
        mujoco.mj_saveLastXML(str(xml), imported)
        scene = ET.parse(xml).getroot()
    ET.SubElement(scene, "option", timestep="0.001", integrator="implicitfast")
    world = scene.find("worldbody")
    mount = ET.Element("body", name="mount", pos="0 0 0.09")
    for child in list(world):
        world.remove(child)
        mount.append(child)
    world.append(mount)
    actuators = ET.SubElement(scene, "actuator")
    for body in mount.iter("body"):
        joint = body.find("joint")
        if joint is None:
            continue
        if body.get("name") in MID:
            joint.set("damping", "0.001")
            body.find("geom").set("rgba", "0.14 0.64 0.88 1")
            ET.SubElement(
                actuators, "position", joint=joint.get("name"), kp="0.12", kv="0.006"
            )
        else:
            body.remove(joint)
    apply_inspire_visual(scene, mount)
    ET.SubElement(world, "light", pos="0 -0.3 0.6", dir="0 0.4 -1")
    ET.SubElement(
        world,
        "geom",
        name="table",
        type="plane",
        size="0.55 0.4 0.01",
        rgba=".27 .34 .37 1",
    )
    ET.SubElement(
        world,
        "geom",
        name="pedestal",
        type="box",
        pos="0 0 .041",
        size=".028 .026 .041",
        rgba=".44 .49 .48 1",
    )
    distal = mount.find(".//body[@name='middle_distal']")
    xml_distal = ET.parse(path).find('.//visual[@name="middle_marker"]/origin')
    ET.SubElement(
        distal,
        "site",
        name="middle_tip_check",
        pos=xml_distal.get("xyz"),
        size=".001",
        rgba="0 0 0 0",
    )
    cad = ROOT / "cad"
    seated = add_bucket(scene, distal, cad, BALL_RADIUS)
    rim_center = RIM_CENTER + [0, 0, hoop_lift_mm / 1000]
    if bench_range:
        # The bench tape measures free flight to the floor. Park the hoop off the lane.
        rim_center[1] += 0.16
        world.find("geom[@name='table']").set("conaffinity", "3")
        # Place the kinematically carried ball just clear of the tessellated cup floor.
        seat_site = distal.find(".//site[@name='bucket_seat']")
        seat_pos = np.fromstring(seat_site.get("pos"), sep=" ")
        seat_pos[2] += 0.0004
        seat_site.set("pos", " ".join(map(str, seat_pos)))
    opening = add_hoop_and_lidar(
        scene,
        world,
        cad,
        hoop_size=hoop_size,
        scan_height_m=scan_height_mm / 1000,
        rim_center=rim_center,
        sensor_xy_m=LIDAR_XY[lidar_side],
    )
    ET.SubElement(
        world,
        "site",
        name="opening",
        pos=" ".join(map(str, rim_center)),
        type="sphere",
        size=str(opening),
        rgba="0 0 0 0",
        group="5",
    )
    ball = ET.SubElement(world, "body", name="ball", pos=" ".join(map(str, seated)))
    ET.SubElement(ball, "freejoint", name="ball_free")
    # A ping-pong ball is hollow. Use the thin spherical shell approximation.
    moment = 2 * BALL_MASS_KG * BALL_RADIUS**2 / 3
    ET.SubElement(
        ball,
        "inertial",
        pos="0 0 0",
        mass=str(BALL_MASS_KG),
        diaginertia=" ".join([str(moment)] * 3),
    )
    ET.SubElement(
        ball,
        "geom",
        name="ball",
        type="sphere",
        size=str(BALL_RADIUS),
        rgba=".99 .72 .25 1",
    )
    if bench_range:
        # The empirical release replaces bucket contacts; only the floor contacts the ball.
        ball.find("geom").set("contype", "2")
        ball.find("geom").set("conaffinity", "0")
    if hand_only:
        world.remove(ball)
    return mujoco.MjModel.from_xml_string(ET.tostring(scene, encoding="unicode"))


def load_cloud_flights(path):
    raw = path.read_bytes()
    manifest = path.with_name("result.json")
    if manifest.exists():
        artifact = json.loads(manifest.read_text())["artifacts"][path.name]
        if hashlib.sha256(raw).hexdigest() != artifact["sha256"]:
            raise ValueError(f"Antioch artifact digest mismatch: {path}")
    doc = json.loads(raw)
    if (
        doc["schema_version"] != 1
        or doc["source"] != "Antioch Isaac Sim PhysX"
        or not math.isclose(doc["ball_radius_m"], BALL_RADIUS)
    ):
        raise ValueError("Expected an Antioch PhysX recording of the 40 mm ball")
    dt = float(doc["physics_dt_s"])
    if not math.isfinite(dt) or dt <= 0:
        raise ValueError("Recording timestep must be positive and finite")
    tracks = {}
    for row in doc["trials"]:
        if row["height_offset_mm"] != 0:
            continue
        delay = row["delay_s"]
        if (
            delay in tracks
            or delay not in RANGES_CM
            or not math.isclose(row["bench_cm"], RANGES_CM[delay])
        ):
            raise ValueError(f"Unexpected nominal bench setting {delay}")
        points = np.asarray(row["positions_m"], dtype=float)
        if (
            points.ndim != 2
            or points.shape[1] != 3
            or len(points) < 2
            or not np.isfinite(points).all()
        ):
            raise ValueError(f"Invalid nominal position data for delay {delay}")
        tracks[delay] = points
    if tracks.keys() != RANGES_CM.keys():
        raise ValueError("Recording needs one nominal lane per measured preset")
    return dt, tracks


class CloudFlightTrial(BenchRangeTrial):
    """Use the local bucket until separation, then play back a measured cloud pose stream."""

    def __init__(self, delay, recordings, hand_model):
        self.recordings = recordings
        self.frame_dt, tracks = recordings
        self.track = tracks[delay]
        self.hand_model = hand_model
        self.hand_data = mujoco.MjData(hand_model)
        super().__init__(delay)

    def reset(self):
        super().reset()
        self.zero_time = None
        self.ended = False

    def step(self, model, data, bent_angles, start_time):
        if self.zero_time is None:
            super().step(model, data, bent_angles, start_time)
            if self.release is None:
                return
            self.height_error = self.release[2] - self.track[0, 2]
            if abs(self.height_error) > 0.0005:
                raise ValueError(
                    f"Cloud release height differs by {self.height_error * 1000:.2f} mm"
                )
            self.zero_time = data.time
            self.translation = self.release - self.track[0]
            # Continue the hand in a separate model containing only the three finger joints.
            # The displayed ball gets its pose exclusively from the recording after this point.
            h = self.hand_data
            mujoco.mj_resetData(self.hand_model, h)
            h.qpos[:] = data.qpos[:3]
            h.qvel[:] = data.qvel[:3]
            h.ctrl[:] = data.ctrl
            h.time = data.time
            h.qacc_warmstart[:] = data.qacc_warmstart[:3]
            mujoco.mj_forward(self.hand_model, h)
        else:
            elapsed = self.hand_data.time - start_time
            if elapsed < self.delay:
                interval = PROFILE["command_update_s"]
                progress = (
                    math.floor((elapsed + 1e-10) / interval) * interval / self.delay
                )
                self.hand_data.ctrl[:] = bent_angles * (1 - progress)
            else:
                self.hand_data.ctrl[:] = 0
            mujoco.mj_step(self.hand_model, self.hand_data)
            data.qpos[:3] = self.hand_data.qpos
            data.qvel[:3] = self.hand_data.qvel
            data.time = self.hand_data.time
        frame = min((data.time - self.zero_time) / self.frame_dt, len(self.track) - 1)
        left = min(int(frame), len(self.track) - 2)
        delta = self.track[left + 1] - self.track[left]
        ball = data.joint("ball_free")
        ball.qpos[:3] = self.translation + self.track[left] + (frame - left) * delta
        self.ended = frame >= len(self.track) - 1
        ball.qvel[:3] = 0 if self.ended else delta / self.frame_dt
        mujoco.mj_forward(model, data)

    def readout(self):
        if self.zero_time is None:
            phase = (
                "Local MuJoCo | Leaving bucket"
                if self.exit_start is not None
                else "Local MuJoCo | Bucket hold"
            )
        elif self.ended:
            phase = "Antioch PhysX | Recording ended"
        else:
            phase = "Antioch PhysX | Recorded ball path"
        return f"{phase}   |   {self.delay:g} s preset"

    def check_exit(self, model, data, bent_angles, start_time, end_time):
        samples = 0
        max_error = 0.0
        stamps = np.arange(len(self.track)) * self.frame_dt
        while data.time < end_time:
            self.step(model, data, bent_angles, start_time)
            if self.zero_time is None:
                continue
            elapsed = data.time - self.zero_time
            reference = np.array(
                [np.interp(elapsed, stamps, axis) for axis in self.track.T]
            )
            expected = self.translation + reference
            max_error = max(
                max_error, float(np.linalg.norm(data.geom("ball").xpos - expected))
            )
            samples += 1
        return {
            "source": "Antioch Isaac Sim PhysX nominal lane",
            "delay_s": self.delay,
            "recorded_frames": len(self.track),
            "release_height_difference_mm": self.height_error * 1000
            if samples
            else None,
            "cloud_render_steps": samples,
            "max_pose_error_mm": max_error * 1000 if samples else None,
            "replay_verified": bool(samples and self.ended and max_error < 1e-7),
        }


def reset_trial(model, data, trial=None):
    """Load a stationary free ball at the bucket seat in the existing fully bent pose."""
    if trial is not None:
        trial.reset()
    mujoco.mj_resetData(model, data)
    for segment, angle in zip(MID, BENT_ANGLES, strict=True):
        data.joint(segment + "_joint").qpos[0] = angle
    data.ctrl[:] = BENT_ANGLES
    mujoco.mj_forward(model, data)
    data.joint("ball_free").qpos[:3] = data.site("bucket_seat").xpos.copy()
    mujoco.mj_forward(model, data)


def step(model, data, trial=None):
    if trial is not None:
        trial.step(model, data, BENT_ANGLES, REST_END)
        return
    # Keep the previous return gesture. Start it only after the loaded-pose hold.
    fraction = np.clip((data.time - REST_END) / (RETURN_END - REST_END), 0, 1)
    data.ctrl[:] = BENT_ANGLES * (0.5 + 0.5 * math.cos(math.pi * fraction))
    mujoco.mj_step(model, data)


def check(model, trial=None):
    data = mujoco.MjData(model)
    reset_trial(model, data, trial)
    if trial is not None:
        return trial.check_exit(model, data, BENT_ANGLES, REST_END, TRIAL_TIME)
    ball = model.geom("ball").id
    middle = {model.geom(name + "_shell").id for name in MID}
    bucket = {
        g
        for g in range(model.ngeom)
        if (model.geom(g).name or "").startswith(CUP_CONTACT_PREFIX)
    }
    rim = data.site("opening").xpos.copy()
    radius = float(model.site("opening").size[0])
    rest = [
        g
        for g in range(model.ngeom)
        if model.geom(g).name
        and model.geom(g).name.endswith("_shell")
        and g not in middle
    ]
    fixed = data.geom_xpos[rest].copy()
    other_motion = 0.0
    prev = data.geom_xpos[ball].copy()
    initial_z = peak = prev[2]
    pivot = data.joint("middle_proximal_joint").xanchor.copy()
    initial_radius = float(np.linalg.norm(prev - pivot))
    axes_at_start = {
        digit: round(float(data.body(digit + "_proximal").xmat.reshape(3, 3)[2, 0]), 6)
        for digit in ("thumb", "index", "middle", "ring", "little")
    }
    seat = data.site("bucket_seat")
    contact_at_rest = False
    touched = released = crossed = scored = False
    release_time = None
    floor = model.geom("table").id
    touched_floor = False
    centered_crossing = False
    lost_contact_ticks = 0
    clearance_mm_at_rest = None
    settled_radius_mm = None
    crossing = None
    tip = data.site("middle_tip_check")
    tip_start = float(tip.xpos[2])
    tip_low = tip_start
    while data.time < TRIAL_TIME:
        step(model, data)
        current = data.geom_xpos[ball].copy()
        tip_low = min(tip_low, float(tip.xpos[2]))
        contact = any(
            ball in c.geom and bucket.intersection(c.geom) and c.dist <= 0.0001
            for c in data.contact
        )
        touched |= contact
        if REST_END - 0.01 <= data.time < REST_END and contact:
            contact_at_rest |= contact
            clearance_mm_at_rest = float(np.linalg.norm(current - seat.xpos)) * 1000
            settled_radius_mm = 1000 * float(np.linalg.norm(current - pivot))
        lost_contact_ticks = 0 if contact else lost_contact_ticks + 1
        if (
            not released
            and touched
            and lost_contact_ticks >= 10
            and np.linalg.norm(current - seat.xpos) > BALL_RADIUS
        ):
            released = True
            release_time = float(data.time)
        touched_floor |= any(
            ball in c.geom and floor in c.geom and c.dist <= 0 for c in data.contact
        )
        other_motion = max(
            other_motion, float(np.abs(fixed - data.geom_xpos[rest]).max())
        )
        if (
            released
            and contact_at_rest
            and not touched_floor
            and crossing is None
            and prev[2] > rim[2] >= current[2]
        ):
            fraction = (rim[2] - prev[2]) / (current[2] - prev[2])
            crossing = prev + fraction * (current - prev)
            crossed = np.linalg.norm(crossing[:2] - rim[:2]) + BALL_RADIUS < radius
            centered_crossing = bool(crossed)
        if crossed:
            if (
                touched_floor
                or np.linalg.norm(current[:2] - rim[:2]) + BALL_RADIUS > radius
            ):
                crossed = False
            elif current[2] + BALL_RADIUS < rim[2] - 0.004:
                scored = True
        peak = max(peak, current[2])
        prev = current
    return {
        "initial_finger_up_axis_z": axes_at_start,
        "middle_tip_start_low_end_mm": [
            round(1000 * z, 2) for z in (tip_start, tip_low, tip.xpos[2])
        ],
        "final_middle_joint_deg": np.degrees(data.qpos[:3]).round(2).tolist(),
        "ball_diameter_mm": float(2000 * model.geom("ball").size[0]),
        "ball_mass_g": float(1000 * model.body("ball").mass[0]),
        "ball_inertia_kg_m2": model.body("ball").inertia.tolist(),
        "bucket_contact": bool(touched),
        "bucket_contact_before_gesture": bool(contact_at_rest),
        "initial_pivot_to_ball_mm": round(initial_radius * 1000, 2),
        "settled_pivot_to_ball_mm": settled_radius_mm,
        "settled_distance_from_seat_mm": clearance_mm_at_rest,
        "separation_confirmed_s": release_time,
        "ball_released": bool(released),
        "ball_rise_m": float(peak - initial_z),
        "other_finger_motion_m": other_motion,
        "ball_center_crossed_inside_rim": centered_crossing,
        "hoop_scored": bool(scored),
    }


def set_camera(camera, trial=None):
    if trial is not None:
        camera.lookat[:] = [-0.18, 0, 0.10]
        camera.distance, camera.azimuth, camera.elevation = 0.80, 90, -12
        return
    camera.lookat[:] = [-0.005, 0, 0.102]
    camera.distance, camera.azimuth, camera.elevation = 0.51, 131, -16


def speed_readout(data, trial=None):
    if trial is not None:
        return trial.readout()
    phase = (
        "Loaded hold"
        if data.time < REST_END
        else ("Return to upright" if data.time < RETURN_END else "Upright hold")
    )
    speed = np.linalg.norm(data.joint("ball_free").qvel[:3])
    return f"{phase}   |   Ball speed now: {speed:.2f} m/s"


def record(model, path, trial=None):
    from PIL import Image, ImageDraw

    data = mujoco.MjData(model)
    reset_trial(model, data, trial)
    camera, options = mujoco.MjvCamera(), mujoco.MjvOption()
    set_camera(camera, trial)
    options.geomgroup[4] = 1  # show the lidar enclosure, excluded from its own scan
    frames = []
    frame_ticks = 10 if trial is not None else 20
    with mujoco.Renderer(model, height=440, width=640) as renderer:
        for tick in range(round(TRIAL_TIME / model.opt.timestep)):
            if tick % frame_ticks == 0:
                renderer.update_scene(data, camera=camera, scene_option=options)
                frame = Image.fromarray(renderer.render().copy())
                draw = ImageDraw.Draw(frame)
                draw.text(
                    (12, 12),
                    speed_readout(data, trial),
                    fill="white",
                    stroke_width=1,
                    stroke_fill="black",
                )
                frames.append(frame)
            step(model, data, trial)
    frames[0].save(
        path,
        save_all=True,
        append_images=frames[1:],
        loop=0,
        duration=20 if trial is not None else 45,
    )


def view(model, trial=None):
    from mujoco import viewer

    paused, reset = Event(), Event()
    presets = dict(zip(map(ord, "123"), sorted(RANGES_CM), strict=True))
    delay = trial.delay if trial is not None else None

    def key(code):
        nonlocal delay
        if trial is not None and code in presets:
            delay = presets[code]
            reset.set()
        elif code in (32, ord("P")):
            if paused.is_set():
                paused.clear()
            else:
                paused.set()
        elif code == ord("R"):
            reset.set()

    data = mujoco.MjData(model)
    reset_trial(model, data, trial)
    with viewer.launch_passive(
        model, data, key_callback=key, show_left_ui=False, show_right_ui=False
    ) as gui:
        set_camera(gui.cam, trial)
        gui.opt.geomgroup[4] = 1
        while gui.is_running():
            start = time.monotonic()
            if reset.is_set() or data.time >= TRIAL_TIME:
                if trial is not None and delay != trial.delay:
                    trial = (
                        CloudFlightTrial(delay, trial.recordings, trial.hand_model)
                        if isinstance(trial, CloudFlightTrial)
                        else BenchRangeTrial(delay)
                    )
                reset_trial(model, data, trial)
                reset.clear()
            if not paused.is_set():
                for _ in range(8):
                    step(model, data, trial)
            hint = "1 / 2 / 3: choose bench trial" if trial is not None else ""
            gui.set_texts((None, None, speed_readout(data, trial), hint))
            gui.sync()
            time.sleep(max(0, 1 / 60 - (time.monotonic() - start)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Measure one trial without opening the viewer",
    )
    parser.add_argument("--hoop", type=int, choices=(60, 80), default=80)
    parser.add_argument(
        "--scan-height-mm",
        type=float,
        default=35,
        help="Optical centre above the floor",
    )
    parser.add_argument("--lidar-side", choices=LIDAR_XY, default="left")
    parser.add_argument(
        "--hoop-lift-mm",
        type=float,
        default=0,
        help="Height of backboard foot above floor",
    )
    parser.add_argument(
        "--scan-json", type=Path, help="Save a read-only simulated scan at rest"
    )
    parser.add_argument(
        "--record", type=Path, help="Save a GIF of the fixed gesture and exit"
    )
    parser.add_argument(
        "--min-range-mm",
        type=float,
        default=0,
        help="Sensor blind zone; zero models an ideal scanner",
    )
    parser.add_argument(
        "--delay-factor",
        type=float,
        choices=sorted(RANGES_CM),
        help="Replay a measured bench setting in the range-calibrated world",
    )
    parser.add_argument(
        "--cloud-flight",
        type=Path,
        help="After bucket release, replay a nominal Antioch flight_batch.json lane",
    )
    args = parser.parse_args()
    if args.cloud_flight and args.delay_factor is None:
        parser.error("--cloud-flight needs --delay-factor 0, 0.15 or 0.3")
    trial = None if args.delay_factor is None else BenchRangeTrial(args.delay_factor)
    if not 0 <= args.min_range_mm < 1500:
        parser.error(
            "The blind zone must be between 0 and 1500 mm, exclusive of maximum."
        )
    if not (0 < args.scan_height_mm < 1000 and 0 <= args.hoop_lift_mm < 1000):
        parser.error(
            "Provide optical and support heights in millimetres within the tabletop scene."
        )
    hand = load_scene(
        args.hoop,
        args.scan_height_mm,
        args.lidar_side,
        args.hoop_lift_mm,
        bench_range=trial is not None,
    )
    if args.cloud_flight:
        follow = load_scene(
            args.hoop,
            args.scan_height_mm,
            args.lidar_side,
            args.hoop_lift_mm,
            bench_range=True,
            hand_only=True,
        )
        trial = CloudFlightTrial(
            args.delay_factor, load_cloud_flights(args.cloud_flight), follow
        )
    if args.scan_json:
        data = mujoco.MjData(hand)
        reset_trial(hand, data)
        args.scan_json.write_text(
            json.dumps(scan_scene(hand, data, args.min_range_mm / 1000), indent=2)
            + "\n"
        )
    if args.check:
        result = check(hand, trial)
        print(json.dumps(result, indent=2))
        if isinstance(trial, CloudFlightTrial) and not result["replay_verified"]:
            raise SystemExit(1)
        if (
            trial is not None
            and not isinstance(trial, CloudFlightTrial)
            and not (result["within_2mm"] and result["clean_exit"])
        ):
            raise SystemExit(1)
    if args.record:
        record(hand, args.record, trial)
    if not args.check and not args.record:
        view(hand, trial)
