# Task evaluation worksheet

Fill this in after the brief arrives. Use the brief’s scoring rules and required scenarios where specified.

## Existing smoke observation

One captured `falling_cube` run completed and passed with Antioch SDK 0.6.21. Both simulator checks passed (`cube fell` and `cube rests on ground`). The final cube center height was 0.0500019 m and final speed was 0.0461290 m/s. The result includes output log and telemetry artifact metadata. This verifies the procedural smoke scenario. Task performance is still unmeasured. [Run result](../results/smoke-final.json) · [Scenario](../starter/sim/smoke.py)

## Task and baseline

| Item | Fill in after the brief |
| --- | --- |
| Task and allowed inputs | Objective, start state, available observations and actions, and episode limits |
| Baseline | Simplest brief-compatible method, exact configuration, and source revision |
| Success predicate | Observable conditions, tolerances, time window, and any disqualifying outcomes |
| Primary metric | Official score or success rate (`successful trials / scheduled trials`), with direction and units |
| Secondary metrics | Task-relevant measures, measurement points, and aggregation rules |
| Failure and retry rules | How to count task failures, timeouts, and platform errors, and when an identical retry is allowed |
| Run configuration | Scene, robot, asset and simulator versions, physics step, trial budget, and seed list |
| Acceptance criteria | Required score or improvement, any per-case minimums, and evidence required |

Use the starter’s `run.add_results` for measured values and `run.check` for explicit pass criteria. Save per-trial results and run IDs so summary scores can be traced to the evidence. [Scenario example](../starter/sim/smoke.py)

## Cases and comparison

| Split | Case IDs and seeds | Setup or variation | Trials per case |
| --- | --- | --- | ---: |
| Development | TBD | Nominal case and selected variations permitted by the brief | TBD |
| Held-out | TBD | Unseen seeds or configurations that exercise brief-relevant variation | TBD |

Freeze the held-out cases, metric definitions, and retry rules before tuning. Evaluate the baseline and final candidate on the same held-out cases and seeds under the same run configuration. Record platform errors and retries with their run IDs and apply the agreed counting rules consistently.

| Held-out case | Baseline score and passes/trials | Candidate score and passes/trials | Change | Run IDs and failure notes |
| --- | --- | --- | --- | --- |
| TBD | TBD | TBD | TBD | TBD |
| Overall | TBD | TBD | TBD | TBD |
