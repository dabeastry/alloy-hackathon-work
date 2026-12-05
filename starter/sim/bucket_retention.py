"""Test whether a soft-ball-sized sphere stays in an open square bin after rim crossing."""

import antioch


@antioch.scenario(tags=["ball", "validation"], config=antioch.SimulationConfig(physics_dt=1 / 120))
def bucket_retention(run: antioch.ScenarioRun, offset_cm: float = 0.0, clearance_cm: float = 6.0):
    import numpy as np
    from isaacsim.core.api.objects import DynamicSphere, FixedCuboid

    if not 0 < clearance_cm <= 100 or abs(offset_cm) > 300:
        raise ValueError("Use a tabletop opening (0–100 cm clearance) and offset within 300 cm.")
    radius = 0.02
    half_width = clearance_cm / 100 + radius
    wall = 0.012
    height = 0.12
    world = antioch.world()
    world.scene.add_ground_plane()
    for axis in (0, 1):
        for sign in (-1, 1):
            name = f"Wall_{axis}_{'P' if sign > 0 else 'N'}"
            position = [0.0, 0.0, height / 2]
            position[axis] = sign * (half_width + wall / 2)
            size = [2 * (half_width + wall), 2 * (half_width + wall), height]
            size[axis] = wall
            world.scene.add(FixedCuboid(prim_path=f"/World/{name}", name=name,
                                        position=np.array(position), size=1.0, scale=np.array(size)))
    ball = world.scene.add(DynamicSphere(prim_path="/World/Ball", name="ball",
                                         position=np.array([offset_cm / 100, 0, height + 2 * radius]),
                                         radius=radius, mass=0.015))
    world.reset()
    consecutive = 0
    longest = 0
    for _ in range(420):
        run.raise_if_cancelled()
        world.step(render=False)
        x, y, z = ball.get_world_pose()[0]
        inside = max(abs(x), abs(y)) <= half_width - radius + 0.001 and z + radius < height
        consecutive = consecutive + 1 if inside else 0
        longest = max(longest, consecutive)
    run.add_results({"offset_cm": offset_cm, "clearance_cm": clearance_cm,
                     "longest_inside_s": longest / 120, "retained": longest >= 240})
    run.check("ball stayed inside for two seconds", longest >= 240)
