"""Loop the three-finger lift at reduced speed in Antioch Mission Control."""

import antioch
import numpy as np

from sim.uhand.faults import PHYSICS_DT, hand_config, normalize_fault
from sim.uhand.replay_scenario import CONTROL_TICKS, LIFT, OPEN, HandRig


@antioch.scenario(
    tags=["uhand", "viewer"],
    capture=False,
    config=antioch.SimulationConfig(
        physics_dt=PHYSICS_DT,
        render_dt=PHYSICS_DT,
        viewport_updates=True,
        extensions=["isaacsim.sensors.experimental.rtx"],
    ),
)
def uhand_live_view(
    run: antioch.ScenarioRun,
    blocked: bool = True,
    view_seconds: int = antioch.param(150, ge=10, le=300),
) -> None:
    """Watch the green index marker lag the thumb and middle during each lift."""
    from time import monotonic, sleep

    from isaacsim.core.utils.viewports import set_camera_view

    config = hand_config({})
    fault = normalize_fault({"name": "blocked_finger" if blocked else "none"})
    rig = HandRig(run, config, fault, seed=1)
    eye = config["camera"]["position"]
    target = config["camera"]["target"]
    set_camera_view(eye=eye, target=target)
    run.add_results({"fault": fault, "marker": "green index", "commanded_lift_deg": LIFT[:3]})
    start = monotonic()
    maximum = 0.0
    for tick in range(round(view_seconds / (PHYSICS_DT * 2))):
        run.raise_if_cancelled()
        if tick % CONTROL_TICKS == 0:
            t = tick * PHYSICS_DT
            angles = LIFT if 1 <= t % 4 < 3 else OPEN
            targets = rig.control.update(t, angles)
            rig.robot.set_dof_position_targets([targets], dof_indices=rig.indices)
        render = tick % (2 * CONTROL_TICKS) == 0
        rig.world.step(render=render)
        if render:
            position = rig.robot.get_dof_positions().numpy()[0, rig.indices[3]]
            maximum = max(maximum, float(np.degrees(position)))
            sleep(max(0.0, start + tick * PHYSICS_DT * 2 - monotonic()))
    run.add_result("max_index_deg", maximum)
    run.check("index showed the selected motion", 15 <= maximum <= 21 if blocked else maximum >= 50)
