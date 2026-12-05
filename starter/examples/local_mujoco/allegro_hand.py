# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["mujoco==3.8.0"]
# ///
"""Exercise the right Allegro Hand in local MuJoCo."""

import argparse
import os
import sys
from math import ceil, isfinite
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

MODEL_REVISION = "da76818e269b82289eba39808e2fb91d679d6994"
MODEL_URL = (
    f"https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{MODEL_REVISION}/wonik_allegro"
)
MODEL_DIR = Path(__file__).resolve().parents[2] / "models" / "wonik_allegro"
SCENE = MODEL_DIR / "scene_right.xml"
MODEL_FILES = (
    "LICENSE",
    "scene_right.xml",
    "right_hand.xml",
    "assets/base_link.stl",
    "assets/link_0.0.stl",
    "assets/link_1.0.stl",
    "assets/link_2.0.stl",
    "assets/link_3.0.stl",
    "assets/link_3.0_tip.stl",
    "assets/link_12.0_right.stl",
    "assets/link_13.0.stl",
    "assets/link_14.0.stl",
    "assets/link_15.0.stl",
    "assets/link_15.0_tip.stl",
)


def download_model() -> None:
    MODEL_DIR.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=MODEL_DIR.parent) as staging_dir:
        for filename in MODEL_FILES:
            destination = MODEL_DIR / filename
            if destination.is_file():
                continue
            staged_file = Path(staging_dir) / Path(filename).name
            with urlopen(f"{MODEL_URL}/{filename}", timeout=30) as response:
                staged_file.write_bytes(response.read())
            destination.parent.mkdir(parents=True, exist_ok=True)
            staged_file.replace(destination)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="Download the required model files")
    motion = parser.add_mutually_exclusive_group()
    motion.add_argument("--throw", action="store_true", help="Grip and throw a lightweight ball")
    motion.add_argument("--hold", action="store_true", help="Grip and keep holding a lightweight ball")
    parser.add_argument("--view", action="store_true", help="Open the interactive viewer after the check")
    args = parser.parse_args()

    if args.download:
        download_model()
    if any(not (MODEL_DIR / filename).is_file() for filename in MODEL_FILES):
        parser.error("Allegro model files are missing. Run once with --download.")

    if args.view and sys.platform == "linux":
        # Select the NVIDIA OpenGL driver before MuJoCo or GLFW loads OpenGL.
        os.environ["__NV_PRIME_RENDER_OFFLOAD"] = "1"
        os.environ["__GLX_VENDOR_LIBRARY_NAME"] = "nvidia"

    import mujoco

    if args.throw or args.hold:
        from allegro_throw import check_throw, make_scene, view_throw

        model = make_scene(SCENE)
        data = mujoco.MjData(model)
        check_throw(model, data, hold_only=args.hold)
        if args.view:
            view_throw(model, data, hold_only=args.hold)
        return

    model = mujoco.MjModel.from_xml_path(str(SCENE))
    data = mujoco.MjData(model)
    actuator = model.actuator("ffa1")
    joint = data.joint("ffj1")
    lower, upper = actuator.ctrlrange
    target = 0.40
    if not lower <= target <= upper:
        raise SystemExit(f"Target {target} rad is outside the actuator range [{lower}, {upper}]")

    steps_per_second = ceil(1.0 / model.opt.timestep)
    mujoco.mj_step(model, data, nstep=steps_per_second)
    initial = float(joint.qpos[0])
    data.ctrl[actuator.id] = target
    mujoco.mj_step(model, data, nstep=steps_per_second)
    measured = float(joint.qpos[0])

    print(f"ffj1 (rad)  start={initial:.3f}  target={target:.3f}  measured={measured:.3f}")
    if not isfinite(measured) or measured - initial < 0.20 or abs(measured - target) > 0.08:
        raise SystemExit("FAIL: the index finger did not track its position command")
    print("PASS: the index finger moved and tracked its position command")

    if args.view:
        from mujoco import viewer

        viewer.launch(model, data)


if __name__ == "__main__":
    main()
