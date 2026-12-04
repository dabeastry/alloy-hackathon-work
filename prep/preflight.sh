#!/usr/bin/env bash
# Recheck the installed starter and the saved smoke evidence before a demo.
set -euo pipefail
cd -- "$(dirname -- "$0")/../starter"
unset PYTHONPATH
uv lock --check --offline
.venv/bin/pytest -q
.venv/bin/ruff check so101 sim examples tests scripts
.venv/bin/antioch scenario collect falling_cube

.venv/bin/python - <<'PY'
import hashlib
import json
from pathlib import Path

results = Path("../results")
run = json.loads((results / "smoke-final.json").read_text())
checks = {item["criterion"]: item["passed"] for item in run["results"]["checks"]}
if (run["scenario"] != "falling_cube" or run["outcome"] != "passed"
        or checks != {"cube fell": True, "cube rests on ground": True}):
    raise SystemExit("Saved falling_cube run failed verification")
for name, filename in [("output", "output.log"), ("telemetry", "telemetry.rrd")]:
    contents = (results / "smoke-artifacts" / filename).read_bytes()
    if hashlib.sha256(contents).hexdigest() != run["artifacts"][name]["sha256"]:
        raise SystemExit(f"Checksum mismatch for {filename}")
print(f"Saved cloud run {run['scenario_run_id']}: both checks passed, both artifacts verified")
PY
