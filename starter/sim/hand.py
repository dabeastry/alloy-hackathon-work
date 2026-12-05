"""Verify loading and joint control of the stock Allegro Hand in Isaac Sim."""

import antioch


def load_allegro(*, palm_up: bool = False):
    from isaacsim.core.experimental.prims import Articulation
    from isaacsim.core.experimental.utils.stage import add_reference_to_stage
    from isaacsim.storage.native import get_assets_root_path
    from pxr import Usd, UsdPhysics

    asset_root = get_assets_root_path()
    if not asset_root:
        raise RuntimeError("Could not resolve the Isaac Sim asset library")

    asset_path = f"{asset_root}/Isaac/Robots/WonikRobotics/AllegroHand/allegro_hand.usd"
    hand = add_reference_to_stage(usd_path=asset_path, path="/World/Hand")
    roots = [
        str(prim.GetPath()) for prim in Usd.PrimRange(hand) if prim.HasAPI(UsdPhysics.ArticulationRootAPI)
    ]
    if len(roots) != 1:
        raise RuntimeError(f"Expected one hand articulation root, found {roots}")

    if palm_up:
        orient_allegro_palm_up(hand)
    antioch.world().reset()
    return Articulation(roots[0]), asset_path, roots[0]


def orient_allegro_palm_up(hand) -> None:
    from pxr import Gf, UsdGeom, UsdPhysics

    rotation = Gf.Rotation(Gf.Vec3d(-1, 1, 0).GetNormalized(), 90)
    transform = Gf.Matrix4d(1.0).SetRotate(rotation)
    transform.SetTranslateOnly(Gf.Vec3d(0, 0, 0.16))
    hand_xform = UsdGeom.Xformable(hand)
    original = hand_xform.GetLocalTransformation()
    hand_xform.MakeMatrixXform().Set(original * transform)

    # The empty body0 relationship anchors this joint in world coordinates.
    joint = UsdPhysics.FixedJoint.Get(hand.GetStage(), hand.GetPath().AppendChild("root_joint"))
    anchor = Gf.Matrix4d(1.0).SetRotate(Gf.Quatd(joint.GetLocalRot0Attr().Get()))
    anchor.SetTranslateOnly(Gf.Vec3d(joint.GetLocalPos0Attr().Get()))
    moved_anchor = anchor * transform
    joint.GetLocalPos0Attr().Set(Gf.Vec3f(moved_anchor.ExtractTranslation()))
    joint.GetLocalRot0Attr().Set(Gf.Quatf(moved_anchor.ExtractRotationQuat()))


@antioch.scenario(tags=["hand", "validation"], capture=False)
def hand_load_check(run: antioch.ScenarioRun) -> None:
    import numpy as np

    articulation, asset_path, root = load_allegro()
    world = antioch.world()
    world.step(render=True)
    joint_names = list(articulation.dof_names)
    joint_positions = articulation.get_dof_positions().numpy()[0]

    run.add_results({"asset": asset_path, "articulation_root": root, "joint_names": joint_names})
    run.check("Allegro exposes 16 degrees of freedom", len(joint_names) == 16)
    run.check("live joint positions are finite", bool(np.isfinite(joint_positions).all()))


HAND_PHYSICS_DT = 1 / 120
BALL_DROP_POSITION = (-0.055, -0.055, 0.230)


def frame_hand_preview(root: str, eye_offset=(0.30, -0.38, 0.24)) -> None:
    from isaacsim.core.utils.viewports import set_camera_view
    from pxr import Gf, Usd, UsdGeom, UsdLux

    stage = antioch.stage()
    prim = stage.GetPrimAtPath(root)
    bounds = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render])
    center = bounds.ComputeWorldBound(prim).ComputeAlignedRange().GetMidpoint()
    UsdLux.DomeLight.Define(stage, "/World/HandPreviewDome").CreateIntensityAttr(800.0)
    key = UsdLux.DistantLight.Define(stage, "/World/HandPreviewKey")
    key.CreateIntensityAttr(1300.0)
    UsdGeom.Xformable(key.GetPrim()).AddRotateXYZOp().Set(Gf.Vec3f(-40, 25, 0))
    set_camera_view(eye=list(center + Gf.Vec3d(*eye_offset)), target=list(center))


@antioch.scenario(
    tags=["hand", "validation"],
    capture=False,
    config=antioch.SimulationConfig(physics_dt=HAND_PHYSICS_DT, render_dt=HAND_PHYSICS_DT),
)
def hand_index_motion_check(run: antioch.ScenarioRun) -> None:
    from pathlib import Path
    from tempfile import TemporaryDirectory

    import numpy as np

    hand, asset_path, _ = load_allegro()
    world = antioch.world()
    joint_name = "index_joint_1"
    index = list(hand.dof_names).index(joint_name)
    target = 0.40
    lower, upper = (float(bound.numpy()[0, index]) for bound in hand.get_dof_limits())
    if not lower <= target <= upper:
        run.fail(f"Target {target} rad is outside the joint limits [{lower}, {upper}] rad")

    for _ in range(120):
        run.raise_if_cancelled()
        world.step(render=False)

    initial = float(hand.get_dof_positions().numpy()[0, index])
    hand.set_dof_position_targets([[target]], dof_indices=[index])
    trajectory = [initial]
    for _ in range(120):
        run.raise_if_cancelled()
        world.step(render=False)
        trajectory.append(float(hand.get_dof_positions().numpy()[0, index]))

    with TemporaryDirectory() as directory:
        path = Path(directory) / "index-finger-motion.csv"
        np.savetxt(
            path,
            np.column_stack((np.arange(len(trajectory)) * HAND_PHYSICS_DT, trajectory)),
            delimiter=",",
            header="time_since_command_s,position_rad",
            comments="",
        )
        run.add_artifact(path, description="Measured index finger position from command through one second")

    if not run.check("joint trajectory is finite", bool(np.isfinite(trajectory).all())):
        return

    measured = trajectory[-1]
    error = abs(target - measured)
    movement_toward_target = abs(target - initial) - error
    run.add_results(
        {
            "asset": asset_path,
            "joint": joint_name,
            "initial_rad": initial,
            "target_rad": target,
            "measured_rad": measured,
            "absolute_error_rad": error,
            "joint_limits_rad": [lower, upper],
            "command_duration_s": 1.0,
        }
    )
    run.check("index finger moved at least 0.20 rad toward the target", movement_toward_target >= 0.20)
    run.check("index finger finished within 0.08 rad of the target", error <= 0.08)


@antioch.scenario(
    tags=["hand", "viewer"],
    capture=False,
    config=antioch.SimulationConfig(physics_dt=HAND_PHYSICS_DT, render_dt=1 / 30, stream=True),
)
def hand_index_live_view(run: antioch.ScenarioRun) -> None:
    """Repeat the index finger motion for two minutes in Mission Control."""
    from time import monotonic, sleep

    hand, _, root = load_allegro()
    frame_hand_preview(root)
    world = antioch.world()
    index = list(hand.dof_names).index("index_joint_1")
    open_angle, closed_angle = 0.0, 0.40
    lower, upper = (float(bound.numpy()[0, index]) for bound in hand.get_dof_limits())
    if not lower <= open_angle < closed_angle <= upper:
        run.fail(f"Preview targets are outside the joint limits [{lower}, {upper}] rad")

    start = monotonic()
    for frame in range(120 * 30):
        run.raise_if_cancelled()
        if frame % 60 == 0:
            target = open_angle if frame % 120 == 0 else closed_angle
            hand.set_dof_position_targets([[target]], dof_indices=[index])
        world.step(render=True)
        sleep(max(0.0, start + (frame + 1) / 30 - monotonic()))


def make_allegro_ball_scene(*, palm_up: bool = False):
    import numpy as np
    from isaacsim.core.api.materials import PhysicsMaterial
    from isaacsim.core.api.objects import DynamicSphere
    from isaacsim.core.experimental.prims import Articulation
    from pxr import Usd, UsdGeom

    _, _, root = load_allegro(palm_up=palm_up)
    world = antioch.world()
    start = np.array(BALL_DROP_POSITION)
    if palm_up:
        palm = antioch.stage().GetPrimAtPath(f"{root}/palm_link")
        cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render])
        bounds = cache.ComputeWorldBound(palm).ComputeAlignedRange()
        start = np.array([*list(bounds.GetMidpoint())[:2], bounds.GetMax()[2] + 0.075])
    material = PhysicsMaterial(
        "/World/BallMaterial", static_friction=1.4, dynamic_friction=1.0, restitution=0.0
    )
    ball = world.scene.add(
        DynamicSphere(
            prim_path="/World/Ball",
            name="ball",
            position=start,
            radius=0.025,
            mass=0.012,
            color=np.array([1.0, 0.35, 0.04]),
            physics_material=material,
        )
    )
    world.reset()
    return Articulation(root), ball, root, start


def ball_receive_pose(hand):
    import numpy as np

    poses = {
        "index": (0.0, 1.15, 0.55, 0.45),
        "middle": (0.0, 1.15, 0.55, 0.45),
        "ring": (0.0, 1.15, 0.55, 0.45),
        "thumb": (0.25, 0.55, 0.60, 0.60),
    }
    targets = {
        f"{finger}_joint_{joint}": angle for finger, pose in poses.items() for joint, angle in enumerate(pose)
    }
    lower, upper = (bound.numpy()[0] for bound in hand.get_dof_limits())
    return np.clip([targets[name] for name in hand.dof_names], lower, upper)


def reset_hand_pose(hand, target) -> None:
    import numpy as np

    hand.set_dof_positions([target])
    hand.set_dof_velocities([np.zeros_like(target)])
    hand.set_dof_position_targets([target])


@antioch.scenario(
    tags=["hand", "validation"],
    capture=False,
    config=antioch.SimulationConfig(physics_dt=HAND_PHYSICS_DT, render_dt=HAND_PHYSICS_DT),
)
def hand_ball_hold(run: antioch.ScenarioRun, live_view: bool = False) -> None:
    """Drop a free ball into the curled fingers of the fixed-base Allegro Hand."""
    from time import monotonic, sleep

    import numpy as np

    hand, ball, root, start = make_allegro_ball_scene()
    world = antioch.world()
    reset_hand_pose(hand, ball_receive_pose(hand))

    if live_view:
        frame_hand_preview(root)
    clock_start = monotonic()
    positions = []
    for tick in range(240):
        run.raise_if_cancelled()
        world.step(render=live_view and tick % 4 == 0)
        positions.append(ball.get_world_pose()[0].copy())
        if live_view and tick % 4 == 0:
            sleep(max(0.0, clock_start + (tick + 4) * HAND_PHYSICS_DT - monotonic()))

    trajectory = np.asarray(positions)
    if not run.check("ball trajectory is finite", bool(np.isfinite(trajectory).all())):
        return
    held = trajectory[120:]
    final = trajectory[-1]
    drift = float(np.linalg.norm(held - held[0], axis=1).max())
    speed = float(np.linalg.norm(ball.get_linear_velocity()))
    run.add_results(
        {
            "ball_radius_m": 0.025,
            "ball_mass_kg": 0.012,
            "release_position_m": start.tolist(),
            "final_position_m": final.tolist(),
            "max_hold_drift_m": drift,
            "final_speed_m_s": speed,
            "hold_window_seconds": 1.0,
        }
    )
    fell = run.check("ball fell freely before reaching the hand", start[2] - final[2] > 0.02)
    stayed_in_hand = run.check(
        "ball stayed above the palm through the final second", bool(np.all(held[:, 2] > 0.15))
    )
    settled = run.check("ball settled in the hand", drift < 0.025 and speed < 0.05)

    if live_view and fell and stayed_in_hand and settled:
        # Pause after the measured hold so the viewer can orbit the final pose.
        world.pause()
        clock_start = monotonic()
        for frame in range(90 * 30):
            run.raise_if_cancelled()
            world.render()
            sleep(max(0.0, clock_start + (frame + 1) / 30 - monotonic()))


@antioch.scenario(
    tags=["hand", "validation"],
    capture=False,
    config=antioch.SimulationConfig(physics_dt=HAND_PHYSICS_DT, render_dt=HAND_PHYSICS_DT),
)
def hand_ball_curl(run: antioch.ScenarioRun, live_view: bool = False) -> None:
    """Catch a falling ball in the upturned palm, then curl and uncurl the fingers."""
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from time import monotonic, sleep

    import numpy as np

    world = antioch.world()
    world.scene.add_ground_plane()
    hand, ball, root, start = make_allegro_ball_scene(palm_up=True)
    names = list(hand.dof_names)
    distal_indices = [names.index(f"{finger}_joint_3") for finger in ("index", "middle", "ring")]
    lower, upper = (bound.numpy()[0] for bound in hand.get_dof_limits())
    curl_by_joint = (0.0, 0.75, 0.45, 0.35)
    curled = np.clip(
        [0.0 if name.startswith("thumb") else curl_by_joint[int(name[-1])] for name in names], lower, upper
    )
    opened = np.clip(np.zeros_like(curled), lower, upper)
    if live_view:
        frame_hand_preview(root, eye_offset=(-0.30, -0.20, 0.42))

    close_start, close_end, open_start, open_end = 144, 216, 276, 372
    trace = []
    for cycle in range(12 if live_view else 1):
        reset_hand_pose(hand, opened)
        if cycle:
            ball.set_world_pose(position=start, orientation=np.array([1.0, 0, 0, 0]))
            ball.set_linear_velocity(np.zeros(3))
            ball.set_angular_velocity(np.zeros(3))

        clock_start = monotonic()
        for tick in range(480):
            run.raise_if_cancelled()
            if close_start <= tick < close_end:
                blend = (tick - close_start + 1) / (close_end - close_start)
                hand.set_dof_position_targets([opened + blend * (curled - opened)])
            if open_start <= tick < open_end:
                blend = (tick - open_start + 1) / (open_end - open_start)
                hand.set_dof_position_targets([curled + blend * (opened - curled)])
            render = live_view and tick % 4 == 0
            world.step(render=render)
            if cycle == 0:
                position = ball.get_world_pose()[0]
                joints = hand.get_dof_positions().numpy()[0, distal_indices]
                trace.append([*position, float(np.mean(joints))])
            if render:
                sleep(max(0.0, clock_start + (tick + 4) * HAND_PHYSICS_DT * 1.8 - monotonic()))

        if cycle == 0:
            measured = np.asarray(trace)
            with TemporaryDirectory() as directory:
                path = Path(directory) / "ball-curl-motion.csv"
                np.savetxt(
                    path,
                    np.column_stack((np.arange(1, len(trace) + 1) * HAND_PHYSICS_DT, measured)),
                    delimiter=",",
                    header="time_s,ball_x_m,ball_y_m,ball_z_m,mean_distal_flexion_rad",
                    comments="",
                )
                run.add_artifact(path, description="Measured ball and finger motion across the three phases")
            if not run.check("ball and finger trajectory is finite", bool(np.isfinite(measured).all())):
                return

            caught_height = float(measured[close_start - 1, 2])
            curled_height = float(measured[open_start - 1, 2])
            final_height = float(measured[-1, 2])
            received_flexion = float(measured[close_start - 1, 3])
            curled_flexion = float(measured[open_start - 1, 3])
            open_flexion = float(measured[-1, 3])
            run.add_results(
                {
                    "caught_ball_height_m": caught_height,
                    "curled_ball_height_m": curled_height,
                    "final_ball_height_m": final_height,
                    "ball_drop_position_m": start.tolist(),
                    "caught_ball_position_m": measured[close_start - 1, :3].tolist(),
                    "received_flexion_rad": received_flexion,
                    "curled_flexion_rad": curled_flexion,
                    "open_flexion_rad": open_flexion,
                }
            )
            catch_offset = float(np.linalg.norm(measured[close_start - 1, :2] - start[:2]))
            run.check(
                "ball drops into the palm", 0.15 < caught_height < start[2] - 0.025 and catch_offset < 0.035
            )
            run.check(
                "fingers curl while the ball stays above the palm",
                curled_flexion - received_flexion > 0.08
                and bool(np.all(measured[close_start:open_start, 2] > 0.15)),
            )
            run.check("fingers uncurl", curled_flexion - open_flexion > 0.25)
            run.check("ball stays off the floor after uncurling", final_height > 0.15)
