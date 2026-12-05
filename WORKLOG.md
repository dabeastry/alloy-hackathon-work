# Hackathon setup

**Setup complete, 5 December 2026.** Await the official brief, rubric and team task before starting the build. To inspect the completed cloud run offline, run `python3 -m json.tool results/smoke-final.json` from this directory. Earlier entries below are chronological checkpoints.

Official main cloned into starter at 6bf63626f99d539df2fad90b978fd113aaf96baa. Read README.md and docs/onboarding.md from that revision. uv 0.13.13 is installed. The lock targets Python 3.12 and Antioch SDK 0.6.21. Raw setup results go in results/ outside the checkout.
 
Next command in starter: uv sync --locked. Then generate antioch.yaml, log in, switch to org_HnzN6KJUhcYpReO2, verify whoami, install project agent setup, collect and run falling_cube. Run pytest, Ruff and local discovery while waiting for login. Stop after setup pending the official brief, rubric and chosen task.

Git object integrity passed and the lockfile checksum is recorded in results/project.log. The official setup script generated a unique, Git-ignored starter/antioch.yaml using system Python (stdlib only). It targets the expected org; membership still requires whoami. Network-approved uv sync --locked is downloading the runtime; see results/sync-approved.log.

Locked sync passed (115 packages, Python 3.12.16, SDK 0.6.21). Browser login succeeded and reported Alloy Robotics Hackathon. Ruff passed. Scenario discovery found five scenarios and the targeted collect found one falling_cube. All 16 tests passed with env -u PYTHONPATH .venv/bin/pytest -q and localhost sockets enabled. Earlier attempts hit an unrelated host pytest plugin and sandbox restrictions on sockets. See results/ for all outputs.
 
Next command from starter: .venv/bin/antioch auth switch --org org_HnzN6KJUhcYpReO2, then auth whoami and setup.

Organization switch confirmed the requested ID was already active. whoami verified Alloy Robotics Hackathon on prod. Project setup completed for Codex and added local skills, MCP config and the official package index. Cloud smoke command started with stable invocation ID alloy-setup-6bf63626-01. Check results/falling-cube.jsonl and falling-cube.stderr before retrying; use the same invocation ID on recovery.

First smoke invocation was rejected before queueing because the SDK requires a 32-character hex UUIDv4. Use the corrected UUID saved in results/invocation-id.txt and results/smoke.jsonl for the actual run. After agent setup, uv lock --check --offline passed. The only tracked change is the package index in pyproject.toml added by antioch setup.

Cloud accepted falling_cube run 6ba5091d0c474565a4a5a80b3e40fd58 for org_HnzN6KJUhcYpReO2. To recover, run from starter: .venv/bin/antioch scenario show 6ba5091d0c474565a4a5a80b3e40fd58 --json. Monitor this run through its terminal state and inspect both checks.

Resumed monitoring the same run. Antioch allocated session ses-5W8436TQPDBDNDGH9XE1EDD3N0 with one RTX PRO 6000 in us-central. Recovery monitor: from starter run .venv/bin/antioch scenario show 6ba5091d0c474565a4a5a80b3e40fd58 --follow --json. Its captured output is in results/smoke-follow.jsonl.

Cloud run completed and passed in 14.4 s. Both checks passed (cube fell, cube rests on ground). Final center height was 0.0500019453 m and final speed was 0.0461289659 m/s. Retrieved the terminal record in results/smoke-final.json. Downloaded the simulator log and telemetry into results/smoke-artifacts/ and independently matched both SHA-256 digests to the server record. The session is managed by Antioch with a five-minute idle timeout.

Build handoff: wait for the brief, rubric and chosen task. Then use up to three smaller Codex agents for research, evaluation and review, isolate their edits, and integrate and verify the demo. Ask before submission.

## Pre-kickoff preparation

Three smaller Codex agents worked in parallel in separate files. The researcher prepared prep/SIMULATOR.md (starter APIs, source examples and a syntax-checked template), the evaluator prepared prep/EVALUATION.md (paired baseline and held-out case worksheet), and the reviewer prepared prep/DEMO.md (tested offline walkthrough and submission review). The official brief, scoring rubric and chosen task are still pending.

From the workspace root run `./prep/preflight.sh`. The integration rehearsal passed locally: locked environment check, 16 tests, Ruff, targeted scenario collection, saved cloud verdict and both artifact checksums. Raw output: results/preflight.log. The preflight uses existing evidence and consumes no GPU time. Chrome setup instructions were supplied; tab access from this coding session is unverified. Disk space is about 1 GiB free on the workspace filesystem.

Next action at kickoff: read the official brief and rubric, confirm the team's task, then populate the evaluation worksheet before implementing and testing the first task-specific baseline.

## Roadmap and competition handoff — 5 December 2026

Saved the team-supplied introduction, all 14 chapters, source links, conditional hackathon example and terminal prompt in prep/ROADMAP.md. These are user-provided field notes. The official brief and rubric still determine the project. README.md (736 words) contains the kickoff handoff and proposed competition strategy; AGENTS.md directs future sessions to these files.

Installed Graphify 0.9.126 using uv tool install with Python 3.12 outside the starter. From the workspace root, graphify extract starter --code-only --no-cluster --max-workers 2 --out prep produced 165 nodes and 340 edges; graphify explain falling_cube --graph prep/graphify-out/graph.json located sim/smoke.py L7. See results/graphify-{install,extract,query}.log and prep/TOOLS.md. Checked JSON inspection with jq and H.264 encoding with FFmpeg and ffprobe using a synthetic clip. Ran ./prep/preflight.sh again: lock check, 16 tests, lint, discovery and both saved smoke-artifact checksums passed. Raw results in results/tool-readiness.log. Approximately 830 MiB disk space remained; large task-specific downloads deferred pending scope.

Next command on recovery is ./prep/preflight.sh from the workspace root. Next user input is the original event brief, rubric, and team task. The researcher/evaluator/reviewer workflow, evidence plan and delivery approval are recorded in README.md.

Rechecked the operator command path from starter: uv run --locked antioch auth whoami verified Alloy Robotics Hackathon and a limit of one parallel session. uv run --locked antioch scenario collect falling_cube returned one run. scenario show retrieved the existing passed run and both checks. To launch a fresh visible simulation, run uv run --locked antioch scenario run falling_cube --stream from starter and open the active session in Mission Control. This verification reused the prior result.

## Repository inventory — 5 December 2026

The official brief and rubric are in `challenge.pdf` (challenge p. 2, submission p. 5, judging p. 6). Build one working tool that addresses a real physical AI or robotics bottleneck. The video round judges Fun, Problem worth solving and Degree of difficulty. Finalists add Live demo, with all four categories weighted equally. Submission closes at 18:30 Sydney time. The PDF requires the submitted work and repo to start on the day. `brief/KICKOFF.md` is the team's partial transcription. No team project choice or additional organizer clarification was found in the checkout.

From the workspace root, `pdftotext -layout challenge.pdf /tmp/alloy-challenge-review.txt` confirmed the brief. `./prep/preflight.sh` first stopped on a read-only uv cache. With `UV_CACHE_DIR=/tmp/alloy-repo-review-uv ./prep/preflight.sh`, the lock check passed and the script stopped because `starter/.venv/bin/pytest` was absent. No tests ran in this checkout. Offline inspection of `results/smoke-final.json` and SHA-256 hashing of the saved artifacts with Python independently confirmed 2/2 checks passed and 2/2 checksums matched for run `6ba5091d0c474565a4a5a80b3e40fd58`. The previous 16/16 test pass is saved in `results/tool-readiness.log`.

Next action once the team chooses its project: record the choice and any organizer clarifications, then run `uv sync --locked` from `starter/` if using the Antioch starter and rerun `./prep/preflight.sh` from the workspace root.

## Allegro Hand starter

Reused the existing Antioch project under `starter/`. Added `starter/sim/hand.py`, which loads NVIDIA’s stock Allegro Hand USD, reports its joint names, and checks for 16 degrees of freedom and finite live joint positions.

From `starter/`, `uv sync --locked` installed 115 packages with Antioch SDK 0.6.21. `uv run --no-sync antioch auth whoami` confirmed Alloy Robotics Hackathon and `uv run --no-sync antioch scenario collect hand_load_check` discovered one run. From the repo root, `./prep/preflight.sh` passed all 16 tests, Ruff, scenario discovery, and the saved falling-cube checks and artifact hashes.

From `starter/`, `uv run --no-sync antioch scenario run hand_load_check --no-stream --invocation-id 4c9f38b47a1546c2b2b092467fc517a5 --json` submitted run `fcdca94cf3f24dc9a14498fd54707bfe`. The run is queued at the one-session account limit because the project in the other checkout has a session waiting for compute. No hand checks have run yet. Next, from `starter/`, use `uv run --no-sync antioch scenario show fcdca94cf3f24dc9a14498fd54707bfe --follow` to read the outcome when capacity is available.

## Local MuJoCo Allegro Hand

Added `starter/examples/local_mujoco/allegro_hand.py` to exercise finger control locally. It uses the right-hand Allegro V3 scene from MuJoCo Menagerie revision `da76818e269b82289eba39808e2fb91d679d6994`. The setup downloaded 14 individual files, including the model license, to the ignored `starter/models/wonik_allegro/` directory. The script uses MuJoCo 3.8.0 in a uv script environment.

From the repo root, `UV_CACHE_DIR=/tmp/alloy-mujoco-uv-cache uv run starter/examples/local_mujoco/allegro_hand.py --download` passed the headless motion check (1/1). From `starter/`, `UV_CACHE_DIR=/tmp/alloy-mujoco-uv-cache uv run --offline examples/local_mujoco/allegro_hand.py` repeated the result. Raw measurement for `ffj1` in radians was `start=-0.036  target=0.400  measured=0.366`. Ruff lint and format checks passed. To inspect the hand interactively, run `uv run examples/local_mujoco/allegro_hand.py --view` from `starter/` on a graphical desktop.

From the repo root, a hidden GLFW/OpenGL context using MuJoCo 3.8.0's Python dependencies reported `AMD GFX1103_R1` by default. Repeating the probe with `__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia` reported `NVIDIA GeForce RTX 4050 Laptop GPU/PCIe/SSE2`, OpenGL `4.6.0 NVIDIA 595.112.07` (2/2 renderer probes succeeded). To use the NVIDIA renderer, run `__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia uv run examples/local_mujoco/allegro_hand.py --view` from `starter/`.

Live status at 14:21 Sydney time on 5 December. From `starter/`, `UV_CACHE_DIR=/tmp/alloy-antioch-uv-cache uv run --no-sync antioch scenario show fcdca94cf3f24dc9a14498fd54707bfe --json` returned phase `prepared`, wait condition `waiting_for_capacity`, and no start time or verdict. Zero checks passed, zero failed, and zero ran. The queue deadline is 15:05:32 Sydney time. From the same directory, `UV_CACHE_DIR=/tmp/alloy-antioch-uv-cache uv run --no-sync antioch session list --all-projects --json` showed one waiting session, `ses-2SCA3ZFQ1B31DXE36DFTFD0NHG`, for the hand run’s project and revision, with three sessions ahead of it. Next check: repeat the same `scenario show` command to see whether the run has started or reached a verdict.

Queue refresh on 5 December at 14:21 Sydney time. From `starter/`, repeated `UV_CACHE_DIR=/tmp/alloy-antioch-uv-cache uv run --no-sync antioch session list --all-projects --json` and `UV_CACHE_DIR=/tmp/alloy-antioch-uv-cache uv run --no-sync antioch scenario show fcdca94cf3f24dc9a14498fd54707bfe --json`. Session `ses-2SCA3ZFQ1B31DXE36DFTFD0NHG` left the compute queue, was assigned one RTX PRO 6000 in `us-central`, and reported `pulling an image`. Run `fcdca94cf3f24dc9a14498fd54707bfe` reported `waiting for its session to start`. Zero checks ran, passed, or failed. Next status check: repeat `scenario show` to confirm execution or verdict.

## NVIDIA rendering for the local MuJoCo viewer

The local Allegro example now sets NVIDIA PRIME offload for `--view` on Linux before loading MuJoCo. From `starter/`, `UV_CACHE_DIR=/tmp/alloy-mujoco-uv-cache uv run --offline --no-project --python 3.12 --with mujoco==3.8.0 python /tmp/alloy_verify_mujoco_viewer_gpu.py examples/local_mujoco/allegro_hand.py` launched the real viewer with the inherited PRIME variables cleared. `nvidia-smi -q -x` showed viewer PID `32398` with a graphics context on the NVIDIA GeForce RTX 4050 Laptop GPU. The viewer and standalone headless motion check passed (2/2), and Ruff lint and format checks passed. From `starter/`, open the viewer with `uv run examples/local_mujoco/allegro_hand.py --view`.

Launched the interactive simulation from `starter/` with `UV_CACHE_DIR=/tmp/alloy-mujoco-uv-cache uv run --offline examples/local_mujoco/allegro_hand.py --view`. The viewer opened and `nvidia-smi -q -x` reported graphics process PID `32519` on the RTX 4050 (1/1 launch verification). The viewer was left open for interaction. Close its window to end the simulation.

## Antioch hand check passed

From `starter/`, `UV_CACHE_DIR=/tmp/alloy-antioch-uv-cache uv run --no-sync antioch scenario show fcdca94cf3f24dc9a14498fd54707bfe --json` confirmed that the headless run completed in 20.0 seconds and passed both checks (2/2). Isaac Sim loaded the stock Allegro USD at `/World/Hand`, reported 16 degrees of freedom, and read finite joint positions. The run recorded `output.log` and a Rerun telemetry artifact. The next check is to command the Isaac Sim index finger and measure its response, using the recorded `index_joint_*` names.

## Antioch index finger motion check passed

Added `hand_index_motion_check` in `starter/sim/hand.py` using the same Allegro asset. It lets the hand settle, reads the position limits of `index_joint_1`, commands 0.400 rad, and records joint position for one simulated second at 120 Hz. From `starter/`, scenario collection found all seven default scenarios, and Ruff lint and format checks passed.

From `starter/`, `UV_CACHE_DIR=/tmp/alloy-antioch-uv-cache uv run --no-sync antioch scenario run hand_index_motion_check --no-stream --invocation-id ae791955c4a94a93a64ae55ddf7187c2 --json` completed run `24e52dd9bafa474da79b9fefa241d1ef` in 18.09 seconds. All checks passed (3/3). The starting angle was `-0.00000262 rad`, the measured final angle was `0.40077269 rad`, and the absolute error was `0.00077269 rad`. The run saved `index-finger-motion.csv`. To inspect the raw measurements, open the CSV artifact from the run record.

## Antioch viewer for Allegro index finger motion

Added `hand_index_live_view` in `starter/sim/hand.py`. It frames and lights the hand, renders at 30 Hz, and alternates the index finger target between 0 and 0.40 rad. The earlier replay run `a8dfd81c5fed489ca49ccb2447e6f95f` errored because the engine image lacked the SDK video helper. Cancelled capture attempts `60028b38413a438bb1ad846b87d1680d` and `bcc264b665f544be871fdd5d68b58d6d` after they stalled. Removed the unverified recording path.

From `starter/`, `UV_CACHE_DIR=/tmp/alloy-antioch-uv-cache uv run --no-sync antioch scenario run hand_index_live_view --stream --timeout 240 --invocation-id c14ab85c05e14af0a6e4ffab29434094 --json` submitted run `92890f8db6274a409a9f419a2679f69f`. Antioch reported it running on `ses-2SCA3ZFQ1B31DXE36DFTFD0NHG` with `livestream=true`. Scenario discovery, Ruff lint, and format checks passed locally. Browser playback remains unverified. Open Mission Control and select that session and its `sim` viewer while the run is active.

## Local MuJoCo ball toss

Added `--throw` to `starter/examples/local_mujoco/allegro_hand.py` and the toss scene and controller in `allegro_throw.py`. A 12 g ball starts on the palm. A 0.18 m actuated wrist slide lifts the hand upward and forward, so the ball gains velocity from contact and releases during deceleration. The trial checks for separation from the hand, a minimum 0.10 m rise and 0.10 m forward travel, at least 0.20 s of flight, and floor contact. The existing finger check remains the default.

From `starter/`, `UV_CACHE_DIR=/tmp/alloy-mujoco-uv-cache uv run --offline examples/local_mujoco/allegro_hand.py --throw` passed three times, with the final result `Release upward speed 3.01 m/s, rise 0.46 m, forward travel 0.37 m, flight 0.71 s`. The command without `--throw` passed (1/1). An inline Python check from `starter/` using the cached MuJoCo interpreter and `PYTHONPATH=examples/local_mujoco` set `STROKE_LENGTH = 0` and verified the trial was rejected (1/1). An offscreen MuJoCo EGL render at 640×480 exposed apex clipping with the first camera settings. The updated camera kept the ball inside the image at 0.40, 0.70, 0.90, 1.28, and 1.60 s (5/5). `.venv/bin/ruff check examples/local_mujoco`, `.venv/bin/ruff format --check examples/local_mujoco`, and `git diff --check` passed. Next action from `starter/` is `uv run examples/local_mujoco/allegro_hand.py --throw --view` to watch the half-speed replay on a desktop.

## Fixed-palm MuJoCo finger toss

Replaced the wrist slide in `starter/examples/local_mujoco/allegro_throw.py` with a fixed palm and a 50 ms curl-and-retract command on the proximal joints of the index, middle, and ring fingers. The ball starts between the index and middle fingers. A full curl kept carrying the ball until its upward speed fell. A position pulse followed by retraction produced a clean release. From `starter/`, the temporary `/tmp/alloy_finger_pulse.py` sweep using the cached MuJoCo 3.8.0 interpreter and `PYTHONPATH=examples/local_mujoco` found 51 floor landings in 432 trials. Then `/tmp/alloy_finger_multi.py` informed the choice of a 35 mm radius and lateral offset for index and middle contact.

From `starter/`, `UV_CACHE_DIR=/tmp/alloy-mujoco-uv-cache uv run --offline examples/local_mujoco/allegro_hand.py --throw` passed (1/1). It measured 1.91 m/s upward release speed, 0.19 m rise, 0.17 m horizontal travel, and 0.49 s flight. The force trace recorded index and middle contact during the flick, with the middle fingertip last before release. An inline EGL render using the cached interpreter and `MUJOCO_GL=egl PYTHONPATH=examples/local_mujoco` confirmed the ball in frame and the palm pose unchanged at 0.13, 0.19, 0.39, 0.58, and 0.69 s (5/5). Setting `FLICK_TARGET` equal to the resting joint angle made the throw check reject the trial (1/1). The default index movement check, Ruff lint and format, and `git diff --check` also passed. From `starter/`, launch the replay with `uv run examples/local_mujoco/allegro_hand.py --throw --view`.

## MuJoCo grip, hold, and throw

Updated `starter/examples/local_mujoco/allegro_throw.py` to start with the index finger open, then close it around a 12 g ball supported by the middle finger. The controller holds, opens into the launch pose, and flicks the fingers while the palm stays fixed. The trial requires at least 0.12 s of continuous opposing force while the ball is nearly stationary, followed by release and a floor landing. An inline kinematics scan and `/tmp/alloy_grip_tune.py` from `starter/` using the cached MuJoCo interpreter and `PYTHONPATH=examples/local_mujoco` explored preset poses. The sweep found 312/576 trials with opposing contact for at least 30 ms and 64 with opposing contact, a rise above 0.07 m, and a floor landing. The selected pose held the ball for the full 0.20 s in the final check.

From `starter/`, `UV_CACHE_DIR=/tmp/alloy-mujoco-uv-cache uv run --offline examples/local_mujoco/allegro_hand.py --throw` passed (1/1). Measured grip 0.20 s, upward release speed 1.86 m/s, rise 0.18 m, horizontal travel 0.32 m, and flight 0.48 s. The index and middle fingers pushed the ball during the flick, and the middle fingertip was last to release. Inline checks using the cached MuJoCo interpreter and `PYTHONPATH=examples/local_mujoco` rejected a disabled closure and a disabled flick (2/2). Offscreen rendering with `MUJOCO_GL=egl` showed the ball inside the frame and identical palm poses at 0.05, 0.22, 0.37, 0.47, 0.65, and 0.95 s (6/6). The default index check passed (1/1), and Ruff lint, Ruff format, and `git diff --check` passed. Next action from `starter/` is `uv run examples/local_mujoco/allegro_hand.py --throw --view` to watch the grip and throw.

## Hold a ball in the Allegro Hand

Requested cancellation of the previous Antioch viewer run `92890f8db6274a409a9f419a2679f69f` from `starter/` using `uv run --no-sync antioch scenario cancel 92890f8db6274a409a9f419a2679f69f`. The viewer run had already completed with outcome `passed`.

Added the local MuJoCo `--hold` mode to keep the four-finger grip closed. From `starter/`, `UV_CACHE_DIR=/tmp/alloy-mujoco-uv-cache uv run --offline examples/local_mujoco/allegro_hand.py --hold` passed with 1.84 s of continuous opposing contact. The throw regression check also passed, and an inline control trial with the grip targets replaced by the open targets correctly failed (3/3 expected outcomes). Opened the local viewer with the same hold command plus `--view`.

Temporary Antioch geometry and placement probes `aa73b71b24c14960941e213226e9f27c` and `773a11d2b58d4f3c9b38bc9b011a614c` found a placement for a free 50 mm, 12 g ball in the stock USD hand. Added `hand_ball_hold` in `starter/sim/hand.py`. From `starter/`, `UV_CACHE_DIR=/tmp/alloy-antioch-uv-cache uv run --no-sync antioch scenario run hand_ball_hold --no-stream --timeout 80 --invocation-id 56cdc2056ebe4a0abcc22f8da4b844a7 --json` passed all checks (4/4) in run `3b817be460b242c992518c37e5a41961`. The ball dropped from 0.230 m to 0.190 m, stayed above the palm for the final simulated second, and ended at 0.0081 m/s. Ruff lint, the local formatting check, and `git diff --check` passed.

From `starter/`, `UV_CACHE_DIR=/tmp/alloy-antioch-uv-cache uv run --no-sync antioch scenario run hand_ball_hold --stream --set live_view=true --timeout 180 --invocation-id 6efcef749b8d4095b46a4e5b6e83ac19 --verbose` launched stream `d57f17277b834d7b920d6da620b9f31a`. In Mission Control, inspect the `sim` viewer while the run is active. The live scenario pauses the final pose for 90 seconds after all hold checks pass.

## Four-finger MuJoCo grasp

The stock Allegro has three non-thumb fingers. Extended only the local grasp/throw scene with a simulated little finger using the stock ring-finger meshes, link lengths, and limits. Repositioned the four finger bases at 34 mm spacing and used a 50 mm radius, 12 g ball. The middle and ring curl beneath the ball while the index and little fingers curl in from the sides. The thumb keeps its neutral target. The check requires opposing, load-bearing contacts from all four fingers with no thumb contact. Preserved the existing `--hold` and `--throw` entry points.

From `starter/`, an exploratory sweep with the cached MuJoCo venv and `PYTHONPATH=examples/local_mujoco` running `/tmp/alloy_four_tune.py` found 69/324 poses with simultaneous opposing four-finger contact for over 60 ms. An inline candidate comparison tested the closing pose against both CLI checks and selected symmetric outer spreads of ±0.18 rad. With `UV_CACHE_DIR=/tmp/alloy-mujoco-uv-cache uv run --offline examples/local_mujoco/allegro_hand.py --hold`, the final model maintained an uninterrupted 1.84 s four-finger grip through the end of the trial (1/1). Final normal forces in newtons were 25.45 index, 0.77 middle, 0.77 ring, and 25.45 little, with no thumb contact. An inline check holding the little finger open rejected the grip (1/1). The same CLI command with `--throw` passed (1/1), with 0.20 s grip, all four fingers in contact during the flick, a 0.15 m rise, 0.31 m horizontal travel, 0.45 s flight, and floor landing. The default stock-model check, Ruff lint and format, and `git diff --check` passed. Inline EGL rendering with `MUJOCO_GL=egl` verified camera framing at seven sampled frames across hold and throw (7/7). Next, from `starter/`, run `uv run examples/local_mujoco/allegro_hand.py --hold --view` to inspect the four-finger grip.

## Smaller ball and deeper finger curl

Reduced the MuJoCo ball from 100 mm to 76 mm in diameter at the same 12 g mass. Retuned the open and grip poses in `starter/examples/local_mujoco/allegro_throw.py` so all four fingers flex their proximal, medial, and distal joints around the smaller ball. The hold check now requires that every ball contact be with the four grasping fingers during the verified hold. Retuned the throw pulse to preserve a floor landing with the new grip.

From `starter/`, used the cached MuJoCo interpreter with `PYTHONPATH=examples/local_mujoco /tmp/alloy-mujoco-uv-cache/environments-v2/allegro-hand-ecf0372b3a4c8692/bin/python /tmp/alloy_small_ball_curl.py` to find three working grip-and-throw poses at 76 mm diameter and selected the centered placement. The final `UV_CACHE_DIR=/tmp/alloy-mujoco-uv-cache uv run --offline examples/local_mujoco/allegro_hand.py --hold` held the ball with all four fingers for 1.82 s (1/1). The same command with `--throw` passed (1/1), with a 0.18 s grip, 0.15 m rise, 0.38 m horizontal travel, and 0.45 s flight before floor contact. The default finger check also passed (1/1). Inline checks using the cached interpreter measured 33.0° of added flexion at the index and little fingers and 19.5° at the middle and ring, summed over each finger's three flexion joints (4/4). The hold check rejected open fingers (1/1). Offscreen EGL checked ball framing at seven sampled phases (7/7). Ruff lint and format and `git diff --check` passed. From `starter/`, run `uv run examples/local_mujoco/allegro_hand.py --hold --view` to inspect the smaller ball and curl.

## Antioch ball drop, curl, and uncurl

Added `hand_ball_curl` in `starter/sim/hand.py`. The ball drops 37 mm into the receiving pose, the index, middle, and ring fingers increase their distal flexion, and the hand uncurls to release the ball onto the floor. The live option repeats the four-second sequence at 1.8 times its simulated duration for easier viewing.

From `starter/`, `UV_CACHE_DIR=/tmp/alloy-antioch-uv-cache uv run --no-sync antioch scenario run hand_ball_curl --no-stream --timeout 90 --invocation-id b21d728f87824d73844c8c386929eef0 --json` passed 5/5 in run `4911e236b3a04dfb8b20b646ed5beb93`. Ball heights were `0.19292 m` after the catch, `0.19003 m` after curling, and `0.02500 m` on the floor. Mean distal flexion was `0.45000`, `0.63000`, then `0.00000 rad`. The run saved `ball-curl-motion.csv`. Ruff lint and scenario discovery passed.

From `starter/`, `UV_CACHE_DIR=/tmp/alloy-antioch-uv-cache uv run --no-sync antioch scenario run hand_ball_curl --stream --set live_view=true --timeout 180 --invocation-id 561ea8c0e7a44cf19383d1890400533f --json` submitted live run `8d92bb918b7a444fbbfd53a0fe33ea8a`. Open that run and select its `sim` viewer in Mission Control.

## Further curl on the 76 mm ball

Increased the closed joint targets for all four non-thumb fingers and advanced the centered ball start by 5 mm along the fingers so the pads could seat around it. The prior diameter, mass, opening pose, and flick timing are reused. From `starter/`, ran the cached MuJoCo interpreter with `PYTHONPATH=examples/local_mujoco` and `/tmp/alloy_deeper_pose.py`. Five of the first 52 candidates passed hold and throw. A narrower follow-up selected the 0.42 rad distal target for the middle and ring fingers.

From `starter/`, `UV_CACHE_DIR=/tmp/alloy-mujoco-uv-cache uv run --offline examples/local_mujoco/allegro_hand.py --hold` passed (1/1), with 1.82 s of continuous four-finger support. The same command with `--throw` passed (1/1), with a 0.16 m rise, 0.29 m horizontal travel, 0.47 s flight, and floor landing. The default finger check passed (1/1). An inline comparison with the previous pose using the cached interpreter measured an additional 11.4° each at the index and little fingers and 7.2° each at the middle and ring, summing flexion joints at the end of the hold (4/4). The final EGL frame verified ball framing and the contact record showed contact from exactly the four fingers. Ruff lint and format and `git diff --check` passed. From `starter/`, run `uv run examples/local_mujoco/allegro_hand.py --hold --view` to inspect the deeper grip.

## uHand fault replay project

The team requested the uHand twin and diagnosis loop. Official brief/rubric
remain in `challenge.pdf` and the partial kickoff record is `brief/KICKOFF.md`.
No new organizer clarification was supplied. From the workspace root, read the
starter examples and pinned CLI help, then wrote `antioch/API_NOTES.md` before
implementation. The lock has SDK 0.6.21; engine pin is 0.5.748 / Isaac 6.0.1.
Zero simulations run at this checkpoint. Next action: generate the primitive
URDF and submit its conversion using the existing starter project.

From `starter/`, `uv run --no-sync antioch scenario collect uhand_convert`
found 1/1 scenario. Submitted the conversion with `scenario run uhand_convert
--no-stream --detach --parallel 1` using invocation
`f2751d7cdeca40e2b1ab7506c585f901`. Accepted run
`f2afcf1bfb7d40e8aaa36512cdf21b59`, see
`results/uhand-convert-submit.jsonl`. No verdict at submission. Next download
the flattened USD when the run completes and exercise the 15 joints in replay.

Conversion run `f2afcf1bfb7d40e8aaa36512cdf21b59` errored before its
checks (0/0). The starter's generic `*.urdf` ignore rule omitted the hand
from the uploaded source bundle. Added narrow source exceptions for its
URDF and USD to `starter/.gitignore`. Raw terminal state is in
`results/uhand-convert-follow.jsonl`. Next resubmit with a fresh invocation
to pick up the corrected bundle.

The URDF retry passed 1/1 checks in Antioch run
`9fc4f6a391714e2e89889790ac7a2cd4` (all 15 revolute joints).
From `starter/`, downloaded the named artifact with
`uv run --no-sync antioch scenario download 9fc4f6a391714e2e89889790ac7a2cd4
--artifact uhand.usd --output sim/uhand/uhand.usd`. The local SHA-256 matched
the recorded digest `61088cfa8ae08f120709756a4e545d0d51e06c54b52a96b2b4b0a29e9f545bb2`.
Raw terminal record: `results/uhand-convert-retry.jsonl`. The first replay is
submitted with invocation `407f2773a3cc42448ecf9c02cd0ab857`.
Next inspect actual 15-DOF tracking before starting the verification sweep.

Nominal run `c01278def71746e597fbb0c6e9e3b983` passed 2/2 checks
from `starter/` with `uv run --no-sync antioch scenario run uhand_replay
--no-stream --parallel 1 --set check_lift=true`. The 61-sample replay
settled within 1.09 degrees on all five fingers. Raw state stream is
`results/uhand-nominal-run.jsonl`. Started the 20-job verification from
`starter/` with `uv run --no-sync python -m sim.uhand.sweep
sim/uhand/examples/verification-grid.json --trace
sim/uhand/examples/contrast-trace.json --sweep-id uhand-20`. Max concurrency
is one. Monitor `results/uhand-20.log` and plot the downloaded traces.

## Wrist-assisted MuJoCo throw

Added a simulated wrist hinge to the local four-finger scene. The wrist starts curling upward 40 ms before the finger flick. Its 0.35 rad target uses a 90 ms smooth transition, timed to keep the ball on the fingers while the wrist accelerates. The hold-only mode keeps the wrist at its rest target. A visual stand marks the fixed side of the hinge, and the throw camera was widened for the higher arc.

From `starter/`, an inline sweep using the cached interpreter and `PYTHONPATH=examples/local_mujoco` found three passing combinations out of 24 and selected the one with the most curl under load. The final `UV_CACHE_DIR=/tmp/alloy-mujoco-uv-cache uv run --offline examples/local_mujoco/allegro_hand.py --throw` passed (1/1). Measured 9.0° of wrist curl during finger contact, 3.29 m/s upward release speed, 0.55 m rise, 0.13 m horizontal travel, and 0.74 s flight before floor contact. The same command with `--hold` passed (1/1) at 1.82 s of continuous four-finger support, and the stock movement check passed (1/1). An inline control with the wrist target set to zero produced 1.83 m/s upward release speed and was rejected by the wrist-motion check (1/1). EGL rendering verified six sampled hold and throw frames (6/6). Ruff lint and format and `git diff --check` passed. From `starter/`, use `uv run examples/local_mujoco/allegro_hand.py --throw --view` to watch the wrist-assisted throw.

## Forward MuJoCo throw

Replaced the near-vertical wrist flick with a loaded downswing to a -0.94 rad wrist target, then a 110 ms upward swing while the four fingers open. This sends the ball along world +X, the neutral wrist-to-fingertip direction. The verdict now requires signed forward speed and a floor landing at least 0.50 m beyond the release point. The side-view camera shows the swing and landing.

From `starter/`, used the cached interpreter with `PYTHONPATH=examples/local_mujoco` and `/tmp/alloy_forward_wrist.py` to compare release timing. The follow-up selected a trajectory with forward speed exceeding upward speed. The final `UV_CACHE_DIR=/tmp/alloy-mujoco-uv-cache uv run --offline examples/local_mujoco/allegro_hand.py --throw` passed (1/1). Release was 2.48 m/s forward and 2.46 m/s upward, with 0.31 m rise, 1.30 m forward travel, a 0.52 s flight, a floor landing, and 15.0° of wrist curl under finger load. The same command with `--hold` passed at 1.82 s (1/1). The default index check, Ruff lint and format, and `git diff --check` passed. An inline control with sideways deflection during flight still landed but traveled only 0.45 m forward and was rejected (1/1). Inline EGL rendering kept the ball in frame across seven timestamps through landing (7/7). From `starter/`, run `uv run examples/local_mujoco/allegro_hand.py --throw --view` to watch the forward throw.

Demo run `4fe611f56cca4c24a1154e9a6f7dd411` passed 4/4 checks, detected a
118.49 px index mismatch, executed one follow-up test on the same simulation,
and identified the hidden 18-degree index stop. Raw state is in
`results/uhand-demo-follow.jsonl`; downloaded camera, JSONL and telemetry are
in `results/uhand-demo/`. No real diagnosis endpoint was supplied. From the
workspace root `UV_CACHE_DIR=/tmp/alloy-antioch-uv-cache ./prep/preflight.sh`
passed 16/16 tests once loopback sockets were enabled, plus lint, discovery
and the two stored smoke artifact hashes. Raw `results/uhand-preflight.log`.

The user asked to see the running hand. From `starter/`, launched
`uv run --no-sync antioch scenario run uhand_live_view --stream --detach
--parallel 1 --timeout 5m` with invocation `47fc7eb92e1647eaaa9cc0ae2d8658a1`.
Run `25f6c7569ea540c390de74a7720becbb` reached running on
`ses-2SCA3ZFQ1B31DXE36DFTFD0NHG` with livestream enabled. Opened the run
record in the external browser and sent the active session reference. Raw
`results/uhand-live-follow.jsonl`. No viewer check had run at startup.
Next inspect the streamed verdict and keep exporting the 20-job sweep.

## Ping pong finger in MuJoCo

Saved the supplied MJCF to `starter/examples/local_mujoco/ping_pong_finger.xml`. From `starter/`, MuJoCo 3.8.0 loaded it successfully with 4 bodies including world, 2 mocap bodies, 1 free joint, and a 0.001 s timestep (1/1 load check). Opened it with `__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia UV_CACHE_DIR=/tmp/alloy-mujoco-uv-cache uv run --offline --no-project --python 3.12 --with mujoco==3.8.0 python -m mujoco.viewer --mjcf=examples/local_mujoco/ping_pong_finger.xml`. `nvidia-smi` confirmed viewer PID `46386` as a graphics process on the RTX 4050 (1/1 renderer check). The desktop viewer is open. Close its window when finished.

Live run `25f6c7569ea540c390de74a7720becbb` passed 1/1 check after its
150-second preview. Peak measured index flexion was 18.044 degrees against
a 55-degree command and 18-degree hard stop. Antioch reported the stream
running on the selected session during the preview. The browser was opened
to the run page. Browser-side playback was not independently inspected.

The first recorded replay `ae40ef2d093041d5a7d73345154ba371` errored before
checks (0/0) on missing FFmpeg, after capturing camera frames. Kept MP4 when
FFmpeg is present and added Pillow GIF export for the pinned engine. A local
fixture encoded 3/3 frames at the expected rate. From `starter/`,
resubmitted with `scenario run uhand_replay --rows
@/tmp/alloy-uhand-video-rows.json --no-stream --parallel 1`. The first retry
was rejected locally for an invalid invocation ID. The corrected retry
uses generated UUID `c80c8676a3574234b37b23cfd1ae13cb`. Next download the
video retry and inspect its frame count. Raw records:
`results/uhand-video-{follow,retry}.jsonl`.

Recorded replay retry `8a4b432d6af242609328c6ff2c74d6e2` passed 2/2
checks from `starter/`. Downloaded all artifacts to `results/uhand-video/`
and decoded the 640 × 480 GIF. It contains 44 frames and the hand changes
pose across the recording. Raw terminal and download receipts are
`results/uhand-video-retry.jsonl` and `results/uhand-video-download.json`.

On the user's request to reopen the viewer, submitted a four-minute stream
from `starter/` with `scenario run uhand_live_view --stream --detach
--parallel 1 --timeout 6m --set view_seconds=240`, invocation
`1267fe62db2944b78bc978f1e1be4c51`, run
`2e87c7ce41794c8a882b3f2ba4ca4713`. Opened its run page in the browser.
Raw submit and follow files use the `results/uhand-live-again-` prefix.
Next confirm running status, send the session reference, and continue
monitoring the sweep.

A local image check matched the projected coordinates to colored pixel
centroids in the recorded replay's final RGB frame (5/5 markers within
2.84 px). It used `starter/.venv/bin/python` from the workspace root with
Pillow and NumPy on `results/uhand-video/replay.gif` and `replay.json`.
The second live run reached running with livestream enabled on
`ses-2SCA3ZFQ1B31DXE36DFTFD0NHG`. The user received the session reference.
Ten of twenty sweep jobs had passed and exported before this stream began.
Next check the stream verdict and resume the sweep on the same GPU.

## Repository push checkpoint

From the repository root, `UV_CACHE_DIR=/tmp/alloy-antioch-uv-cache
./prep/preflight.sh` passed all 16 tests with localhost access enabled, plus
Ruff and falling-cube discovery. Saved run `6ba5091d0c474565a4a5a80b3e40fd58`
passed 2/2 checks and matched 2/2 artifact hashes. The first sandboxed attempt
passed 10 tests and could not open localhost sockets for six teleop tests.
The staged diff check passed with `core.whitespace=cr-at-eol` for the generated
CSV. `git add -A` and `git commit` captured the simulation work and saved
results in `5b08e3e`. `git push origin main` succeeded, and local `HEAD`
matched `origin/main`. The viewer and sweep checkpoint below arrived during
the push. Commit and push that checkpoint, then verify the working tree.

The second viewer run completed with 1/1 check and the same 18.044-degree
maximum before the user's stop request reached the runner. From `starter/`,
`uv run --no-sync antioch scenario cancel 2e87c7ce41794c8a882b3f2ba4ca4713
--json` confirmed terminal state. Raw `results/uhand-live-again-cancel.json`.
The first local sweep monitor exited with signal 15 after 10/20 passes.
Reran the original command with the same `uhand-20` sweep ID and saved plan.
Completed run IDs were reused. The queued resistance run is
`74ebcb2916ee468bb875bcab3e3f5d9f`. Resume log is
`results/uhand-20-resume.log`. Next finish all 20 rows, verify bytes and
generate the eight-panel plot.

## Middle-finger bucket and hoop CAD
Placed the team's three hoop assembly STLs in cad/ beside robot-finger-attachment.stl. The two supplied photos in cad/mounting-photos/ show the bucket and its mounting on the uHand. Team-reported pivot-to-ball-centre distances are 92 mm with the finger horizontal and 101 mm with it vertical. The ball initially rides in the bucket and its release point varies with speed. These are bench observations for a future model update. The existing bare-finger replay predates the attachment. Verified four binary STL triangle counts and decoded both PNGs from the repository root. Next action: inspect the CAD assembly and compare a simulated release to a measured trial.

## Kickoff shortlist

Saved the partial onsite brief in brief/KICKOFF.md and five distinct project proposals, demo tests and judge sources in prep/KICKOFF-IDEAS.md. README.md links both. Used three Codex subagents for judge research, local simulator feasibility and Gemini availability. From workspace root, headless Google Chrome with a fresh profile opened https://luma.com/0q4dr875 and confirmed the event title and 18:30 hard cutoff. Used web sources for public work and cross-checked starter APIs. Opened the Gemini web app in normal Chrome; no readable app controls, attached browser connector, Gemini CLI or API credential were available. No Gemini research output. No new scenario run. Existing cloud smoke evidence remains under results/.

Team choice pending. Recommended first experiment if approved: same commanded pusher motion on three trials (centred parcel, off-centre jam, same off-centre start with rails). If chosen, begin a same-day submission repo, preserve run IDs and thresholds, and reserve time for the three-minute unlisted video and form before 18:30 Sydney. Next action: team selects one of the five.

## Cup-grip execution roadmap — 5 December, Sydney

Read README.md, latest WORKLOG entry, PLAN.md and challenge.pdf (pdftotext -layout challenge.pdf -, from workspace root). The official rubric and submitting instructions are now available, pp. 5–8. Interpreted team's latest explicit live goal as holding an empty cup using its Hiwonder hand. The reusable product is a skills-aware experiment coordinator. The earlier ball plan is marked superseded for this roadmap. Wrote SIX-HOUR-ROADMAP.md and build-log/first-cards.jsonl. Checked six unique assignees and step IDs, all proposed with no invented evidence. Read Alloy documentation for MCAP missions and CSV chat attachments and Hiwonder references for board-version checks. Existing cloud evidence covers the falling cube only. No new grip, mission upload, code integration, hardware run or submission occurred during planning. GPU quota previously one concurrent session; local storage measured ~220 MiB free. The pdf lists David van Vliet as Antioch judge and Alex Langshur as CTO/presenter.

Next action: from root, open SIX-HOUR-ROADMAP.md and jq -c '{assignee,instruction,success_check}' build-log/first-cards.jsonl for the first six work orders. Team accepts cards, identifies board, opens its Alloy workspace, and captures one real baseline. Keep times, manual steps, intervention evidence, real attempt and mission/run IDs on both build and grip timelines. Internal submission target 18:15, hard cutoff 18:30. User approves submission.

## Team decision, 12:21 AEDT — ball first
Team prefers the ball demo and would like cup grip afterward. Changed projectsummary.md, README and plan pointers, preserved the cup cards separately, and issued six proposed ball build cards. Verified six distinct assignees. Hardware feasibility and task-specific cloud results remain unmeasured. Next action at bench: Sithula, Pixlemon and dabeastry film five soft-ball releases at each of two settings into a fixed test area and compare controllability to scatter. Select throw or gravity release by 13:00. Only start cup after the ball evidence and video are secured.

## Runnable coordinator — 5 December, Sydney

Implemented coordinator/ (web console, SQLite state machine, reviewed Codex plans, one evidence-driven replan, background Antioch worker, Markdown and MCAP exports) and starter/sim/bucket_retention.py. Run from workspace root: python3 -m coordinator.server --codex --antioch. Listening on 127.0.0.1:8765. Three Codex agents implemented independent UI, recipe and export files. An initial local Ollama attempt closed the connection; the running version uses the tested existing Codex login, with a read-only, ephemeral drafting session. No API key needed for current configuration.

Verified real cloud retention scenario 834cb9eaf2294356a8947f0b4378587d, centre offset 0 cm and usable half-width 6 cm, retention 3.408 s, check passed; results/bucket-retention-final.json. The scenario models a vertical drop near rim height with a rigid sphere and box-shaped bin. This is simulation evidence only. The goal-to-work-order integration test generated three role-specific orders for a mock tray and exported report and MCAP after explicitly synthetic operator entries. results/coordinator-codex-check.log and results/coordinator-ball-check.log capture results. Next action: open the operator console, enter real bench resources and measurements, run numbered physical trials, and verify an exported mission in Alloy. No clinical validation or real hand operation was performed.

Follow-through: actual Codex generated three reviewed training-tray work orders; a synthetic “camera unavailable” blocker triggered a second Codex plan, which was accepted and completed using labelled software fixtures. Replanning transcript: results/coordinator-replan-check.log; persisted API result: results/coordinator-replan-final.json. The ball workflow changed setting A to B following a synthetic miss, rejected duplicate version 0 with HTTP 409, and exported a Markdown report and an MCAP mission. Its two background Antioch jobs, b3ae15fddab641528d5a9e2b8fd74ff8 and f9c1fb427bd54bff8314d4a723da2fae, both completed and matched their revision inputs; results/coordinator-ball-final.json. Raw bench outcomes in these integration checks are synthetic. Next physical step: enter three or more real offsets for each of the two existing settings, plus a clip of the verification trial.

## Cloudflare audience setup

Fetched and read the official Cloudflare agent setup prompt, ran its general skills installation and registered the Codex Cloudflare MCP URL. Installer reported 24 skills. MCP and Wrangler account OAuth were requested in the desktop browser; at last check both lacked completed authorization. Optional beta cf CLI skipped; existing Wrangler 4.114.0 is available. Built a mobile audience page, sanitized outbound publisher, same-Wi-Fi read-only adapter and Workers static assets + SQLite Durable Object configuration. Dry-run build passed. A local Worker integration check passed GET, signed update, rejection of an unsigned write and an unapproved title, and clear.

Deployed a temporary public Cloudflare Quick Tunnel for audience port 8770, leaving operator port 8765 loopback-only. First provision attempt returned 429; retry worked. Public endpoint https://pubmed-simultaneously-raymond-maximize.trycloudflare.com/ verified over HTTPS; public /api/live showed rehearsal and private /api/runs/... returned 404. QR in results/audience-public-qr.png decoded to that URL; LAN fallback 172.20.86.81:8770, results/audience-wifi-qr.png. Switched between two rehearsal runs and verified the public page changed; restored ball rehearsal. To broadcast a real experiment, run python3 -m coordinator.audience_lan --select-only --run RUN_ID --source live. Account deployment instructions and restart paths are in coordinator/cloudflare/README.md. No AWS infrastructure or plan changes.

Final availability check from ~/alloy-hackathon-work: an uncached HTTPS GET to the public /api/live returned the selected ball rehearsal. Both viewer and tunnel processes were present. Wrangler whoami reported unauthenticated and codex mcp list showed Cloudflare enabled with login pending. The account-owned Worker remains undeployed. Next operator action for a permanent URL: run npx wrangler@4.114.0 login in the workspace and approve the intended account in the browser, then follow coordinator/cloudflare/README.md. For today's temporary link, scan results/audience-public-qr.png on a phone, then select the real run as documented.

## 13:34 AEDT status and demo recovery
From ~/alloy-hackathon-work, checked operator, LAN and public URLs. Before recovery 0/3 worked (connection refused locally and HTTP 530 publicly). Restarted as transient user services with systemd-run --user: alloy-demo-operator (coordinator.server --codex --antioch), alloy-demo-audience (coordinator.audience_lan on port 8770 with saved rehearsal), and alloy-demo-tunnel (cloudflared HTTP/2 to port 8770). All 3 checks passed after restart. Rehearsal 13ecfa19776d4779958704d0f38267ad has 9 audience events. New public URL https://velocity-ever-count-seo.trycloudflare.com/ returned 200 for / and /api/live. Replaced results/audience-public-qr.png, verified decoding, and updated coordinator/cloudflare/README.md. Raw service logs: journalctl --user -u alloy-demo-operator -u alloy-demo-audience -u alloy-demo-tunnel. Next action: team records five physical attempts at each existing setting, enters signed offsets and clearance at http://127.0.0.1:8765, then starts verification and film capture. Switch the phone feed using python3 -m coordinator.audience_lan --select-only --run REAL_RUN_ID --source live. Verify the exported MCAP in Alloy. Only ~138 MiB free on laptop filesystem; keep camera originals on a phone or external drive.

## 13:40 AEDT — repair the idea-to-plan path
The screenshot showed an unbuilt Arduino hand and a hoop routed by keyword to a bucket-retention calibration form. Made build planning the default in the UI. Calibration is an explicit choice for a measured bucket rig. A fresh hoop idea now starts with team resources and a first success check. Old calibration runs can change to planning before measurements, keeping the same ID and history. Verified with an isolated Coordinator and SQLite database: five routing cases passed, unsupported hoop calibration rejected, in-place recovery preserved ID, stale update rejected, and submission queued a planner job without a cloud job. Restarted alloy-demo-operator after confirming zero running/queued jobs.

Recovered Bhavi's unmeasured run d6579a81ddfc45239d107bed6934c9e5 in place through POST /plan and /steps, using the team's previously supplied skills and a proposed tabletop feasibility criterion. Actual Codex draft completed with three tasks. Saved the raw plan to results/hoop-build-plan.json. Headless Chrome verified the live page displayed the draft and approval button. No work order was approved and no hardware observation was entered. The last proposed card is a stationary drop through a hoop, a preliminary check for the eventual throw. Next action: open http://127.0.0.1:8765/?run=d6579a81ddfc45239d107bed6934c9e5 and review the first task with Sithula.

## 15:37 AEDT — pivot to the hoop simulation
Fetched origin/main at febeae7. Its newer work covers the uHand and a local Allegro toss, with no Pi/RPLIDAR hoop scenario found. Requested the separate repository URL if applicable. The active task is simulation-first: a fixed tabletop hoop, a ball released with two simulated speed presets, and a horizontal 360-degree scan. Added starter/sim/hoop_throw.py and prep/render_hoop_replay.py. From starter/, uv run --locked antioch auth whoami confirmed Alloy Robotics Hackathon. Ruff passed and scenario collect found 1 run. Submitted with uv run --locked antioch scenario run hoop_throw --no-stream --timeout 5m --detach --json. ID 6ae42976ee3b4fc98142e268b1be78d3. Raw receipt results/hoop-submit.json. Next command: uv run --locked antioch scenario show 6ae42976ee3b4fc98142e268b1be78d3 --follow --json. Snapshot rays are independent of actuator presets. Raspberry Pi hardware and physical lidar are not connected by this scenario.

At 15:39 AEDT the cloud session was waiting with five sessions ahead. Started a transient user service to finish the existing job, check artifact digests and render its cloud replay independently of the chat. Reattach from the repo root with ./prep/finish_hoop_run.sh 6ae42976ee3b4fc98142e268b1be78d3. In parallel, ran an independent MuJoCo 3.17.0 preview with the same fixed scene/presets using uv run --no-project --with mujoco==3.17.0 --with 'pillow>=11,<13' python prep/preview_hoop.py results/hoop-local-preview. Verified 2 outcomes: low missed, high scored; 101 ball positions per trial, 21 GIF frames, 780×520. The high trial crossed 4.1 mm from center. These results are local physics only.

## 15:47 AEDT — Antioch hoop verified end to end
User confirmed the current GitHub repository is the intended one. Antioch assigned ses-6VVW0GMK06QX1ZMZWQ1M0Y359V. Run 6ae42976ee3b4fc98142e268b1be78d3 completed, 3/3 checks passed. Isaac recorded 101 ball poses per preset. Low missed (23.52 cm from center at descending rim crossing), high scored (4.12 mm from center and subsequently below rim); 3/360 simulated scan rays returned, forward range 508 mm. First background collector was interrupted by a script edit; reran ./prep/finish_hoop_run.sh 6ae42976ee3b4fc98142e268b1be78d3 without resubmitting. Verified artifact SHA-256, independently recomputed both crossings, and decoded the 780×520 animated replay. Raw result, scan, trajectory, download receipt and GIF in results/hoop-6ae42976ee3b4fc98142e268b1be78d3/. Next action: open replay.gif, then capture a read-only real Pi scan if a comparison to the physical stand is wanted.

## 15:52 AEDT — GUI for the team's middle-finger-only setup
Pulled origin/main at febeae7 via git worktree add --detach .checkouts/team-main origin/main and git -C .checkouts/team-main pull --ff-only origin main. Brought that revision's starter/sim/uhand sources into the active starter. Product listing ID 1005007648753595 is indexed as the Hiwonder uHand UNO. The team's fixed-palm URDF is an approximation. Added prep/view_middle_finger.py and ran uv run --no-project --with mujoco==3.17.0 python prep/view_middle_finger.py --check. Contact, release and stationary other fingers all passed; hoop scored false, ball rose 0.04927 m. Raw data results/middle-finger-gui-check.json. Started the local interactive viewer with that command without --check under user unit alloy-middle-finger-gui. Rendered and decoded results/middle-finger-view.gif (600×400). Space pauses, R resets, drag rotates.
Also collected 1 Antioch middle_ball_view scenario based on the upstream uHand USD. Submitted stream-enabled cloud run 4df5b4d1f4104452adab20980dac6fd7, session ses-1JZ460W1HDZBNSBPQFN5JSAWTB. Initial state waiting for compute. User service alloy-middle-finger-monitor follows the run and downloads results in results/middle-finger-cloud. Next command from starter/: uv run --locked antioch scenario show 4df5b4d1f4104452adab20980dac6fd7 --json. The earlier successful hoop replay used a preset ball velocity; it did not establish finger-driven scoring.

## Hoop STL and mounting photo upload
Fetched origin/main at b860068 and pushed commit 5af1960 from .checkouts/team-main using git push origin HEAD:main. Verified the remote main SHA and all four STL binary records and both image files. Assets are also under cad/ in this workspace. The attachment holds the ball early in the motion; supplied centre distances from the finger pivot are 92 mm horizontal and 101 mm vertical, with speed-dependent release observed. Next action: use these bench references when updating the contact scene; no new simulation result was claimed for the CAD upload.

## 16:07 AEDT — contact simulation with mounted CAD and floor lidar
User confirmed the 80 mm hoop. Updated the local MuJoCo viewer to seat the hoop in the backboard socket, put the foot on the floor, attach the printed bucket to the distal middle link with its socket facing the palm, and use the CAD-derived concave inner wall for contacts. The ball remains a free body. Set its initial centre 92 mm from the proximal pivot in the horizontal reference; at rest the solved distance was 93.39 mm. The vertical 101 mm reference is unverified. Assumptions: 12 g attachment, 40 mm ball, left-of-base simulated laser 50 mm horizontally from the mount centre, 35 mm optical height, unmeasured horizontal hoop placement. Floor and bench treated as one plane. The earlier Antioch bare-finger run errored because its URDF was excluded. Restored the upstream source-model ignore exceptions in the active starter. This CAD scene ran locally.

From workspace root, uv run --no-project --with mujoco==3.17.0 python prep/view_middle_finger.py --hoop 80 --scan-json results/hoop-cad/scan.json --check produced results/hoop-cad/trial.json. Initial contact, passive separation and stationary other fingers were observed; hoop misses 1/1. No policy training took place. The ideal simulated scan hit the rim with 32 rays and board with 9. With --min-range-mm 150 it hit the rim with 0 rays and board with 9. The range-only arc check changed true to false. Raw second scan results/hoop-cad/scan-150mm-blind-zone.json. Verified 75-frame 640x440 replay and rendered both scans. Ruff passed. GUI running under alloy-hoop-cad-gui. Next: measure real lidar model/window height, floor-to-palm offset, hoop pose, and capture a side-on trial to check the vertical ball position and separation against the fixed-motion baseline.

## Inspire hybrid and ping-pong ball
Fetched origin/main at f34238d and fast-forwarded .checkouts/team-main. The pushed scenario references NVIDIA's Isaac 6.0 Inspire hand and a perpendicular attachment on right_middle_2. Replaced the solid flat palm and its collider in the local viewer with the asset's contoured palm/base and their convex collision approximations. Retargeted middle finger visuals onto the existing contact rig, kept the CAD bucket mounting, 80 mm hoop, floor lidar and original motion. Source geometry digest checks are in prep/inspire_visual.py. The existing ball already measured 40 mm and 2.7 g. Replaced its solid-sphere inertia (4.32e-7 kg m²) with thin-shell inertia (7.20e-7 per axis). Updated scoring so later floor penetration cannot count as clearing the rim.

Ran from the workspace root: MUJOCO_GL=egl uv run --no-project --with mujoco==3.17.0 --with pillow python prep/view_middle_finger.py --record results/hoop-cad/inspire-hybrid.gif --scan-json results/hoop-cad/hybrid-scan.json --check. Verified 640×440, 75 frames, bucket seated before movement, separation, other fingers stationary, miss 1/1. uv run --no-project --with mujoco==3.17.0 python prep/measure_ball_travel.py produced results/hoop-cad/hybrid-travel.json. The new trial reached the floor at 0.805 s with 131.4 mm net horizontal displacement from last cup contact; intervening palm, base and rim contacts. The original flat-palm/solid-ball scene had no floor contact in three seconds. Paired four-case comparison in results/hoop-cad/hybrid-comparison.json. Local viewer unit alloy-inspire-hybrid-gui launched and exited cleanly after inspection. Next command to reopen: uv run --no-project --with mujoco==3.17.0 python prep/view_middle_finger.py --hoop 80.

## Five fingers, back-mounted bucket, and main checkout updated
The team clarified that all five fingers remain at their existing locations, with palm and wrist removed. Pulled origin/main into the primary workspace, ending at de3eacd with git pull --ff-only origin main reporting up to date. Combined both worklogs and preserved the working changes. The local model rolls each finger 180 degrees about its own longitudinal axis at its original knuckle; the fixed shells follow the same transform. Removed palm and wrist visual and collision geometries. The printed bucket is fixed to the dorsal side of the middle distal link and loads opening-up. The test stand, floor lidar and 80 mm hoop retain their poses.
From the repository root, MUJOCO_GL=egl uv run --no-project --with mujoco==3.17.0 --with pillow python prep/view_middle_finger.py --record results/hoop-cad/fingers-dorsal.gif --check produced the replay and results/hoop-cad/fingers-dorsal-trial.json. Checked all five fixed knuckle world positions against the URDF, their flipped local Z axes, dorsal bucket axis and world-up loading pose, and absence of palm and wrist colliders. Confirmed initial 92 mm pivot-to-ball-centre radius, contact before gesture, separation, zero rise above start, and a miss in 1/1 fixed-gesture trial. Ruff passed. Next command to reopen the updated local GUI: uv run --no-project --with mujoco==3.17.0 python prep/view_middle_finger.py --hoop 80.

## Upright middle-finger bend and return
Corrected the local MuJoCo rig so all five reference finger axes point vertically up at their original knuckles. The middle finger alone bends down, holds, then extends back under joint control before the viewer resets. Dorsal attachment and inner surface stay rigidly registered in the finger frame. The 92 mm horizontal-reference fit is retained; no vertical remeasurement was inferred.
From the workspace root, MUJOCO_GL=egl uv run --no-project --with mujoco==3.17.0 --with pillow python prep/view_middle_finger.py --hoop 80 --record results/hoop-cad/upright-cycle.gif --check produced the replay. Raw measurement: results/hoop-cad/upright-cycle.json. Verified all five initial up axes, stationary other digits, and middle tip height 170.00 → 105.79 → 170.00 mm; all three middle joints ended within 0.5 degrees of upright. Images at results/hoop-cad/upright-poses.png. The sideways-opening bucket drops the initially placed ball before the gesture; no throw was scored. Ruff passed. Replaced the older live viewer with user unit alloy-upright-fingers-viewer. Next command to reopen: uv run --no-project --with mujoco==3.17.0 python prep/view_middle_finger.py --hoop 80.

## Loaded bent finger and first hardware measurement workflow

From the workspace root, reset the local MuJoCo scene with the middle finger bent, the free ping-pong ball seated in the dorsal bucket, and the other fingers upright. The bent angles use the existing modeled endpoint. Hardware travel is still unmeasured. The GUI and replay show instantaneous speed. User service alloy-loaded-bucket-viewer restarted and reported active.

Ran `MUJOCO_GL=egl uv run --no-project --with mujoco==3.17.0 --with pillow python prep/view_middle_finger.py --hoop 80 --record results/hoop-cad/loaded/replay.gif --check` and `uv run --no-project --with mujoco==3.17.0 python prep/measure_ball_travel.py --samples results/hoop-cad/loaded/samples.csv > results/hoop-cad/loaded/flight.json`. The fixed stroke retained the ball before motion in 1/1 trial and scored 0/1. Release at 1.091 s measured 0.377 m/s, already descending. Peak pre-obstacle speed was 1.199 m/s at 1.183 s. Pedestal and rim contacts preceded touchdown at 1.280 s, 70.63 mm horizontally from the first free sample. Raw pose checks are in results/hoop-cad/loaded/trial.json. Verified the 103-frame 640×440 replay, six contact-event edge cases, two synthetic camera measurements and lint on all three scripts. No hardware clip or real speed measurement has arrived.

Next action is to record the existing bench motion side-on with a ruler in plane, write down capture FPS, first-touch distance and any contact. From the workspace root run `/usr/bin/python3 prep/measure_bench_clip.py trial-01.mp4 --capture-fps 240 --scale-mm 100 --output results/bench/trial-01.json`, substituting the actual FPS and reference length. Repeat for further clips and use the summary command in README.md. Reserve a separate trial for checking agreement after calibration.

## Bench-range calibration on the local MuJoCo viewer

The team confirmed the tape measured horizontally from below release to first floor touch. Saved the three supplied duration/distance pairs and command metadata in prep/bench_range_world.json. Individual repeat readings were unavailable. Implemented an empirical release in the existing GUI for the three bench settings. Used the prior model's bent-to-vertical joint geometry, assumed release within 3° of upright and a 35 mm rise after release. The calibration lane gives the free ball only floor collisions after release and parks the hoop off to the side. No Pi commands were sent.

From the repo root, ran `uv run --no-project --with mujoco==3.17.0 python prep/view_middle_finger.py --delay-factor 0.15 --check` for each supplied delay. The 0, 0.15 and 0.30 s settings landed at 41.4188, 36.9277 and 13.7739 cm. All three passed the 2 mm tolerance and each was within 1 mm. Three reset checks reproduced the same results. Release positions, first-contact positions and distance errors are in results/hoop-cad/range-fit/delay-{0,0.15,0.3}.json. The original contact-mode check matched the saved loaded/trial.json exactly. Ruff passed. Rendered results/hoop-cad/range-fit/replay.gif with --delay-factor 0 --record using EGL and Pillow. GUI service alloy-bench-range-viewer launched at 0.15 s. Next demo action: focus the viewer and press 1, 2, 3 to replay the respective measurements. For independent validation, collect another existing-setting trial and compare its distance and early flight frames against the saved fit.

## Smooth exit through the bucket opening

The earlier range replay pinned the ball to the seat until near upright and assigned a new velocity in one step. Updated the local MuJoCo range mode to read the current bucket pose, carry the ball through the moving CAD opening and match free-flight velocity at the lip. The 40 ms transition and start orientation are replay assumptions. The three measured ranges are the calibration targets. The GUI uses the same step function as the headless run.

From the workspace root, ran `uv run --no-project --with mujoco==3.17.0 python prep/view_middle_finger.py --delay-factor 0.15 --check` for 0, 0.15 and 0.30 s. All 3/3 cleared the cup walls at every 1 ms sample from the start of exit to first floor touch. All 3/3 landed within 1 mm of the bench measurements (41.403, 37.014, 13.795 cm). The velocity-vector changes across the release step were 0.0225, 0.0144 and 0.0045 m/s. Raw checks are in results/hoop-cad/range-fit/delay-{0,0.15,0.3}.json. The original contact-mode check matched its previous JSON. Ruff passed. Regenerated results/hoop-cad/range-fit/replay.gif at 10 ms simulation-frame spacing and restarted alloy-bench-range-viewer. Next action is to watch the revised exit with keys 1–3 or compare it with a side-on hardware clip.

## Pi source pulled and passive scan verification started

From the workspace root, `git pull --ff-only origin main` advanced de3eacd to 953a768 (physical stuff). The new files are rpi/lidar.py and rpi/servos.py. Inspected both without opening a serial port or driving GPIO. The original scanner prints at most one range every 0.2 s. The GPIO script drives both channels together. The team reports ±45° physical base travel. The repository has no independent base-axis mapping. The three range measurements use first floor touch as their endpoint.

The independent CAD fixtures ran with centered, raised, occluded, blind-zone and cylindrical-decoy geometries. Results are in results/scan-visibility/independent-fixtures.json. In the centered fixture the scanner was 200 mm from the ring centre and the near rim returned at 155 mm. The decoy also produced a matching arc. Next action is to fit the scan-level visibility check using development scenes and compare its held-out predictions against independent simulation raycasts.

## Parallel scan benchmark, hardware-format correction and independent retest

Workspace root, upstream 953a768. Ran `OPENBLAS_NUM_THREADS=1 uv run --no-project --with mujoco==3.17.0 python prep/scan_visibility.py --per-split 1024 --workers 8`. 2,048 distinct placements produced 4,096 scans with 0 and 150 mm assumed blind zones. The 64-case pilot reproduced across worker counts. Ran `python3 prep/train_rim_visibility.py fit results/scan-visibility/bench-cases.jsonl results/scan-visibility`. On the 2,048 held-out scans the fitted ideal-data feature had 81.93% balanced accuracy. Simply quantizing to the Pi decoder's 0.25 mm units reduced it to 53.15%. Refit using rounded development ranges only. The independent agent froze a fresh split and ran `uv run --no-project --with mujoco==3.17.0 python prep/verify_scan_visibility.py --fresh generate` followed by the same command with `--fresh score`. On 1,280 paired scans across 640 new placements, original/revised balanced accuracies were 54.14%/76.71%. Revised confusion totals TP 257, TN 653, FP 332, FN 38. This measures passive scan evidence, with no actuator outputs or hoop-make claims. World heights, clutter and blind zones are simulation assumptions. No real scans were supplied.

Independent checks passed 5/5 known fixtures and reproduced 4,320 rays in 12 held-out scenes within 0.001 mm. The 90 mm cylinder fixture fooled the existing arc heuristic. The passive Pi recorder passed 8/8 synthetic serial and CLI checks. New source remains local. Raw outputs are in results/scan-visibility/bench-cases.jsonl, detector-predictions.jsonl, independent-verification.json, fresh-cases.jsonl, fresh-predictions.jsonl, fresh-summary.json and pi-capture-synthetic.log. Next action is to copy updated rpi/lidar.py to the Pi and run `python3 rpi/lidar.py --capture hoop-present.jsonl --revolutions 10`, then repeat with the hoop removed and a new filename. Replay both on the laptop with the README command.

## Antioch parallel workloads and local replay pending

Verified the signed-in Alloy Robotics Hackathon organization has one simultaneous session. Submitted 27 independent fixed-preset flight lanes in one Isaac world (run a9a94cbd8be542e299b4fc23369008d2) and four lidar shards (invocation 15241746759645669e8e6b35aba6d5a8). Each shard requests an 11,520-ray CUDA batch and independent PhysX references. The flight uses the three existing bench ranges, model-derived release heights and nine nearby heights per preset. Commands from starter: uv run --locked antioch scenario run bench_flight_batch --paths sim/bench_flight_batch.py --no-stream --detach and four parameter rows for the scan_batch scenario. Exact IDs and code revisions are in results/antioch-flight/submit.json and results/antioch-scan/submit.json. Invocations are already submitted. Next command to resume downloads from the workspace root: python3 prep/collect_antioch_batch.py results/antioch-flight/submit.json and the same for results/antioch-scan/submit.json. Cloud is provisioning. The local archived scan preview is distinct from this submission.

## First Antioch flight replay and independent scan results

Run a9a94cbd8be542e299b4fc23369008d2 passed on Antioch. All 27 lanes produced 121 recorded 3-D samples. After artifact SHA verification, the local MuJoCo viewer was started with `uv run --no-project --with mujoco==3.17.0 python prep/view_antioch_flights.py results/antioch-flight/a9a94cbd8be542e299b4fc23369008d2/flight_batch.json`. The independent position check verified all 3,267 samples. No ball centre crossed below one radius; solver contacts kept the centre at or just above the geometric floor. The archived positions alone therefore do not report first-contact range. Direct PhysX contact reports were enabled and the same fixed ensemble was resubmitted under run bbf87b97d10d43a488d413a258bc50c1. Next action is to verify its contact records with prep/verify_antioch_flights.py. The first two downloaded lidar shards passed. A submitted shard alone spans 11,520 simultaneous CUDA queries checked against PhysX. Raw artifacts are in results/antioch-{flight,scan,contact}/<run ID>/.

## Live online hand and Raspberry Pi ring evidence

The cloud scan suite finished 4/4 and independent verification reproduced 46,080 GPU and PhysX ranges on 128 viewpoints. Report in results/antioch-scan/independent-verification.json. The contact-instrumented cloud repeat passed all 27 lanes. Corrected collection to wait until completed rather than the artifact-finalization phase; the verifier uses the actual ground collider and near-event change in vertical velocity. It verified 27/27 actor contacts. These are speculative PhysX contact reports, ahead of literal crossing of the mathematical floor. Raw in results/antioch-contact/bbf87b97d10d43a488d413a258bc50c1 and results/antioch-contact/verification.json.

From starter/, submitted mounted_hand_stream with --stream --set view_seconds=600 --timeout 15m --detach. Online hand run b1336625e90a41709f233cffae3a3235 used session ses-3BF5HNJC1H68ZG17DMVFMXFMGF; livestream flag and viewport_ready heartbeat verified. Native Isaac streamed rendering of 42 geometries, 103 recorded pose frames at 50 Hz and 0.5× playback. The hand motion through release is locally generated, and the nominal ball trajectory after release was returned by Antioch. Receipt and logs in results/online-hand/. Mission Control opened in Chrome. A server log reported one WebRTC handshake failure; browser frame receipt is unverified. The Isaac viewport remains active. Direct session URL is in the response.

Built the read-only Pi observer with python3 prep/package_ring_watch.py. rpi/ring_watch.py and results/pi-download/ring_watch.pyz use complete real serial turns and the fitted scan-only model. Tested the two-turn synthetic serial protocol and eight capture checks. Downloaded the packaged file over the laptop Wi-Fi interface and compared bytes; its offline run produced all three expected statuses on a ring, a negative and an empty scan. Only the bundle is in the directory served on 172.20.86.81:8877 by alloy-pi-ring-download. No live physical scan was supplied. Next action on the Pi is curl -fSLo ring_watch.pyz http://172.20.86.81:8877/ring_watch.pyz and /usr/bin/python3 ring_watch.pyz --port /dev/ttyAMA0 --revolutions 10.

Follow-up stream check: the Isaac engine logged a successful WebRTC client connection at 06:40:06 UTC, after the earlier handshake error. Stream and media sockets were open. This confirms a client connection at the server; decoded browser video was not independently observed.

## Revised bench ranges and deterministic Pi observation

The team replaced the three release-to-first-floor distances with 52, 49 and 29 cm for the existing 0, 0.15 and 0.30 s delays. Wrote prep/bench_range_world.json, regenerated starter/sim/bench_flight_inputs.json from the measured targets and checked local release poses, leaving earlier cloud artifacts intact. All three runs of `uv run --no-project --with mujoco==3.17.0 python prep/view_middle_finger.py --delay-factor SETTING --check` passed the 2 mm distance and clean-exit checks. Results in results/bench-range-v2/delay-*.json. Submitted Antioch bench batch 2228b6d49e0d4604b68a73761554b48a. The separate Pi reviewer verified the actual lidar and servo scripts without hardware and documented both in rpi/README.md.

Rebuilt the Pi bundle with the new calibration under --bench-presets and an optional --confirm-turns 3 consistency check on scan-level ring evidence. Re-fetched the zipapp via Wi-Fi and checked all nine synthetic transitions including lack of returns, an interruption, a sustained positive and a sustained negative. Raw checks in results/bench-range-v2/pi-consensus-check.jsonl. No live-target-to-actuator control added. Next command: python3 prep/collect_antioch_batch.py results/bench-range-v2/flight/submit.json, verify the artifact, then stream the mounted hand with the updated cloud paths.

## GitHub handoff on push-current-work

The requested random-hoop turn-and-throw behavior is absent from this snapshot. The project includes the mounted-hand replay, passive Pi observer, three revised fixed-preset measurements and their checked simulation results. No Pi hardware was contacted or driven. Publish on the existing push-current-work branch and verify its remote commit against HEAD.

## Randomized goal-drop, turn and shot demo

Generated three screen-recordable virtual scenes with seed 3345644082. The hoop is placed at a descending point on one of the three recorded fixed-preset Antioch flights, the scene is rotated to a sampled yaw in each of three sectors, and only the mounted arm turns after the goal settles. This is a staged replay for the hackathon, independent of real lidar, GPIO and reinforcement learning. The step sequence and resulting world poses are in starter/sim/assets/goal_show.npz. Input flight run 2228b6d49e0d4604b68a73761554b48a.

From repo root, ran `uv run --no-project --with mujoco==3.17.0 python prep/export_mounted_stream.py results/bench-range-v2/flight/2228b6d49e0d4604b68a73761554b48a/flight_batch.json /tmp/alloy-goal-source.npz --all-presets` then `python3 prep/build_goal_show.py /tmp/alloy-goal-source.npz starter/sim/assets/goal_show.npz --seed 3345644082` (the results copy was verified byte-for-byte). Exported 712 frames at 50 Hz. Independently checked 33/33 conditions including drop before turn before release, stationary pivot, and full sphere/rim clearance. Actual yaw −32.577°, +33.814°, +12.274°. Minimum full-sphere clearance 1.494 mm. Hash and per-shot evidence in results/goal-demo/check.json. MP4 from the identical pose archive is in results/goal-demo/demo.mp4. Next action is to confirm viewport_ready in Antioch, open the live session and preserve the on-screen recording.

The final H.264 MP4 is 1280×720, 30 fps, 428 decoded frames, 14.267 s. Opened fullscreen on the laptop in looping service alloy-random-goal-video. Antioch run 63d5a836ce60410f9524ac3a49f05d8e started the same sequence in session ses-3XRAKXTMJB8W8YGW0XGTKSTBAA. Verified livestream=true and viewport_ready=true after Isaac rendered the first frame; the heartbeat reports three shots, 44 geoms and 712 world frames at 50 Hz. See results/goal-demo/online.json. Next demo action is to screen-record one loop, or use the checked-in MP4 directly.

## Ten-position recording loop, 18:09 Sydney

From the repository root, ran `python3 prep/build_goal_show.py /tmp/alloy-goal-source.npz results/goal-demo/show.npz --seed 3404693184` (seed saved for reproduction) and copied the archive to `starter/sim/assets/goal_show.npz`. The previous three-shot loop used one spot per archived trajectory. The updated loop samples ten angular sectors, alternates sides, and starts the first drop at the previous cycle’s final arm bearing. The three source flights repeat across the ten placements. Generated 2,382 frames spanning 47.64 s. Raw manifest in `results/goal-demo/build.json`. Next action is to verify every crossing, publish the movie, and confirm the live Antioch viewport loaded all ten shots.

The independent CAD pose audit passed 120/120 shot checks. All ten positions were distinct, with a closest pair of 58.73 mm. The entire 40 mm ball cleared the aperture on ten descending passages, with a minimum modeled clearance of 1.49 mm. The maximum absolute base yaw was 40.53°. The final 1280×720 MP4 is 1,430 frames at 30 fps (47.67 s) and the fullscreen loop is active on the laptop.

Antioch run `3ba267d2f5df4ea9ba9974523d327caf` superseded the three-shot stream in session `ses-3XRAKXTMJB8W8YGW0XGTKSTBAA`. Server confirmed livestream, viewport ready, ten shots, 2,382 frames and 1× playback. Receipt in `results/goal-demo/online.json`. Audience browser reception was not independently observed. Next action is to screen-record the fullscreen loop or use the MP4 directly. To restart the online loop from the repository root, run `(cd starter && uv run --locked antioch scenario run goal_show --stream --set view_seconds=600 --timeout 15m --detach)`.
