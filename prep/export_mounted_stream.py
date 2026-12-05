"""Export the visible MuJoCo hand and recorded cloud ball motion for Isaac playback."""

import argparse
import hashlib
from pathlib import Path

import mujoco
import numpy as np
from bench_range_world import RANGES_CM
from view_middle_finger import (
    TRIAL_TIME,
    CloudFlightTrial,
    load_cloud_flights,
    load_scene,
    reset_trial,
    step,
)


def export(recording, output, delay, *, all_presets=False):
    scene = load_scene(bench_range=True)
    hand = load_scene(bench_range=True, hand_only=True)
    recordings = load_cloud_flights(recording)
    delays = sorted(recordings[1]) if all_presets else [delay]
    data = mujoco.MjData(scene)
    visible = np.flatnonzero(
        (scene.geom_rgba[:, 3] > 0) & np.isin(scene.geom_group, [0, 1, 2, 4])
    )
    names = [scene.geom(i).name for i in visible]
    shapes = [
        mujoco.mjtGeom(scene.geom_type[i]).name.removeprefix("mjGEOM_").lower()
        for i in visible
    ]
    archive = {
        "names": np.array(names),
        "types": np.array(shapes),
        "rgba": scene.geom_rgba[visible],
        "size": scene.geom_size[visible],
        "fps": 50,
        "preset_delays_s": delays,
        "bench_ranges_cm": [RANGES_CM[d] for d in delays],
        "schema_version": 1,
        "source": "Mounted MuJoCo hand; nominal ball poses from Antioch Isaac Sim PhysX",
        "cloud_run_id": recording.parent.name,
        "flight_sha256": hashlib.sha256(recording.read_bytes()).hexdigest(),
    }
    for slot, geom in enumerate(visible):
        if shapes[slot] != "mesh":
            continue
        mesh = scene.geom_dataid[geom]
        start_v, start_f = scene.mesh_vertadr[mesh], scene.mesh_faceadr[mesh]
        vertices = scene.mesh_vert[start_v : start_v + scene.mesh_vertnum[mesh]]
        faces = scene.mesh_face[start_f : start_f + scene.mesh_facenum[mesh]]
        if faces.min() < 0 or faces.max() >= len(vertices):
            raise ValueError(f"Nonlocal mesh indices for {names[slot]}")
        archive[f"v_{slot}"] = vertices
        archive[f"f_{slot}"] = faces

    stride = round(1 / (archive["fps"] * scene.opt.timestep))
    if not np.isclose(stride * scene.opt.timestep * archive["fps"], 1):
        raise ValueError("Export frame grid must align with the MuJoCo timestep")
    positions, rotations = [], []
    starts, releases, ends = [], [], []
    for preset in delays:
        trial = CloudFlightTrial(preset, recordings, hand)
        reset_trial(scene, data, trial)
        starts.append(len(positions))
        for tick in range(round(TRIAL_TIME / scene.opt.timestep)):
            if tick % stride == 0:
                positions.append(data.geom_xpos[visible].copy())
                quats = np.empty((len(visible), 4))
                for i, geom in enumerate(visible):
                    mujoco.mju_mat2Quat(quats[i], data.geom_xmat[geom])
                rotations.append(quats)
            step(scene, data, trial)
        if not trial.ended:
            raise ValueError("Incomplete recorded cloud motion")
        releases.append(trial.zero_time)
        ends.append(trial.zero_time + (len(trial.track) - 1) * trial.frame_dt)
    if len(delays) == 1:
        archive.update(
            preset_delay_s=delays[0],
            cloud_release_time_s=releases[0],
            cloud_recording_end_s=ends[0],
        )
    archive.update(
        positions=np.asarray(positions, dtype=np.float32),
        quats=np.asarray(rotations, dtype=np.float32),
        preset_start_frames=starts,
        preset_cloud_release_times_s=releases,
        preset_cloud_recording_ends_s=ends,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(".tmp.npz")
    np.savez_compressed(temporary, **archive)
    temporary.replace(output)
    print(
        f"{len(positions)} frames, {len(visible)} visible geoms, {shapes.count('mesh')} meshes, {output.stat().st_size} bytes"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path)
    parser.add_argument("output", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--all-presets",
        action="store_true",
        help="Cycle all nominal recorded bench presets",
    )
    mode.add_argument(
        "--delay-factor", choices=(0.0, 0.15, 0.3), default=0.15, type=float
    )
    args = parser.parse_args()
    export(args.recording, args.output, args.delay_factor, all_presets=args.all_presets)
