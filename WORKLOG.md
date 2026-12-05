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
