"""Check cloud provenance and measure first-floor ranges from the recorded flight lanes."""

import argparse
import hashlib
import json
from itertools import pairwise
from pathlib import Path

import numpy as np


def verify(folder):
    raw = (folder / "flight_batch.json").read_bytes()
    result = json.loads((folder / "result.json").read_text())
    if (
        result["outcome"] != "passed"
        or hashlib.sha256(raw).hexdigest()
        != result["artifacts"]["flight_batch.json"]["sha256"]
    ):
        raise ValueError("Cloud run did not pass or artifact hash differs")
    data = json.loads(raw)
    rows = data["trials"]
    expected = {(d, h) for d in [0, 0.15, 0.3] for h in range(-20, 21, 5)}
    if (
        len(rows) != 27
        or {(r["delay_s"], r["height_offset_mm"]) for r in rows} != expected
    ):
        raise ValueError("Incomplete fixed-preset and release-height combinations")
    nominal = []
    floor_crossings = 0
    for row in rows:
        path = np.asarray(row["positions_m"])
        if (
            path.shape != (121, 3)
            or not np.isfinite(path).all()
            or abs(path[:, 1] - path[0, 1]).max() > 0.001
        ):
            raise ValueError(f"Invalid lane recording {row['lane']}")
        # Independent two-sample interpolation of first descending floor crossing.
        crossing_cm = None
        for a, b in pairwise(path):
            if b[2] <= data["ball_radius_m"] < a[2]:
                x = np.interp(data["ball_radius_m"], [b[2], a[2]], [b[0], a[0]])
                crossing_cm = float(100 * (path[0, 0] - x))
                break
        reported = row["first_floor_cm"]
        if (reported is None) != (crossing_cm is None) or (
            reported is not None and abs(reported - crossing_cm) > 1e-6
        ):
            raise ValueError("Cloud and independent floor measurements disagree")
        floor_crossings += crossing_cm is not None
        if row["height_offset_mm"] == 0:
            nominal.append(
                {
                    "delay_s": row["delay_s"],
                    "hardware_cm": row["bench_cm"],
                    "cloud_cm": crossing_cm,
                }
            )
    return {
        "run_id": result["scenario_run_id"],
        "frames": sum(len(r["positions_m"]) for r in rows),
        "lanes": len(rows),
        "first_floor_crossings": floor_crossings,
        "nominal": nominal,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.folder), indent=2))
