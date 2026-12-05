"""Play recorded Antioch ball positions in MuJoCo with the release points aligned."""

import argparse
import json
import time
import xml.etree.ElementTree as ET
from itertools import pairwise
from pathlib import Path
from threading import Event

import mujoco
import numpy as np

COLORS = ["0.98 0.52 0.19 1", "0.1 0.78 0.76 1", "0.77 0.59 1 1"]


def scene(trials, artifact):
    radius = artifact["ball_radius_m"]
    root = ET.Element("mujoco")
    ET.SubElement(root, "visual").append(
        ET.Element("global", offwidth="840", offheight="460")
    )
    ET.SubElement(root.find("visual"), "headlight", ambient=".55 .55 .55")
    world = ET.SubElement(root, "worldbody")
    ET.SubElement(world, "light", pos="-.3 -.1 1", dir="0 0 -1", diffuse="1 1 1")
    ET.SubElement(world, "geom", type="plane", size="1 1 .01", rgba=".21 .25 .29 1")
    for cm in range(0, 51, 5):
        ET.SubElement(
            world,
            "geom",
            type="box",
            pos=f"{-cm / 100} 0 .001",
            size=".001 .09 .001",
            rgba=".55 .57 .60 1",
        )
    if "rim_center_m" in artifact:
        center = np.array(artifact["rim_center_m"])
        angles = np.linspace(0, 2 * np.pi, 33)
        circle = center + (artifact["rim_inner_radius_m"] + 0.003) * np.stack(
            (np.cos(angles), np.sin(angles), np.zeros_like(angles)), axis=1
        )
        for a, b in pairwise(circle):
            ET.SubElement(
                world,
                "geom",
                type="capsule",
                size=".003",
                fromto=" ".join(map(str, np.r_[a, b])),
                rgba=".9 .5 .15 1",
            )
    for i, _ in enumerate(trials):
        body = ET.SubElement(world, "body", name=f"ball{i}", mocap="true")
        ET.SubElement(body, "geom", type="sphere", size=str(radius), rgba=COLORS[i])
    model = mujoco.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
    return model, mujoco.MjData(model)


def camera(cam, archived):
    cam.lookat[:] = [-0.22, 0, 0.115]
    cam.distance, cam.azimuth, cam.elevation = 0.77, 88, -14
    if archived:
        cam.lookat[:] = [-0.10, 0, 0.19]
        cam.distance = 1.1


def set_frame(model, data, paths, frame):
    for i, path in enumerate(paths):
        data.mocap_pos[i] = path[frame]
    mujoco.mj_forward(model, data)


def draw_paths(scene, paths, frame):
    for color, points in zip(COLORS, paths, strict=False):
        rgba = np.fromstring(color, sep=" ")
        history = list(points[: frame + 1 : 4])
        if frame % 4:
            history.append(points[frame])
        for a, b in pairwise(history):
            geom = scene.geoms[scene.ngeom]
            mujoco.mjv_initGeom(
                geom,
                mujoco.mjtGeom.mjGEOM_LINE,
                np.zeros(3),
                a,
                np.eye(3).ravel(),
                rgba,
            )
            mujoco.mjv_connector(geom, mujoco.mjtGeom.mjGEOM_LINE, 2.5, a, b)
            scene.ngeom += 1


def playback(trials):
    paths = []
    for i, trial in enumerate(trials):
        points = np.array(trial["positions_m"])
        if "height_offset_mm" in trial:
            points[:, 1] += (i - 1) * 0.065 - points[0, 1]
        paths.append(points)
    return paths


def label(trials):
    return "    ".join(
        f"{color}: {row['delay_s']:g} s"
        for color, row in zip(("Orange", "Teal", "Violet"), trials, strict=True)
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path)
    parser.add_argument("--gif", type=Path)
    args = parser.parse_args()
    artifact = json.loads(args.artifact.read_text())
    rows = artifact["trials"]
    archived = "rim_center_m" in artifact
    if archived:
        offsets = [0]
        group = {0: rows}
        title = "Earlier Antioch hoop run"
        key = "Orange: low  |  Teal: high"
    else:
        offsets = sorted({row["height_offset_mm"] for row in rows})
        group = {
            k: sorted(
                (r for r in rows if r["height_offset_mm"] == k),
                key=lambda r: r["delay_s"],
            )
            for k in offsets
        }
        title = "Antioch bench flight batch"
        key = label(group[0])
    trials = group[0]
    model, data = scene(trials, artifact)
    paths = playback(trials)
    frames = len(paths[0])
    dt = artifact["physics_dt_s"]
    if args.gif:
        from PIL import Image, ImageDraw, ImageFont

        cam = mujoco.MjvCamera()
        camera(cam, archived)
        font = ImageFont.truetype("DejaVuSans.ttf", 16)
        images = []
        with mujoco.Renderer(model, height=460, width=840) as renderer:
            for frame in range(0, frames, 3):
                set_frame(model, data, paths, frame)
                renderer.update_scene(data, camera=cam)
                draw_paths(renderer.scene, paths, frame)
                image = Image.fromarray(renderer.render().copy())
                draw = ImageDraw.Draw(image)
                draw.text(
                    (16, 16),
                    title,
                    fill="white",
                    font=font,
                )
                draw.text((16, 40), key, fill="white", font=font)
                draw.text(
                    (16, 64),
                    f"Recorded time {frame * dt:.3f} s   |   Floor marks every 5 cm",
                    fill="white",
                    font=font,
                )
                images.append(image)
        images[0].save(
            args.gif,
            save_all=True,
            append_images=images[1:],
            duration=[50] * (len(images) - 1) + [900],
            loop=0,
        )
        return
    from mujoco import viewer

    change = Event()
    paused = Event()
    index = offsets.index(0)

    def press(code):
        nonlocal index
        if code in (262, 263):
            index = (index + (1 if code == 262 else -1)) % len(offsets)
            change.set()
        if code == 32:
            if paused.is_set():
                paused.clear()
            else:
                paused.set()

    with viewer.launch_passive(
        model, data, key_callback=press, show_left_ui=False, show_right_ui=False
    ) as gui:
        camera(gui.cam, archived)
        frame = 0
        while gui.is_running():
            if change.is_set():
                paths = playback(group[offsets[index]])
                change.clear()
                frame = 0
            set_frame(model, data, paths, min(frame, frames - 1))
            with gui.lock():
                gui.user_scn.ngeom = 0
                draw_paths(gui.user_scn, paths, min(frame, frames - 1))
            gui.set_texts(
                (
                    None,
                    None,
                    f"{title}  |  {key}\n"
                    + ("" if archived else f"Height offset {offsets[index]:+} mm"),
                    "Space: pause" if archived else "Left/right: height   Space: pause",
                )
            )
            gui.sync()
            if not paused.is_set():
                frame = (frame + 1) % (frames + 30)
            time.sleep(1 / 60)


if __name__ == "__main__":
    main()
