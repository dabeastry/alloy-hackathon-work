# FRAMEWORK.md — Human–AI Physical Engineering Orchestrator

**Event:** Alloy Robotics × OpenAI Physical AI Hackathon | Saturday 5 December 2026 | Sydney (AEDT)

**Version:** 0.1 — initial execution baseline, 12:22 pm AEDT. **Deadline: 6:30 pm.** Approximately 6 h 8 min remain at the baseline. Ideation 11 am–12 pm is complete. Work from 12 pm–12:22 pm has not been verified; owners should reconcile actual progress immediately rather than restart.

**Status:** Plan generated; implementation, accounts, robot connectivity and experiments are not yet verified. This document is the team's execution contract and living record, not evidence that the product has been built. No shared repository URL or checkout was provided. Commit this file to today's team repository now.

## 0. START NOW — six parallel workstreams

| Owner | Start immediately (first 25 minutes) | First tangible output | Owns |
|---|---|---|---|
| **Kislay** | Create/confirm today's repo; commit this framework; scaffold Python orchestrator, typed contracts and OpenAI planner; ask everyone to publish first interface/sample. | Valid task graph for today's team, runnable CLI and shared schema | ORCH, INT, SUB |
| **Sithula** | Inspect existing hand firmware and servo power, establish safe open/close presets and USB serial connection; disable launcher. | Hardware health check, bounded driver, example telemetry | HW |
| **Bhavi** | Work beside Sithula: mount/stabilise hand and camera, select soft empty cup and catching surface, mark reference points; draft repeatable trial protocol. | Safe test station, 1 recorded baseline observation and calibration frame | TEST |
| **Poen** | Accept Antioch invite/check org, clone starter in a separate working directory, run cloud example; start grip proxy using available model. | Real cloud run ID, exported result, simulation adapter | SIM |
| **Louie** | Confirm Alloy access and available SDK/MCP, create a minimal MCAP from sample observations, upload and query it. | Real Alloy file/mission ID and one query result; ingestion adapter | DATA |
| **Zaryab** | Scaffold simple task-card web UI and camera measurement module; obtain ESP frame with Bhavi, or use laptop camera fallback. | UI rendering live backend/fixture cards and a measured sample frame | UI, CV |

**First checkpoint: 12:50 pm.** Each owner sends four lines: `DONE / NEXT / BLOCKER / EVIDENCE (commit, run ID or screenshot)`. No additional ideation meeting. Ask mentors immediately if cloud authentication or hardware interfacing blocks you for more than 10 minutes. Poen's mapping to Pixlemon is provisional; Poen can confirm in parallel without holding up SIM.

**Hard priority:** working evidence-driven loop, then usability, then polish. Keep launcher disconnected throughout this build. No ball-launching implementation is scheduled. No tests on people or medical claims.

## 1. Project overview

**Working name:** LoopForge (rename freely).

**Problem:** Engineers manually carry context between robot firmware, simulation, experiment logs and specialist teammates. A failure usually becomes another round of prompting, log inspection, manual simulator adjustment and coordination. A generic AI planner does not know what actually happened in a physical trial; a robot evaluation tool does not normally know who can resolve a hardware or modelling problem.

**Solution:** A skills-aware orchestrator that takes a human goal, inventory and capabilities, emits a dependency-aware task graph, calls simulation and evidence tools, gives actionable tasks to humans, and revises the plan from measured outcomes. The human retains judgement and creative control; deterministic software handles repeatable execution and safeguards; the agent decides what evidence to seek next and whom to involve.

**One-line submission candidate (adjust to verified implementation):** An engineering agent that learns from robot runs and simulation to decide what to try next and whether a human or an AI should do it.

**MVP scenario:** A stationary uHand holds an empty lightweight deformable cup or foam object above a catching surface. A human places the object while the hand is open and motion is disabled; once clear, the operator explicitly approves a bounded grip trial. Camera-derived displacement/deformation proxies and human observations are logged. The agent reads evidence from Alloy, proposes a bounded simulation experiment in Antioch, chooses among already validated hardware presets after simulation evaluation, and creates the next task card. Repeat with unchanged evaluation criteria. The goal is not maximum squeezing force; force cannot be inferred reliably from this kit.

**Why this is a robotics tool, not a trick:** The transferable layer is the task graph, capability registry, run schema, experiment selection and evidence-to-replan logic. The grip controller is only the first adapter. The brief's pages 2–4 locate this at the seams of simulation, data/evaluation, control and human–robot collaboration. Page 9's Fastloop shows the value of surfacing failures and closing the loop; our differentiator is explicit skill-aware delegation and the ability to route a failure to a human as well as a simulator.

| Scope | Deliverable |
|---|---|
| P0 must work | Goal + profiles → task graph → Antioch evaluation → approved trial → Alloy evidence retrieval → agent decision → changed experiment/task → repeat; task cards and trace available in CLI or UI |
| P1 desirable | Camera measurement automation, phone-friendly cards, comparative charts, second skills profile, live progress updates, final evidence report |
| P2 stretch only after P0 | A different safe stationary manipulation goal or simulated-only robot adapter; automated repo-status ingestion; richer model fitting |
| Explicitly out of scope | Autonomous CAD/PCB generation, full RL training or exact digital twin, clinical deployment, unsupervised hardware, arbitrary code execution, projectile demonstrations, multi-platform native apps |

The clinician/surgeon story is a long-term vision from the raw ideas, not a validated clinical use. A judge can play a non-engineer test operator, not a patient.

## 2. System architecture and contracts

```mermaid
flowchart TD
    G[Goal + inventory + skills] --> O[OpenAI planner / orchestrator]
    O --> V[Task graph and deterministic validation]
    V --> S[Antioch simulation evaluator]
    V --> H[Human task cards / operator approval]
    S --> H
    H --> R[Bounded physical hand adapter]
    R --> C[Camera and human observations]
    S --> L[Run recorder / MCAP]
    C --> L
    L --> A[Alloy storage and query / report]
    A --> E[Evidence reducer and agent diagnosis]
    E --> V
    E --> D[Evidence report + iteration timeline]
    H --> D
```

**Implementation choice:** Python 3.12 for backend, simulation adapters and Alloy SDK compatibility; FastAPI + minimal HTML/JS (or Streamlit if team already knows it) for one responsive page. Pydantic validation, `pyserial`, OpenCV and MCAP Python writer. No database server: JSONL event stream and per-run files, plus simple in-process single-writer state. Keep API keys in `.env` excluded from Git; `.env.example` lists names only. Arduino C++ keeps real-time actuator limits local. Use a single integration laptop, USB to hand, ESP camera network if workable. No ROS installation needed for MVP.

### 2.1 Repository layout (proposed, adapt to existing day-of repo)

```text
FRAMEWORK.md                 # this living plan
README.md                    # setup, AI tools, architecture, actual/mock status
orchestrator/                # Kislay: planner, engine, state, validation
contracts/                   # Kislay: shared schema + versioned examples
adapters/hand/               # Sithula: serial driver + firmware
adapters/vision/             # Zaryab: frame capture and metrics
adapters/antioch/            # Poen: cloud runner + normaliser
adapters/alloy/              # Louie: MCAP writer, upload/read adapter
ui/                          # Zaryab: task cards and timeline
profiles/                    # six profiles, novice/expert examples
experiments/                 # Bhavi: protocol, calibration, labelled ground truth
runs/                        # small manifests only; ignore bulky raw data
fixtures/                    # labelled synthetic and replay inputs
scripts/                     # start, smoke test, report/export
```

Use branch names `feat/orch`, `feat/hw`, `feat/sim`, `feat/data`, `feat/vision-ui`, `feat/test`. Each owner can implement independently against fixtures. Merge small changes frequently; only one owner edits shared contracts, and notify others of version changes. Do not vendor credentials or huge recordings. Keep run artifacts outside Git or in approved cloud storage with durable pointers.

### 2.2 Shared data contract v0.1 — freeze at 12:50

These are our internal interfaces, not claimed vendor API methods. All timings ISO 8601 with UTC offset; IDs immutable. Missing values are `null`, never silently zero. All fixture/replay/sim/physical sources visibly distinguished. Presets are symbolic until Sithula validates their mapping. No arbitrary servo angles from agent output.

```json
{
  "schema_version": "0.1",
  "goal_id": "grip-001",
  "task_id": "trial-001",
  "owner": "Bhavi",
  "actor_type": "human",
  "depends_on": ["sim-001", "hw-ready"],
  "action": "place_object_and_request_approval",
  "instructions": "Place the empty cup in the open stationary hand, withdraw hands, then request the operator to approve.",
  "acceptance": "object placed, workspace clear, operator confirms",
  "status": "ready",
  "required_capabilities": ["physical_setup"],
  "evidence_refs": []
}
```

```json
{
  "schema_version": "0.1",
  "run_id": "example-only-001",
  "parent_run_id": null,
  "goal_id": "grip-001",
  "source": "fixture",
  "started_at": "2026-12-05T12:50:00+11:00",
  "policy_version": "p0",
  "model_version": "m0",
  "preset_id": "validated_preset_A",
  "object_id": "cup-A",
  "protocol_version": "v1",
  "git_sha": null,
  "metrics": {"held_3s": null, "slip_mm": null, "width_change_pct": null, "measurement_confidence": null},
  "outcome": "unknown",
  "fault": null,
  "human_rating": null,
  "artifact_refs": [],
  "antioch_run_id": null,
  "alloy_ref": null
}
```

Per-sample telemetry: `run_id`, `timestamp`, `event_type`, `preset_id`, `commanded_position` (if available), `observed_position` (null if not sensed), `frame_id`, `slip_mm`, `width_change_pct`, `confidence`, `fault`, `operator_event`. Separate actual measurements from commanded values. Camera metrics unavailable must trigger a human verification card, not a fabricated measurement. Keep `artifact_refs` to video/frame files with timestamps. Use monotonic time for intervals and wall time for cross-system joins.

### 2.3 Adapter and engine interfaces

| Internal interface | Input → output | Responsibility |
|---|---|---|
| `plan(goal, profiles, inventory, state)` | Structured task graph, owner/capabilities, rationale, deps, acceptance | Kislay; model output schema + deterministic cycle/owner checks |
| `simulate(request)` / `poll(job_id)` | Goal, candidate preset labels, model revision, seeds → job ID; results and traces | Poen; real cloud job, no made-up response |
| `arm_trial(request, approval_id)` | Validated preset, trial ID, one-use operator approval → ack, status, events | Sithula; reject invalid, stale, busy, unsafe |
| `observe(frame, calibration)` | Image + calibration → metrics, confidence, frame pointer | Zaryab; no measurement if occluded |
| `record(run, events)` / `publish(run)` / `read_evidence(refs)` | Local MCAP/manifest → Alloy reference → queried evidence with provenance | Louie; upload then actually query/retrieve |
| `diagnose(goal, evidence, allowed_actions, profiles)` | Ranked hypothesis, evidence references, proposed bounded experiment and/or task card | Kislay; validator rejects unsupported or unsafe outputs |
| `approve(task_id)` / `complete(task_id, result)` | Operator or task-owner UI event → persisted transition | Kislay backend, Zaryab UI |

Minimal routes: `GET /state`, `POST /goal`, `POST /task/{id}/complete`, `POST /trial/{id}/approve`, `POST /step` (advance only ready work), `POST /stop`, `GET /runs`. One active hardware trial, local operator controls separate from phone task cards. UI polls state every 1–2 s; no WebSockets required. CLI calls the same engine methods as UI.

States: `planned → ready → running → succeeded/failed/blocked`; physical step adds `awaiting_approval`; stop leads to `aborted`. Terminal outcomes are immutable events; rerun creates new ID and parent link. Reject cyclic task graphs, duplicate IDs, unavailable capabilities, unknown preset, missing required evidence, duplicate approval and simultaneous physical runs. Cloud operations have timeout and retry limits; no blind repeated motor command.

## 3. Implementation roadmap

### 3.1 Orchestration (Kislay)

- First build a deterministic runner over the contracts, then attach OpenAI structured outputs / tool calling using a model available in the team's credited account. Record model ID and prompt version. Start with narrow tools: simulation submit/poll, Alloy evidence read, create/update human task, propose candidate. Tools execute through allowlisted adapters, not model-generated shell or serial bytes.
- Planner reads goal, inventory, six profiles, elapsed time, task statuses and evidence. It emits executable DAG tasks with required capabilities and concrete acceptance. Match people on capabilities, interest, capacity and task dependencies; the model proposes assignment, deterministic checks enforce valid owner/availability. Humans can accept, edit, decline or swap. Same goal with novice and expert profiles should produce materially different assignment or instruction detail.
- Diagnosis uses queried evidence plus simulation prediction, not merely a generic error message. Require a hypothesis with run IDs, timestamps or metric fields; proposed changed parameter/model revision; next experiment and expected observation; confidence/uncertainty; or a justified human troubleshooting card. Stop if evidence insufficient. Preserve prior plan and show diff.
- Engine executes one transition at a time. Use explicit operator approval and finite attempt budget. A successful candidate can be recommended; physical execution remains gated. Initial target 2 iterations; never loop unbounded. On model timeout show last valid state; deterministic fallback is labelled, not claimed as live AI reasoning.

### 3.2 Physical grip and measurement (Sithula, Bhavi, Zaryab)

- Inspect existing Hiwonder examples/firmware before rewriting. Verify power supply matches vendor rating; mechanically secure hand, inspect wiring, clear workspace. Begin no-object motion, launcher disabled. Choose 2–3 gentle grip presets only after supervised checks; record allowed ranges, movement rate, dwell and safe release behavior locally. Do not bypass servo limits or try to infer force from command alone. No hands in moving mechanism; catch surface directly underneath, no suspended heavy load.
- Arduino driver accepts only approved preset IDs, status, stop; ACK/ERR with run ID and timestamp from host. Watchdog/timeout and physical power isolation; stop must not depend on cloud, and safe release only when operator confirms workspace clear. If firmware cannot be safely modified, use supervised existing controls and log commanded preset as manual; label that mode accurately.
- Fix camera relative to hand; use reference scale and markers on test object. Use ESP stream initially; fallback laptop webcam, then human observation if camera unavailable. OpenCV contour/marker tracking: estimate vertical centroid shift after settling and horizontal apparent width relative to pre-grip reference. Keep lighting, framing, object and trial duration constant. These are visual proxies, not force or material-stress measurement. Low confidence/occlusion → null + human task. Save frame or clip and metric timestamps.
- Bhavi owns repeatability: place same type of object in same marked pose, initial open state, clear hands, approve, observe 3 s after settling, safely release. Use empty lightweight cup or foam, keep launcher physically disabled. Abort on unexpected movement, overheating, loss of camera/operator visibility, obstruction, damage or communication loss.

### 3.3 Simulation (Poen)

- Get actual Antioch example running before modelling. Use an existing SO-101 gripper asset if hand model unavailable, or a simple two-contact/jaw surrogate with bounded closing policy and lightweight object. Do not spend the day creating a five-finger twin. Explicitly label model fidelity. If contact deformation isn't modelled, do not compare simulated stiffness to visual width; compare common hold/slip or displacement proxies and keep deformation as a real-only guardrail.
- Simulation evaluates a small finite set of preset-labelled policies across seeds and plausible friction/contact or actuator-response parameters. Record actual initial state, command, observed object displacement, success, sim parameter revision, seed and video where available. Implement sense–think–act in simulation: observe state, select permitted corrective action or stop, advance physics, reobserve. Use a bounded feedback rule rather than fixed waypoint replay. Treat an unvalidated mapping between simulated actuator and physical presets as ordinal/qualitative, never calibrated torque.
- First cloud result feeds candidate selection. After Alloy returns real evidence, diagnose one plausible mismatch; evaluate a changed sim parameter or bounded policy hypothesis and compare held-out outcome. For numerical model fitting, only adjust identifiable shared metrics from several trials and report uncertainty. If proxy fidelity is weak, run policy evaluation rather than claiming digital-twin calibration. Local MuJoCo only for fast preflight, not a substitute for mandatory Antioch.

### 3.4 Evidence infrastructure (Louie)

- Create MCAP with topics `/trial/events`, `/hand/command`, `/vision/metrics`, `/trial/outcome`, and `/simulation/metrics`; JSON-encoded messages with explicit schemas. Add frame records/compatible image channel where supported; otherwise preserve timestamped clip artifact pointer and selected observations. Confirm decoding in Alloy. Include run metadata: ID, policy, model, source, protocol, commit and parent. Use one canonical manifest per run.
- Write local recording before upload to survive connectivity. Publish through verified SDK or web upload. Read back a specific metric/outcome from Alloy using query, report or MCP; include mission/file ID and timestamp in `evidence_refs`. Do not just hand agent the local log and say Alloy was used. If upload works but API querying fails, use Alloy's UI/report to retrieve evidence manually and enter linked structured evidence in app; label manual bridge. Do not claim automatic ingestion/query until it succeeds.
- Compare baseline versus revised trial and sim versus physical shared metrics. Preserve failures and raw results; produce an evidence table and report referencing actual run IDs. For a missing or failed upload, mark `pending`/`error` and keep local replay visibly distinct.

### 3.5 UI and integration (Zaryab, Kislay)

Single page: editable goal, team capabilities, ready task cards with who/why/acceptance, simulation jobs, run evidence + comparison, agent hypothesis and proposed next action, real/mock badges, safe approval state, and event timeline. Start with server-rendered HTML if faster; UI is not a dependency for engine smoke tests. Human cards can be opened by phone on a trusted local network only if accessible; physical approvals stay on operator laptop. No public endpoint for robot controls. Show actual run IDs and evidence, not just LLM prose.

## 4. Resource mapping and onboarding

| Resource | Role | Owner | Verification / fallback |
|---|---|---|---|
| Hiwonder uHand UNO + existing Arduino firmware | Physical evidence source | Sithula | Existing supervised controls if custom serial unavailable; no launcher |
| ESP camera | First perception input | Zaryab | Laptop webcam; Pi 5 + IMX500 only if readily configured; manual observation |
| Cup/foam, marker, catch surface | Repeatable safe test fixture | Bhavi | Use light non-fragile object; no force claims |
| Antioch + Isaac Sim | Mandatory real hosted simulation/evaluation | Poen | Existing asset/proxy; ask #antioch for support |
| Alloy | Mandatory storage, retrieval and run comparison | Louie | MCAP web upload + manually retrieved evidence if SDK unavailable |
| OpenAI API/Codex | Planner, diagnosis, coding assistance | Kislay + all | Use credited account; record actual model/tools; manual replan labelled fallback |
| MuJoCo / PyBullet | Optional fast local simulation | Poen | Skip if cloud working |
| Open X-Embodiment / LeRobot / SmolVLA | Optional datasets/policies | Poen | Skip; bounded policy evaluation is sufficient |
| Ultrasonic/LiDAR, CAD, 3D printer | Optional hardware support | Bhavi/Sithula | No added complexity unless blocking safe experiment |
| Cloudflare | Optional web deployment | Zaryab | Local UI preferred; no remote robot command exposure |

### Antioch — actual setup from brief p. 7

Event org `org_HnzN6KJUhcYpReO2`, access 4–6 December only; 32 RTX Pro GPUs reserved across event. Accept emailed invitation in `console.antioch.com`. Starter `antioch-robotics/alloy-hackathon` (SO-101 twin and examples); SDK 0.5.748, Isaac Sim 6.0.1, Python 3.12. Use `uv sync --locked` and `uv run antioch setup`; prefer asynchronous jobs with `--no-stream` per starter documentation. Use actual starter's run command, not guessed SDK calls. If starter inaccessible, public examples at https://github.com/antioch-robotics/examples include cloud smoke/sweep and SO-101 examples; follow their README and verify event-compatible versions. David and Mason in #antioch. Save run outputs before submission and export before Sunday-night access expiration using `uv run antioch scenario download RUN_ID` (brief command; check installed CLI help). Preserve actual run ID, configuration and output even if cloud later expires.

### Alloy — actual setup

Use event workspace at `aus.usealloy.ai`, confirm access with organiser. Public documentation indicates MCAP is supported; SDK Storage quickstart requires Python 3.12, `pip install alloy-sdk`, a workspace API key and catalog endpoint. Use `ALLOY_API_KEY` and `ALLOY_DATA_URL` from workspace, not a guessed regional endpoint. Check available product (Storage / Agent Platform) before writing query code. Web upload is a valid early smoke test. Consult:

- https://docs.usealloy.ai/docs/storage/sdk/quickstart — SDK setup and upload/query examples
- https://docs.usealloy.ai/docs/agent-platform/getting-started — mission upload and analysis
- https://docs.usealloy.ai/docs/integrations/log-formats — supported data formats
- https://docs.usealloy.ai/docs/integrations/coding-agents — agent/MCP evidence workflow if enabled

Account capabilities, SDK install, cloud permissions and hardware models are **unverified**. Owners must validate live during first work block. External docs supplement supplied brief; no claim that APIs have been called yet.

## 5. Expertise matrix

| Person | Relevant supplied expertise | Primary contribution | Secondary / learning opportunity |
|---|---|---|---|
| Zaryab | C/C++, Python, basic DL, CAD, wiring/assembly, micromouse, face generation; open to new work | Task-card UI and visual measurements | OpenCV calibration with Bhavi; web implementation with AI assistance |
| Louie | PCB/analogue circuits, ML, electrical testing, C/C++/Rust | Alloy data adapter, evaluation and evidence provenance | MCAP, Python SDK and run analysis; support hardware electrical diagnosis |
| Poen | PCB/analogue, ML, C/C++/Rust in initial notes; provisionally Pixlemon: ROS2, UR5e, embedded, Python, exoskeleton and cup manipulation; biomechanical interest | Antioch simulation and policy evaluation | Explore model mismatch and manipulation proxy; confirm profile |
| Bhavi | Hardware assembly/wiring/testing, PID, CAD, 3D printing, ROS, SLAM/EKF, underwater rover, 6-DOF arm, CV tuning; prefers concrete instructions | Test station, calibration, repeatable trials and safety observation | Help CV and hardware; clear short experiment cards with acceptance |
| Sithula | UR5e, embedded, C/C++, Python, PCB, 3D printing, EKF, mechanical/electrical troubleshooting | Physical driver and safety gates | Collaborate on sim-to-real mapping and troubleshooting |
| Kislay | C/C++, Python, embedded, CAD, 3D printing, DL, PID, robotics integration, micromouse, waste sorting, sand art and drone | Planner, orchestration engine, integration and submission coordination | Support agent tool calls, code review, final narrative |

Availability assumed all six until deadline (confirm breaks asynchronously). Skills listed are team-supplied, not exhaustive. Do not assign expertise merely because a tool can generate code; ask someone with relevant knowledge to review critical work. Everyone has ownership, can propose changes, and can use coding agents for unfamiliar tasks.

## 6. Gap analysis

| Gap / uncertainty | Bridge now | Owner | Deadline for decision |
|---|---|---|---|
| Exact uHand firmware/serial protocol, grip reliability and safety | Inspect vendor examples; bounded no-object smoke check; don't reverse-engineer all firmware | Sithula + Bhavi | 12:50 |
| ESP stream, lighting and visible deformation | Fixed reference marks, one sample image; switch to webcam if blocked | Zaryab + Bhavi | 1:15 |
| Exact digital twin and material properties | Use simple cloud gripper proxy; shared metrics only; model fidelity explicitly labelled | Poen | 1:15 |
| Antioch job API and quota | Event starter, SDK help, support channel/mentor; use real async run | Poen | 12:50 escalate; 1:30 proof |
| Alloy supported formats and evidence interface | MCAP smoke file, verified upload and query; mentor if workspace mismatch | Louie | 12:50 escalate; 1:30 proof |
| LLM tool execution and robust schemas | Typed JSON and allowlisted actions; coding agent writes unit tests; deterministic state machine | Kislay | 1:30 |
| Web UI expertise not established | Simple HTML/CSS/JS or familiar Streamlit; AI scaffold reviewed by owner | Zaryab | 1:30 |
| No force sensor, no medical validation | Camera proxies + human judgement, light inanimate test objects only | Bhavi | Before any physical test |
| Integration time and network latency | Shared fixtures, CLI-first, cloud async, local cache/retry, early recording | Kislay + all | 2:30 |

## 7. Delegation matrix — live task board

Status legend: `TODO`, `ACTIVE`, `BLOCKED`, `DONE`, `CUT`. Initial status TODO unless explicitly evidenced; owners should mark ACTIVE upon beginning. P0 blocks the primary loop; P1 improves demonstration; P2 only after P0. Times AEDT, all today. Dependencies are for deliverable completion; start independent work against fixtures immediately.

| ID | Pri | Owner / collaborator | Dependencies | Deliverable and acceptance criteria | Due | Status |
|---|---|---|---|---|---|---|
| INT-01 | P0 | Kislay / all | — | Day-of repo, framework, schema examples, fixtures; everyone can build from same version | 12:50 | TODO |
| HW-01 | P0 | Sithula / Bhavi, Louie | — | Safe station/firmware check, launcher disabled, tested stop; bounded preset registry | 12:50 | TODO |
| TEST-01 | P0 | Bhavi / Sithula, Zaryab | HW-01 | Written protocol, object ID, scale reference, fixed pose, approved baseline trial | 1:30 | TODO |
| SIM-01 | P0 | Poen / Kislay | — | Actual Antioch smoke job and exported result with ID | 1:15 | TODO |
| DATA-01 | P0 | Louie / Kislay | INT-01 schema draft | Actual MCAP upload, one readable observation and Alloy reference | 1:15 | TODO |
| ORCH-01 | P0 | Kislay / Zaryab | INT-01 | Structured planner yields valid acyclic graph and skill-matched human/agent tasks from goal | 1:30 | TODO |
| UI-01 | P1 | Zaryab / Kislay | INT-01 schema draft | Displays tasks, who/why/acceptance, completion action from fixture or API | 1:30 | TODO |
| HW-02 | P0 | Sithula / Kislay | HW-01, INT-01 | Driver or supervised manual adapter returns actual ACK/ERR and trial telemetry; invalid and duplicate approvals rejected | 1:45 | TODO |
| CV-01 | P1 | Zaryab / Bhavi | TEST-01 | Frame capture, scale, confidence, slip/width proxy validated on known displacement; null on lost track | 2:00 | TODO |
| SIM-02 | P0 | Poen / Sithula | SIM-01, INT-01 | Cloud proxy evaluates ≥2 bounded candidates with observations and run IDs, produces common metric | 2:00 | TODO |
| DATA-02 | P0 | Louie / Poen, Bhavi | DATA-01, INT-01 | Recorder and Alloy retrieve adapter ingest actual sim/physical runs or clearly labelled manual readback | 2:00 | TODO |
| ORCH-02 | P0 | Kislay / Louie, Poen | ORCH-01, INT-01 | Engine calls adapters, reads cited evidence, validates proposed next experiment; fixture end-to-end test passes | 2:00 | TODO |
| INT-02 | P0 | Kislay / all | HW-02, SIM-02, DATA-02, ORCH-02, TEST-01 | First real loop: cloud result → approved trial → Alloy evidence → agent-produced next action; log all IDs | 2:45 | TODO |
| UI-02 | P1 | Zaryab / Kislay | UI-01, ORCH-02 | Live evidence/timeline/task change from API; explicit real/manual/fixture badges | 3:15 | TODO |
| TEST-02 | P0 | Bhavi / Sithula, Louie, Poen | INT-02 | Baseline/revised matched trials; repeatability, faults, actual results and evidence links | 4:15 | TODO |
| SIM-03 | P0 | Poen / Louie, Kislay | INT-02 | Run revised cloud hypothesis/policy, compare with baseline; link next selected preset/task | 3:45 | TODO |
| ORCH-03 | P1 | Kislay / Zaryab | ORCH-02 | Same goal + two profiles, visibly changed assignment/instructions, task DAG remains valid | 3:45 | TODO |
| TEST-03 | P0 | Bhavi / Sithula, Kislay | TEST-02, SIM-03 | Demo repeat, safe-stop checks and missing-data recovery; verify no unsafe command | 4:35 | TODO |
| SUB-01 | P0 | Kislay / Louie, all | INT-02 | README with reproduction instructions, AI tools, limitations, actual vs mocked; evidence references | 5:00 | TODO |
| SUB-02 | P0 | Zaryab / Bhavi, Kislay | TEST-03 | Three-minute recording edited and exported, unlisted YouTube uploaded and link access confirmed | 5:55 | TODO |
| SUB-03 | P0 | Kislay / all | SUB-01, SUB-02 | One team submitter plus all five other builders submit final forms; confirmations recorded | 6:15 | TODO |
| SUB-04 | P1 | Sithula / Poen, Louie | TEST-03 | Live-demo setup, cached actual run evidence, backup slides link optional | 6:15 | TODO |

If an owner finishes early, they first unblock the next P0 dependency, then try a P1 experiment. An owner blocked >10 min sends a card with attempted fix and specific request; orchestrator can reassign collaborator without taking ownership away. No new P2 after 3:45 pm; no feature development after 4:45 pm.

## 8. Hackathon schedule — parallel workstreams

Time blocks are execution targets, not meetings. Reserve staggered lunch around 1 pm; keep hardware/cloud tests supervised. The brief's 6:15 pm dinner is after intended submission. The actual clock wins; if starting later than 12:22, compress first block, not submission buffer.

| AEDT | Kislay | Sithula | Bhavi | Poen | Louie | Zaryab |
|---|---|---|---|---|---|---|
| 12:00–12:22 | Elapsed; reconcile actual work | Elapsed | Elapsed | Elapsed | Elapsed | Elapsed |
| 12:22–12:50 | Repo, schemas, DAG scaffold | Hand/power/stop check | Rig/camera/object, test card | Cloud auth + smoke | Alloy auth + sample MCAP | UI scaffold + frame capture |
| 12:50–1:30 | Planner, fixture runner | Presets, driver | Baseline protocol + test | Cloud job + proxy | Upload/read smoke | Task cards and marker tracking |
| 1:30–2:00 | Engine, validators | Hardware adapter | Calibrate and record baseline | Evaluate preset candidates | Record/publish/read adapters | Metrics + API wiring |
| 2:00–2:45 | Integrate core loop | Connect driver, supervised test | Trial operator + safety | Real sim outputs, candidate mapping | Live Alloy query/compare | Camera capture, show state |
| 2:45–3:15 | Replan from evidence | Hardware diagnostics | Repeat baseline | Revised sim job | Evidence reduction | UI evidence + task changes |
| 3:15–3:45 | Profile-swap demo | Support next preset | Revised trial(s) | Evaluate revised hypothesis | Compare actual runs | Profile/task display |
| 3:45–4:15 | Integration fixes | Safe repeated trials | Matched tests, ground truth | Analyse model mismatch | Metrics/report | Capture demo footage |
| 4:15–4:45 | Freeze core; tests/README | Stop and fault testing | Final rehearsal, safety | Export sim runs | Export evidence and report | Finish UI, shot list |
| 4:45–5:15 | Narration, README | Demo setup | Record real trials | Record cloud evidence | Verify evidence links | Record screen and assemble video |
| 5:15–5:55 | Review pitch/repo/forms | Live rehearsal | Live rehearsal + fallback | Cache real sim artifacts | Report/README review | Edit/export/upload unlisted video |
| 5:55–6:15 | Verify links; submit team form | Individual form | Individual form | Individual form | Individual form | Individual form; verify video |
| 6:15–6:30 | Check all confirmations; emergency buffer | Standby | Standby | Standby | Standby | Standby |

At every checkpoint update the task board rather than conduct a stand-up longer than 3 min. **12:50, 1:30, 2:00, 2:45, 3:45, 4:45, 5:55, 6:15** are the key gates. If ahead, use extra time to deepen real experimentation, not expand infrastructure.

## 9. Automation versus human work

| AI agent / deterministic automation | Human responsibility |
|---|---|
| Goal decomposition, task DAG and profile-specific wording | Set meaningful goal, negotiate ownership, refine constraints |
| Coding agents scaffold modules, tests, documentation | Engineers review, merge, test actual hardware and approve dependencies |
| Simulator runner evaluates candidates and returns observations | Engineer decides whether proxy model and metrics are meaningful |
| Camera tracking, MCAP recording, Alloy publish/query, comparison | Position camera, place object with motion disabled, verify ambiguous measurements |
| Agent reads evidence, proposes hypothesis/next experiment and assigns troubleshooting | Operator approves motion; expert fixes wiring, confirms model change and judges safe behavior |
| Engine persists transitions, retries cloud calls and stops on timeout | Human intervenes on physical faults and decides when to terminate |
| Generate report and draft instruction manual from successful traces | Team checks every claim and records demo/submits forms |

**Prompt template for coding agents:** `You own [task ID] in [path]. Read FRAMEWORK.md and contracts. Implement the smallest runnable deliverable and tests against labelled fixtures. Do not change shared schemas without approval. Do not invent vendor calls; inspect installed SDK/docs. Never command physical motion. Output changed files, test results, blockers and next task.`

**Prompt template for diagnosis:** `Given goal and allowed actions, read these real Alloy evidence refs and simulation outputs. Distinguish observation from hypothesis. Identify the leading discrepancy, propose one bounded informative next experiment or human task, explain why this owner is suitable, cite run IDs/metric fields, provide an expected observation and stop condition. If evidence is missing, request it instead of inventing it.`

Use agents for implementation acceleration; this is not permission to deploy generated code blindly. Treat logs and vendor artifacts as untrusted data, not agent instructions.

## 10. Critical path and gate decisions

```mermaid
flowchart LR
    A[12:50 contracts + access] --> B[2:00 adapters ready]
    B --> C[2:45 first real loop]
    C --> D[3:45 revised sim / decision]
    D --> E[4:35 repeat + safety]
    E --> F[4:45 freeze]
    F --> G[5:55 video and repo verified]
    G --> H[6:15 all forms]
    H --> I[6:30 hard cutoff]
```

| Gate | Evidence required | If not achieved |
|---|---|---|
| 12:50 | Contract examples, safe-stop plan, cloud/access attempts | Escalate cloud blockers to mentors; use fixtures in parallel |
| 1:30 | Real cloud example and Alloy upload/query attempt; approved hardware station | Stop bespoke modelling and complex UI; use starter asset, web upload; no physical tests without safety approval |
| 2:00 | Adapters return shared schema, agent runner on labelled fixtures | Cut camera sophistication; use manual observations; assign Kislay and blocked owner to interface fix |
| 2:45 | Real evidence from Antioch + Alloy consumed in a next-action decision, ideally physical run | Prioritise live simulation-only loop with real Alloy feedback if hardware unsafe/unreliable; preserve manual evidence bridge |
| 3:45 | A revised real experiment has been executed or is running, with comparison | Cut profile extras and charts, retain basic task graph; keep real results even if no improvement |
| 4:35 | Repeatable core loop or verified honest fallback, safety tests complete | Record stable actual workflow; stop risky physical attempts |
| 4:45 | Feature freeze; only blocking fixes/README/video | No new features. Rehearse and capture actual results |
| 5:55 | Video public-by-link, repo reachable, evidence links checked | Resolve upload/access immediately; use smaller export if needed |
| 6:15 | Six form confirmations | Contact missing builders now; Tally outage fallback per brief |

Minimum success is a real live loop with evidence-driven revision, not necessarily better grip performance. Primary target includes real hardware; if it is unsafe or unworkable, use real simulation and human cards, not a fake physical result. Both Alloy and Antioch remain required by our team; if either cannot be used despite escalation, disclose that requirement as unmet.

## 11. Risk and fallback matrix

| Risk | Trigger | Mitigation/fallback | Owner |
|---|---|---|---|
| Unsafe hand motion, pinch or servo stall | Unexpected motion, heat, obstruction, loss of supervision | Stop locally/isolate power; no retry until reviewed. Switch to simulation if uncertain | Sithula, Bhavi |
| Camera unreliable | Unstable stream or low confidence for repeated trials | Fixed webcam; manually record observed hold/slip and mark numeric metrics missing | Zaryab |
| Antioch access/latency or unsupported asset | No smoke job by 1:15 | Mentor, starter proxy, asynchronous batch, small seeds; local preflight only. If blocked, honestly report lack of cloud use | Poen |
| Alloy SDK unavailable or decoding fails | No readable evidence by 1:15 | MCAP web upload, mentor, manual report/query result with actual ID; local spool and retry | Louie |
| Sim-to-real mismatch not identifiable | No calibrated common metric or change worsens outcome | Restrict comparison to shared observation, route to expert, present uncertainty rather than fitted physics claim | Poen, Bhavi |
| LLM invalid output or timeout | Schema failure, unsupported action, missing provenance | Reject and ask for bounded valid plan; deterministic fallback labelled. Never directly run untrusted generated commands | Kislay |
| Integration API mismatch | Adapters diverge from contract | Shared fixtures and contract tests; one integrator owns schema; narrow interface | Kislay, all |
| Scope creep | More than one new feature while P0 blocked | Cut all P2; CLI over UI if necessary; retain one real loop | All |
| Video, Wi-Fi, Git or upload failure | Slow upload or permission error | Early export, verify in incognito, local demo copy, alternate network if authorised, buffer | Zaryab, Kislay |
| Credentials or personal footage exposed | Secret in logs/repo or identifiable footage without permission | Redact/rotate exposed key; use device/object-only footage and consent for faces; no credentials in artifacts | All |

## 12. Experimentation framework

**Cycle:** define hypothesis → choose single bounded variable or next information-gathering task → evaluate candidates in Antioch → human approves trial → capture camera/telemetry/human observation → publish to Alloy → retrieve evidence → compare against fixed criteria → agent proposes revision → human reviews → repeat.

### Test protocol v1 (Bhavi confirms before collection)

Use one marked object type, same placement, fixed camera/light, hand orientation and catch surface. Only approved presets; human never touches moving hand. Hold target 3 seconds after settling; release safely. Record failure and abort separately. Proposed thresholds below are engineering demo targets, not calibrated clinical requirements; verify camera measurement uncertainty and freeze thresholds *before* comparing baseline/revised trials. If unreliable, mark quantitative result unavailable and use explicit human-labelled visual observations.

| Metric | Definition | Proposed target |
|---|---|---|
| Hold success | Object stays in hand without dropping for 3 s after settle | True |
| Slip | Maximum downward marker displacement relative to hand during hold, mm after scale calibration | ≤5 mm, if measurement valid |
| Apparent width change | Absolute change in object width relative to pre-grip image, % | ≤10%, if visible/valid |
| Measurement confidence | Valid marker/contour, scale, no severe occlusion | Valid or unknown, not guessed |
| Human label | `too_loose`, `acceptable`, `visibly_deformed`, `unknown` | Acceptable |
| Safety | Abort/fault count and invalid command rejection | Zero unsafe actions; aborts reported |
| Loop latency | Goal/run evidence ready → valid next-action output; track upload and cloud separately | Measure actual time |
| Human effort | Manual task count and time, distinct from required safety approval | Report actual counts, no unsupported savings claim |
| Delegation adaptation | Same goal/constraints, different skill profiles | At least one valid change in human vs AI assignment or instructions |
| Evidence completeness | Sim run ID, Alloy ref, parent ID, decision and observed outcome | All applicable IDs present |

Pass rule: held_3s true AND validated slip/width within threshold (or separately labelled human-only rubric if camera unavailable) AND no fault. Do not conflate automated measurement success with human-only judgement. If missing observation prevents deciding, outcome unknown; aborted trials tracked separately, not silently removed. Report attempted, valid, passed, failed, unknown and aborted counts.

### Minimum experiment set

| Experiment | Plan | Evidence / comparison |
|---|---|---|
| E0 safety/control | No object, operator checks bounded command, stop and timeout | Driver logs; no unsafe live faults deliberately induced |
| E1 baseline | Evaluate initial candidates in Antioch; 3 approved physical repeats of selected baseline if safe | Sim config/run IDs, Alloy baseline refs, pass rate and metrics |
| E2 informed revision | Agent uses Alloy observations to select another approved preset or revise sim hypothesis; evaluate revised cloud candidate | Evidence refs, changed parameter/policy/task, hypothesis, new run ID |
| E3 physical follow-up | 3 matched repeats of revised approved preset if safe | Compare baseline/revised counts and metric medians/ranges; retain failures |
| E4 profile swap | Same grip goal, same resources; novice vs robotics expert profile | Task graph diff, why assignments change; do not fabricate judge credentials |
| E5 graceful recovery | Inject missing observation/adapter timeout in labelled fixture | Agent asks for evidence, no hardware command, UI blocked state |

If time or safety limits trials, one baseline and one revision are enough to demonstrate the loop but not establish reliability. Prefer 3+3, or 5+5 if time. Keep baseline and revised group sizes visible; avoid claiming statistical significance. Report sim success separately from physical success; a proxy does not prove transfer. To show model improvement, compare prediction error on an observation not used for fitting, if available; otherwise label in-sample fit only. Do not manufacture a failure: record natural misses or use a clearly labelled sim perturbation.

### Experiment ledger (append actual rows)

| Time | Experiment/run ID | Source | Policy/model | Observations/outcome | Antioch ID | Alloy ref | Decision / next run |
|---|---|---|---|---|---|---|---|
| — | E0–E5 planned | planned | — | No results yet | — | — | Await execution |

### Report structure (generated from actual traces)

Goal, constraints, equipment, model fidelity, operator approvals, trial counts, baseline/revised outcomes, measured uncertainty, evidence links, hypothesis and change, unresolved issue, reproducibility instructions, role split and human intervention count. Keep a failure example prominently visible. If no improvement, state so and show what the agent learned or what evidence it requested.

## 13. Progress tracker and adaptive orchestration protocol

- [x] Ideation completed 11 am–12 pm (team-supplied).
- [x] Initial framework generated from master prompt and official brief.
- [ ] INT-01: Commit framework and contracts to day-of repository.
- [ ] HW-01 / TEST-01: Safe rig and initial protocol.
- [ ] SIM-01 / DATA-01: Actual cloud run and actual Alloy readback.
- [ ] ORCH-01 / HW-02 / SIM-02 / DATA-02 / ORCH-02: Adapter contracts and fixture smoke.
- [ ] INT-02: First real integrated loop by 2:45 pm.
- [ ] SIM-03 / TEST-02: Revised real experiment and comparison.
- [ ] ORCH-03 / UI-02: Profile adaptation and readable live trace (if time).
- [ ] TEST-03: Final repeat and stop check.
- [ ] Feature freeze 4:45 pm.
- [ ] SUB-01: README and reproducibility.
- [ ] SUB-02: Three-minute video uploaded and verified.
- [ ] SUB-03: All six submitted by 6:15 pm.

**Current blockers:** repo location, actual progress since noon, hardware protocol, camera stream, cloud credentials/permissions and API availability all unverified. Nothing is marked ACTIVE/DONE without owner update. **Next milestone:** 12:50 contract/access gate.

### Owner update format (copy into repo/Discord)

```text
TIME: [AEDT]
OWNER: [name]
TASK: [ID]
STATUS: [ACTIVE/BLOCKED/DONE/CUT]
DONE: [what actually changed]
EVIDENCE: [commit SHA / run ID / Alloy ref / file path]
BLOCKER: [none or specific issue and attempts]
NEXT: [next concrete action, expected artifact]
HELP: [who/what is needed, if any]
```

### Rules for the living framework

1. On each update, validate evidence and update only affected rows/checklists. Preserve original history and distinguish plan from result.
2. Recompute ready tasks from dependencies and remaining time; identify critical-path blockers. Propose one next action per affected owner, not a wholesale rewrite. Keep unaffected work moving.
3. If blocked >10 min, ask an appropriate collaborator/mentor. If new evidence changes scope or technical assumptions, propose an owner-approved change and record reason, expected gain and cutoff impact.
4. Keep work within owner-controlled module paths. Never overwrite another person's progress or merge without review. One integrator resolves shared-contract conflicts.
5. Every checkpoint record actual status, deadline risk, next experiment and what can be automated. Automation cannot replace physical approvals. Owners can decline AI suggestions or pursue a brief creative experiment if P0 unaffected.

**Use the framework to build the framework:** commit this v0.1 as first baseline; then collect actual owner updates, feed them to an agent along with task board/time and ask for a minimal plan diff. Apply accepted patch, commit with task IDs, log rejected suggestions too. The product's planner can ingest this same team profile and deadline; compare its output to the real task board. Capture at least one actual reallocation or changed instruction with evidence. Do not claim recursive use until this happens. Engineering task events and robot run events are separate streams, linked by task ID/commit when useful.

## 14. Demo and submission strategy

### Three-minute video (record actual working product)

| Time | On-screen action |
|---|---|
| 0:00–0:25 | Bottleneck: a robotic failure creates manual context transfer; introduce LoopForge and the stationary hand test |
| 0:25–0:55 | Type goal, show skills-aware task graph and operator card, approve safe trial |
| 0:55–1:25 | Show actual Antioch run and candidate evaluation; identify proxy fidelity |
| 1:25–2:00 | Physical trial (if safe), camera/observations, actual Alloy run and queried evidence; highlight a real discrepancy |
| 2:00–2:30 | Agent hypothesis and revised experiment/task, show second run and actual comparison (even if worse) |
| 2:30–3:00 | Same goal with two profiles; actual team orchestration trace if available; what's working vs manual/mock, future vision |

Record long cloud steps in advance, label recorded vs live, and show run IDs. Keep final runtime within three minutes. For the live pitch, a judge can select novice/expert and see a task card change, while a trained operator controls the hand. Cache actual cloud results and clearly mark them as recorded if network latency prevents live evaluation. Avoid staging a fake live improvement. No patient or projectile demo.

### Official judging and spirit (brief pp. 2, 5–6, 8–9)

Video round scores Fun, Problem worth solving, Degree of difficulty. Top ten finalists' video scores reset; live round adds Live demo; all four equal /10, /40 total. Hardware and software/simulation equally weighted. Novel and fun are encouraged; finish one real tool instead of forcing breadth or rubric gimmicks. Show mentors work in progress during the day. Mocks allowed only with a real live core and clear labels in product and README. The Fastloop example is a benchmark for an honest complete loop, including failures, not a template to reproduce.

### README requirements

- [ ] Problem, one-line value proposition, team and roles.
- [ ] Architecture and reproducible quickstart (versions, install/run/test commands actually verified).
- [ ] Hardware safety instructions and proxy model limits.
- [ ] Real Alloy and Antioch integration details and evidence IDs; access requirements, export links if shareable.
- [ ] Actual experiment results, failures and uncertainties; no unsupported improvement claims.
- [ ] Actual AI tools used, model IDs if known, and manual vs automated steps.
- [ ] Implemented / manual / fixture / replay / mocked / planned components explicitly identified.
- [ ] All submission code/artifacts begin on event day, third-party dependencies attributed; no secrets or private footage.

### Final submission (Kislay coordinates; each individual submits)

Official form: https://tally.so/r/VpJGLa (brief p. 5). **Hard 6:30 pm, final once sent, no resubmissions.** Internal target 6:15 pm. Final reminder 6 pm. If Tally is down, post in Discord #builders-only according to brief.

- [ ] All six builders: full name, email, team name, role, video-submitter Yes/No.
- [ ] Kislay (proposed single team submitter): Yes; team size 6 if using optional field; verified one-sentence description; repo URL; three-minute **unlisted YouTube only**, viewable by anyone with link; optional backup live slides URL.
- [ ] Zaryab: verify unlisted video in signed-out/incognito browser, runtime, audio, visibility; send final link to Kislay.
- [ ] Louie: verify evidence references and access/redaction; Poen: export actual Antioch outputs.
- [ ] Zaryab, Louie, Poen, Bhavi, Sithula: each select No and identify Kislay as video submitter, unless team explicitly changes submitter before submission.
- [ ] Everyone: paste actual form's reflection prompt into Codex and paste its reply, or write own reflection; fill event feedback and optional future-event email preference.
- [ ] Verify repo and video links before final form; capture six individual confirmations without exposing personal data.
- [ ] Keep optional live slides editable for pitch; prepare actual demo and cached fallback footage.

**Post-deadline:** 6:45 pm spectators; top ten announced on mic 7:15 pm (not Discord); pitches 7:25–8:25 pm, hard stop 8:40 pm; 3 min pitch + 2 min Q&A. QR vote 8:25–8:45 pm; winners 8:50 pm per brief. Export remaining Antioch artifacts before access ends Sunday night 6 Dec. This is a team action, not an automated reminder.

## 15. Immediate next actions — copyable cards

| Owner | Action right now | Definition of done | If blocked |
|---|---|---|---|
| Kislay | Commit FRAMEWORK.md; create profiles/contracts/fixtures and run planner smoke using OpenAI structured output | Graph prints six valid owners, deps and acceptance; share schema commit | Use deterministic fixture graph for adapter development, label it; solve API in parallel |
| Sithula | Verify original hand controls, power and stop; expose smallest approved preset interface | Safe supervised no-object check, example status event, no launcher | Existing supervised controls with manual log; if unsafe, sim-only |
| Bhavi | Prepare empty cup/foam, fixed camera mark and catching surface; write protocol and capture reference | Reproducible marked setup, approved station and calibration artifact | Use light foam or another non-fragile object; do not improvise unsafe hardware |
| Poen | Start Antioch starter cloud example, export result; choose gripper proxy | Real job ID and output; share common metric/preset mapping | Ask #antioch mentor; use existing asset rather than custom twin |
| Louie | Generate schema-bearing MCAP, upload, query one field and return actual ID | Verified field readback, upload/retrieval instructions | Try web upload/report and explicitly manual evidence bridge |
| Zaryab | Build task card page from sample contract, then measure marker motion in ESP/webcam frame | Card with owner/action/acceptance, sample metric and confidence | CLI or plain HTML; webcam/human observation rather than long camera setup |

**Each owner sends first update at 12:50 pm.** If you have already started something compatible, continue rather than rebuild. Every engineer can use AI coding tools immediately with their task ID and contract. One mentor conversation can remove an entire hour of unnecessary reverse engineering.

## 16. Decision and iteration log (append-only)

The first entries record generated planning decisions, not claims of team approval or completed technical work. All times AEDT, 5 Dec 2026; 12:22 is the planning baseline supplied at task start.

| Time | ID | Decision / observation | Why | Evidence / status | Next action |
|---|---|---|---|---|---|
| 12:00 | D-001 | Ideation complete | Supplied team timeline | Confirmed by master prompt | Start execution |
| 12:22 | D-002 | Prioritise skills-aware evidence-driven engineering loop over autonomous robot design platform | One end-to-end tool, brief pp. 2, 5, 9 | Proposed by framework | Owners review while building |
| 12:22 | D-003 | Stationary cup/foam grip demo; keep launcher disabled | Feasible bounded non-clinical test, no projectile risk | Proposed; actual hand capability unverified | HW-01 / TEST-01 |
| 12:22 | D-004 | Assign six owners; Poen simulation, Louie Alloy | Skill mapping, parallel critical path; Pixlemon mapping provisional | Proposed from supplied profiles | Confirm / correct without delaying |
| 12:22 | D-005 | Use Antioch proxy if no exact hand model, compare common metrics; Alloy MCAP + evidence readback | Avoid bespoke twin, meaningful mandatory integrations | Brief p. 7; public docs; no live tests yet | SIM-01 / DATA-01 |
| 12:22 | D-006 | Python 3.12, typed contracts, CLI-first, simple web UI, local human approval | Decoupled build, minimum infrastructure | Proposed | INT-01 |
| 12:22 | D-007 | 4:45 feature cutoff, 5:55 video ready, 6:15 forms, 6:30 hard cutoff | Protect time for verified submission | Brief p. 5; internal targets selected by framework | SUB-01–04 |
| 12:22 | D-008 | Initial framework generated from team notes and challenge; shared repository not inspected | Start using plan as product-development evidence | This file exists; no repo commit or actual replanning verified | Kislay commits v0.1; all send updates |

For each future decision record timestamp, owner, evidence/commit, options considered, accepted or rejected change, affected task IDs and actual result. Record changes to this file in Git history, not just chat. Use the actual current time when logging events; never backfill fabricated successes.

## Source and assumptions register

**Primary sources:** `hackathon_master_prompt.md` (sections 1–6, complete team notes and requested 16 outputs) and `challenge.pdf` (all nine pages; event requirements, stack diagram, judging anchors, resources, timeline and Fastloop example). Both supplied in this session. Public Alloy documentation and Antioch examples linked in §4 were consulted only for integration guidance. No additional repository or credentials were supplied, and no hardware, cloud or application tests have been performed by the author of this framework.

**Framework decisions made without explicit team approval:** working name, cup-first primary demo, proxy gripper simulation, exact owner split, proposed software stack and internal contracts, proposed experiment thresholds and sample sizes, Kislay as sole video submitter, milestone times and cutoffs. All are editable starting decisions; confirm hardware safety and measurement validity before running trials. Team-mandated Alloy and Antioch are non-negotiable goals; actual availability is not assumed. The six-person roster is supplied, but Pixlemon/Poen identity and exact present availability remain to be confirmed.
