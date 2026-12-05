"""Simulated sense–think–act diagnosis using the live uHand camera projections."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import Request, urlopen

import antioch
import numpy as np

from sim.uhand.faults import FINGERS, hand_config, normalize_fault
from sim.uhand.replay_scenario import (
    LIFT,
    LIFT_TRACE,
    HandRig,
    simulation_config,
    validate_trace,
)
from sim.uhand.sweep import diagnostic_trace

VISIBLE_THRESHOLD_PX = 12
MAX_TESTS = 4
DEFAULT_HIDDEN = '{"name":"blocked_finger","params":{"finger":"index","stop_angle":18}}'


def marker_error(observed, expected):
    if any(value is None for value in (*observed, *expected)):
        return None
    return float(np.linalg.norm(np.subtract(observed, expected)))


def stub_diagnose(history, rig, finger):
    if len(history) == 1:
        return {"next_test": {"name": "single_finger_sweep", "finger": finger}}
    result = history[-1]["trace"]
    if history[-1]["test"] != "single_finger_sweep":
        return {"next_test": {"name": "single_finger_sweep", "finger": finger}}
    index = FINGERS.index(finger)
    probes = [
        (12, 0.76),
        (35, 1.40),
        (60, 2.16),
    ]
    points = [
        min(range(len(result["t"])), key=lambda i: abs(result["t"][i] - target_t)) for _, target_t in probes
    ]
    measured = [result["camera_marker_px"][point][index] for point in points]
    if any(None in point for point in measured):
        return {"conclusion": {"name": "inconclusive", "reason": "diagnostic marker out of frame"}}

    def residual(stop):
        errors = []
        for (command, _), observed in zip(probes, measured, strict=True):
            candidate = [0] * 6
            candidate[index] = min(command, stop)
            expected = rig.nominal_pixels(candidate)[index]
            error = marker_error(observed, expected)
            if error is None:
                return float("inf")
            errors.append(error)
        return float(np.sqrt(np.mean(np.square(errors))))

    stop = min(range(61), key=residual)
    score = residual(stop)
    if 3 <= stop < 55 and score <= 6:
        return {
            "conclusion": {
                "name": "blocked_finger",
                "finger": finger,
                "stop_angle": stop,
                "rms_error_px": score,
            }
        }
    return {"conclusion": {"name": "inconclusive", "finger": finger}}


def diagnose(url, history, rig, finger):
    if url:
        request = Request(
            url,
            data=json.dumps({"trace": history[-1]["trace"], "history": history}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=6) as handle:
                answer = json.load(handle)
            if not isinstance(answer, dict) or not (
                bool(answer.get("conclusion")) ^ bool(answer.get("next_test"))
            ):
                raise ValueError("expected exactly one conclusion or next_test")
            return answer, "http"
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            # Log the error class only. The URL can carry service credentials.
            return stub_diagnose(history, rig, finger), f"stub_after_{type(exc).__name__}"
    return stub_diagnose(history, rig, finger), "stub"


def write_row(handle, row):
    handle.write(json.dumps(row, allow_nan=False) + "\n")
    handle.flush()


def write_measurements(handle, test, result):
    # The external Alloy logger contract is pending. Follow the starter sample envelope.
    samples = zip(result["t"], result["commanded_deg"], result["camera_marker_px"], strict=True)
    for t, angles, markers in samples:
        write_row(
            handle,
            {
                "type": "sample",
                "test": test,
                "t": t,
                "command": angles,
                "observation": {"camera_marker_px": markers},
            },
        )
    return {key: result[key] for key in ("run_name", "t", "commanded_deg", "camera_marker_px")}


@antioch.scenario(tags=["uhand", "demo"], config=simulation_config(), capture=False)
def uhand_demo(
    run: antioch.ScenarioRun,
    hidden_fault_json: str = DEFAULT_HIDDEN,
    seed: int = 1,
    capture_image: bool = True,
) -> None:
    """Detect a marker mismatch and run diagnostic tests on one live hand instance."""
    from PIL import Image

    fault = normalize_fault(json.loads(hidden_fault_json))
    rig = HandRig(run, hand_config({}), fault, seed, capture_rgb=capture_image)
    endpoint = os.environ.get("DIAGNOSE_URL")
    history = []
    conclusion = None
    test = "three_finger_lift"
    commands = LIFT_TRACE
    with TemporaryDirectory() as folder:
        directory = Path(folder)
        log = directory / "demo.jsonl"
        with log.open("w") as events:
            write_row(
                events, {"type": "header", "format": "uhand-demo-v1", "keys": list(FINGERS), "seed": seed}
            )
            for attempt in range(MAX_TESTS + 1):
                write_row(events, {"type": "act", "test": test, "command_trace": commands})
                result = rig.replay(commands, test)
                observed = write_measurements(events, test, result)
                history.append({"test": test, "trace": observed})
                if attempt == 0:
                    expected = rig.nominal_pixels(LIFT)
                    errors = [
                        marker_error(actual, reference)
                        for actual, reference in zip(result["camera_marker_px"][-1], expected, strict=True)
                    ]
                    visible_errors = [(value, i) for i, value in enumerate(errors) if value is not None]
                    worst, worst_index = max(visible_errors, default=(0, 1))
                    finger = FINGERS[worst_index]
                    mismatch = any(value is None for value in errors) or worst > VISIBLE_THRESHOLD_PX
                    write_row(
                        events,
                        {"type": "mismatch", "error_px": errors, "detected": mismatch, "finger": finger},
                    )
                    run.add_result("initial_marker_error_px", errors)
                    run.check("initial camera mismatch detected", mismatch)
                    if not mismatch:
                        conclusion = {"name": "no_mismatch"}
                        break
                response, source = diagnose(endpoint, history, rig, finger)
                write_row(events, {"type": "diagnosis", "source": source, **response})
                if response.get("conclusion"):
                    conclusion = response["conclusion"]
                    break
                next_test = response["next_test"]
                if isinstance(next_test, str):
                    next_test = {"name": next_test}
                test = next_test["name"]
                commands = validate_trace(
                    next_test["command_trace"]
                    if "command_trace" in next_test
                    else diagnostic_trace(test, next_test.get("finger", finger))
                )
            write_row(events, {"type": "end", "tests": len(history) - 1, "conclusion": conclusion})
        if rig.sensor is not None:
            rgb = rig.read_rgb()
            if rgb is not None:
                image = directory / "camera.png"
                Image.fromarray(rgb).save(image)
                run.add_artifact(image)
            run.check("RGB camera returned a frame", rgb is not None)
        run.add_artifact(log)
        run.add_results({"conclusion": conclusion, "tests": len(history) - 1})
        run.check("diagnosis concluded after a live follow-up test", len(history) > 1 and bool(conclusion))
        if not endpoint and fault["name"] == "blocked_finger":
            run.check(
                "stub identified the hidden blocked finger",
                isinstance(conclusion, dict)
                and conclusion.get("name") == fault["name"]
                and conclusion.get("finger") == fault["params"]["finger"],
            )
