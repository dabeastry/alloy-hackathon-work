# Experiment coordinator

A person brings a problem, available people and equipment, and an observable pass condition. The coordinator issues one work order at a time, records the evidence and produces a handoff report. There are two execution paths. A new idea becomes a reviewed benchtop protocol. A supported experiment can also dispatch simulator jobs.

## Run on the team laptop

From the repo root:

```bash
python3 -m coordinator.server --codex --antioch
```

Open http://127.0.0.1:8765. The web service itself uses Python’s standard library. The optional flags use the signed-in Codex CLI and the installed Antioch CLI in starter/.venv. The server submits tabletop simulation jobs under the authorized hackathon organization. Without flags, the operator can still use the recorded-evidence workflow and the local ball model.

The service binds to the laptop by default. For a phone demo on a trusted team hotspot, start it with `--host 0.0.0.0`, open the laptop’s hotspot IP on the phone, and share the run link. This prototype uses possession of the run URL to edit a run. Anyone able to reach the service can start experiments. Keep only de-identified bench information in it. SQLite stores progress in ~/.local/share/alloy-coordinator/runs.sqlite3; use --db for a different file. Keep one server per database.

## Start from a build idea

Use the default build-plan option for a new hand, hoop or mechanism. Describe your people, equipment and the first observable test. With Codex enabled, review the proposed tasks and approve the first one. Each owner records what happened. If you opened an older run that asks for bucket measurements, choose **Help me plan the build** to keep your goal and run history. The bucket simulation checks retention in a container. A hoop pass needs its own evidence.

## Try the surgeon persona

1. Type “Help my trainees spot an item missing from a mock instrument tray.” Choose guided setup. Use training props.
2. Enter “Trainee, bench technician, four labelled wooden blocks, reference photo and timer.” Set the acceptance criterion to “Correctly identify the missing block in two staged trials, each in under 30 seconds.”
3. With --codex, the background worker drafts three work orders. Inspect the owners, instructions and evidence required. Approve the draft to issue its first card. Alternatively, continue the specialist handoff while the draft is pending.
4. Enter the actual observation or a clip reference after each card. A failed or blocked check triggers one revised proposal based on the recorded evidence. The reviewer approves the revision. If the checks still fail, the report records the unresolved outcome.
5. Download the Markdown report and the MCAP mission. A new domain starts with a feasibility protocol; executing a new physical simulation requires registering an adapter for that task. This workflow supports mock-ups and bench evaluation. Clinical use requires independent domain validation.

## Run the ball experiment

Choose the measured bucket workflow and type “Get a soft ball into a bucket.” Enter the actual usable half-width and at least three signed rim-crossing measurements for each of two existing, operator-tested settings. Describe what A and B mean. The local model replays the measured distribution and selects a setting by estimated rim alignment. The current operator gets a bench card. Record two-second retention, signed offset or “unknown”, and a clip or operator observation.

A measured miss updates the estimated bias and chooses the next card. A confirmed hold or a three-verification-attempt limit concludes the run. Compare frozen candidates in a separate matched trial block to establish reliability. The operator supplies hardware and camera observations in this version.

With --antioch, each in-domain model revision queues an Isaac Sim check of **one median offset**, independent of the operator card. The cloud scenario uses a square bin, a rigid sphere and a vertical drop from just above the rim. It tests conditional retention after rim crossing. It does not reproduce the hand release, ball flight, spin, cup compliance, or the whole distribution. Each job uses a stable invocation ID and saves its remote run ID and result. Inspect the finished run report for all model revisions. To inspect the cloud scenario directly:

```bash
cd starter
uv run --locked antioch scenario collect bucket_retention
uv run --locked antioch scenario run bucket_retention --set offset_cm=0 --set clearance_cm=6 --no-stream
```

## How to extend the framework

| Component | Where it runs | What to change |
| --- | --- | --- |
| Operator console | coordinator/index.html | Show human instructions, assignee, evidence and model draft. The same URL resumes on another screen. |
| Experiment state and recipes | coordinator/experiment.py | Define supported inputs, calibration, evidence fields, next action, and a terminal pass/fail/handoff. Keep these rules measurable and versioned. |
| Server and background workers | coordinator/server.py | Persist cards and jobs atomically; reject stale submissions. Codex returns proposed work orders as data. Only registered Python adapters can dispatch jobs. |
| Cloud simulation | starter/sim/bucket_retention.py | Add a new measured scenario for a new task. Record assumptions, units and run IDs. |
| Evidence | coordinator/mission.py | Download a timestamped MCAP file with operator, model and simulator provenance. Upload it via Alloy Missions and inspect the signals. [Alloy upload guide](https://docs.usealloy.ai/docs/agent-platform/getting-started) |

For the live team build, ig_zeus owns orchestration; Louie_O replaces the retention proxy with the measured release model; Pixlemon supplies camera-derived observations; Sithula owns the hand command adapter and operator control; Zartarius verifies an exported mission in Alloy; dabeastry supplies numbered physical trials and independent video evidence. The generic planner’s suggested simulation is a proposed work order until a corresponding adapter exists. A failed trial and its evidence stay in the handoff.

**AI tools used for this component:** Codex implemented and reviewed the prototype. The optional runtime planner uses Codex CLI. The checked-in code requires no Gemini or Ollama service.
