# uHand API notes

Read before implementation: the workspace README, latest WORKLOG checkpoint and
roadmap, the starter README and onboarding, assets, SO-101 and recording-format
docs, and the smoke, robot-check, replay, Allegro and local example patterns.

- **Runtime.** The starter lock pins Python 3.12 and Antioch SDK 0.6.21.
  The Dockerfile pins engine 0.5.748 with Isaac Sim 6.0.1. Keep the lock and
  existing project identity. Store these files in the existing `sim` sync tree.
- **Asset conversion and loading.** SO-101 calls `antioch.load_asset` for the
  catalog USD; the Allegro example uses native `add_reference_to_stage` for
  a USD URL. For a local URDF, the documented Isaac 6 importer is
  `URDFImporter(URDFImporterConfig(...)).import_urdf()` with the importer
  extension enabled and `fix_base=True`. Export flattened USD and load it
  via the same native reference pattern. Confirm articulation root and DOF names
  after import. Isaac 6 authors Newton mimic constraints on import, so the
  default PhysX replay uses explicitly scaled targets for the three joints.
  [Importer](https://docs.isaacsim.omniverse.nvidia.com/6.0.1/importer_exporter/ext_isaacsim_asset_importer_urdf.html)
  [Mimic migration](https://docs.isaacsim.omniverse.nvidia.com/latest/migration_guides/isaac_sim_6_0/urdf_mjcf_importer_exporter_pipeline.html)
- **Scenario.** Decorate a function taking `antioch.ScenarioRun` with
  `@antioch.scenario` and `SimulationConfig`. Engine imports stay inside the
  body. Pass replay JSON as a scalar string via `--rows`. Use `run.check`
  for measured verdicts and `run.add_artifact` for files.
- **Control and state.** Find `ArticulationRootAPI` under the reference,
  reset the World, and wrap the root with experimental `Articulation`.
  Map names to indices. Set position targets in radians, step the World,
  and read `get_dof_positions().numpy()`. Read distal link poses from
  `RigidPrim.get_world_poses()`, in meters and WXYZ order. Author force drive
  stiffness, damping, effort caps and revolute limits through USD before reset.
  USD angular drive gains are per degree. Articulation tensor commands are
  radians. Render and physics dt must match if using `world.step(render=True)`
  for a single physics tick. External opening spring and resistance damping
  use `Articulation.set_dof_efforts` each physics tick.
  [Isaac experimental prims API](https://docs.isaacsim.omniverse.nvidia.com/6.0.1/py/source/extensions/isaacsim.core.experimental.prims/docs/index.html)
- **Camera.** Enable `isaacsim.sensors.experimental.rtx`, author `RtxCamera`
  with camera pose and optics, and attach `CameraSensor` with RGB and
  resolution (height, width). Read the `(data, info)` returned by
  `get_data("rgb")`, which can be empty during warm-up. Pose uses USD optical
  axes (+X right, +Y up, -Z forward). Compute marker projections from the live
  distal-link pose and the same camera intrinsics. Use rendered RGB for
  optional video. Ordinary headless sweep runs use projected marker telemetry.
  The pinned engine has Pillow and lacks the FFmpeg executable, so it exports
  a GIF from captured frames. Engines with FFmpeg can encode MP4.
  [Isaac camera docs](https://docs.isaacsim.omniverse.nvidia.com/6.0.1/sensors/isaacsim_sensors_camera.html)
- **Async jobs.** In this locked CLI, `--no-stream` disables livestream;
  `--detach` returns after submission. Poll `uv run antioch scenario show RUN_ID --json`
  and download with `uv run antioch scenario download RUN_ID` (add
  `--artifact NAME --output PATH` for a single file). Use a stable invocation
  ID for safe resubmission. Forward each job's exact parameters via `--rows`.
- **Open questions.** Real hand dimensions, per-channel calibration and servo
  dynamics, marker colors and camera extrinsics/intrinsics were placeholders in
  the brief. The Alloy logger schema and diagnosis service request/response
  contract were absent. The fallback uses the starter's header/sample/end
  JSONL pattern with uHand fields and the documented demo adapter.
