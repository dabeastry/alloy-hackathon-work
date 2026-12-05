"""Fixed tabletop hoop game with two simulated release presets and a planar scan."""

import antioch


@antioch.scenario(tags=["hoop"], config=antioch.SimulationConfig(physics_dt=1 / 120, render_dt=1 / 60))
def hoop_throw(run: antioch.ScenarioRun):
    import json
    import math
    from pathlib import Path

    import numpy as np
    from isaacsim.core.api.objects import DynamicSphere, FixedCuboid
    from isaacsim.core.utils.viewports import set_camera_view
    from omni.physx import get_physx_scene_query_interface
    from pxr import UsdLux

    world = antioch.world()
    world.scene.add_ground_plane()
    UsdLux.DomeLight.Define(antioch.stage(), "/World/Light").CreateIntensityAttr(1200)
    rim_z, rim_radius, thickness = 0.23, 0.105, 0.012
    ball_radius = 0.025
    spawn = np.array([-0.33, 0.0, 0.20])
    segments = 32
    for i in range(segments):
        theta = i * math.tau / segments
        yaw = theta + math.pi / 2
        name = f"Rim_{i}"
        world.scene.add(FixedCuboid(
            prim_path=f"/World/{name}", name=name, size=1.0,
            position=np.array([rim_radius * math.cos(theta), rim_radius * math.sin(theta), rim_z]),
            orientation=np.array([math.cos(yaw / 2), 0.0, 0.0, math.sin(yaw / 2)]),
            scale=np.array([2 * (rim_radius + thickness / 2) * math.tan(math.pi / segments), thickness, thickness]),
            color=np.array([0.95, 0.28, 0.05])))
    world.scene.add(FixedCuboid(prim_path="/World/Stand", name="stand", size=1.0,
                                position=np.array([rim_radius + thickness, 0.0, rim_z / 2]),
                                scale=np.array([0.018, 0.035, rim_z]), color=np.array([0.2, 0.3, 0.35])))
    ball = world.scene.add(DynamicSphere(prim_path="/World/Ball", name="ball", position=spawn,
                                         radius=ball_radius, mass=0.008, color=np.array([0.2, 0.65, 0.95])))
    world.reset()
    set_camera_view(eye=[-0.55, -1.0, 0.6], target=[-0.1, 0, 0.20])
    out = Path("outputs/hoop")
    out.mkdir(parents=True, exist_ok=True)
    # Independent read-only snapshot at stand height. Distances are in the sensor frame.
    query = get_physx_scene_query_interface()
    sensor_origin = (-0.40, 0.0, 0.10)
    scan = []
    for angle in range(360):
        a = math.radians(angle)
        hit = query.raycast_closest(sensor_origin, (math.cos(a), math.sin(a), 0.0), 1.5)
        scan.append(round(float(hit["distance"]) * 1000, 2) if hit["hit"] else None)
    scan_file = out / "scan.json"
    scan_file.write_text(json.dumps({"source": "Isaac PhysX planar raycast", "origin_m": sensor_origin,
                                     "first_angle_deg": 0, "angle_step_deg": 1, "range_mm": scan}))
    run.add_artifact(scan_file)
    clear_radius = rim_radius - thickness / 2
    trace = {"rim_center_m": [0, 0, rim_z], "rim_inner_radius_m": clear_radius, "ball_radius_m": ball_radius,
             "physics_dt_s": 1 / 120, "trials": []}
    for name, velocity in [("low", [0.52, 0.0, 1.10]), ("high", [0.90, 0.0, 1.90])]:
        ball.set_world_pose(position=spawn)
        ball.set_angular_velocity(np.zeros(3))
        ball.set_linear_velocity(np.array(velocity))
        points = [spawn.tolist()]
        crossing = None
        below = False
        for _ in range(100):
            run.raise_if_cancelled()
            world.step(render=False)
            previous = points[-1]
            current = ball.get_world_pose()[0].tolist()
            points.append(current)
            if crossing is None and previous[2] > rim_z >= current[2]:
                fraction = (previous[2] - rim_z) / (previous[2] - current[2])
                crossing = [p + fraction * (q - p) for p, q in zip(previous, current, strict=True)]
            if crossing is not None and current[2] + ball_radius < rim_z - thickness / 2:
                below = True
        scored = bool(crossing and math.hypot(*crossing[:2]) + ball_radius <= clear_radius and below)
        trace["trials"].append({"preset": name, "initial_velocity_m_s": velocity, "positions_m": points,
                                "crossing_m": crossing, "scored": scored})
    trace_file = out / "trajectory.json"
    trace_file.write_text(json.dumps(trace))
    run.add_artifact(trace_file)
    low, high = trace["trials"]
    run.add_results({"low_scored": low["scored"], "high_scored": high["scored"],
                     "scan_bins": len(scan), "scan_returns": sum(r is not None for r in scan),
                     "low_crossing_m": low["crossing_m"], "high_crossing_m": high["crossing_m"]})
    run.check("low preset misses the fixed hoop", not low["scored"] and low["crossing_m"] is not None)
    run.check("high preset passes down through the hoop", high["scored"])
    run.check("planar scan sees the stand ahead", scan[0] is not None and 450 < scan[0] < 550)
