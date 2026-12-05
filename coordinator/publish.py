"""Publish a read-only audience view of one local experiment to Cloudflare."""

import argparse
import json
import os
import re
import stat
import sys
import time
from datetime import datetime, timezone
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

UTC = timezone.utc  # noqa: UP017 - the laptop also runs Python 3.10
LOCAL_API = "http://127.0.0.1:8765/api/runs/"
POLL_SECONDS = 3
HEARTBEAT_SECONDS = 30
PHASES = {
    "calibrate": "Calibrating", "trial": "Bench trial", "scope": "Defining the goal",
    "review": "Reviewing the plan", "evidence": "Collecting evidence",
    "work_orders": "Following work orders",
}
OUTCOMES = {"complete": "Completed", "handoff": "Specialist handoff", "unresolved": "Review needed"}
EVENTS = {
    "Selected a bench recipe": "Experiment started",
    "Opened a feasibility brief": "Experiment started",
    "Updated the empirical model": "Model updated",
    "Requested another observation": "Observation requested",
    "Operator entered bench calibration": "Bench observation recorded",
    "Recorded specialist-reviewed observation": "Bench observation recorded",
    "Local simulation selected setting A": "Simulation evaluated",
    "Local simulation selected setting B": "Simulation evaluated",
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def utc_iso(moment):
    return moment.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def snapshot(state, source):
    events = []
    for event in state.get("history", [])[-12:]:
        stamp = event.get("recorded_at_ns")
        if type(stamp) is not int or not 0 < stamp < 2**63:
            continue
        title = event.get("title", "")
        origin = event.get("source")
        if origin == "antioch":
            label = "Antioch check finished"
        elif origin == "model_advisor":
            label = "Plan drafted"
        elif title in EVENTS:
            label = EVENTS[title]
        elif re.fullmatch(r"Operator reported trial \d+", title):
            label = "Bench observation recorded"
        elif origin == "operator_entry":
            label = "Work order updated"
        else:
            label = "Coordinator updated"
        events.append({"label": label, "time": utc_iso(datetime.fromtimestamp(stamp / 1e9, UTC))})

    return {
        "active": True,
        "source": source,
        "title": "Ball-to-bucket experiment" if state.get("recipe") == "tabletop_bucket" else "Bench experiment",
        "stage": OUTCOMES.get(state.get("status")) or PHASES.get(state.get("phase"), "Experiment in progress"),
        "events": events,
    }


def token_from_file(path):
    with path.open() as handle:
        mode = os.fstat(handle.fileno()).st_mode
        if not stat.S_ISREG(mode) or mode & 0o077:
            raise ValueError("Use a private regular token file (chmod 600).")
        return handle.read().strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True, help="HTTPS origin of the deployed audience Worker")
    select = parser.add_mutually_exclusive_group(required=True)
    select.add_argument("--run", help="Local coordinator run ID")
    select.add_argument("--clear", action="store_true", help="Clear the audience view and exit")
    parser.add_argument("--source", choices=("rehearsal", "live"), default="rehearsal")
    parser.add_argument("--once", action="store_true", help="Publish one update and exit")
    parser.add_argument("--token-file", type=Path, help="Private file containing the audience write token")
    args = parser.parse_args()
    url = urlsplit(args.url)
    if (url.scheme != "https" or not url.hostname or url.username is not None
            or url.path not in ("", "/") or url.query or url.fragment):
        parser.error("--url must be an HTTPS origin without credentials, path or query")
    if args.run and not re.fullmatch(r"[a-f0-9]{32}", args.run):
        parser.error("--run must be a 32-character lowercase hexadecimal coordinator run ID")
    try:
        token = token_from_file(args.token_file) if args.token_file else os.getenv("ALLOY_AUDIENCE_TOKEN", "").strip()
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if not token or any(ch.isspace() for ch in token):
        parser.error("Set ALLOY_AUDIENCE_TOKEN or use --token-file with a valid token.")

    opener = build_opener(NoRedirect())
    endpoint = args.url.rstrip("/") + "/api/live"
    previous = None
    last_sent = 0.0
    failures = 0
    while True:
        try:
            if args.clear:
                view = {"active": False}
            else:
                with opener.open(LOCAL_API + args.run, timeout=5) as response:
                    view = snapshot(json.load(response), args.source)
            now = time.monotonic()
            if view != previous or now - last_sent >= HEARTBEAT_SECONDS:
                payload = dict(view)
                if view["active"]:
                    payload["updated_at"] = utc_iso(datetime.now(UTC))
                req = Request(endpoint, data=json.dumps(payload).encode(), method="PUT",
                              headers={"Content-Type": "application/json", "Authorization": "Bearer " + token})
                with opener.open(req, timeout=10):
                    pass
                if view != previous:
                    print("Audience updated:", view.get("stage", "cleared"), flush=True)
                previous, last_sent = view, now
            if args.once or args.clear:
                return 0
            failures = 0
            time.sleep(POLL_SECONDS)
        except HTTPError as exc:
            transient = exc.code in (408, 425, 429) or exc.code >= 500
            print(f"Audience update failed (HTTP {exc.code}).", file=sys.stderr, flush=True)
            if not transient:
                return 1
        except (OSError, HTTPException, ValueError) as exc:
            print(f"Audience update unavailable ({type(exc).__name__}).", file=sys.stderr, flush=True)
        else:
            continue
        failures += 1
        if (args.once or args.clear) and failures >= 3:
            return 1
        time.sleep(min(30, 2 ** min(failures, 5)))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
