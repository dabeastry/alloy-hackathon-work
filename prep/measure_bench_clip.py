"""Measure early free-flight velocity from a fixed, side-on recording.

Place a reference of known length in the plane of the ball. Use the original
capture frame rate and a clip with one decoded frame per captured frame.
"""

import argparse
import json
import math
import sys
from pathlib import Path

import cv2


def measure(scale, scale_mm, centres, fps):
    px = math.dist(*scale)
    if px == 0:
        raise ValueError("Choose two distinct reference endpoints.")
    if len(centres) < 2:
        raise ValueError("Mark the ball on at least two distinct free-flight frames.")
    mm_per_px = scale_mm / px
    frames = sorted(centres)
    times = [(f - frames[0]) / fps for f in frames]
    mean_t = sum(times) / len(times)
    variance = sum((t - mean_t) ** 2 for t in times)

    def slope(axis):
        # Least-squares displacement per second over the marked window.
        mean_px = sum(centres[f][axis] for f in frames) / len(frames)
        return (
            mm_per_px
            / 1000
            * sum(
                (t - mean_t) * (centres[f][axis] - mean_px)
                for f, t in zip(frames, times)
            )
            / variance
        )

    vx, vy = slope(0), -slope(1)
    return {
        "reference_endpoints_px": scale,
        "reference_length_mm": scale_mm,
        "scale_mm_per_px": mm_per_px,
        "capture_fps": fps,
        "free_flight_centres": [
            {"frame_zero_based": f, "xy_px": centres[f]} for f in frames
        ],
        "window_from_clip_start_s": [frames[0] / fps, frames[-1] / fps],
        "window_duration_s": times[-1],
        "velocity_right_up_m_s": [vx, vy],
        "observed_planar_speed_m_s": math.hypot(vx, vy),
        "method": "Magnitude of least-squares image-plane velocity over marked frames.",
    }


def annotate(cap, start_frame):
    window = "Bench measurement"
    frame = start_frame
    scale = []
    centres = {}
    message = ""
    decoded_frame = None
    factor = 1.0
    height = width = 0
    cv2.namedWindow(window, cv2.WINDOW_AUTOSIZE)

    def mark(event, x, y, flags, data):
        if event == cv2.EVENT_LBUTTONDOWN and 0 <= x < width and 0 <= y < height:
            point = (round(x / factor), round(y / factor))
            if len(scale) < 2:
                scale.append(point)
            else:
                centres[frame] = point

    cv2.setMouseCallback(window, mark)
    while True:
        if frame != decoded_frame:
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame)
            ok, image = cap.read()
            if not ok:
                raise ValueError(f"Cannot decode frame {frame}.")
            factor = min(1.0, 1100 / image.shape[1], 700 / image.shape[0])
            background = cv2.resize(image, None, fx=factor, fy=factor)
            height, width = background.shape[:2]
            decoded_frame = frame
        image = background.copy()
        for point in scale + ([centres[frame]] if frame in centres else []):
            pos = tuple(round(c * factor) for c in point)
            cv2.drawMarker(image, pos, (0, 220, 255), cv2.MARKER_CROSS, 16, 2)
        label = (
            f"Click reference endpoint {len(scale) + 1}/2"
            if len(scale) < 2
            else f"Click free ball centre ({len(centres)} frames marked)"
        )
        # Pad to keep instructions and feedback legible on low-resolution clips.
        image = cv2.copyMakeBorder(
            image, 0, 78, 0, max(0, 680 - image.shape[1]), cv2.BORDER_CONSTANT
        )
        for i, line in enumerate(
            (
                f"Frame {frame}   {label}",
                "A/D: -/+1 frame   J/L: -/+10   X: unmark   R: reset   Enter: save   Q: quit",
                message,
            )
        ):
            cv2.putText(
                image,
                line,
                (6, image.shape[0] - 57 + 23 * i),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1,
            )
        cv2.imshow(window, image)
        key = cv2.waitKey(40) & 255
        if key == 255:
            if cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                return None
            continue
        message = ""
        if key in (13, 10):
            if len(scale) == 2 and math.dist(*scale) > 0 and len(centres) >= 2:
                return scale, centres
            message = (
                "Need two distinct scale endpoints and at least two marked ball frames."
            )
        elif key in (27, ord("q")):
            return None
        elif key == ord("r"):
            scale.clear()
            centres.clear()
        elif key == ord("x"):
            centres.pop(frame, None)
        elif key in map(ord, "adjl"):
            delta = {"a": -1, "d": 1, "j": -10, "l": 10}[chr(key)]
            frame = max(
                0, min(int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) - 1, frame + delta)
            )


def summarise(paths):
    trials = []
    for path in dict.fromkeys(p.resolve() for p in paths):
        data = json.loads(path.read_text())
        speed = data["observed_planar_speed_m_s"]
        if not math.isfinite(speed) or speed < 0:
            raise ValueError(f"Invalid observed speed in {path}.")
        trials.append(
            {
                "result": str(path),
                "source_clip": data["source_clip"],
                "window_from_clip_start_s": data["window_from_clip_start_s"],
                "observed_planar_speed_m_s": speed,
            }
        )
    return {
        "trial_file_count": len(trials),
        "highest_observed_early_flight": max(
            trials, key=lambda trial: trial["observed_planar_speed_m_s"]
        ),
    }


def main():
    if sys.argv[1:2] == ["summary"]:
        parser = argparse.ArgumentParser(description="Summarise one result per throw.")
        parser.add_argument("results", nargs="+", type=Path)
        paths = parser.parse_args(sys.argv[2:]).results
        try:
            print(json.dumps(summarise(paths), indent=2))
        except (ValueError, TypeError, KeyError, OSError) as exc:
            parser.error(f"Invalid trial result: {exc}")
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--capture-fps", type=float, required=True)
    parser.add_argument("--scale-mm", type=float, required=True)
    parser.add_argument("--start-frame", type=int, default=0)
    parser.add_argument(
        "--landing-distance-mm",
        type=float,
        help="Measured horizontal distance from release to first landing",
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    for value in (args.capture_fps, args.scale_mm):
        if not math.isfinite(value) or value <= 0:
            parser.error(
                "Capture fps and reference length must be positive and finite."
            )
    if args.start_frame < 0:
        parser.error("Start frame must be at least zero.")
    distance = args.landing_distance_mm
    if distance is not None and (not math.isfinite(distance) or distance < 0):
        parser.error("Landing distance must be nonnegative and finite.")
    if args.output.exists():
        parser.error("Choose a new output filename to preserve earlier trials.")

    cap = cv2.VideoCapture(str(args.video))
    try:
        if not cap.isOpened():
            parser.error(f"Cannot open {args.video}.")
        playback_fps = cap.get(cv2.CAP_PROP_FPS)
        selected = annotate(cap, args.start_frame)
        if selected is None:
            return
        scale, centres = selected
        result = measure(scale, args.scale_mm, centres, args.capture_fps)
    except (cv2.error, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    finally:
        cap.release()
        cv2.destroyAllWindows()
    result.update(
        {
            "source_clip": str(args.video),
            "container_playback_fps": playback_fps
            if math.isfinite(playback_fps)
            else None,
            "reported_horizontal_release_to_first_landing_mm": distance,
        }
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as handle:
        handle.write(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(
        f"Observed planar speed {result['observed_planar_speed_m_s']:.3f} m/s. Saved {args.output}."
    )


if __name__ == "__main__":
    main()
