"""Stage randomized virtual goal drops around recorded ball flights for screen recording."""

import argparse
import json
import secrets
from pathlib import Path

import numpy as np

OPENING = np.array([-0.09, 0.151, 0.035])  # opening site in the CAD bench export
RIM_HEIGHT = 0.12


def rotate(points, degrees):
    a = np.deg2rad(degrees)
    c, s = np.cos(a), np.sin(a)
    return points @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])


def orient(quats, degrees):
    a = np.deg2rad(degrees / 2)
    c, s = np.cos(a), np.sin(a)
    w, x, y, z = quats.T
    return np.column_stack((c * w - s * z, c * x - s * y, c * y + s * x, c * z + s * w))


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def build(file, output, seed):
    with np.load(file, allow_pickle=False) as archive:
        a = dict(archive)
    p, q = a.pop("positions"), a.pop("quats")
    names = a["names"].tolist()
    ball = names.index("ball")
    goal = [names.index("cad_rim"), names.index("cad_backboard")]
    arm = [
        i
        for i, n in enumerate(names)
        if n not in ("table", "lidar_case", "lidar_head", "cad_rim", "cad_backboard")
    ]
    board = goal[1]
    # Put the CAD ground foot on a narrow riser, behind the side-mounted board.
    leg_offset = rotate((p[0, board] - OPENING)[None, :], -90)[0]
    extras = ["goal_riser", "base_index"]
    a["names"] = np.array(names + extras)
    a["types"] = np.append(a["types"], ["box", "box"])
    a["size"] = np.vstack(
        (
            a["size"],
            [[0.053, 0.012, (RIM_HEIGHT - OPENING[2]) / 2], [0.014, 0.004, 0.0015]],
        )
    )
    a["rgba"] = np.vstack(
        (a["rgba"], [[0.32, 0.40, 0.44, 1.0], [0.94, 0.69, 0.17, 1.0]])
    )
    rng = np.random.default_rng(seed)
    # Sample each sector once. Alternate sides so the audience can see each turn.
    sectors = np.linspace(-40.5, 40.5, 10) + rng.uniform(-1.5, 1.5, 10)
    left, right = rng.permutation(sectors[:5]), rng.permutation(sectors[5:])
    yaw = np.column_stack((left, right)).ravel()
    if rng.integers(2):
        yaw = -yaw
    bank = np.array_split(np.arange(len(p)), a["preset_start_frames"][1:])
    tracks = np.resize(rng.permutation(len(bank)), len(yaw))
    fps = int(a["fps"])
    previous = yaw[-1]
    pos, quat = [], []
    stats = {
        k: []
        for k in (
            "shot_starts",
            "shot_drop_end",
            "shot_turn_end",
            "shot_release",
            "shot_crossing",
            "shot_end",
            "hoop_centres",
        )
    }
    for degrees, indices in zip(yaw, tracks, strict=True):
        track = bank[indices]
        release = int(np.ceil(a["preset_cloud_release_times_s"][indices] * fps))
        # Place the virtual hoop on a descending recorded arc, then rotate the whole
        # scene. This is staging for the demo and provides no hardware commands.
        xyzt = p[track, ball]
        j = next(
            k
            for k in range(release, len(track) - 1)
            if xyzt[k, 2] > RIM_HEIGHT >= xyzt[k + 1, 2]
        )
        f = (RIM_HEIGHT - xyzt[j, 2]) / (xyzt[j + 1, 2] - xyzt[j, 2])
        aperture = rotate((xyzt[j] + f * (xyzt[j + 1] - xyzt[j]))[None, :], degrees)[0]
        aperture[2] = RIM_HEIGHT
        first = len(pos)
        drop, turn = 42, 105
        # Hold the loaded hand during drop and yaw, then show release at half speed.
        last = min(j + 10, len(track) - 1)
        for tick in range(turn + 2 * last + 37):
            sample = np.clip((tick - turn) / 2, 0, last)
            k = int(sample)
            k1 = min(last, k + 1)
            t = sample - k
            here = p[track[k]] * (1 - t) + p[track[k1]] * t
            qa, qb = q[track[k]], q[track[k1]]
            blend = (
                qa * (1 - t)
                + np.where(np.sum(qa * qb, axis=1, keepdims=True) < 0, -qb, qb) * t
            )
            rot = blend / np.linalg.norm(blend, axis=1, keepdims=True)
            bearing = previous + (degrees - previous) * smooth(
                (tick - drop - 7) / (turn - drop - 7)
            )
            here[arm] = rotate(here[arm], bearing)
            rot[arm] = orient(rot[arm], bearing)
            drop_z = 0.14 * (1 - min(1, tick / drop) ** 2)
            shift = aperture + [0, 0, drop_z]
            here[goal] = rotate(p[track[0], goal] - OPENING, degrees - 90) + shift
            rot[goal] = orient(q[track[0], goal], degrees - 90)
            leg = rotate(leg_offset[None, :], degrees)[0] + shift
            leg[2] = (RIM_HEIGHT - OPENING[2]) / 2 + drop_z
            index_mark = rotate(np.array([[-0.014, 0, 0.084]]), bearing)[0]
            pos.append(np.vstack((here, leg, index_mark)))
            quat.append(
                np.vstack(
                    (
                        rot,
                        orient(np.array([[1, 0, 0, 0]]), degrees)[0],
                        orient(np.array([[1, 0, 0, 0]]), bearing)[0],
                    )
                )
            )
        for key, value in zip(
            stats,
            (
                first,
                first + drop,
                first + turn,
                first + turn + 2 * release,
                first + turn + 2 * j,
                len(pos) - 1,
                aperture,
            ),
            strict=True,
        ):
            stats[key].append(value)
        previous = degrees
    for key in list(a):
        if key.startswith("preset_") or key == "bench_ranges_cm":
            del a[key]
    a.update(
        stats,
        seed=seed,
        shot_track_ids=tracks,
        yaw_deg=yaw,
        positions=np.array(pos, np.float32),
        quats=np.array(quat, np.float32),
        fps=fps,
        source="Scripted virtual placement and arm turn; recorded Antioch free flight",
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(output, **a)
    print(
        json.dumps(
            {
                "seed": seed,
                "frames": len(pos),
                "placements": len(yaw),
                "angles_deg": yaw.round(1).tolist(),
                "seconds": len(pos) / fps,
            }
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recorded_hand", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    build(
        args.recorded_hand,
        args.output,
        secrets.randbits(32) if args.seed is None else args.seed,
    )
