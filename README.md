# Alloy hackathon | team handoff

**My recommendation:** choose the highest-weight judging criterion we can demonstrate with a complete physical task. Write down what a judge should see and what measurement would prove it. If the task is placing an object, for example, define success as the released object remaining inside the target after the gripper retreats. Touching the object can help diagnose a run, but it earns no placement credit. The official brief determines what we actually build.

## What I need from you when the prompt drops

Paste the prompt and rubric verbatim, or save the originals under `brief/` and send the paths. Photos of slides are fine. Include the team’s chosen task, judging weights, required tech or sponsor integrations, permitted assets and pre-event work, hardware and compute access, demo length, submission format, deadline and time zone. Mark unknowns as unknown and send what you have immediately.

If you get one question with an organizer, ask **“What must the judges see or receive for full credit on the highest-weight criterion?”** Send their exact answer and distinguish it from team suggestions. Tell me who will present and who can operate hardware if needed.

Copy this into this chat or a fresh Codex session opened in this workspace:

> Read README.md and the latest WORKLOG.md checkpoint. The official prompt and rubric are [attachment or paths]. Our task is [choice]. Deadline and demo slot are [time and zone]. The organizers clarified [quote]. Map each criterion to evidence, then build and run the smallest scored baseline. Ask me about logins, a change to the chosen project, or submission. Own integration and keep checkpointing.

## How we use the build window

1. **Agree on the experiment.** I’ll turn each rubric item into a demo step, evidence file and owner. The researcher finds the shortest implementation path, the evaluator freezes the success rule and held-out cases, and the reviewer challenges the demo against the rubric. Each edits separate files. You can focus on organizers and teammates.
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

**Current position:** the [partial kickoff brief](brief/KICKOFF.md) is in. It welcomes unconventional ideas and asks for one finished thing. See the [five candidate projects](prep/KICKOFF-IDEAS.md). The full rubric and team choice are pending. The public submission cutoff is 18:30 Sydney time.
