"""Plot measured nominal versus faulty Antioch trajectories from one sweep."""

import argparse
import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

FINGERS = ("thumb", "index", "middle", "ring", "little")
TITLES = {
    "blocked_finger": "Blocked finger",
    "unpowered_servo": "Unpowered servo",
    "weak_servo": "Weak servo",
    "added_resistance": "Added resistance",
    "dropped_commands": "Dropped commands",
    "latency_increase": "Increased latency",
    "wiring_swap": "Wiring swap",
    "camera_shift": "Camera shift",
}


def plot(directory, output, seed):
    with (directory / "index.csv").open() as handle:
        rows = [row for row in csv.DictReader(handle) if row["seed"] == str(seed) and row["file"]]
    baseline = next(row for row in rows if row["name"] == "none")
    nominal = json.loads((directory / baseline["file"]).read_text())
    fig, panels = plt.subplots(4, 2, figsize=(11, 10), sharex=True, constrained_layout=True)
    measurements = {}
    for key, axis in zip(TITLES, panels.flat, strict=True):
        label = TITLES[key]
        axis.grid(alpha=0.18)
        axis.spines[["top", "right"]].set_visible(False)
        row = next((row for row in rows if row["name"] == key and row["test"] == baseline["test"]), None)
        if row is None:
            raise ValueError(f"sweep lacks a completed {key} replay for seed {seed}")
        result = json.loads((directory / row["file"]).read_text())
        if nominal["t"] != result["t"] or nominal["commanded_deg"] != result["commanded_deg"]:
            raise ValueError(f"{row['file']} used a different command trace")
        time = nominal["t"]
        q0 = np.asarray(nominal["joint_deg"])
        q1 = np.asarray(result["joint_deg"])
        px0 = np.array(nominal["camera_marker_px"], dtype=float)
        px1 = np.array(result["camera_marker_px"], dtype=float)
        error_deg = np.abs(q0 - q1)
        error_px = np.linalg.norm(px0 - px1, axis=2)
        if key == "camera_shift":
            finger = np.unravel_index(np.nanargmax(error_px), error_px.shape)[1]
            component = np.nanargmax(np.nanmax(np.abs(px0[:, finger] - px1[:, finger]), axis=0))
            first, second = px0[:, finger, component], px1[:, finger, component]
            axis.set_ylabel(f"Marker {'xy'[component]} (px)")
        else:
            finger = (
                FINGERS.index(result["params"]["finger"])
                if result["params"].get("finger") in FINGERS
                else (np.unravel_index(np.argmax(error_deg), error_deg.shape)[1])
            )
            first, second = q0[:, finger], q1[:, finger]
            axis.set_ylabel("Proximal angle (°)")
        measurements[key] = {
            "run_id": row["run_id"],
            "finger_shown": FINGERS[finger],
            "peak_joint_delta_deg": round(float(np.max(error_deg)), 3),
            "peak_marker_delta_px": round(float(np.nanmax(error_px)), 3),
        }
        axis.plot(time, first, color="#215a8e", lw=2, label="Nominal")
        axis.plot(time, second, color="#d25030", lw=1.7, ls="--", label="Fault")
        axis.set_title(f"{label} · {FINGERS[finger]}", loc="left", fontsize=11, weight="bold")
    panels[0, 1].legend(loc="upper right", frameon=False)
    for axis in panels[-1]:
        axis.set_xlabel("Simulation time (s)")
    fig.suptitle(f"uHand fault replay · Antioch · seed {seed}", fontsize=15, weight="bold")
    fig.savefig(output, dpi=160)
    plt.close(fig)
    return measurements


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--output", type=Path, default=Path("faults_overview.png"))
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    print(json.dumps(plot(args.directory, args.output, args.seed), indent=2))


if __name__ == "__main__":
    main()
