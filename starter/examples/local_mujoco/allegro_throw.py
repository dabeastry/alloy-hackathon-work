"""Grip and toss a ball with four fingers on an Allegro-based MuJoCo hand."""

import time
from math import degrees, hypot
from pathlib import Path

import mujoco

BALL_RADIUS = 0.038
SETTLE_TIME = 0.065
CLOSE_TIME = 0.10
HOLD_TIME = 0.20
OPEN_TIME = 0.075
HOLD_START = SETTLE_TIME + CLOSE_TIME
COCK_START = HOLD_START + HOLD_TIME
COCK_TIME = 0.29
SWING_START = COCK_START + COCK_TIME + 0.025
SWING_TIME = 0.11
WRIST_RANGE = (-0.99, 0.65)
WRIST_COCKED = -0.94
WRIST_FINISH = 0.02
TRIAL_TIME = 1.65
HOLD_TRIAL_TIME = 2.00
FINGER_NAMES = {"ff": "index", "mf": "middle", "rf": "ring", "lf": "little"}
CRADLE_FLEXION = (-0.06, -0.10, 0.20)
INNER_OPEN = (0.0, -0.06, -0.10, 0.08)
INNER_CLOSED = (0.0, 0.06, -0.06, 0.42)
INNER_CRADLE = (0.0, *CRADLE_FLEXION)
# Each pose contains base spread, proximal, medial, and distal joint targets.
OPEN_POSES = (
    (0.40, 0.42, 0.08, -0.15),
    INNER_OPEN,
    INNER_OPEN,
    (-0.40, 0.42, 0.08, -0.15),
)
GRIP_POSES = (
    (-0.35, 0.61, 0.24, 0.27),
    INNER_CLOSED,
    INNER_CLOSED,
    (0.35, 0.61, 0.24, 0.27),
)
RELEASE_POSES = ((0.22, *CRADLE_FLEXION), INNER_CRADLE, INNER_CRADLE, (-0.22, *CRADLE_FLEXION))


def add_wrist(spec: mujoco.MjSpec) -> None:
    palm = spec.body("palm")
    # The stock palm frame maps local +Z toward the fingers. Local +Y rotation lifts them.
    palm.add_joint(
        name="wrist_flexion",
        type=mujoco.mjtJoint.mjJNT_HINGE,
        pos=[0, 0, -0.085],
        axis=[0, 1, 0],
        limited=True,
        range=WRIST_RANGE,
        armature=0.006,
    )
    drive = spec.add_actuator(
        name="wrist_drive",
        target="wrist_flexion",
        trntype=mujoco.mjtTrn.mjTRN_JOINT,
        ctrllimited=True,
        ctrlrange=WRIST_RANGE,
        forcelimited=True,
        forcerange=[-8, 8],
    )
    drive.set_to_position(kp=140, kv=1.6)
    # Mark the fixed side of the hinge so the wrist motion is clear in the viewer.
    for ends, radius in (
        ([-0.085, 0, -0.095, -0.085, 0, 0.10], 0.018),
        ([-0.085, -0.048, 0.10, -0.085, 0.048, 0.10], 0.013),
    ):
        spec.worldbody.add_geom(
            type=mujoco.mjtGeom.mjGEOM_CAPSULE,
            fromto=ends,
            size=[radius, 0, 0],
            rgba=[0.25, 0.36, 0.44, 1],
            contype=0,
            conaffinity=0,
        )


def add_little_finger(spec: mujoco.MjSpec) -> None:
    """Extend the throw scene using the stock ring finger's link geometry and joint limits."""
    parent = spec.body("palm")
    for link, name in enumerate(("base", "proximal", "medial", "distal")):
        parent = parent.add_body(name=f"lf_{name}", pos=spec.body(f"rf_{name}").pos)
        joint_default = spec.find_default(name)
        parent.add_joint(joint_default, name=f"lfj{link}")
        parent.add_geom(spec.find_default(f"{name}_visual"))
        parent.add_geom(spec.find_default(f"{name}_collision"))
        spec.add_actuator(
            joint_default,
            name=f"lfa{link}",
            target=f"lfj{link}",
            trntype=mujoco.mjtTrn.mjTRN_JOINT,
        )
    tip = parent.add_body(name="lf_tip")
    tip.add_geom(spec.find_default("fingertip_visual"))
    tip.add_geom(spec.find_default("fingertip_collision"))
    spec.add_exclude(bodyname1="palm", bodyname2="lf_base")


def make_scene(path: Path) -> mujoco.MjModel:
    spec = mujoco.MjSpec.from_file(str(path))
    spec.option.timestep = 0.001
    spec.body("palm").pos = [0, 0, 0.10]
    add_wrist(spec)
    add_little_finger(spec)
    for prefix, y in zip(FINGER_NAMES, (0.051, 0.017, -0.017, -0.051), strict=True):
        finger = spec.body(f"{prefix}_base")
        finger.pos = [0, y, 0]
        finger.quat = [1, 0, 0, 0]
    for actuator in spec.actuators:
        if actuator.name[:2] in FINGER_NAMES:
            actuator.set_to_position(kp=22, kv=0.03)
            actuator.forcelimited = True
            actuator.forcerange = [-1.6, 1.6]

    ball = spec.body("object")
    # The inner fingers support the ball as the outer fingers close around it.
    ball.pos = [0.116, 0, 0.108 + BALL_RADIUS]
    geom = ball.geoms[0]
    geom.name = "ball"
    geom.type = mujoco.mjtGeom.mjGEOM_SPHERE
    geom.size = [BALL_RADIUS, 0, 0]
    geom.mass = 0.012
    geom.rgba = [1, 0.44, 0.12, 1]
    return spec.compile()


def reset(model: mujoco.MjModel, data: mujoco.MjData) -> None:
    mujoco.mj_resetData(model, data)
    for actuator_id in range(model.nu):
        joint_id = int(model.actuator(actuator_id).trnid[0])
        lower, upper = model.joint(joint_id).range
        neutral = max(lower, min(0.0, upper))
        data.joint(joint_id).qpos[0] = neutral
        data.ctrl[actuator_id] = neutral
    for prefix, pose in zip(FINGER_NAMES, OPEN_POSES, strict=True):
        for link, angle in enumerate(pose):
            data.joint(f"{prefix}j{link}").qpos[0] = angle
            data.actuator(f"{prefix}a{link}").ctrl[0] = angle
    mujoco.mj_forward(model, data)


def smoothstep(phase: float) -> float:
    phase = max(0.0, min(phase, 1.0))
    return phase**3 * (10 + phase * (-15 + 6 * phase))


def step(model: mujoco.MjModel, data: mujoco.MjData, *, hold_only: bool = False) -> None:
    if hold_only or data.time < SWING_START:
        start, end = OPEN_POSES, GRIP_POSES
        blend = smoothstep((data.time - SETTLE_TIME) / CLOSE_TIME)
    else:
        start, end = GRIP_POSES, RELEASE_POSES
        blend = smoothstep((data.time - SWING_START) / OPEN_TIME)

    for prefix, start_pose, end_pose in zip(FINGER_NAMES, start, end, strict=True):
        for link, (initial, final) in enumerate(zip(start_pose, end_pose, strict=True)):
            data.actuator(f"{prefix}a{link}").ctrl[0] = initial + (final - initial) * blend

    if not hold_only:
        if data.time < SWING_START:
            # Lower the fingertips while the four fingers still hold the ball.
            wrist_target = WRIST_COCKED * smoothstep((data.time - COCK_START) / COCK_TIME)
        else:
            # The upward swing carries the ball forward while the fingers open.
            blend = smoothstep((data.time - SWING_START) / SWING_TIME)
            wrist_target = WRIST_COCKED + (WRIST_FINISH - WRIST_COCKED) * blend
        data.actuator("wrist_drive").ctrl[0] = wrist_target
    mujoco.mj_step(model, data)


def check_throw(model: mujoco.MjModel, data: mujoco.MjData, *, hold_only: bool = False) -> None:
    reset(model, data)
    ball_id = model.geom("ball").id
    floor_id = model.geom("floor").id
    ball_joint = data.joint(int(model.body("object").jntadr[0]))
    wrist = data.joint("wrist_flexion")
    wrist_before_swing = wrist_curl_under_load = 0.0
    finger_geom_names = [model.body(int(body_id)).name[:2] for body_id in model.geom_bodyid]
    grip_duration = longest_grip = 0.0
    previous_fingers: set[str] = set()
    push_fingers: set[str] = set()
    release_fingers: set[str] = set()
    flight_start = None
    launch_height = forward_speed = upward_speed = rise = forward_travel = flight_time = 0.0
    landed = False
    trial_time = HOLD_TRIAL_TIME if hold_only else TRIAL_TIME
    while data.time < trial_time:
        step(model, data, hold_only=hold_only)
        mujoco.mj_forward(model, data)
        holding = HOLD_START <= data.time and (hold_only or data.time < COCK_START)
        contacts: set[int] = set()
        fingers: set[str] = set()
        grip_contacts = []
        finger_loaded = False
        for contact in data.contact:
            if ball_id not in contact.geom or contact.efc_address < 0:
                continue
            other = int(contact.geom[0] if contact.geom[1] == ball_id else contact.geom[1])
            contacts.add(other)
            prefix = finger_geom_names[other]
            if prefix in FINGER_NAMES:
                fingers.add(prefix)
                force = data.efc_force[contact.efc_address]
                if force > 0.01:
                    finger_loaded = True
                    if data.time >= SWING_START and flight_start is None:
                        push_fingers.add(prefix)
                if holding and force > 0.023:
                    # Orient the contact normal toward the ball for either geom ordering.
                    normal = contact.frame[:3] * (1 if contact.geom[1] == ball_id else -1)
                    grip_contacts.append((prefix, normal))

        opposed = any(
            first != second and normal_a @ normal_b < -0.40
            for index, (first, normal_a) in enumerate(grip_contacts)
            for second, normal_b in grip_contacts[index + 1 :]
        )
        all_fingers_loaded = {prefix for prefix, _ in grip_contacts} == FINGER_NAMES.keys()
        supported_only_by_fingers = all(finger_geom_names[other] in FINGER_NAMES for other in contacts)
        if (
            opposed
            and all_fingers_loaded
            and supported_only_by_fingers
            and hypot(*ball_joint.qvel[:3]) < 0.08
        ):
            grip_duration += model.opt.timestep
            longest_grip = max(longest_grip, grip_duration)
        else:
            grip_duration = 0.0

        if hold_only:
            continue

        if data.time <= SWING_START:
            wrist_before_swing = float(wrist.qpos[0])
        elif flight_start is None and finger_loaded:
            wrist_curl_under_load = max(wrist_curl_under_load, float(wrist.qpos[0]) - wrist_before_swing)

        # World +X points from the wrist toward the fingertips in the neutral pose.
        x, _, z = ball_joint.qpos[:3]
        vx, _, vz = ball_joint.qvel[:3]
        if flight_start is None:
            if floor_id in contacts:
                break
            if data.time >= SWING_START and previous_fingers and not contacts and vz > 0.25:
                flight_start = float(data.time)
                launch_x, launch_height = x, z
                forward_speed, upward_speed = vx, vz
                release_fingers = previous_fingers
        elif not contacts:
            rise = max(rise, z - launch_height)
        else:
            landed = floor_id in contacts
            forward_travel = x - launch_x
            flight_time = data.time - flight_start
            break
        previous_fingers = fingers

    print(f"Opposed four-finger grip held for {longest_grip:.2f} s")
    if hold_only:
        if grip_duration < 1.8:
            raise SystemExit(
                "FAIL: the hand did not sustain an unsupported grip through the end of the trial"
            )
        print("PASS: index, middle, ring, and little fingers held the ball under gravity")
        return

    print(
        f"Release speed {forward_speed:.2f} m/s forward and {upward_speed:.2f} m/s upward, "
        f"rise {rise:.2f} m, forward travel {forward_travel:.2f} m, flight {flight_time:.2f} s"
    )
    if longest_grip < 0.12:
        raise SystemExit("FAIL: all four fingers did not sustain a grip without thumb contact")
    wrist_degrees = degrees(wrist_curl_under_load)
    print(f"Wrist curled {wrist_degrees:.1f} degrees while the fingers still loaded the ball")
    if wrist_degrees < 5:
        raise SystemExit("FAIL: the wrist did not curl far enough before release")
    if (
        len(push_fingers) < 2
        or forward_speed < 0.5
        or forward_travel < 0.50
        or flight_time < 0.20
        or not landed
    ):
        raise SystemExit("FAIL: the ball did not fly forward and land at least 0.50 m past release")
    print(
        f"Fingers in contact during swing: {', '.join(name for key, name in FINGER_NAMES.items() if key in push_fingers)}"
    )
    print(
        f"Last contact before release: {', '.join(name for key, name in FINGER_NAMES.items() if key in release_fingers)}"
    )
    print("PASS: the hand gripped the ball, curled its wrist to throw, and the ball landed on the floor")


def view_throw(model: mujoco.MjModel, data: mujoco.MjData, *, hold_only: bool = False) -> None:
    from mujoco import viewer

    reset(model, data)
    with viewer.launch_passive(model, data) as window:
        with window.lock():
            window.cam.lookat[:] = [0.06, 0, 0.13] if hold_only else [0.66, 0, 0.12]
            window.cam.distance = 0.48 if hold_only else 1.90
            window.cam.azimuth = 130 if hold_only else 90
            window.cam.elevation = -22
        frame_steps = 8
        while window.is_running():
            start = time.monotonic()
            with window.lock():
                if not hold_only and data.time >= TRIAL_TIME:
                    reset(model, data)
                if not hold_only or data.time < HOLD_TRIAL_TIME:
                    for _ in range(frame_steps):
                        step(model, data, hold_only=hold_only)
            window.sync()
            time.sleep(max(0.0, 2 * frame_steps * model.opt.timestep - (time.monotonic() - start)))
