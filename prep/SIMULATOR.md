# Simulator quick reference

The existing checkout is configured for Alloy Robotics Hackathon. Its pinned runtime is Python 3.12, Antioch SDK 0.6.21, and Isaac Sim 6.0.1 in engine image 0.5.748. Isaac runs on an Antioch cloud GPU. See the [starter setup](../starter/docs/onboarding.md) and [completed smoke run](../results/smoke-final.json).

## Minimal scenario template

Use [`starter/sim/smoke.py`](../starter/sim/smoke.py) as the reference. The shorter template below uses procedural geometry and has passed a syntax check. The linked starter scenario is the version verified on the cloud GPU. Add a scenario under `starter/sim/` with a unique function name when the build begins.

```python
import antioch


@antioch.scenario(config=antioch.SimulationConfig(physics_dt=1 / 60, render_dt=1 / 60))
def example_scenario(run: antioch.ScenarioRun) -> None:
    import numpy as np
    from isaacsim.core.api.objects import DynamicCuboid

    world = antioch.world()
    world.scene.add_ground_plane()
    cube = world.scene.add(
        DynamicCuboid(
            prim_path="/World/Cube",
            name="cube",
            position=np.array([0.0, 0.0, 1.0]),
            size=0.1,
            mass=0.1,
            color=np.array([0.2, 0.6, 0.9]),
        )
    )
    world.reset()
    for _ in range(180):
        run.raise_if_cancelled()
        world.step(render=False)
    height_m = float(cube.get_world_pose()[0][2])
    run.add_results({"final_height_m": height_m})
    run.check("cube settled at ground height", abs(height_m - 0.05) < 0.015)
```

Import Isaac Sim, USD, and renderer modules inside the scenario so local discovery only needs the SDK. Create the scene before calling `world.reset()`, then step a bounded number of times and evaluate measured state. The full smoke example also checks final speed and sets a light and camera view for visual inspection.

## Run and inspect

Run commands from `starter/`. Substitute the actual scenario name once it exists.

```bash
env -u PYTHONPATH uv run --locked pytest -q
uv run --locked ruff check so101 sim examples tests scripts
uv run --locked antioch scenario collect example_scenario
uv run --locked antioch scenario run example_scenario --no-stream
uv run --locked antioch scenario show RUN_ID --follow --json
```

- Collection is local and prints the runs a selection would start. `--set KEY=VALUE` supplies a scenario parameter. Multiple values can create multiple runs, so check the selection first.
- The run command waits by default. Use `--detach` to return after submission and `scenario show RUN_ID --follow` to resume monitoring. Use `--stream` for the Isaac viewport in Mission Control, with rendering enabled in the scenario.
- The project syncs `sim/` and `so101/`. Use `--session SESSION_ID` for an existing session when needed. Dockerfile changes require a fresh session. [Project configuration](../starter/antioch.example.yaml) · [Troubleshooting](../starter/docs/troubleshooting.md)

## APIs worth reusing

| Need | Starter API and example |
| --- | --- |
| Scene and physics | `antioch.world()`, `antioch.stage()`, `world.scene.add(...)`, `world.reset()`, `world.step(render=...)`. [Smoke](../starter/sim/smoke.py) |
| Catalog assets | `antioch.load_asset(name, prim_path=..., version=...)` places an asset. `antioch.fetch_asset(name, version=...)` returns its local package path. Pin a known version and check physics limitations in the index. NVIDIA assets use native Isaac/USD references. [Asset guide](../starter/docs/assets.md) · [Index](../starter/assets.json) |
| Articulations | Find the USD prim with `UsdPhysics.ArticulationRootAPI`, wrap it with `isaacsim.core.experimental.prims.Articulation`, map indices by `dof_names`, inspect `get_dof_limits()`, drive with `set_dof_position_targets(..., dof_indices=...)`, and measure `get_dof_positions()`. [SO-101 model check](../starter/sim/robot_check.py) |
| Evaluation artifacts | `run.check(label, condition)` records a verdict check, `run.add_results({...})` records metrics, and `run.add_artifact(path)` registers a generated file. For an image, the robot check uses `antioch.capture_viewport()` with viewport updates enabled. The workcell check uses a dedicated camera and Replicator RGB render product. [Robot check](../starter/sim/robot_check.py) · [Workcell check](../starter/sim/workcell_check.py) |

SO-101 hardware is optional. If the workcell is relevant, pin `hackathon/so101-workcell@1.0.1`. Its tested support surface is 0.42 m high. Treat catalog visuals and colliders as separate properties, and check the task's actual success condition in the scenario. [Starter validation](../starter/docs/validation.md)
