# 6-hour build plan (written 11:45, Saturday 5 December 2026, Sydney)

**Original ball proposal.** Use [the current six-person execution plan](projectsummary.md) for the timeline, bench decision, gravity-release fallback and cup stretch gate.

Hard cutoff 18:30. Our target: submit by 18:15.

## What we are building

An agent that takes a goal plus a description of the people and tools available, then splits the work between
AI agents, robots, simulation and "natural agents" (humans) according to what each can do.

> One sentence for the form (use only if it ends up true): "An agent that turns a goal into robot actions,
> simulation runs and human work orders matched to your team's skills, and learns from every attempt."

Demo goal: our robot hand gets a ball into a bucket.

## The loop

    goal + team profile
      -> planner picks the next step and who does it (ai | sim | robot | human)
      -> step runs, and its success check is measured
      -> result logged to Alloy
      -> planner reads the result, updates the plan, repeats

### Team profile (planner input)

    {"people": [{"id": "p1", "skills": {"python": 2, "electronics": 1, "mechanical": 1, "ml": 0}}],
     "tools": ["robot hand", "webcam", "cardboard", "rubber bands", "tape measure"],
     "minutes_left": 360}

Skills run from 0 (none) to 3 (expert). Changing the profile must visibly change the plan.

### Step record (shared by every component; agree on it first)

    {"step_id": "s07", "actor": "human", "assignee": "p1", "requires": {"mechanical": 1},
     "instruction": "Move the band to notch 3", "success_check": "launch angle 45 +/- 5 deg",
     "measurement": null, "passed": null, "started_at": null, "ended_at": null}

Code, not the model, rejects a step whose `requires` exceeds the assignee's skills or names a missing tool.

## Where the sponsors fit

**Antioch (simulation).** A scenario `ball_to_bucket` under `starter/sim/`: launch a ball with a given speed,
angle and bucket distance, and check that it lands inside. We model the release, not the hand (no hand asset
seen in the starter). Loop: observe the real landing, fit the simulated launch speed, search settings, tell the
robot or human what to change. We have seen a limit of one parallel session, so batch many balls in one run
or run sequentially in one session. Never block the live demo on a cloud run: also keep a local projectile model.

**Alloy (run data).** Write each attempt as one MCAP file (commands, tracked ball positions, step records)
plus `metadata.json` (operator, team profile, plan version, sim or real). MCAP is accepted for upload.
Rerun `.rrd` and plain video were not listed as upload formats in the docs pages checked.
Upload by browser first; automate with the `alloy-sdk` Python package if time allows
(https://docs.usealloy.ai/docs/storage/sdk, read the quickstart for install and API key).
Alloy also has an MCP server at https://aus.usealloy.ai/mcp (setup: https://aus.usealloy.ai/agent-setup.md),
so the planner or a coding agent may be able to query and compare attempts.

## Roles (4; a fifth person takes testing and the video)

| Role | Owns | Folder |
| --- | --- | --- |
| A. Hand and rig | Hand control, release motion, launcher if needed, camera mount | `app/hand/` |
| B. Planner and screen | LLM planner, team profile, step checks, one-page UI | `app/planner/` |
| C. Simulation | Antioch scenario, speed fit, local fallback model | `starter/sim/` |
| D. Data and vision | Ball tracking, MCAP writer, Alloy upload and comparison | `app/data/` |

## Timeline

| Time | A. Hand and rig | B. Planner and screen | C. Simulation | D. Data and vision | Gate at end of block |
| --- | --- | --- | --- | --- | --- |
| 11:45-12:15 | Move hand from script | Agree step record | Free disk space, start session | Sign up to Alloy, upload any sample MCAP | Hand moves; Alloy and Antioch both reachable |
| 12:15-13:00 | 10-throw test, filmed | Planner returns valid steps | Ball and bucket scenario | Track ball in video | **13:00: throw or launcher?** |
| 13:00-14:30 | Build chosen rig (planner issues the instructions) | Skill and tool checks, UI | Search speed and angle | Write MCAP per attempt | One real attempt logged in Alloy |
| 14:30-15:30 | Repeatability | Feed results back into planner | Fit sim to real landings | Compare attempts in Alloy | **15:30: full loop runs once, end to end** |
| 15:30-16:30 | Tune with the loop | Second team profile (expert) | Held-out bucket distance | Attempt counts and chart | Success rate over 10 tries, recorded |
| 16:30-17:00 | Fix failures only | Fix failures only | Fix failures only | Fix failures only | **17:00: feature freeze** |
| 17:00-17:45 | Film | README, AI tools list | Save run IDs, download outputs | Export evidence | 3-minute video uploaded unlisted |
| 17:45-18:15 | Everyone: check links signed out, submit, each person fills in the form | | | | Submitted |
| 18:15-18:30 | Buffer | | | | |

## If something fails

| Problem by | Fallback |
| --- | --- |
| 12:15 hand will not move from script | Use the vendor app or controller; the human triggers it as a work order |
| 13:00 throw falls short | Hand triggers a rubber-band launcher |
| 14:30 Antioch not working | Local projectile model runs the loop; keep one person trying Antioch |
| 14:30 vision unreliable | Human enters landing distance, shown as a human measurement step |
| 15:30 ball rarely lands | Wider bucket, shorter distance; report the real rate |

## Three-minute video

1. 0:00 A person types the goal. The team profile says "beginners".
2. 0:30 The agent assigns steps to humans, sim and robot.
3. 1:00 Real attempt misses. The miss appears in Alloy.
4. 1:30 Sim is fitted to the miss; a human gets one precise instruction.
5. 2:00 Ball goes in. Show successes out of total attempts.
6. 2:30 Swap in the expert profile: the plan changes (label it "plan only" unless run).

## Rules we keep

- Label anything mocked, in the product and the README.
- Report all attempts, including misses.
- README lists the AI tools used, and says `starter/` is the organizers' code rather than ours.
- Checkpoint decisions and run IDs in `WORKLOG.md`.
