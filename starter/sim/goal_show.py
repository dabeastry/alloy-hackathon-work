"""Online viewport for the randomized tabletop hoop demonstration."""

import antioch

from sim.mounted_hand_stream import play_archive


@antioch.scenario(
    tags=["uhand", "viewer", "hoop"],
    config=antioch.SimulationConfig(stream=True, viewport_updates=True, physics_dt=1 / 30, render_dt=1 / 30),
)
def goal_show(run: antioch.ScenarioRun, view_seconds: int = antioch.param(600, ge=5, le=720)):
    play_archive(run, view_seconds, "goal_show.npz")
