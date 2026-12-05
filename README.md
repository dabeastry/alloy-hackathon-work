# Alloy hackathon | team handoff

## Random hoop screen recording

[Play the 14-second MP4](results/goal-demo/demo.mp4). In each of three scenes the goal drops and settles, the mounted fingers rotate about the base, and the ball passes through the ring. The demo chooses seeded virtual placements along prerecorded flight paths. The same sequence loops in Mission Control. Each recorded yaw stays within ±45°. The simulation is scripted and uses no reinforcement learning or hardware input. [Independent timing and clearance checks](results/goal-demo/check.json)

Launch the online version from the repository root:

```bash
(cd starter && uv run --locked antioch scenario run goal_show --stream --set view_seconds=600 --timeout 15m --detach)
```

## Live hand on Antioch and Pi ring check

Open the active session's **sim** viewer in Mission Control. The online Isaac viewport loops a recorded sequence of the actual mounted fingers, bucket, ball and hoop. It includes the hand motion through release and the recorded Antioch ball flight. The bundled archive currently shows the earlier 0.15 s recording. The exporter supports a three-preset cycle when given a new verified cloud recording. The team measured 52, 49 and 29 cm, respectively, from below release to first floor touch. Each clip replays a fixed trial. To launch another ten-minute session after the current one ends, run this from the repo root.

```bash
(cd starter && uv run --locked antioch scenario run mounted_hand_stream --stream --set view_seconds=600 --timeout 15m --detach)
```

From the Pi on the laptop's Wi-Fi, download the read-only ring check. If the Pi reports a missing Python dependency, install `python3-serial` and `python3-numpy` with apt. Close any other reader of the lidar serial port before starting.

```bash
curl -fSLo ring_watch.pyz http://172.20.86.81:8877/ring_watch.pyz
/usr/bin/python3 ring_watch.pyz --bench-presets
/usr/bin/python3 ring_watch.pyz --port /dev/ttyAMA0 --revolutions 10 --confirm-turns 3
```

With three-turn confirmation, the additional confirmed value requires three consecutive matching observations. One line per revolution reports `rim_like_arc`, `no_rim_evidence` or `insufficient_scan`. The frozen model compares the visible near-side arc with the outer contour of the 80 mm hoop. An object with a similar curvature can also pass. Only the Python bundle is served on port 8877. Rebuild it with `python3 prep/package_ring_watch.py`.

## Replay Antioch cloud output in MuJoCo

Antioch runs the physics. MuJoCo plays the downloaded ball positions and lidar returns. The flight scene starts at release and steps 27 independent lanes together. It combines the three existing bench presets with nine assumed release-height offsets. The scan scenario batches 32 viewpoints per GPU dispatch and compares the GPU ranges to Isaac PhysX raycasts. This scan uses a segmented 80 mm ring and a rectangular backboard.

To resume the submitted runs from the repo root, run each collector in its own terminal. Re-running a collector uses the saved run IDs.

```bash
python3 prep/collect_antioch_batch.py results/antioch-flight/submit.json
python3 prep/collect_antioch_batch.py results/antioch-scan/submit.json
```

After download, open either viewer. The flight viewer starts at the nominal release height. Left and right switch between height offsets, and Space pauses playback. In the lidar viewer, left and right select the recorded viewpoint and Space starts autoplay.

```bash
uv run --no-project --with mujoco==3.17.0 python prep/view_antioch_flights.py results/antioch-flight/*/flight_batch.json
uv run --no-project --with mujoco==3.17.0 python prep/view_antioch_scans.py results/antioch-scan --source gpu
```

## Pi lidar capture and simulated rim visibility

The physical scripts arrived in commit `953a768` under `rpi/`. The servo script drives both GPIO channels together. The team reports ±45° of base travel. The source contains no separate base-axis calibration. The laptop experiment below measures whether one horizontal scan contains evidence of the rim. Its truth label requires at least three simulated first returns from the 80 mm hoop CAD.

With the updated `rpi/lidar.py` on the Pi, capture ten full turns with the hoop present. Move the hoop out of view and repeat with a fresh filename. Each line contains one complete turn, host timestamps and the original angle, range and quality readings. On the laptop, replay the copied files using Python with NumPy.

```bash
# Pi
python3 rpi/lidar.py --capture hoop-present.jsonl --revolutions 10
python3 rpi/lidar.py --capture hoop-absent.jsonl --revolutions 10
# Laptop
python3 prep/train_rim_visibility.py replay results/scan-visibility/detector.json hoop-present.jsonl
python3 prep/train_rim_visibility.py replay results/scan-visibility/detector.json hoop-absent.jsonl
```

Eight MuJoCo workers generated 2,048 distinct placements, each scanned with two blind-zone assumptions. We fitted the scan classifier on 1,024 placements and evaluated on 1,024 separate placements. Rounding the model's input to the Pi packet format exposed a large accuracy loss. Fitting on data rounded the same way restored sensitivity, with false positives on lookalike geometry. A horizontal scan can miss an elevated or occluded rim entirely. The reported rates depend on the simulated distribution.

```bash
OPENBLAS_NUM_THREADS=1 uv run --no-project --with mujoco==3.17.0 python prep/scan_visibility.py --per-split 1024 --workers 8
python3 prep/train_rim_visibility.py fit results/scan-visibility/bench-cases.jsonl results/scan-visibility
uv run --no-project --with mujoco==3.17.0 python prep/verify_scan_visibility.py
```

On a fresh 640-placement challenge at quarter-millimetre resolution, the revised fit recognized 257/295 positive scans and gave 332 false alarms in 985 negative scans. Real Pi performance awaits capture. [Fresh independent challenge](results/scan-visibility/fresh-summary.json)

[Scan results](results/scan-visibility/bench-summary.json) · [Fitted visibility checks](results/scan-visibility/detector.json) · [Independent verification](results/scan-visibility/independent-verification.json)

## Bench-calibrated ping-pong ball flight

Open the local MuJoCo viewer from the repository root.

```bash
uv run --no-project --with mujoco==3.17.0 python prep/view_middle_finger.py --delay-factor 0.15
```

Press **1**, **2** or **3** to switch trials, **Space** to pause and **R** to replay. Add `--check` to measure first floor contact headlessly.

| Key | Command delay | Team tape measurement | MuJoCo first floor touch |
|---|---:|---:|---:|
| 1 | 0 s | 52 cm | 51.88 cm |
| 2 | 0.15 s | 49 cm | 49.02 cm |
| 3 | 0.3 s | 29 cm | 28.99 cm |

The tape starts directly below release. The reported settings command the servos from 132° to 50°. At zero delay the command changes immediately and the simulated joints still take time to move. Range mode carries the ball in the seat, then moves it out through the CAD opening over 40 ms during the finger swing. As the trailing edge clears the lip, MuJoCo takes over free flight with matching velocity. The headless check measures clearance against the cup wall at every millisecond of the exit and flight up to the first floor contact. The hoop sits outside the measurement lane. The exit timing, pose and 3.5 cm rise above release are modeling assumptions. Side-on footage would let us check both and measure release speed. The three landing marks are calibration data.

[World parameters and measured ranges](prep/bench_range_world.json) · [Revised fixed-preset replay](results/bench-range-v2/fixed-preset.gif) · [Revised calibration checks](results/bench-range-v2/) · [Earlier calibration replay](results/hoop-cad/range-fit/replay.gif)

## Mounted bucket and 80 mm hoop

Open the local MuJoCo GUI from the repository root with `uv run --no-project --with mujoco==3.17.0 python prep/view_middle_finger.py --hoop 80`. Press **R** to reset or **Space** to pause. The bucket-bearing middle finger starts at the modeled fully bent pose, holds a free 40 mm, 2.7 g ball, then extends to vertical. The other four fingers stay upright. The bucket and 80 mm hoop use the team's CAD. The overlay shows instantaneous simulated ball speed. The local simulated lidar uses an assumed scan height of 35 mm and sits 50 mm from the base.

In the recorded run the ball stayed seated until the stroke. At its final separation from the bucket its speed was 0.377 m/s with a downward vertical component. It contacted the pedestal and rim before reaching the floor. The real release still needs a side-on recording. [Replay](results/hoop-cad/loaded/replay.gif) · [Flight measurements](results/hoop-cad/loaded/flight.json) · [Per-step samples](results/hoop-cad/loaded/samples.csv)

For each hardware trial, film side-on with a fixed camera, include a ruler in the flight plane and record the original capture FPS. Measure horizontally from directly below release to first floor touch and note any intervening contacts. Example for a 240 fps recording with a 100 mm reference:

```bash
/usr/bin/python3 prep/measure_bench_clip.py trial-01.mp4 --capture-fps 240 --scale-mm 100 --output results/bench/trial-01.json
/usr/bin/python3 prep/measure_bench_clip.py summary results/bench/trial-*.json
```

Add `--landing-distance-mm` and your measured distance to the first command. Click the ruler endpoints, then the ball centre in consecutive free-flight frames immediately after separation. The estimate covers motion in the camera plane. The summary reports the fastest observed trial and sample count.

## Current demo · tabletop hoop

Run the new physics scene from `starter/` with `uv run --locked antioch scenario run hoop_throw --no-stream --detach`. It compares two fixed release speeds and exports the measured ball paths and a 360° planar scan. From the repo root, run `./prep/finish_hoop_run.sh RUN_ID` to follow that job and build its replay. The release is modeled as the ball’s initial velocity. The scan is generated in Isaac Sim. The Pi and physical actuator are separate integration work.

[Verified Antioch replay](results/hoop-6ae42976ee3b4fc98142e268b1be78d3/replay.gif) · [Local MuJoCo preview](results/hoop-local-preview/replay.gif) · [Antioch scenario](starter/sim/hoop_throw.py) · [Latest checks](WORKLOG.md)

## Earlier experiment coordinator

**Run the prototype:** from this directory, run `python3 -m coordinator.server --codex --antioch` and open http://127.0.0.1:8765. Try a non-clinical mock tray idea or the soft-ball bench experiment. [Framework guide](coordinator/README.md)

**My recommendation:** choose the highest-weight judging criterion we can demonstrate with a complete physical task. Write down what a judge should see and what measurement would prove it. If the task is placing an object, for example, define success as the released object remaining inside the target after the gripper retreats. Touching the object can help diagnose a run, but it earns no placement credit. The official brief determines what we actually build.

## What I need from you when the prompt drops

Paste the prompt and rubric verbatim, or save the originals under `brief/` and send the paths. Photos of slides are fine. Include the team’s chosen task, judging weights, required tech or sponsor integrations, permitted assets and pre-event work, hardware and compute access, demo length, submission format, deadline and time zone. Mark unknowns as unknown and send what you have immediately.

If you get one question with an organizer, ask **“What must the judges see or receive for full credit on the highest-weight criterion?”** Send their exact answer and distinguish it from team suggestions. Tell me who will present and who can operate hardware if needed.

Copy this into this chat or a fresh Codex session opened in this workspace:

> Read README.md and the latest WORKLOG.md checkpoint. The official prompt and rubric are [attachment or paths]. Our task is [choice]. Deadline and demo slot are [time and zone]. The organizers clarified [quote]. Map each criterion to evidence, then build and run the smallest scored baseline. Ask me about logins, a change to the chosen project, or submission. Own integration and keep checkpointing.

## How we use the build window

1. **Agree on experiment.** I’ll turn each rubric item into a demo step, evidence file and owner. The researcher finds the shortest implementation path, the evaluator freezes the success rule and held-out cases, and the reviewer challenges the demo against the rubric. Each edits separate files. You can focus on organizers and teammates.
2. **Get the first scored run early.** The Antioch/Isaac setup already runs end to end. Start there if the brief permits. A scripted policy gives us a repeatable baseline. Use the first quarter of the available build window as a planning target for a complete attempt, including a saved failure if necessary.
3. **Fix a failure we can explain.** Capture the observation, action, timestamp and physical outcome around one failure. Test one change to sensing, control or recovery on the same starting states. Record scene and asset versions, policy revision, parameters, seed, interventions, elapsed time, verdict and replay path for every trial. Count timeouts and failed runs under rules chosen in advance.
4. **Give the judge a fair comparison.** Show baseline and updated successes out of total attempts, intervention counts and timing. Run the frozen versions on held-out conditions, report the sample size, and state the hardest case still failing. If the rubric rewards commercial impact, translate a measured change into something an operator cares about, such as completed tasks per hour. Label assumptions behind any estimate.
5. **Protect the finish.** Reserve the final quarter for a timed rehearsal, an offline replay and a fresh-terminal reproduction. Open the submission package as a judge would. You approve the final send. Add a learned policy, second simulator or Chrome extension only when it earns identifiable rubric credit or makes the evidence materially easier to inspect.

## Resume after an interruption

From `~/alloy-hackathon-work`, run:

```bash
./prep/preflight.sh
graphify explain falling_cube --graph prep/graphify-out/graph.json
```

The first command checks the locked starter, runs local tests and verifies our saved cloud evidence. The second finds the scenario source. Graphify covers starter code. The durable context for decisions and experiments lives in the files below.

| What you need | Where it lives |
| --- | --- |
| Latest decision, command, result and next action | [Worklog](WORKLOG.md) |
| Your complete roadmap notes and terminal prompt | [Roadmap](prep/ROADMAP.md) |
| Starter APIs, commands and examples | [Simulator reference](prep/SIMULATOR.md) |
| Baseline, retry rules and held-out comparison | [Evaluation worksheet](prep/EVALUATION.md) |
| Presenter script and submission review | [Demo rehearsal](prep/DEMO.md) |
| Tool versions, graph rebuild and browser setup | [Tools](prep/TOOLS.md) |
| Verified cloud evidence for setup | [Falling-cube result](results/smoke-final.json) |

**Current position:** the team prioritizes the [ball-to-bucket project and six assignments](projectsummary.md). The cup hold is a second task after the ball loop and evidence are complete. Target submission 18:15 Sydney, official cutoff 18:30.
