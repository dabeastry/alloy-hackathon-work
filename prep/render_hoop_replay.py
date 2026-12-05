"""Render Antioch's logged ball positions and recorded hoop verdicts to an offline GIF."""

import argparse
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDTH = 780
PANEL_HEIGHT = 220
HEADER = 80
INK = "#182c35"
MUTED = "#56636b"
RIM = "#bd5631"
TRACE = "#216b85"


def font(size):
    try:
        return ImageFont.truetype("DejaVuSans.ttf", size)
    except OSError:
        return ImageFont.load_default(size=size)


def project(point):
    # Orthographic view from the front, a little above the hoop.
    x, y, z = point
    return x, z * 0.96 + y * 0.28


def render(log, destination):
    trials = log["trials"]
    dt = log["physics_dt_s"]
    if not trials or not all(trial["positions_m"] for trial in trials) or dt <= 0:
        raise ValueError("Provide at least one position per trial and a positive physics timestep.")
    cx, cy, cz = log["rim_center_m"]
    radius = log["rim_inner_radius_m"]
    ball_radius = log["ball_radius_m"]
    ring = []
    for i in range(73):
        angle = 2 * math.pi * i / 72
        ring.append(project((cx + radius * math.cos(angle), cy + radius * math.sin(angle), cz)))
    tracks = [[project(point) for point in trial["positions_m"]] for trial in trials]
    scene = ring + [point for track in tracks for point in track]
    left = min(x for x, _ in scene) - ball_radius
    right = max(x for x, _ in scene) + ball_radius
    low = min(z for _, z in scene) - ball_radius
    high = max(z for _, z in scene) + ball_radius
    scale = min((WIDTH - 90) / max(right - left, 0.001), (PANEL_HEIGHT - 70) / max(high - low, 0.001))

    def screen(point, top):
        x, z = point
        return WIDTH / 2 + (x - (left + right) / 2) * scale, top + 45 + (high - z) * scale

    title_font, label_font, body_font = font(26), font(18), font(15)
    canvas = Image.new("RGB", (WIDTH, HEADER + PANEL_HEIGHT * len(trials)), "#f8f7f2")
    draw = ImageDraw.Draw(canvas)
    draw.text((24, 12), "Hoop trial replay", fill=INK, font=title_font)
    draw.text((24, 48), "Recorded ball paths from the physics simulation", fill=MUTED, font=body_font)
    ball_px = max(2, ball_radius * scale)
    paths = []
    for row, (trial, track) in enumerate(zip(trials, tracks, strict=True)):
        top = HEADER + row * PANEL_HEIGHT
        draw.line((20, top, WIDTH - 20, top), fill="#b8c2bd")
        draw.text((24, top + 10), trial["preset"], fill=INK, font=label_font)
        draw.line([screen(point, top) for point in ring], fill=RIM, width=4)
        paths.append([screen(point, top) for point in track])

    last = max(map(len, tracks)) - 1
    stride = max(1, round(0.04 / dt), math.ceil(last / 100))
    indexes = list(range(0, last + 1, stride))
    if indexes[-1] != last:
        indexes.append(last)
    frames, durations = [], []
    for n, step in enumerate(indexes):
        image = canvas.copy()
        pen = ImageDraw.Draw(image)
        pen.text((WIDTH - 24, 22), f"{step * dt:.2f} s", fill=MUTED, font=label_font, anchor="ra")
        for row, (trial, path) in enumerate(zip(trials, paths, strict=True)):
            end = min(step + 1, len(path))
            if end > 1:
                pen.line(path[:end], fill=TRACE, width=3)
            x, y = path[end - 1]
            pen.ellipse((x - ball_px, y - ball_px, x + ball_px, y + ball_px), fill="#ef9b42", outline=INK)
            if end == len(path):
                verdict, color = ("Scored", "#267047") if trial["scored"] else ("Missed", "#8b432f")
                pen.text((WIDTH - 24, HEADER + row * PANEL_HEIGHT + 10), verdict, fill=color,
                         font=label_font, anchor="ra")
        frames.append(image)
        delay = 1800 if step == last else max(10, round((indexes[n + 1] - step) * dt * 1000))
        durations.append(delay)
    frames[0].save(destination, format="GIF", save_all=True, append_images=frames[1:],
                   duration=durations, loop=0, disposal=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(json.loads(args.recording.read_text()), args.output)
