"""Render a recorded random-goal sequence with its original CAD geometry to H.264."""

import argparse
import os
import subprocess
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")

import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from view_middle_finger import load_scene

WIDTH, HEIGHT = 1280, 720
FPS = 30


def font(size, weight="Regular"):
    return ImageFont.truetype(f"/usr/share/fonts/truetype/lato/Lato-{weight}.ttf", size)


def camera(model, positions, names):
    """Fit all recorded moving objects in one fixed, elevated three-quarter view."""
    cam = mujoco.MjvCamera()
    mujoco.mjv_defaultCamera(cam)
    cam.azimuth, cam.elevation = 98, -23
    azimuth, elevation = np.radians([cam.azimuth, cam.elevation])
    forward = np.array(
        [
            np.cos(azimuth) * np.cos(elevation),
            np.sin(azimuth) * np.cos(elevation),
            np.sin(elevation),
        ]
    )
    right = np.cross(forward, [0, 0, 1])
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    pts = positions[:, ~np.isin(names, ["table", "ball"])].reshape(-1, 3)
    # Margin includes the extents of the backboard and meshes around their origins.
    coords = np.column_stack((pts @ right, pts @ up, pts @ forward))
    midpoint = (coords.min(axis=0) + coords.max(axis=0)) * 0.5
    center = midpoint[0] * right + midpoint[1] * up + midpoint[2] * forward
    p = pts - center
    fov = np.tan(np.radians(model.vis.global_.fovy / 2))
    horizontal = (np.abs(p @ right) + 0.055) / (fov * WIDTH / HEIGHT * 0.90)
    vertical = (np.abs(p @ up) + 0.025) / (fov * 0.81)
    cam.distance = float(np.max(np.maximum(horizontal, vertical) - p @ forward))
    cam.lookat[:] = center
    return cam


def add_geom(scene, kind, size, pos, mat, color):
    geom = scene.geoms[scene.ngeom]
    mujoco.mjv_initGeom(geom, kind, size, pos, mat, color)
    scene.ngeom += 1
    return geom


def line(scene, a, b, size, color):
    kind = mujoco.mjtGeom.mjGEOM_LINE
    geom = add_geom(scene, kind, np.zeros(3), a, np.eye(3).ravel(), color)
    mujoco.mjv_connector(geom, kind, size, a, b)


def render(source, dest, preview=None, max_frames=None):
    with np.load(source, allow_pickle=False) as a:
        names, positions, quats = (a[k] for k in ("names", "positions", "quats"))
        sample_fps = float(a["fps"])
        starts = a["shot_starts"] if "shot_starts" in a else np.array([0])
        timeline = {
            k: a[k]
            for k in (
                "shot_drop_end",
                "shot_turn_end",
                "shot_release",
                "shot_crossing",
                "yaw_deg",
            )
            if k in a
        }
        kinds, sizes, colors = [a[k] for k in ("types", "size", "rgba")]
    model = load_scene(bench_range=True)
    model.vis.global_.offwidth = WIDTH
    model.vis.global_.offheight = HEIGHT
    model.vis.headlight.ambient[:] = [0.52, 0.52, 0.52]
    model.vis.headlight.diffuse[:] = [0.58, 0.58, 0.58]
    model.vis.quality.shadowsize = 2048
    model.geom("table").rgba[:] = [0.19, 0.25, 0.28, 1]
    model.geom("table").size[:2] = [4, 4]
    model.geom("ball").rgba[:] = [1, 0.67, 0.17, 1]
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    geom_ids = np.array(
        [mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, str(n)) for n in names]
    )
    native = geom_ids >= 0
    extra = np.flatnonzero(~native)
    ball = names.tolist().index("ball")
    mat = np.empty((len(names), 9))
    ends = list(starts[1:]) + [len(positions)]
    cameras = [
        camera(model, positions[start:end], names)
        for start, end in zip(starts, ends, strict=True)
    ]
    options = mujoco.MjvOption()
    options.geomgroup[:] = [1, 1, 1, 0, 1, 0]
    title, label, small = font(28, "Bold"), font(17, "Bold"), font(15)
    dest.parent.mkdir(parents=True, exist_ok=True)
    stop = len(positions) if max_frames is None else min(len(positions), max_frames)
    frames = np.minimum(
        (np.arange(0, stop / sample_fps, 1 / FPS) * sample_fps).round().astype(int),
        stop - 1,
    )
    preview_frame = len(frames) // 2
    if "shot_crossing" in timeline:
        # Use a descending ball on its approach to the hoop for the cover image.
        shot = len(starts) // 2
        approach = timeline["shot_crossing"][shot] - round(0.1 * sample_fps)
        preview_frame = int(np.argmin(np.abs(frames - approach)))
    temp = dest.with_suffix(".tmp.mp4")
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{WIDTH}x{HEIGHT}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "veryfast",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(temp),
    ]
    with (
        mujoco.Renderer(model, height=HEIGHT, width=WIDTH) as renderer,
        subprocess.Popen(args, stdin=subprocess.PIPE) as video,
    ):
        for frame_index, i in enumerate(frames):
            data.geom_xpos[geom_ids[native]] = positions[i, native]
            for j, q in enumerate(quats[i]):
                mujoco.mju_quat2Mat(mat[j], q)
            data.geom_xmat[geom_ids[native]] = mat[native]
            shot = np.searchsorted(starts, i, side="right") - 1
            renderer.update_scene(data, camera=cameras[shot], scene_option=options)
            world = renderer.scene
            for j in extra:
                kind = getattr(mujoco.mjtGeom, "mjGEOM_" + str(kinds[j]).upper())
                add_geom(world, kind, sizes[j], positions[i, j], mat[j], colors[j])
            for tick in np.arange(-1.0, 1.01, 0.1):
                line(
                    world,
                    [tick, -1, 0.00035],
                    [tick, 1, 0.00035],
                    1,
                    [0.32, 0.40, 0.43, 0.55],
                )
                line(
                    world,
                    [-1, tick, 0.00035],
                    [1, tick, 0.00035],
                    1,
                    [0.32, 0.40, 0.43, 0.55],
                )
            phase = ""
            if timeline:
                drop, turn, release, cross = [
                    timeline[k][shot]
                    for k in (
                        "shot_drop_end",
                        "shot_turn_end",
                        "shot_release",
                        "shot_crossing",
                    )
                ]
                if i <= drop:
                    phase = "Goal drops"
                elif i <= turn:
                    phase = "Base turns"
                elif i < release:
                    phase = "Finger stroke"
                elif i < cross:
                    phase = "Ball in flight"
                else:
                    phase = "Through the hoop"
                if release <= i <= cross + 10:
                    trail = positions[max(int(release), i - 8) : i + 1, ball]
                    for k in range(1, len(trail)):
                        line(
                            world,
                            trail[k - 1],
                            trail[k],
                            2.7,
                            [1, 0.75, 0.31, 0.7 * k / len(trail)],
                        )
            image = Image.fromarray(renderer.render())
            draw = ImageDraw.Draw(image, "RGBA")
            draw.rectangle((0, 0, WIDTH, 70), fill=(14, 25, 31, 239))
            draw.text((30, 16), "Random hoop challenge", font=title, fill="#f3f6f4")
            draw.text(
                (WIDTH - 30, 23),
                f"PLACEMENT   {shot + 1} / {len(starts)}",
                font=label,
                anchor="ra",
                fill="#b9d2d4",
            )
            if phase:
                draw.rounded_rectangle(
                    (
                        28,
                        HEIGHT - 58,
                        28 + draw.textlength(phase, font=label) + 30,
                        HEIGHT - 20,
                    ),
                    radius=9,
                    fill=(14, 25, 31, 215),
                )
                draw.text((42, HEIGHT - 50), phase, font=label, fill="#f7f8f3")
            draw.text(
                (WIDTH - 30, HEIGHT - 36),
                "SIMULATED REPLAY",
                font=small,
                anchor="ra",
                fill="#dce6e6",
                stroke_width=1,
                stroke_fill="#26383d",
            )
            if preview and frame_index == preview_frame:
                image.save(preview)
            video.stdin.write(image.tobytes())
        video.stdin.close()
        if video.wait() != 0:
            raise RuntimeError("Video encoding failed")
    temp.replace(dest)
    print(f"{dest}  {len(frames)} frames  {len(frames) / FPS:.2f} s  {WIDTH}×{HEIGHT}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--preview", type=Path)
    parser.add_argument("--max-frames", type=int)
    args = parser.parse_args()
    render(args.source, args.output, args.preview, args.max_frames)
