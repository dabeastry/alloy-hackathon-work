#!/usr/bin/env bash
# Resume an existing Antioch job and build its replay from downloaded physics poses.
set -euo pipefail
run_id=${1:?Pass the existing Antioch scenario run ID}
[[ "$run_id" =~ ^[[:xdigit:]]{32}$ ]] || { echo "Expected a 32-character run ID" >&2; exit 2; }
cd "$(dirname "$0")/../starter"
out="../results/hoop-$run_id"
mkdir -p "$out"
uv run --locked antioch scenario show "$run_id" --follow --json > "$out/follow.jsonl" || echo "Reading the final run record" >&2
uv run --locked antioch scenario show "$run_id" --json > "$out/result.json"
uv run --locked antioch scenario download "$run_id" -o "$out" --json > "$out/download.json"
uv run --locked python - "$out" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

folder = Path(sys.argv[1])
result = json.loads((folder / "result.json").read_text())
print("Cloud outcome:", result["outcome"])
for check in result["results"].get("checks", []):
    print("PASS" if check["passed"] else "FAIL", check["criterion"])
if result["outcome"] != "passed":
    raise SystemExit(f"Check {folder}/output.log")
for name in ("trajectory.json", "scan.json"):
    data = (folder / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != result["artifacts"][name]["sha256"]:
        raise SystemExit(f"Artifact digest mismatch: {name}")
PY
uv run --locked python ../prep/render_hoop_replay.py "$out/trajectory.json" "$out/replay.gif"
echo "Replay: $out/replay.gif"
