"""Step isolated lanes together in one PhysX world for the fixed bench-range replay."""

import antioch


@antioch.scenario(
    tags=["bench-replay"], config=antioch.SimulationConfig(physics_dt=1 / 240, render_dt=1 / 60)
)
def bench_flight_batch(run: antioch.ScenarioRun):
    import json
    import math
    from itertools import pairwise
    from pathlib import Path

    import numpy as np
    from isaacsim.core.api.objects import DynamicSphere
    from omni.physx import get_physx_simulation_interface
    from pxr import PhysicsSchemaTools, PhysxSchema

    config = json.loads(Path(__file__).with_name("bench_flight_inputs.json").read_text())
    world = antioch.world()
    world.scene.add_ground_plane()
    radius = 0.020
    dt = 1 / 240
    rows, balls = [], []
    for preset in config["presets"]:
        h = preset["release_height_m"]
        vz = math.sqrt(2 * 9.81 * config["modeled_rise_m"])
        t_floor = (vz + math.sqrt(vz**2 + 2 * 9.81 * (h - radius))) / 9.81
        vx = -(preset["range_cm"] / 100) / t_floor
        # A common release motion across nine starting heights tests a model assumption.
        for offset_mm in (-20, -15, -10, -5, 0, 5, 10, 15, 20):
            i = len(rows)
            y = 0.15 * (i - 13)
            pos = [0, y, h + offset_mm / 1000]
            ball = world.scene.add(
                DynamicSphere(
                    prim_path=f"/World/LaneBall{i}",
                    name=f"ball{i}",
                    radius=radius,
                    mass=0.0027,
                    position=np.array(pos),
                )
            )
            body_prim = antioch.stage().GetPrimAtPath(f"/World/LaneBall{i}")
            PhysxSchema.PhysxContactReportAPI.Apply(body_prim).CreateThresholdAttr().Set(0.0)
            balls.append((ball, np.array([vx, 0.0, vz])))
            rows.append(
                {
                    "lane": i,
                    "delay_s": preset["delay_s"],
                    "bench_cm": preset["range_cm"],
                    "height_offset_mm": offset_mm,
                    "positions_m": [pos],
                }
            )
    world.reset()
    for ball, velocity in balls:
        ball.set_linear_velocity(velocity)
    first_contacts = {}
    paths = {f"/World/LaneBall{i}": i for i in range(len(rows))}
    frame = 0

    def on_contact(headers, points):
        for header in headers:
            actors = [str(PhysicsSchemaTools.intToSdfPath(actor)) for actor in (header.actor0, header.actor1)]
            for side, actor in enumerate(actors):
                lane = paths.get(actor)
                if lane is None or lane in first_contacts or not header.num_contact_data:
                    continue
                pos = points[header.contact_data_offset].position
                first_contacts[lane] = {
                    "frame": frame,
                    "other_actor": actors[1 - side],
                    "position_m": [float(pos[j]) for j in range(3)],
                }

    subscription = get_physx_simulation_interface().subscribe_contact_report_events(on_contact)
    for frame in range(1, 121):
        run.raise_if_cancelled()
        world.step(render=False)
        for row, (ball, _) in zip(rows, balls, strict=True):
            row["positions_m"].append(ball.get_world_pose()[0].tolist())
    del subscription
    for row in rows:
        row["first_physx_contact"] = first_contacts.get(row["lane"])
    # Estimate first floor touch from the downward crossing of z = radius. Solver
    # contact offsets can stop the centre just above the plane; record that explicitly.
    for row in rows:
        path = row["positions_m"]
        row["first_floor_cm"] = None
        for i, (a, b) in enumerate(pairwise(path)):
            if a[2] > radius >= b[2]:
                f = (a[2] - radius) / (a[2] - b[2])
                row["first_floor_cm"] = -100 * (a[0] + f * (b[0] - a[0]))
                row["floor_frame"] = i + 1
                break
    out = Path("outputs/flight/flight_batch.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "source": "Antioch Isaac Sim PhysX",
                "physics_dt_s": dt,
                "ball_radius_m": radius,
                "trials": rows,
            },
            allow_nan=False,
        )
    )
    run.add_artifact(out)
    run.add_results(
        {
            "lanes": len(rows),
            "frames_per_lane": len(rows[0]["positions_m"]),
            "floor_crossings": sum(r["first_floor_cm"] is not None for r in rows),
        }
    )
    run.check("PhysX reported a floor contact for every lane", len(first_contacts) == len(rows))
    run.check(
        "27 separate lanes recorded", len(rows) == 27 and all(len(r["positions_m"]) == 121 for r in rows)
    )
    run.check(
        "every ball moved horizontally and descended close to the floor",
        all(
            r["positions_m"][-1][0] < -0.08 and min(p[2] for p in r["positions_m"]) < radius + 0.005
            for r in rows
        ),
    )
