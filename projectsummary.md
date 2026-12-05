# Ball first, cup second | six-hour project summary

**Goal for the demo:** a judge asks the Hiwonder hand to put a soft ball in a nearby bucket. A phone card tells a teammate how to set up the trial. Antioch predicts the outcome, the bench team runs it, Alloy exposes the difference, and the coordinator changes the next experiment. The deliverable is a skills-aware experiment coordinator. The ball makes its decisions visible.

## First 20 minutes: prove the hardware assumption

Use a soft foam ball, a stationary hand, a wide tabletop bucket and a fixed camera. Mark the hand and bucket positions. First check that the hand can release the ball without a person supplying the motion. Hold the bucket position fixed and film five attempts at each of two repeatable hand settings, alternating settings. Record the command, actual release, landing and any human assistance. If settings produce a visible, repeatable change greater than the scatter within each setting, use that control for the experiment. A made basket is optional at this stage.

If the hand simply opens and drops the ball, call it a release. For a measurable alternative, have the hand release the ball onto a short gravity ramp, with two marked starting positions selected by a human work order. Score the same bucket task and record the human adjustment. This retains the complete learning loop and gives the skill-aware planner a real job. Try the hand first; the team chooses the ramp if needed.

## Six people, six first actions

| Owner | Start now | Hand off |
| --- | --- | --- |
| Sithula | Identify the controller, prove open/release, and test two reproducible settings. | Setting ID, control mode, release event and which observations the device actually reports. |
| dabeastry | Mark the bench, number the trials, load the ball consistently, and film every attempt. | Two comparable sets of clips, including misses and manual interventions. |
| Pixlemon | Use the fixed camera, a contrasting ball and a scale in the plane of motion. Track release and miss distance; use manual frame clicks until tracking works. | Trial ID, timestamps, signed error, confidence and whether the ball stayed in the bucket. |
| Louie_O | Build the proposed ball_to_bucket scenario in Antioch using the measured release states. Model the ball and bucket first. | For each candidate setting, a predicted outcome, run ID and trace. Use the last observed miss to choose the next setting; test this policy against fixed settings. |
| Zartarius | Encode the first real attempt as MCAP and open it in the team’s Alloy workspace. Add the model prediction and release event under the same trial ID. | Mission link and the time at which prediction and observation diverge; second trial to compare after correction. |
| ig_zeus | Connect the goal, team profiles, phone work order and desktop trial timeline. Issue the six build cards now and capture their real acknowledgements. | A human completion advances the experiment once; a recorded miss changes the next work order. Own integration and presentation. |

## Keep the experiment fair

A hit means the ball enters the fixed bucket and remains in it for two seconds. Alongside hits/attempts, report signed short/long error at a clearly defined event visible in both sim and camera, such as the descending ball crossing rim height, and mark unobservable crossings as missing. Annotate lateral misses separately. Use the first trials to calibrate one parameter such as release delay; fit only what the measured data can distinguish. Save old and updated model versions. Reserve one reachable target position in advance; freeze both policies before trying it. Compare the same starting positions and count every trial, including failed releases, separately reporting interventions. If the outcome stays poor, show what the retest actually found.

## Schedule and evidence

- **By 13:00:** choose throw or gravity release from the bench clips. Agree on the trial record. Check that one real event can be opened in Alloy and start the first task-specific Antioch run.
- **By 14:15:** connect goal → simulation → human card → release → measured result → next card. Store one build-task decision from the running framework as well as the robot trial.
- **By 15:15:** show one physical miss with its timestamp, the model discrepancy, one changed setting or work order, and a matched retest. Save both Antioch run IDs and Alloy evidence.
- **By 16:15:** finish held-out trials, capture the skill-profile swap on an identical input, save the raw counts, film the loop and test the offline replay. A setup operator can get a placement card while an engineer can get a calibration card.
- **Cup stretch gate:** only after the ball loop, held-out results and video footage are secured. Reuse the planner, cards, trial IDs and logger. Change the task to a stationary three-second unsupported paper-cup hold and measure slip and visible deformation. A plan-only preview gets that label. Keep the ball video as the submission.
- **17:00 feature freeze; 17:45 video target; 18:15 internal submission target; 18:30 Sydney hard cutoff.** Every builder completes the form and reflection; one person supplies the same-day repo, one sentence and three-minute unlisted YouTube video with team approval.

**Opening shot:** a miss, its prediction and the resulting human work order. End with what happened on the unseen position. The product claim is the handoff and tested update. Show the phone, the real hand, the Antioch run and the exact Alloy event that drove the decision. List tools actually used and identify simulated or manual steps in the product and README. [Official brief](challenge.pdf)
