# Alloy Physical AI Roadmap — field notes

Reviewed 5 December 2026 (Sydney). These notes cover the introduction and all 14 chapter panels of the [Alloy Physical AI Roadmap](https://www.usealloy.ai/roadmap). Alloy’s chapter videos were marked “Coming soon.” The notes draw on linked readings and available talk descriptions and transcript material. The hackathon example is conditional on the event brief.

## Introduction and A. Why

**Start here.** Robotics draws on software, mechanical engineering, electronics, controls and ML. Most of the engineering work sits between proving a task is possible and making it reliable and economical to deploy.

**1. Physical AI.** A robot’s outputs change its environment. Contact, timing, sensing and recovery therefore matter in a way a standalone text or image generator does not have to account for. A generative model can still be a component, for example to interpret an instruction or forecast future frames. Jim Fan’s Physical Turing Test proposes evaluating human-like physical competence. A single curated demo is weak evidence of generality. [NVIDIA glossary](https://www.nvidia.com/en-us/glossary/generative-physical-ai/) · [Jim Fan’s 2025 talk](https://www.youtube.com/watch?v=_2NijXqBESI)

**2. Reliability.** If each of 100 required steps succeeds 99% of the time conditional on reaching it, whole-task success is 0.99¹⁰⁰ ≈ 36.6%. At 99.9% per step it is about 90.5%, and at 99.99% it is about 99.0%. Measure end-to-end success directly, including recovery and interventions. Edge cases can recur across multiple steps and multiple units. [Karpathy on why self-driving took so long, 1:42:55](https://www.dwarkesh.com/p/andrej-karpathy)

## B. How a robot works

**3. Robot anatomy.** Links connect through joints. Degrees of freedom count independent coordinates. Forward kinematics maps joint coordinates to pose. Inverse kinematics seeks joint coordinates for a target pose and may have several solutions or no feasible solution. Feedback keeps sensing and acting in a loop. On your Mars Rover, ultrasonic readings are observations, steering logic is the policy and motor PWM is actuation. [Robot Learning: A Tutorial](https://arxiv.org/html/2510.12403v1)

**4. Policies.** A policy maps observations, a goal and sometimes recent history to one or more actions. Learning helps with messy observations and contact patterns where rules are difficult to specify. Kinematics, fast feedback and joint limits can still structure the system. Sutton’s Bitter Lesson argues for methods such as search and learning that benefit from greater computation. [The Bitter Lesson](https://bitterlesson.org/) · [Robot Learning tutorial](https://arxiv.org/html/2510.12403v1)

## C. How robots learn

**5. Imitation.** Teleoperate to collect synchronised observation–action episodes. Behaviour cloning learns to predict what the operator did. Errors can push the learned policy into states absent from the demos, so record corrective and recovery trajectories. ACT predicts a short sequence of actions. Diffusion policies generate action sequences through iterative denoising and can represent multiple sensible trajectories. Executing part of a chunk before replanning trades smooth motion for responsiveness. Split training and evaluation by whole episodes or conditions. [Robot Learning tutorial](https://arxiv.org/html/2510.12403v1) · [SO-101 guide](https://huggingface.co/docs/lerobot/so101)

**6. Reinforcement learning.** Actions change the environment and reward drives policy updates. Rewarding a gripper for touching an object can encourage tapping when the real task is placing it in a bin. Verify success independently and inspect rollouts. Human interventions can supply recoveries, demonstrations or labels. Real hardware trials carry reset, time and wear costs. [Robot Learning tutorial](https://arxiv.org/html/2510.12403v1) · [Physical Intelligence](https://www.pi.website/blog/pistar06)

**7. Simulation.** Use cheap resets, matched experiments and parallel rollouts. Aggregate throughput depends on models, rendering, policy and hardware. Differences in friction, lighting, compliance and delay can hurt transfer. Randomise plausible conditions, then evaluate on held-out scenarios. A digital twin models a specific system. Digital cousins broaden the training distribution with related scenes. [MuJoCo](https://mujoco.readthedocs.io/en/stable/overview.html) · [NVIDIA training and simulation overview](https://www.nvidia.com/en-us/glossary/generative-physical-ai/)

## D. Foundation models

**8. Data.** Human video is plentiful and covers diverse tasks but omits precise robot commands. Wearables add motion signals and still require retargeting. Robot episodes offer action labels and embodiment-specific evidence. Cross-embodiment corpora improve coverage while introducing differences in camera layouts, control rates, units and action spaces. Check learning curves on the target task before generalising a reported scaling law. [Robot Learning tutorial](https://arxiv.org/html/2510.12403v1) · [Jim Fan’s 2026 talk](https://www.youtube.com/watch?v=3Y8aq_ofEVs)

**9. VLAs.** Vision–language–action models use cameras, instructions and often robot state to produce actions. RT-2 uses action tokens. π0 uses flow matching for continuous action chunks. GR00T N1 illustrates slower semantic processing paired with faster execution. SmolVLA is a 450M-parameter example with asynchronous inference. Check camera names, joint order, units, action scaling and latency when choosing a checkpoint. [RT-2](https://robotics-transformer2.github.io/) · [π0](https://www.pi.website/blog/pi0) · [GR00T](https://developer.nvidia.com/isaac/gr00t) · [SmolVLA](https://huggingface.co/blog/smolvla)

**10. World models.** Forecast possible future observations or latent states. An action-conditioned model can forecast outcomes for candidate commands. DreamZero is a world-action model that learns to produce future video and actions jointly. Video realism and closed-loop task completion need separate evaluation. Compare against a baseline at the same task conditions and measure inference latency. [DreamZero](https://arxiv.org/abs/2602.15922)

## E. Closing the loop

**11. Learning loops.** Capture versioned observations, actions, timestamps, outcomes and interventions. Review failures and near misses. Turn them into regression cases and reserve separate trials to test generalisation. A development loop changes code, configuration or recovery logic. A training loop feeds experience and labels back into the learned policy. π*0.6 illustrates the latter. Alloy’s RoboE-Bench also tests whether an engineering agent can trace claims to evidence and compare versions. [π*0.6](https://www.pi.website/blog/pistar06) · [RoboE-Bench](https://www.usealloy.ai/benchmark)

**12. Toolbox.** LeRobot with an SO-101 leader/follower setup supports teleoperation, recording and policy workflows. MuJoCo models robot dynamics and contact. ROS 2 connects components with topics, services and actions. tf2 tracks coordinate frames through time. rosbag2 records and replays messages. Reproducing a simulator rollout also needs the scene, configuration and initial state. Antioch offers cloud simulation. Codex can implement, script, evaluate and package the demo. [SO-101](https://huggingface.co/docs/lerobot/so101) · [MuJoCo](https://mujoco.readthedocs.io/en/stable/overview.html) · [ROS 2](https://docs.ros.org/en/jazzy/) · [Antioch](https://antioch.com/) · [Codex](https://developers.openai.com/codex)

## F. Business

**13. Commercial models.** Capital sales, recurring consumables, robots-as-a-service, per-task pricing and fleet software monetise different parts of the deployment. Simple payback equals upfront incremental cost divided by monthly net benefit. Count integration, uptime, maintenance, field support and useful throughput. [Universal Robots ROI guide](https://www.universal-robots.com/blog/calculating-roi-and-payback-period-for-your-robotic-investment/)

**14. SwarmFarm and Waymo.** SwarmFarm illustrates scaling smaller agricultural machines with recurring software revenue and field support. Waymo illustrates geographically phased operation and the importance of fleet utilisation. Its remote agents answer specific requests and the automated driving system decides whether to use that advice. [SwarmFarm field review](https://www.futurefarming.com/tech-in-focus/field-robots/user-review-swarmbot-5-scores-well-after-7-500-hours-on-australian-farm/) · [Waymo remote assistance](https://waymo.com/blog/shorts/advice-not-control-the-role-of-remote-assistance/)

## Apply it to the hackathon

If the event brief suits MuJoCo and a Chrome extension, demo one manipulation task with a measurable end state. Use a scripted baseline to establish the experiment, then add a learned policy if the prompt and available data justify it. Log each run with its seed, policy version, environment, timestamps and outcome. Show a failed grasp, the timestamped evidence, the change to recovery, and results across matching seeds plus a held-out set. An extension can show a replay, the failure timeline and summary metrics. Show run counts and interventions alongside pass rate. Treat hardware transfer as a separate measurement.

**Prompt for terminal Codex**

> Read these notes and the actual event brief. Choose one measurable robotics task that serves the judging criteria. Implement a runnable baseline first. Define success conditions, fixed evaluation seeds, and a run manifest with replay artifacts. Link diagnoses to timestamps and test the proposed change. Report baseline and updated success counts, interventions and timing on matched and held-out conditions. Add an extension if it makes the evidence easier to inspect. Deliver reproducible commands and a short demo path.
