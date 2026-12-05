"""Resume an Antioch batch from its saved submission, downloading each completed run."""

import argparse
import json
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def cli(*args):
    return subprocess.run(
        ["uv", "run", "--locked", "antioch", "scenario", *args, "--json"],
        cwd=ROOT / "starter",
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def collect(folder, record):
    run = record["scenario_run_id"]
    out = folder / run
    out.mkdir(exist_ok=True)
    phase = None
    while True:
        for attempt in range(3):
            try:
                raw = cli("show", run)
                break
            except subprocess.CalledProcessError:
                if attempt == 2:
                    raise
                time.sleep(2)
        state = json.loads(raw)
        if state["phase"] != phase:
            phase = state["phase"]
            print(run, phase, state["outcome"], flush=True)
            with (out / "states.jsonl").open("a") as stream:
                stream.write(
                    json.dumps(
                        {
                            "phase": phase,
                            "outcome": state["outcome"],
                            "recorded_at": state["recorded_at"],
                        }
                    )
                    + "\n"
                )
        if phase == "completed" and state["outcome"]:
            (out / "result.json").write_text(raw)
            (out / "download.json").write_text(cli("download", run, "-o", str(out)))
            return state["outcome"] == "passed"
        time.sleep(12)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("submission", type=Path)
    args = parser.parse_args()
    path = args.submission.resolve()
    records = json.loads(path.read_text())
    with ThreadPoolExecutor(max_workers=min(4, len(records))) as pool:
        passed = list(pool.map(lambda row: collect(path.parent, row), records))
    raise SystemExit(0 if all(passed) else 1)
