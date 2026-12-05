# uHand fault replay in Antioch

A fixed-palm, five-finger Isaac Sim twin replays recorded servo commands and
exports simulated joint and marker observations. The root `antioch/` path points
to `starter/sim/uhand/`, which is already in the starter's cloud sync mapping.

## Run

Run these commands from `starter/` after configuring and signing into the
starter project. The lock installs SDK 0.6.21 with Python 3.12 and the Dockerfile
uses engine 0.5.748 / Isaac Sim 6.0.1.

```bash
uv sync --locked
uv run antioch scenario collect --paths sim/uhand
uv run antioch scenario run uhand_replay --no-stream --parallel 1 --set check_lift=true
uv run antioch scenario download RUN_ID
```

To watch the asymmetric lift, run `uv run antioch scenario run uhand_live_view
--stream --detach --parallel 1 --timeout 5m`. Open the run's session in Mission
Control and select its `sim` viewer. The red thumb and blue middle finger
lift with the green index limited to 18°. Set `--set blocked=false` for the
nominal view.

For a recorded trace, edit a copy of [the example request](examples/replay.json).
Wrap it as an exact CLI parameter row and submit it. If `record_video` is true,
download all artifacts to keep `replay.json` with its camera recording. The
engine exports an animated GIF when FFmpeg is unavailable.

```bash
jq -c '[{replay_json: tojson}]' sim/uhand/examples/replay.json > /tmp/uhand-rows.json
uv run antioch scenario run uhand_replay --rows @/tmp/uhand-rows.json --no-stream --detach --parallel 1
uv run antioch scenario show RUN_ID --json
uv run antioch scenario download RUN_ID --output outputs/uhand-replay
```

The URDF is the geometry source. After changing it, run
`uv run antioch scenario run uhand_convert --no-stream --parallel 1` and download
its `uhand.usd` artifact using `--artifact uhand.usd --output sim/uhand/uhand.usd
--force`. Commit the URDF and converted USD together.

## Replay contract

- Command rows contain increasing timestamps in seconds and six integer
  commands in 0–180. Order is thumb, index, middle, ring, little, spare wrist.
  Channels are zero-based for wiring swaps and mapping. The wrist input is
  retained in the result and has no physical joint.
- The replay starts open at rest and holds each command until the next control
  update at 50 Hz. Physics ticks at 200 Hz. The final timestamp marks the end
  of the trace. Add a final hold row to measure settling after a command. The
  reported final time rounds up to the next physics tick if needed.
- `t`, `commanded_deg`, `joint_deg`, `fingertip_xyz`, and `camera_marker_px`
  are aligned samples. `commanded_deg` is the six-channel command selected by
  the scheduler before faults and calibration. `joint_deg` gives five
  measured proximal degrees. Fingertips are world XYZ in meters. Projection
  uses the simulated camera's pinhole model with the origin at the top left
  and reports `[null, null]` for a marker outside the image. The output's
  `fault` is the name and `params` contains its resolved parameters. Video
  adds a relative `video_path`.
- Override the shared `actuator`, individual `fingers`, `channel_mapping`,
  `linkage`, or `camera` in `hand_params_override`. Default calibration is
  one joint degree per command degree, clipped at the 75° mechanical travel.
  Set `gain` to `75/180` (as a JSON number) to map the full servo range
  linearly onto that travel.
- Each 50 Hz command passes through channel mapping, a latency queue, seeded
  dropout, deadband, backlash, gain and offset, slew limiting, and the joint
  position drive. The linkage scales the three targets by 1.0, 1.0 and 0.8.

| Fault | Parameters |
| --- | --- |
| `none` | Empty object |
| `blocked_finger` | `finger`, `stop_angle` (degrees) |
| `unpowered_servo` | `finger` |
| `weak_servo` | `finger`, `effort_scale` (0–1) |
| `added_resistance` | `finger`, `k_spring` (N·m/rad), `extra_damping` (N·m·s/rad) |
| `dropped_commands` | `rate` (0–1), `finger` (name or `all`) |
| `latency_increase` | `ms` |
| `wiring_swap` | `ch_a`, `ch_b` (0–5) |
| `camera_shift` | `dx`, `dy`, `dz` in world meters and `droll`, `dpitch`, `dyaw` as camera-local XYZ degrees |

## Hypothesis and diagnostic sweeps

```bash
uv run python -m sim.uhand.sweep sim/uhand/examples/verification-grid.json \
  --trace sim/uhand/examples/contrast-trace.json --sweep-id uhand-20
uv run python -m sim.uhand.sweep sim/uhand/examples/diagnostic-grid.json \
  --diagnostic-tests --finger index --sweep-id uhand-diagnostic
```

A grid expands each fault's parameter arrays and the shared seed array.
`max_concurrency` limits jobs in flight and defaults to one GPU. A sweep
submits one detached, no-stream job per row, polls it, verifies downloaded
SHA-256 digests, and writes replay JSONs and `index.csv` under
`results/<sweep_id>/`. Run the same command with the same ID to resume
interrupted downloads or polling. The plan preserves each invocation ID.
The `artifacts/` subdirectories hold raw exports, CLI receipts and run states.

Pass `--diagnostic-tests` for a single-finger sweep, step response, slow
close-and-hold, and channel identification. For custom tests, pass
`--test-traces tests.json` where each object key is a test name and its value
is a command trace array. Diagnostic rankings use the smallest pairwise
RMS marker separation over common visible samples and seeds, minus the
largest same-hypothesis RMS across seeds. Larger scores indicate stronger
separation for the closest hypothesis pair in that grid. The calibration,
noise and visibility of real camera data determine whether the ranking transfers.

Plot the eight seed-1 contrasts from the workspace root with a Python
environment containing Matplotlib and NumPy.

```bash
python antioch/plot_faults.py results/uhand-20 --output faults_overview.png
```

## Diagnosis demo

```bash
uv run antioch scenario run uhand_demo --no-stream --parallel 1
uv run antioch scenario download RUN_ID --output outputs/uhand-demo
```

The scenario commands a three-finger lift, compares the final projected markers
to nominal, and executes each requested diagnostic in the same running
simulation. The export includes `demo.jsonl` and a camera frame. The default
stub proposes a stepped single-finger sweep and estimates the blocked travel
from marker residuals. It returns an inconclusive diagnosis for observations
outside the model it can fit.

To call a real service, make `DIAGNOSE_URL` available to the remote `sim`
service via its Antioch secret configuration. For each request the adapter
POSTs `{"trace": {...}, "history": [...]}` with command and marker samples.
The endpoint responds with `{"next_test": {"name": "...", "finger": "index"}}`
(or includes a custom `command_trace` in that object) or
`{"conclusion": ...}`. Without an available endpoint the scenario uses the
stub. The team's Alloy logger schema was absent. The exported JSONL follows
the starter-style header, samples and end records, with action, mismatch and
diagnosis events. The endpoint contract and logger envelope are provisional.

## Geometry and calibration

The URDF uses a 70 × 75 × 18 mm palm and 5 mm-radius finger links. Thumb,
index, middle, ring and little segment lengths in mm are 28/20/16,
32/22/17, 37/25/18, 35/23/17 and 28/19/15. The thumb base uses
(-12, -40, 0) mm and -48° yaw. The default fixed camera is at
(0.23, -0.16, 0.29) m aimed at (0.042, -0.01, 0.021) m.
These dimensions, servo gains, limits and marker colors are provisional.
A bench calibration should replace them with measured values.

The imported model has all 15 revolute joints. It uses the controller-side
linkage fallback for PhysX, independent force drives, and simplified rigid
links with self-collision disabled. It preserves gravity and hard stops.
Projected markers bypass image segmentation and occlusion. The camera can
independently capture real simulated RGB frames for review.

See [API notes](API_NOTES.md) for the pinned API patterns and unresolved
hardware and integration questions.
