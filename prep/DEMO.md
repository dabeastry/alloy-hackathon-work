# Alloy Robotics Hackathon demo rehearsal

The workspace contains a verified starter smoke run. Use this rehearsal for a setup walkthrough. Fill in the project demo and submission checklist once the official brief, rubric and team task arrive.

## Organizer-facing rehearsal

**Opening (15 seconds).** “We verified our Antioch setup by running the starter’s falling-cube simulation in Isaac Sim. It checks that the cube falls and settles on the ground.”

**Show the result (30 seconds).** From the workspace root, display the checks and measurements from the saved run. This command works offline and prints only the fields needed for the walkthrough.

```bash
python3 - <<'PY'
import json
from pathlib import Path

run = json.loads(Path("results/smoke-final.json").read_text())
result = run["results"]
print(f'{run["scenario"]} | {run["phase"]} | {run["outcome"]}')
for check in result["checks"]:
    status = "PASS" if check["passed"] else "FAIL"
    print(f'{status}  {check["criterion"]}')
print(f'Final cube center height  {result["final_height_m"]:.6f} m')
print(f'Final cube speed          {result["final_speed_m_s"]:.6f} m/s')
PY
```

**Explain the result (15 seconds).** “Both checks passed. The center of the 10 cm cube finished about 5 cm above the ground, with a speed of 0.046 m/s, below the starter’s 0.05 m/s settling threshold. This run verifies the simulation setup.” The run used procedural geometry, so it supplies no evidence of robot motion, grasping, policy performance or behavior on physical hardware. [Scenario source](../starter/sim/smoke.py) · [Saved run record](../results/smoke-final.json)

## Private rubric and submission checklist

- [ ] Capture the official brief and rubric, confirm the chosen task with the team, and record the deadline with its time zone, submission channel, demo duration and deliverable requirements.
- [ ] For each official criterion, record its wording and weight, the exact demo step, the artifact and where to find the result, and the teammate responsible. Flag missing evidence before rehearsing.
- [ ] Replace the setup walkthrough as the main demo with the team’s task. Show the task input or starting state, the behavior, and the result against a stated success threshold. Record the tested revision and configuration alongside the result.
- [ ] Time the walkthrough and verify its saved fallback from a fresh terminal. Keep final evidence accessible offline and check that the intended reviewers can open all submission links.
- [ ] Review the sharing package for credentials, internal identifiers in raw logs, asset terms and attribution. The setup record and local artifacts are for internal reference unless reviewed for sharing. [Upstream terms and attribution](../starter/UPSTREAM.md)
- [ ] Verify the final package against the official instructions, get the user’s approval before submission, and save the receipt after an authorized submission.

The saved [simulator log](../results/smoke-artifacts/output.log) and [telemetry](../results/smoke-artifacts/telemetry.rrd) match the run record’s SHA-256 digests. The setup run was captured with livestream disabled. [Setup worklog](../WORKLOG.md)
