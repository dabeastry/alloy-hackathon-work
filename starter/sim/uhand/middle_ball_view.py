"""Watch a free tabletop ball respond to the modeled uHand middle finger."""

import json
import math
from pathlib import Path
from time import monotonic, sleep

import antioch
import numpy as np

from sim.uhand.faults import PHYSICS_DT, hand_config, normalize_fault
from sim.uhand.replay_scenario import CONTROL_TICKS, OPEN, HandRig

BALL_RADIUS = 0.012
SPAWN = np.array([0.100, -0.009, BALL_RADIUS + 0.006])
RIM = np.array([-0.085, -0.009, 0.040])
RIM_RADIUS = 0.035
RIM_THICKNESS = 0.004


def add_scene(world):
    from isaacsim.core.api.objects import DynamicSphere, FixedCuboid

    def box(name, position, scale, color, yaw=0.0):
        world.scene.add(FixedCuboid(
            prim_path=f"/World/{name}", name=name, position=np.array(position),
            size=1.0, scale=np.array(scale), color=np.array(color),
            orientation=np.array([math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)]),
        ))

    box("Bench", [0, 0, -0.065], [0.55, 0.4, 0.012], [0.21, 0.25, 0.29])
    box("PalmBase", [0, 0, -0.033], [0.055, 0.052, 0.05], [0.25, 0.28, 0.31])
    box("HoopStand", [RIM[0] - RIM_RADIUS, RIM[1], -0.010], [0.006, 0.008, 0.100],
        [0.31, 0.35, 0.39])
    for i in range(24):
        angle = i * math.tau / 24
        pos = RIM + [RIM_RADIUS * math.cos(angle), RIM_RADIUS * math.sin(angle), 0]
        box(f"Rim_{i}", pos, [2 * RIM_RADIUS * math.tan(math.pi / 24), RIM_THICKNESS, RIM_THICKNESS],
            [1.0, 0.28, 0.03], angle + math.pi / 2)
    return world.scene.add(DynamicSphere(prim_path="/World/Ball", name="ball", position=SPAWN,
                                        radius=BALL_RADIUS, mass=0.0025, color=np.array([0.96, 0.86, 0.28])))


@antioch.scenario(tags=["uhand", "viewer", "hoop"], capture=False, config=antioch.SimulationConfig(
    physics_dt=PHYSICS_DT, render_dt=PHYSICS_DT, viewport_updates=True,
    extensions=["isaacsim.sensors.experimental.rtx"],
))
def middle_ball_view(run: antioch.ScenarioRun, view_seconds: int = antioch.param(120, ge=4, le=300)) -> None:
    from isaacsim.core.utils.viewports import set_camera_view
    from PIL import Image

    config = hand_config({})
    config["camera"].update(position=[0.19, -0.37, 0.24], target=[0, -0.012, 0.025])
    ball = add_scene(antioch.world())
    rig = HandRig(run, config, normalize_fault({"name": "none"}), seed=1, capture_rgb=True)
    set_camera_view(eye=config["camera"]["position"], target=config["camera"]["target"])
    cycle_ticks = round(2.4 / PHYSICS_DT)
    middle_angle = max_other_angle = max_lift = 0.0
    trials = scores = airborne_streak = 0
    airborne = scored = False
    frames, trace = [], []
    start = monotonic()
    tick = 0
    prev = SPAWN
    previous_vz = 0.0
    # Finish at least the first complete trial so short runs also save evidence.
    while tick < cycle_ticks or monotonic() - start < view_seconds:
        run.raise_if_cancelled()
        phase = tick % cycle_ticks
        if phase == 0:
            ball.set_world_pose(position=SPAWN)
            ball.set_linear_velocity(np.zeros(3))
            ball.set_angular_velocity(np.zeros(3))
            prev, previous_vz = SPAWN, 0.0
            airborne_streak, scored = 0, False
            trials += 1
        if tick % CONTROL_TICKS == 0:
            command = OPEN.copy()
            if 0.30 <= phase * PHYSICS_DT < 1.4:
                command[2] = 50  # repository's existing middle finger lift
            targets = rig.control.update(tick * PHYSICS_DT, command)
            rig.robot.set_dof_position_targets([targets], dof_indices=rig.indices)
        render = tick % 8 == 0
        rig.world.step(render=render)
        pos = ball.get_world_pose()[0]
        vz = float(ball.get_linear_velocity()[2])
        max_lift = max(max_lift, float(pos[2] - SPAWN[2]))
        # Consecutive rising free-fall samples above spawn indicate upward separation.
        ballistic = pos[2] > SPAWN[2] + 0.002 and vz > 0 and abs((vz - previous_vz) / PHYSICS_DT + 9.81) < 1
        airborne_streak = airborne_streak + 1 if ballistic else 0
        airborne = airborne or airborne_streak >= 3
        if not scored and prev[2] > RIM[2] >= pos[2]:
            cross = prev + (pos - prev) * ((prev[2] - RIM[2]) / (prev[2] - pos[2]))
            if np.linalg.norm(cross[:2] - RIM[:2]) + BALL_RADIUS <= RIM_RADIUS - RIM_THICKNESS / 2:
                scored = True
                scores += 1
        prev, previous_vz = pos.copy(), vz
        if render:
            angles = np.degrees(rig.robot.get_dof_positions().numpy()[0, rig.indices])
            middle_angle = max(middle_angle, float(abs(angles[6])))
            max_other_angle = max(max_other_angle, float(np.max(np.abs(np.r_[angles[:6], angles[9:]]))))
            if tick < cycle_ticks:
                trace.append({"t_s": tick * PHYSICS_DT, "ball_xyz_m": pos.tolist(),
                              "joint_deg": angles.tolist(), "ball_vz_m_s": vz})
                rgb = rig.read_rgb()
                if rgb is not None:
                    frames.append(Image.fromarray(rgb).convert("P", palette=Image.Palette.ADAPTIVE))
            sleep(max(0, start + (tick + 1) * PHYSICS_DT * 1.6 - monotonic()))
        tick += 1

    out = Path("outputs/middle_ball_view")
    out.mkdir(exist_ok=True, parents=True)
    path = out / "first_trial.json"
    path.write_text(json.dumps({"samples": trace, "ball_radius_m": BALL_RADIUS, "rim_xyz_m": RIM.tolist()}))
    run.add_artifact(path)
    if len(frames) > 1:
        path = out / "middle_ball.gif"
        frames[0].save(path, save_all=True, append_images=frames[1:], duration=70, loop=0)
        run.add_artifact(path)
    run.add_results({"middle_proximal_max_deg": middle_angle, "other_joints_max_abs_deg": max_other_angle,
                     "ball_max_rise_m": max_lift, "upward_free_flight_observed": airborne,
                     "trials_started": trials, "downward_hoop_crossings": scores, "frames": len(frames)})
    run.check("middle finger moved under its own joint command", middle_angle > 10.0)
    run.check("other fingers held their resting pose within 5 degrees", max_other_angle < 5.0)
