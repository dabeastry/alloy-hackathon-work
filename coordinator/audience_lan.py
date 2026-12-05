"""Read-only same-Wi-Fi audience page for one explicitly chosen run."""
import argparse
import json
import os
import re
import tempfile
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

from .publish import UTC, LOCAL_API, snapshot, utc_iso

PAGE = (Path(__file__).parent / "audience/index.html").read_bytes()


SELECTION = Path.home() / ".local/share/alloy-coordinator/audience-selection.json"


def select(run, source):
    SELECTION.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=SELECTION.parent, delete=False) as f:
        json.dump({"run": run, "source": source}, f)
    os.replace(f.name, SELECTION)


class Viewer(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.partition("?")[0]
        if path == "/":
            body, mime = PAGE, "text/html; charset=utf-8"
        elif path == "/api/live":
            try:
                selection = json.loads(SELECTION.read_text())
                with urlopen(LOCAL_API + selection["run"], timeout=4) as response:
                    public = snapshot(json.load(response), selection["source"])
                public["updated_at"] = utc_iso(datetime.now(UTC))
            except (OSError, ValueError):
                return self.send_error(503, "Laptop coordinator unavailable")
            body, mime = json.dumps(public).encode(), "application/json"
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True)
    parser.add_argument("--source", choices=["rehearsal", "live"], default="rehearsal")
    parser.add_argument("--port", type=int, default=8770)
    parser.add_argument("--select-only", action="store_true", help="Switch the current audience view and exit.")
    args = parser.parse_args()
    if not re.fullmatch("[a-f0-9]{32}", args.run):
        parser.error("Expected a coordinator run ID")
    # Check that the selected run exists before switching the public broadcast.
    with urlopen(LOCAL_API + args.run, timeout=5) as response:
        state = json.load(response)
    if state.get("id") != args.run:
        parser.error("Coordinator returned an unexpected run.")
    select(args.run, args.source)
    if args.select_only:
        print("Audience selection updated:", args.source)
        raise SystemExit(0)
    server = ThreadingHTTPServer(("0.0.0.0", args.port), Viewer)
    server.serve_forever()
