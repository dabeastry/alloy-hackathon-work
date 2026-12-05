"""Deterministic, human-supervised experiment recipes.

State is JSON serializable. Only the caller persists it. Each transition consumes
the values for the current card and returns a new state or raises ValueError.
"""

import re
from copy import deepcopy
from math import isfinite
from statistics import median
from time import gmtime, strftime, time_ns
from uuid import uuid4

OUTCOMES = ["Held for 2 seconds", "Miss", "No release", "Unscorable"]
MAX_TRIALS = 3
REVIEW_PATHS = ["Finish with a feasibility handoff", "Record a reviewed non-clinical mock-up test"]


def _text(value, label, limit=2000):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"Enter {label} (1–{limit} characters).")
    return value.strip()


def _number(value, label):
    if value is True or value is False:
        raise ValueError(f"Enter a finite number for {label}.")
    try:
        number = float(value)
    except (ValueError, TypeError, OverflowError):
        raise ValueError(f"Enter a finite number for {label}.") from None
    if not isfinite(number) or abs(number) > 100_000:
        raise ValueError(f"{label} must be a finite measurement within 100,000 cm.")
    return number


def _samples(value, label):
    parts = _text(value, label).split(",")
    if not 3 <= len(parts) <= 50:
        raise ValueError(f"Enter 3–50 comma-separated measurements for {label}.")
    return [_number(part.strip(), label) for part in parts]


def _field(key, label, kind="text"):
    return {"key": key, "label": label, "type": kind}


def _event(state, title, detail, source="coordinator"):
    state["history"].append(
        {"title": title, "detail": detail, "time": strftime("%Y-%m-%dT%H:%M:%SZ", gmtime()),
         "recorded_at_ns": time_ns(), "source": source}
    )


def _card(state, title, instruction, fields):
    state["card"] = {"title": title, "instruction": instruction, "fields": fields}


def open_build_plan(state):
    state.update(recipe="feasibility", phase="scope")
    _event(state, "Opened a feasibility brief", "The next step is to plan the build with the people and equipment available.")
    _card(state, "What can your team start with?",
          "List the equipment you have, who can help, and what already works. Then describe what you want to see in the first test. You can start with an unassembled kit.",
          [_field("resources", "What do you have? Include people, equipment and anything still missing."),
           _field("criterion", "What would a successful first test look like?")])


def start(goal, operator, skill, workflow=None):
    goal = _text(goal, "a goal")
    operator = _text(operator, "the operator name", 100)
    if skill not in ("operator", "engineer"):
        raise ValueError("Choose operator or engineer.")
    words = set(re.findall(r"[a-z]+", goal.casefold()))
    ball_recipe = bool(words & {"ball", "balls", "basketball", "softball"})
    ball_recipe = ball_recipe and bool(words & {"bucket", "bin", "basket"})
    if workflow not in (None, "plan", "calibrate"):
        raise ValueError("Choose a build plan or a measured bucket experiment.")
    if workflow == "calibrate" and not ball_recipe:
        raise ValueError("Calibration compares two existing ball-release settings for a container that retains the ball. Choose a build plan for a hoop or a new mechanism.")
    if workflow == "plan" or (workflow is None and words & {"build", "assemble", "design", "hoop"}):
        ball_recipe = False

    state = {
        "id": uuid4().hex, "goal": goal, "operator": operator, "skill": skill,
        "version": 0, "status": "active", "card": None, "history": [], "result": None,
        "recipe": "tabletop_bucket" if ball_recipe else "feasibility",
        "phase": "calibrate" if ball_recipe else "scope",
    }
    if ball_recipe:
        _event(state, "Selected a bench recipe", "Scope: a soft tabletop ball, fixed bucket and two existing, operator-approved release settings A and B.")
        _card(state, "Measure the two existing settings",
              "Keep the foam ball, hand and bucket fixed. Alternate settings A and B. At the descending rim-height crossing, measure horizontal displacement from the bucket centre: short is negative and long is positive. Use the same view and units for every trial. If the bench setup cannot produce visible crossings, stop and review it with the team.",
              [_field("target", "Fixed setup, camera view and what A and B physically mean"),
               _field("clearance", "Usable half-width: (bucket opening minus ball diameter) / 2, in cm", "number"),
               _field("samples_a", "Setting A: observed signed offsets in cm, separated by commas (at least three)"),
               _field("samples_b", "Setting B: observed signed offsets in cm, separated by commas (at least three)")])
    else:
        open_build_plan(state)
    return state


def _simulation(state):
    """Replay each recorded rim crossing with an estimated common bias.

    Rank settings by predicted in-window fraction, then median absolute error.
    This is a small empirical uncertainty model. Rim alignment and retention
    are different observables; only a bench trial can establish retention.
    """
    clearance = state["calibration"]["clearance"]
    scores = {}
    for setting, samples in state["calibration"]["samples"].items():
        offsets = [value + state["bias_cm"] for value in samples]
        scores[setting] = {
            "aligned": sum(abs(x) <= clearance for x in offsets),
            "total": len(offsets),
            "median_cm": median(offsets),
            "median_abs_cm": median(abs(x) for x in offsets),
        }
    def rank(setting):
        score = scores[setting]
        return (-score["aligned"] / score["total"], score["median_abs_cm"], setting)
    return min(scores, key=rank), scores


def _next_trial(state):
    setting, scores = _simulation(state)
    score = scores[setting]
    state["prediction"] = {"setting": setting, "scores": scores, "bias_cm": state["bias_cm"],
                           "offset_cm": score["median_cm"], "clearance_cm": state["calibration"]["clearance"],
                           "revision": 1 + len(state["trials"])}
    detail = "; ".join(
        f'{s}: {v["aligned"]}/{v["total"]} rim crossings inside width, median {v["median_cm"]:+.2f} cm'
        for s, v in scores.items()
    )
    _event(state, "Local simulation selected setting " + setting,
           f"Empirical replay, bias {state['bias_cm']:+.2f} cm. {detail}. Retention requires a bench observation.", "local_model")
    if state["skill"] == "engineer":
        instruction = (f"Apply the already-tested bench setting {setting}. Keep the geometry fixed. Compare the measured rim-crossing offset with the "
                       f"predicted median {score['median_cm']:+.2f} cm. Record the clip and the two-second retention verdict.")
    else:
        instruction = (f"Ask the bench operator to select the marked setting {setting}. Place the same foam ball and start the camera. "
                       "Have the operator run one release. Watch whether the ball stays in the bucket for two seconds and record your clip.")
    _card(state, f"Bench trial {len(state['trials']) + 1}: use setting {setting}", instruction,
          [dict(_field("outcome", "What happened?", "select"), options=OUTCOMES.copy()),
           _field("error_cm", "Observed short/long offset in cm, or unknown"),
           _field("evidence", "Clip ID or operator observation")])
    state["phase"] = "trial"


def _calibrate(state, values):
    clearance = _number(values["clearance"], "usable half-width")
    if clearance <= 0:
        raise ValueError("The usable half-width must be positive.")
    samples = {s: _samples(values["samples_" + s.lower()], f"setting {s}") for s in ("A", "B")}
    state["calibration"] = {
        "target": _text(values["target"], "the fixed setup and setting definitions"),
        "clearance": clearance, "samples": samples,
    }
    state["trials"] = []
    state["bias_cm"] = 0.0
    _event(state, "Operator entered bench calibration",
           f"{state['calibration']['target']}. Usable half-width {clearance:g} cm. "
           f"Signed offsets (cm), A {samples['A']}, B {samples['B']}.", "operator_entry")
    _next_trial(state)


def _trial(state, values):
    outcome = values["outcome"]
    if outcome not in OUTCOMES:
        raise ValueError("Select a bench outcome.")
    evidence = _text(values["evidence"], "an evidence reference or observation")
    raw = values["error_cm"]
    observed = None if str(raw).strip().casefold() == "unknown" else _number(raw, "observed offset")
    if outcome == "No release" and observed is not None:
        raise ValueError("For a missing release enter unknown for its rim-crossing offset.")

    prediction = state["prediction"]
    setting = prediction["setting"]
    trial = {"setting": setting, "outcome": outcome, "error_cm": observed,
             "evidence": evidence, "prediction": deepcopy(prediction)}
    state["trials"].append(trial)
    count = len(state["trials"])
    display = "unknown" if observed is None else f"{observed:+.2f} cm"
    _event(state, f"Operator reported trial {count}",
           f"Setting {setting}. {outcome}. Observed offset {display}. Evidence: {evidence}.", "operator_entry")
    passed = outcome == OUTCOMES[0]
    if passed or count >= MAX_TRIALS:
        state["status"] = "complete" if passed else "unresolved"
        state["phase"] = "finished"
        state["card"] = None
        verdict = (f"One operator-reported two-second hold with setting {setting}."
                   if passed else "The bench trial budget ended without a confirmed two-second hold.")
        state["result"] = (f"{verdict} Confirmed holds: {int(passed)}/{count} verification attempts. "
                           f"Original setup: {state['calibration']['target']}. "
                           "Reproduce using the calibration offsets and ordered trial evidence below. "
                           "Run a fresh held-out block before claiming reliability.")
    else:
        if observed is not None:
            # Estimate the shared setup bias from physical residuals against
            # the original calibration (never feed predictions back as data).
            samples = state["calibration"]["samples"]
            residuals = [t["error_cm"] - median(samples[t["setting"]])
                         for t in state["trials"] if t["error_cm"] is not None]
            state["bias_cm"] = median(residuals)
            _event(state, "Updated the empirical model",
                   f"Median observed residual against the original calibration: {state['bias_cm']:+.2f} cm.", "local_model")
        else:
            _event(state, "Requested another observation",
                   "Offset unavailable. Repeat with the same calibration, check camera visibility and record the outcome.")
        _next_trial(state)


def _scope(state, values):
    resources = _text(values["resources"], "available people and tools")
    criterion = _text(values["criterion"], "an observable success criterion")
    state["brief"] = {"resources": resources, "criterion": criterion}
    _event(state, "Recorded acceptance criteria", f"Resources: {resources}. Success measure: {criterion}.", "operator_entry")
    state["phase"] = "review"
    instruction = ("Identify who can implement and validate a simulator or measurement adapter. Define the smallest bench check."
                   if state["skill"] == "engineer" else
                   "Name the colleague who can assess this idea, and describe one bench observation you would like them to verify.")
    _card(state, "Prepare a specialist handoff", instruction,
          [_field("specialist", "Review owner or role"), _field("test", "First bench feasibility check"),
           dict(_field("next", "What evidence is available?", "select"), options=REVIEW_PATHS.copy())])


def _review(state, values):
    owner = _text(values["specialist"], "a review owner", 150)
    test = _text(values["test"], "a first feasibility check")
    _event(state, "Prepared specialist review", f"{owner}. Proposed bench check: {test}.", "operator_entry")
    path = values["next"]
    if path not in REVIEW_PATHS:
        raise ValueError("Choose a review path.")
    state["brief"].update(specialist=owner, test=test)
    if path == REVIEW_PATHS[1]:
        state["phase"] = "evidence"
        _card(state, "Record the specialist-reviewed bench result",
              f"Enter the reviewer's observed result from the non-clinical mock-up check: {test}. "
              f"Compare it with the original criterion: {state['brief']['criterion']}. "
              "Use a de-identified observation or clip reference.",
              [dict(_field("verdict", "Reviewer's verdict", "select"),
                    options=["Criterion met", "Criterion missed", "Inconclusive"]),
               _field("observation", "Observed measurement and units"),
               _field("evidence", "Bench record or clip reference")])
        return
    state.update(status="handoff", phase="finished", card=None,
                 result=(f"Feasibility brief for {owner}. Goal: {state['goal']}. "
                         f"Resources: {state['brief']['resources']}. Acceptance: {state['brief']['criterion']}. "
                         f"Next check: {test}. Execution awaits specialist review and a supported experiment recipe."))


def _evidence(state, values):
    verdict = values["verdict"]
    if verdict not in ("Criterion met", "Criterion missed", "Inconclusive"):
        raise ValueError("Choose a bench verdict.")
    observation = _text(values["observation"], "the observed measurement")
    evidence = _text(values["evidence"], "a bench record or clip reference")
    owner = state["brief"]["specialist"]
    _event(state, "Recorded specialist-reviewed observation",
           f"{owner}: {verdict}. {observation}. Evidence: {evidence}.", "operator_entry")
    state.update(status="complete" if verdict == "Criterion met" else "unresolved",
                 phase="finished", card=None,
                 result=(f"Bench feasibility record for {state['goal']}. "
                         f"Test: {state['brief']['test']}. Criterion: {state['brief']['criterion']}. "
                         f"Reviewer: {owner}. Reported outcome: {verdict}. Observation: {observation}. "
                         f"Evidence: {evidence}. Scope: one human-reported non-clinical bench check."))



def advance(state, values):
    if state.get("status") != "active":
        raise ValueError("This run has already finished.")
    if not values or not isinstance(values, dict):
        raise ValueError("Submit the current card fields as an object.")
    required = {field["key"] for field in state["card"]["fields"]}
    if set(values) != required:
        raise ValueError("Submit exactly the fields requested on the current card.")
    handlers = {"calibrate": _calibrate, "trial": _trial, "scope": _scope, "review": _review,
                "evidence": _evidence}
    updated = deepcopy(state)
    handlers[state["phase"]](updated, values)
    updated["version"] += 1
    return updated
