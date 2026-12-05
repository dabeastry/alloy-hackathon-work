"""Export coordinator events as an uncompressed MCAP mission using JSON Schema."""

import json
import struct
import time
import zlib

MAGIC = b"\x89MCAP0\r\n"
EVENT_SCHEMA = {
    "type": "object",
    "properties": {
        "run_id": {"type": "string"},
        "goal": {"type": "string"},
        "operator": {"type": "string"},
        "source": {"type": "string"},
        "clock": {"type": "string"},
        "event": {"type": "object"},
    },
    "required": ["run_id", "source", "clock", "event"],
}


def _json(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")


def _prefixed(data):
    return struct.pack("<I", len(data)) + data


def _string(value):
    return _prefixed(value.encode("utf-8"))


def _record(opcode, payload):
    return struct.pack("<BQ", opcode, len(payload)) + payload


def mission_bytes(state: dict) -> bytes:
    """Package the recorded history; require no network or cloud credentials."""
    file = bytearray(MAGIC)
    file.extend(_record(1, _string("") + _string("Alloy hackathon experiment coordinator")))
    file.extend(_record(3, struct.pack("<H", 1) + _string("CoordinatorEvent")
                        + _string("jsonschema") + _prefixed(_json(EVENT_SCHEMA))))
    file.extend(_record(4, struct.pack("<HH", 1, 1) + _string("/coordinator/events")
                        + _string("json") + _prefixed(b"")))

    exported_at_ns = time.time_ns()
    for sequence, event in enumerate(state["history"], start=1):
        recorded_at = event.get("recorded_at_ns")
        clock = "coordinator_record_time"
        if recorded_at is None:
            recorded_at = exported_at_ns
            clock = "export_time_only"
        message = {
            "run_id": state["id"],
            "goal": state["goal"],
            "operator": state["operator"],
            "source": event.get("source", "coordinator_history"),
            "clock": clock,
            "event": event,
        }
        header = struct.pack("<HIQQ", 1, sequence, recorded_at, recorded_at)
        file.extend(_record(5, header + _json(message)))

    file.extend(_record(15, struct.pack("<I", zlib.crc32(file))))
    # MCAP permits short sequential recordings to omit the optional summary.
    file.extend(_record(2, struct.pack("<QQI", 0, 0, 0)))
    file.extend(MAGIC)
    return bytes(file)
