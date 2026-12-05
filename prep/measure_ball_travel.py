"""Observe ball release and first landing in the fixed MuJoCo scene."""

import argparse
import csv
import json
from pathlib import Path
from typing import NamedTuple

import mujoco
import numpy as np
from view_middle_finger import (
    CUP_CONTACT_PREFIX,
    REST_END,
    load_scene,
    reset_trial,
    step,
)


class Sample(NamedTuple):
    time: float
    position: np.ndarray
    velocity: np.ndarray
    contacts: set[str]

    @property
    def speed(self):
        return float(np.linalg.norm(self.velocity))


def observe(model, horizon_s):
    data = mujoco.MjData(model)
    reset_trial(model, data)
    ball = model.geom("ball").id
    while data.time < horizon_s:
        # With implicitfast, mj_step leaves contacts and geom_xpos at the start of
        # the step. Save the free joint's world linear velocity at that same time.
        timestamp = round(data.time, 9)
        velocity = data.joint("ball_free").qvel[:3].copy()
        step(model, data)
        surfaces = {
            model.geom(int(b if a == ball else a)).name or "unnamed"
            for contact in data.contact
            for a, b in [contact.geom]
            if (a == ball or b == ball) and contact.dist <= 0
        }
        yield Sample(timestamp, data.geom_xpos[ball].copy(), velocity, surfaces)
        if "table" in surfaces:
            return


def summarize(samples):
    landing = samples[-1] if "table" in samples[-1].contacts else None
    support_index = next(
        (
            i
            for i in reversed(range(len(samples)))
            if any(name.startswith(CUP_CONTACT_PREFIX) for name in samples[i].contacts)
        ),
        None,
    )
    support = samples[support_index] if support_index is not None else None
    after = samples[support_index + 1 :] if support is not None else []
    impact_index = next(
        (i for i, sample in enumerate(after) if sample.contacts), len(after)
    )
    impact = after[impact_index] if impact_index < len(after) else None
    first_surface = None
    if impact is not None:
        first_surface = {
            "contact_time_s": impact.time,
            "clear_air_steps": impact_index,
            "surface_names": sorted(impact.contacts),
            "horizontal_displacement_mm": float(
                np.linalg.norm((impact.position - support.position)[:2]) * 1000
            ),
        }

    # Only the contiguous contact-free interval immediately after final bucket
    # contact qualifies. A bounce off a finger or the floor cannot start it.
    flight = after[:impact_index]
    if flight and flight[0].time < REST_END:
        flight = []
    release = flight[0] if flight else None
    peak = max(flight, key=lambda sample: sample.speed) if flight else None
    landing_delta = (
        (landing.position - release.position)[:2] * 1000
        if landing and release
        else None
    )
    direction = None
    if release is not None:
        vz = release.velocity[2]
        direction = "upward" if vz > 0 else "downward" if vz < 0 else "level"

    return {
        "stroke_start_s": REST_END,
        "last_bucket_contact_s": support.time if support else None,
        "release_time_s": release.time if release else None,
        "release_velocity_xyz_m_s": release.velocity.tolist() if release else None,
        "release_speed_m_s": release.speed if release else None,
        "release_vertical_direction": direction,
        "peak_free_flight_speed_m_s": peak.speed if peak else None,
        "peak_free_flight_time_s": peak.time if peak else None,
        "free_flight_sample_count": len(flight),
        "first_surface_after_bucket": first_surface,
        "first_touchdown_s": landing.time if landing else None,
        "last_supported_ball_xyz_m": support.position.tolist() if support else None,
        "first_touchdown_ball_xyz_m": landing.position.tolist() if landing else None,
        "first_free_to_touchdown_delta_xy_mm": landing_delta.tolist()
        if landing_delta is not None
        else None,
        "first_free_to_touchdown_horizontal_mm": float(np.linalg.norm(landing_delta))
        if landing_delta is not None
        else None,
        # The original release-to-touchdown field uses the last supported sample.
        "horizontal_displacement_release_to_touchdown_mm": (
            float(np.linalg.norm((landing.position - support.position)[:2]) * 1000)
            if landing and support
            else None
        ),
        "horizontal_displacement_start_to_touchdown_mm": (
            float(np.linalg.norm((landing.position - samples[0].position)[:2]) * 1000)
            if landing
            else None
        ),
        "other_contacts_between_bucket_and_floor": sorted(
            set().union(*(sample.contacts for sample in after)) - {"table"}
        ),
    }


def measure(model, horizon_s=3.0, samples_path=None):
    if not np.isfinite(horizon_s) or horizon_s <= 0:
        raise ValueError("horizon_s must be positive and finite")
    samples = list(observe(model, horizon_s))
    if samples_path is not None:
        with Path(samples_path).open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(
                [
                    "time_s",
                    "x_m",
                    "y_m",
                    "z_m",
                    "vx_m_s",
                    "vy_m_s",
                    "vz_m_s",
                    "speed_m_s",
                    "contacts",
                ]
            )
            for sample in samples:
                writer.writerow(
                    [
                        sample.time,
                        *sample.position,
                        *sample.velocity,
                        sample.speed,
                        "|".join(sorted(sample.contacts)),
                    ]
                )
    return {
        "diameter_mm": 2000 * float(model.geom("ball").size[0]),
        "mass_g": 1000 * float(model.body("ball").mass[0]),
        "principal_inertia_kg_m2": model.body("ball").inertia.tolist(),
        "observation_window_s": horizon_s,
        **summarize(samples),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--samples",
        type=Path,
        help="write per-step observations through first floor contact to a CSV",
    )
    args = parser.parse_args()
    print(json.dumps(measure(load_scene(), samples_path=args.samples), indent=2))
