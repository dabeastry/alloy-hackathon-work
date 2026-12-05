"""Run and export bounded batches of Antioch uHand hypothesis replays."""

import argparse
import csv
import hashlib
import itertools
import json
import os
import subprocess
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np

from sim.uhand.faults import FINGERS
from sim.uhand.replay_scenario import DEFAULT, validate_replay

STARTER = Path(__file__).resolve().parents[2]
RESULTS = STARTER.parent / "results"


def row(t, finger, angle):
    angles = [0] * 6
    angles[FINGERS.index(finger)] = angle
    return {"t": t, "angles": angles}


def diagnostic_trace(name, finger="index"):
    if name == "channel_identify":
        rows = [row(0, finger, 0)]
        for i, channel_finger in enumerate(FINGERS):
            rows.extend([row(0.25 + i * 0.7, channel_finger, 45), row(0.65 + i * 0.7, channel_finger, 0)])
        return rows + [row(4, finger, 0)]
    if name == "single_finger_sweep":
        points = [(0, 0), (0.3, 12), (0.85, 35), (1.5, 60), (2.2, 60), (2.4, 0), (2.8, 0)]
    elif name == "step_response":
        points = [(0, 0), (0.3, 60), (1.1, 0), (1.9, 0)]
    elif name == "slow_close_and_hold":
        points = [(0, 0)] + [(round(0.25 + i * 0.1, 3), i * 3) for i in range(1, 21)] + [(3.25, 60)]
    else:
        raise ValueError(f"unknown diagnostic trace {name!r}")
    return [row(t, finger, angle) for t, angle in points]


def expand(spec, command_trace, diagnostics):
    tests = list(diagnostics.items()) if diagnostics is not None else [("replay", command_trace)]
    seeds = spec.get("seeds", [1])
    if not isinstance(seeds, list) or not seeds or any(type(seed) is not int for seed in seeds):
        raise ValueError("seeds must be a nonempty array of integers")
    for test, trace in tests:
        for fault in spec["hypotheses"]:
            axes = fault.get("params", {})
            if not isinstance(axes, dict) or any(
                not isinstance(values, list) or not values for values in axes.values()
            ):
                raise ValueError("each hypothesis parameter axis must be a nonempty array")
            for combination in itertools.product(*(axes.values()), seeds):
                params = dict(zip(axes, combination[:-1], strict=True))
                yield (
                    test,
                    validate_replay(
                        {
                            **DEFAULT,
                            "command_trace": trace,
                            "fault": {"name": fault["name"], "params": params},
                            "seed": combination[-1],
                            "hand_params_override": spec.get("hand_params_override", {}),
                            "record_video": spec.get("record_video", False),
                        }
                    ),
                )


def atomic_text(path, content):
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".")
    try:
        with os.fdopen(fd, "w") as handle:
            handle.write(content)
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)


def cli(*args, retry=3):
    command = ["uv", "run", "--no-sync", "antioch", "scenario", *args, "--json"]
    for attempt in range(retry):
        try:
            proc = subprocess.run(
                command, check=False, cwd=STARTER, text=True, capture_output=True, timeout=120
            )
            if proc.returncode == 0:
                return json.loads(proc.stdout)
            failure = proc.stderr.strip() or proc.stdout.strip()
        except subprocess.TimeoutExpired:
            failure = "CLI timed out after 120 seconds"
        if attempt + 1 < retry:
            time.sleep(2**attempt)
    raise RuntimeError(f"{' '.join(command[:7])}: {failure}")


def download_run(run_id, folder, replay_path):
    folder.mkdir(parents=True, exist_ok=True)
    receipt = cli("download", run_id, "--output", str(folder))
    atomic_text(folder / "download.json", json.dumps(receipt, indent=2) + "\n")
    paths = {}
    for artifact in receipt["files"]:
        path = Path(artifact["path"])
        if not path.is_absolute():
            path = STARTER / path
        if hashlib.sha256(path.read_bytes()).hexdigest() != artifact["sha256"]:
            raise RuntimeError(f"checksum mismatch for {path}")
        paths[artifact["artifact"]] = path
    if "replay.json" in paths:
        result = json.loads(paths["replay.json"].read_text())
        if "video_path" in result:
            result["video_path"] = str(paths[result["video_path"]].relative_to(replay_path.parent))
        atomic_text(replay_path, json.dumps(result, allow_nan=False) + "\n")
        return replay_path.name
    return ""


def run_job(job, directory, poll_seconds):
    name = job["name"]
    folder = directory / "artifacts" / name
    folder.mkdir(parents=True, exist_ok=True)
    replay_file = directory / f"{name}.json"
    state_file = folder / "state.json"
    args_file = folder / "rows.json"
    args_file.write_text(json.dumps([{"replay_json": json.dumps(job["replay"], separators=(",", ":"))}]))
    run_id = None
    result = {"job": name, "test": job["test"], **job["replay"]["fault"], "seed": job["replay"]["seed"]}
    try:
        prior = json.loads(state_file.read_text()) if state_file.exists() else {}
        run_id = prior.get("scenario_run_id")
        if not run_id:
            states = cli(
                "run",
                "uhand_replay",
                "--no-stream",
                "--detach",
                "--parallel",
                "1",
                "--invocation-id",
                job["invocation_id"],
                "--rows",
                f"@{args_file}",
            )
            if len(states) != 1:
                raise RuntimeError(f"expected one scenario row, received {len(states)}")
            prior = states[0]
            run_id = prior["scenario_run_id"]
            atomic_text(state_file, json.dumps(prior, indent=2) + "\n")
        while prior.get("completed_at") is None:
            time.sleep(poll_seconds)
            prior = cli("show", run_id)
        atomic_text(state_file, json.dumps(prior, indent=2) + "\n")
        result.update(
            run_id=run_id,
            outcome=prior["outcome"],
            file=download_run(run_id, folder, replay_file),
            error=prior.get("error") or "",
        )
        if result["outcome"] == "passed" and not result["file"]:
            raise RuntimeError("passed run provided no replay.json")
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        result.update(run_id=run_id or "", outcome="export_error", file="", error=str(exc))
    return result


def write_index(directory, rows):
    from io import StringIO

    output = StringIO()
    csv_rows = csv.DictWriter(
        output, fieldnames=["job", "test", "name", "params", "seed", "run_id", "outcome", "file", "error"]
    )
    csv_rows.writeheader()
    for row in rows:
        csv_rows.writerow({**row, "params": json.dumps(row["params"], sort_keys=True)})
    atomic_text(directory / "index.csv", output.getvalue())


def rank_tests(directory, rows):
    """Rank tests by their hardest pair of hypotheses using projected marker RMS."""
    from collections import defaultdict

    measures = defaultdict(lambda: defaultdict(list))
    for row in rows:
        result = json.loads((directory / row["file"]).read_text())
        label = (row["name"], json.dumps(row["params"], sort_keys=True))
        measures[row["test"]][label].append(np.array(result["camera_marker_px"], dtype=float))

    def distance(lhs, rhs):
        offsets = lhs - rhs
        valid = offsets[np.isfinite(offsets).all(axis=2)]
        return float(np.sqrt(np.mean(np.sum(valid**2, axis=1)))) if len(valid) else 0.0

    ranking = []
    for test, groups in measures.items():
        noise = max(
            (distance(a, b) for trials in groups.values() for a, b in itertools.combinations(trials, 2)),
            default=0.0,
        )
        separations = [
            (min(distance(a, b) for a in groups[left] for b in groups[right]), left, right)
            for left, right in itertools.combinations(groups, 2)
        ]
        if separations:
            weakest, left, right = min(separations)
            ranking.append(
                {
                    "test": test,
                    "min_pair_rms_px": weakest,
                    "median_pair_rms_px": float(np.median([item[0] for item in separations])),
                    "max_within_hypothesis_rms_px": noise,
                    "score_px": weakest - noise,
                    "closest_pair": [
                        {"name": name, "params": json.loads(params)} for name, params in (left, right)
                    ],
                }
            )
    ranking.sort(key=lambda row: (-row["score_px"], -row["median_pair_rms_px"], row["test"]))
    atomic_text(directory / "diagnostic-ranking.json", json.dumps(ranking, indent=2) + "\n")


def sweep(spec, command_trace, diagnostics, directory):
    directory.mkdir(parents=True, exist_ok=True)
    plan_path = directory / "plan.json"
    definitions = []
    for i, (test, replay) in enumerate(expand(spec, command_trace, diagnostics), 1):
        name = f"{i:03d}-{replay['fault']['name']}-s{replay['seed']}"
        replay["run_name"] = name
        definitions.append({"name": name, "test": test, "replay": replay})
    if not definitions:
        raise ValueError("sweep has no jobs")
    if plan_path.exists():
        jobs = json.loads(plan_path.read_text())
        if [{k: v for k, v in job.items() if k != "invocation_id"} for job in jobs] != definitions:
            raise ValueError("existing sweep ID has different inputs")
    else:
        jobs = [{**job, "invocation_id": uuid.uuid4().hex} for job in definitions]
        atomic_text(plan_path, json.dumps(jobs, indent=2) + "\n")
    concurrency = spec.get("max_concurrency", 1)
    if type(concurrency) is not int or concurrency < 1:
        raise ValueError("max_concurrency must be a positive integer")
    polling = spec.get("poll_seconds", 4)
    if not isinstance(polling, (int, float)) or not 0.5 <= polling <= 300:
        raise ValueError("poll_seconds must be between 0.5 and 300")
    rows = []
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        pending = [pool.submit(run_job, job, directory, polling) for job in jobs]
        for future in as_completed(pending):
            result = future.result()
            rows.append(result)
            write_index(directory, sorted(rows, key=lambda row: row["job"]))
            print(
                f"{len(rows)}/{len(jobs)} {result['job']} {result['outcome']} {result['run_id']}", flush=True
            )
            if result["error"]:
                print(result["error"], flush=True)
    passed = all(row["outcome"] == "passed" and row["file"] for row in rows)
    if diagnostics is not None and passed:
        rank_tests(directory, rows)
    return passed


def load_trace(path):
    data = json.loads(path.read_text())
    return data["command_trace"] if isinstance(data, dict) else data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("grid", type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--trace", type=Path)
    group.add_argument("--diagnostic-tests", action="store_true")
    group.add_argument("--test-traces", type=Path, help="JSON object of named command trace arrays")
    parser.add_argument("--finger", choices=FINGERS, default="index")
    parser.add_argument("--sweep-id", default=uuid.uuid4().hex[:12])
    parser.add_argument("--results", type=Path, default=RESULTS)
    args = parser.parse_args()
    if args.sweep_id in {".", ".."} or Path(args.sweep_id).name != args.sweep_id:
        parser.error("--sweep-id must be a simple directory name")
    spec = json.loads(args.grid.read_text())
    directory = (args.results / args.sweep_id).resolve()
    if args.diagnostic_tests:
        diagnostics = {
            name: diagnostic_trace(name, args.finger)
            for name in ("single_finger_sweep", "step_response", "slow_close_and_hold", "channel_identify")
        }
    else:
        diagnostics = json.loads(args.test_traces.read_text()) if args.test_traces else None
    return 0 if sweep(spec, load_trace(args.trace) if args.trace else None, diagnostics, directory) else 1


if __name__ == "__main__":
    raise SystemExit(main())
