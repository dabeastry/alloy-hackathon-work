"""Parameter validation and a deterministic 50 Hz servo command pipeline."""

import math
from collections import deque
from copy import deepcopy
from pathlib import Path
from random import Random

import yaml

FINGERS = ("thumb", "index", "middle", "ring", "little")
LINKS = ("proximal", "middle", "distal")
CONTROL_DT = 0.02
PHYSICS_DT = 0.005
CAMERA_AXES = ("dx", "dy", "dz", "droll", "dpitch", "dyaw")
FAULT_FIELDS = {
    "none": {},
    "blocked_finger": {"finger": "index", "stop_angle": 18},
    "unpowered_servo": {"finger": "index"},
    "weak_servo": {"finger": "index", "effort_scale": 0.005},
    "added_resistance": {"finger": "index", "k_spring": 0.12, "extra_damping": 0.012},
    "dropped_commands": {"rate": 0.86, "finger": "all"},
    "latency_increase": {"ms": 180},
    "wiring_swap": {"ch_a": 0, "ch_b": 3},
    "camera_shift": dict.fromkeys(CAMERA_AXES, 0),
}


def numeric(value, minimum=-math.inf, maximum=math.inf):
    if type(value) not in (float, int) or not math.isfinite(value) or not minimum <= value <= maximum:
        raise ValueError(f"expected finite number in [{minimum}, {maximum}], got {value!r}")
    return value


def normalize_fault(fault):
    name = fault["name"]
    if name not in FAULT_FIELDS:
        raise ValueError(f"unknown fault {name!r}")
    params = fault.get("params", {})
    if not isinstance(params, dict) or params.keys() - FAULT_FIELDS[name].keys():
        raise ValueError(f"unexpected parameters for {name}: {params!r}")
    params = {**FAULT_FIELDS[name], **params}
    if (
        "finger" in params
        and params["finger"] not in FINGERS
        and not (name == "dropped_commands" and params["finger"] == "all")
    ):
        raise ValueError(f"unknown finger {params['finger']!r}")
    for key in {"effort_scale", "rate"} & params.keys():
        numeric(params[key], 0, 1)
    for key in {"stop_angle", "k_spring", "extra_damping", "ms"} & params.keys():
        numeric(params[key], 0)
    for key in set(CAMERA_AXES) & params.keys():
        numeric(params[key])
    if name == "wiring_swap":
        a, b = params["ch_a"], params["ch_b"]
        if any(type(ch) is not int or not 0 <= ch < 6 for ch in (a, b)) or a == b:
            raise ValueError("wiring_swap requires two distinct zero-based channels in 0..5")
    return {"name": name, "params": params}


def hand_config(overrides):
    cfg = yaml.safe_load(Path(__file__).with_name("hand_params.yaml").read_text())
    if not isinstance(overrides, dict) or overrides.keys() - cfg.keys():
        raise ValueError("unknown hand_params_override keys")
    base_actuator = cfg["actuator"]
    for key in ("actuator", "camera"):
        values = overrides.get(key, {})
        if not isinstance(values, dict) or values.keys() - cfg[key].keys():
            raise ValueError(f"unknown {key} overrides")
        cfg[key].update(values)
    for key in ("channel_mapping", "linkage", "fingers"):
        cfg[key] = deepcopy(overrides.get(key, cfg[key]))
    mapping = cfg["channel_mapping"]
    if (
        not isinstance(mapping, list)
        or len(mapping) != 5
        or any(type(channel) is not int or channel not in range(6) for channel in mapping)
        or len(set(mapping)) != 5
    ):
        raise ValueError("channel_mapping must contain five distinct channels from 0..5")
    linkage = cfg["linkage"]
    if not isinstance(linkage, list) or len(linkage) != 3 or linkage[0] != 1:
        raise ValueError("linkage must be three multipliers, starting with 1")
    for value in linkage:
        numeric(value, 0, 1)
    fingers = cfg["fingers"]
    if not isinstance(fingers, dict) or fingers.keys() - set(FINGERS):
        raise ValueError("unknown per-finger overrides")
    for finger in FINGERS:
        per_finger = fingers.get(finger, {})
        if not isinstance(per_finger, dict) or per_finger.keys() - base_actuator.keys():
            raise ValueError(f"unknown actuator settings for {finger}")
        fingers[finger] = {**base_actuator, **per_finger}
        for key, value in fingers[finger].items():
            limit = {"drop_rate": 1, "max_flex_deg": 75}.get(key, math.inf)
            numeric(value, -math.inf if key == "offset_deg" else 0, limit)
    camera = cfg["camera"]
    for key in ("position", "target"):
        if len(camera[key]) != 3:
            raise ValueError(f"camera {key} must be xyz")
        for value in camera[key]:
            numeric(value)
    w, h = camera["resolution"]
    if any(type(n) is not int or n < 2 or n % 2 for n in (w, h)):
        raise ValueError("camera resolution must have two positive even integers")
    for key in ("focal_length_m", "horizontal_aperture_m"):
        numeric(camera[key], 1e-6)
    return cfg


class Controller:
    def __init__(self, config, fault, seed):
        self.fault = fault
        self.mapping = config["channel_mapping"].copy()
        self.linkage = config["linkage"]
        self.actuators = deepcopy(config["fingers"])
        self.random = Random(seed)
        self.buffers = [deque() for _ in FINGERS]
        self.latched = [0.0] * 5
        self.deadband_state = [0.0] * 5
        self.backlash_state = [0.0] * 5
        self.target = [0.0] * 5
        self.springs = {}
        self.limits = [self.actuators[f]["max_flex_deg"] for f in FINGERS]
        self.configure_fault()

    def configure_fault(self):
        name, params = self.fault["name"], self.fault["params"]
        if name == "wiring_swap":
            a, b = params["ch_a"], params["ch_b"]
            swap = {a: b, b: a}
            self.mapping = [swap.get(channel, channel) for channel in self.mapping]
        for idx, finger in enumerate(FINGERS):
            actuator = self.actuators[finger]
            if name == "latency_increase":
                actuator["latency_ms"] += params["ms"]
            if params.get("finger") not in (finger, "all"):
                continue
            if name == "blocked_finger":
                self.limits[idx] = min(self.limits[idx], params["stop_angle"])
            elif name == "unpowered_servo":
                actuator.update(stiffness=0, damping=0, effort_limit=0)
            elif name == "weak_servo":
                actuator["effort_limit"] *= params["effort_scale"]
            elif name == "added_resistance":
                self.springs[idx] = (params["k_spring"], params["extra_damping"])
            elif name == "dropped_commands":
                actuator["drop_rate"] = 1 - (1 - actuator["drop_rate"]) * (1 - params["rate"])

    def update(self, t, angles):
        for i, finger in enumerate(FINGERS):
            cfg = self.actuators[finger]
            buffer = self.buffers[i]
            buffer.append((t + cfg["latency_ms"] / 1000, angles[self.mapping[i]]))
            while buffer and buffer[0][0] <= t + 1e-9:
                _, command = buffer.popleft()
                if self.random.random() >= cfg["drop_rate"]:
                    self.latched[i] = command
            if abs(self.latched[i] - self.deadband_state[i]) >= cfg["deadband_deg"]:
                self.deadband_state[i] = self.latched[i]
            center = self.deadband_state[i]
            half_gap = cfg["backlash_deg"] / 2
            self.backlash_state[i] = min(center + half_gap, max(center - half_gap, self.backlash_state[i]))
            goal = cfg["offset_deg"] + cfg["gain"] * self.backlash_state[i]
            goal = min(cfg["max_flex_deg"], max(0, goal))
            step = cfg["max_speed_deg_s"] * CONTROL_DT
            self.target[i] += min(step, max(-step, goal - self.target[i]))
        return [math.radians(q * multiplier) for q in self.target for multiplier in self.linkage]
