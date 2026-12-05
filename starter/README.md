# Alloy Robotics Hackathon × Antioch

Antioch lets you develop robotics simulations on your laptop and run them on
cloud GPUs with Isaac Sim or Isaac Lab. Use the console to view simulations,
inspect results, and manage assets. No local GPU or Isaac installation is needed.

## Start here

1. **Accept your email invitation to the Antioch Console** using the invited
   address. Open the [Antioch Console](https://console.antioch.com/?org_id=org_HnzN6KJUhcYpReO2)
   and select **Alloy Robotics Hackathon**. Ask an organizer if your invite is missing.
2. **Use the [documentation inside the Antioch Console](https://console.antioch.com/docs/quickstart/welcome-to-antioch)
   for main onboarding and platform usage.** Start with
   [SDK setup](https://console.antioch.com/docs/quickstart/install-the-sdk) and
   [agent setup](https://console.antioch.com/docs/quickstart/set-up-your-agent).
3. Follow the [hackathon starter setup](docs/onboarding.md) to run the examples
   in this repo, or use your own project with Antioch.

## Assets and robots

- **Alloy catalog:** in the console, open **Assets → Organization**. At the root
  you'll find scenes, robots, props, warehouse kits, and articulated mechanisms
  across several folders—not just `hackathon/`.
- **NVIDIA library:** use Isaac's stock robots, environments, and props directly
  from NVIDIA; the full library is not copied into Alloy.
- **Bring your own robot:** open-source digital twins are welcome. A URDF with
  its referenced meshes is a valid starting point; ask your Antioch-enabled
  agent to convert it to USD and check scale, joints, and physics.

See [Assets and robots](docs/assets.md) for the short catalog, library links,
and an example conversion prompt.

## Choose a project

**SO-101 is optional.** Hardware is not required to participate.

| Goal | Start with |
| --- | --- |
| Run a simulation without hardware | [Starter setup](docs/onboarding.md#run-the-hackathon-starter) and `sim/smoke.py` |
| Test Allegro Hand finger motion locally | [Local MuJoCo example](#test-an-allegro-hand-locally) |
| Control a simulated SO-101 from a physical leader | [Optional SO-101 guide](docs/so101.md) |
| Collect demonstrations or explore training | [Data and training](docs/data-and-training.md) |
| Find simulator and robot APIs | [External documentation](docs/resources.md#external-documentation) |

[Antioch documentation links](docs/resources.md#antioch-console-documentation) ·
[Troubleshooting](docs/troubleshooting.md) · [Validation status](docs/validation.md)

The examples pin Python 3.12, Antioch 0.6.21, Isaac Sim 6.0.1, and optional
LeRobot 0.6.1. Keep downloaded assets, credentials, and generated data out of
commits; see [sources and asset usage](UPSTREAM.md).

## Test an Allegro Hand locally

From `starter/`, download the right-hand model and run the finger check:

```bash
uv run examples/local_mujoco/allegro_hand.py --download
```

The example uses MuJoCo 3.8.0 and downloads the right-hand scene, meshes, and
BSD-2-Clause license from [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/da76818e269b82289eba39808e2fb91d679d6994/wonik_allegro)
into the ignored `models/wonik_allegro/` directory. The check commands the
index finger's proximal joint to 0.40 rad and prints the measured angle.
On later runs, omit `--download`. Add `--view` on a graphical desktop to open
the interactive viewer after the check. On Linux the example selects NVIDIA
PRIME offload for OpenGL rendering. Standard MuJoCo still computes physics on
the CPU.

To grip or throw a ball with four fingers, run one of these commands:

```bash
uv run examples/local_mujoco/allegro_hand.py --hold --view
uv run examples/local_mujoco/allegro_hand.py --throw --view
```

This local scene adds a simulated little finger to the stock Allegro hand and
spaces the four fingers evenly. The middle and ring fingers lift under the
76 mm, 12 g ball, while the index and little fingers curl in around it. The
thumb keeps its rest command. Both modes check that the ball is supported
solely by opposing contacts from all four fingers. In throw mode, the wrist
lowers the fingertips while the hand grips the ball, then swings upward as the
fingers open. The ball must land at least 50 cm forward of its release point,
in the direction from wrist to fingertips. Omit `--view` to run the physics
checks without a window.

To watch the stock Allegro hand catch and hold a ball in Isaac Sim, run this
from `starter/` and open the simulator viewer in Antioch Mission Control:

```bash
uv run antioch scenario run hand_ball_hold --stream --set live_view=true
```

The check releases a free 50 mm diameter ball into the curled fingers and
measures the hold for one simulated second. The viewer then pauses on the
held pose for 90 seconds so you can inspect it from different angles.
