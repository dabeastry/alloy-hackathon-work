"""Range-only reconstruction of three measured tabletop ping-pong ball trials."""

import json
import math
from pathlib import Path

import mujoco
import numpy as np

PROFILE = json.loads(Path(__file__).with_suffix(".json").read_text())
RANGES_CM = {p["delay_s"]: p["distance_cm"] for p in PROFILE["observations"]}


class BenchRangeTrial:
    def __init__(self, delay):
        self.delay = delay
        self.target_cm = RANGES_CM[delay]
        self.reset()

    def reset(self):
        self.release = None
        self.landing = None
        self.origin_x = None
        self.exit_start = None
        self.previous_exit = None
        self.previous_position = None

    def step(self, model, data, bent_angles, start_time):
        # Map the two commanded servo endpoints onto the three modeled link joints.
        elapsed = max(0.0, data.time - start_time)
        interval = PROFILE["command_update_s"]
        sampled_time = math.floor((elapsed + 1e-10) / interval) * interval
        if data.time < start_time:
            fraction = 0.0
        elif self.delay == 0 or elapsed >= self.delay:
            fraction = 1.0
        else:
            fraction = sampled_time / self.delay
        data.ctrl[:] = bent_angles * (1.0 - fraction)
        ball = data.joint("ball_free")
        if self.release is None:
            # Read poses at this step's qpos. mj_step leaves sites at the preceding pose.
            mujoco.mj_kinematics(model, data)
            seat = data.site("bucket_seat").xpos
            exit_point = data.site("bucket_exit").xpos
            axis = data.body("finger_bucket").xmat.reshape(3, 3)[:, 2]
            dt = model.opt.timestep
            position = seat.copy()
            if (
                self.exit_start is None
                and fraction > 0
                and -axis[0] >= PROFILE["exit_start_forward_component"]
            ):
                self.exit_start = data.time
            if self.exit_start is not None:
                duration = PROFILE["modeled_exit_duration_s"]
                u = min(1.0, (data.time - self.exit_start + 1e-12) / duration)
                gravity = -model.opt.gravity[2]
                vz = math.sqrt(2 * gravity * PROFILE["assumed_apex_above_release_m"])
                height = exit_point[2] - model.geom("ball").size[0]
                flight_time = (vz + math.sqrt(vz**2 + 2 * gravity * height)) / gravity
                velocity = np.array([-self.target_cm / (100 * flight_time), 0, vz])
                exit_velocity = (exit_point - self.previous_exit) / dt
                # Moving-frame Hermite curve. Match the moving seat at entry and
                # match free-flight velocity as the back of the sphere clears the lip.
                blend = u**3 * (10 - 15 * u + 6 * u**2)
                position = seat + blend * (exit_point - seat)
                # Apply the tangent correction late, after the ball rises out of
                # the narrow seat. Its endpoint derivative is one, its curvature zero.
                tangent = u**6 * (u - 1) * (7 - 6 * u)
                position += duration * tangent * (velocity - exit_velocity)
                if u >= 1.0:
                    self.release = position.copy()
                    self.origin_x = self.release[0]
                    ball.qvel[:3] = velocity
            ball.qpos[:3] = position
            if self.release is None and self.previous_position is not None:
                ball.qvel[:3] = (position - self.previous_position) / dt
            self.previous_position = position.copy()
            self.previous_exit = exit_point.copy()
        mujoco.mj_step(model, data)
        if self.release is not None and self.landing is None:
            pair = {model.geom("ball").id, model.geom("table").id}
            for contact in data.contact:
                if set(contact.geom) == pair and contact.dist <= 0:
                    # Both the geom position and contact belong to the pre-integration state.
                    self.landing = data.geom("ball").xpos.copy()
                    break

    def check_exit(self, model, data, bent_angles, start_time, end_time):
        """Measure rendered motion and sphere-to-wall distances independently of the fit."""
        bucket = [
            i
            for i in range(model.ngeom)
            if model.geom(i).name.startswith("bucket_contact_")
        ]
        ball = model.geom("ball").id
        positions = []
        release_frame = None
        gaps = []
        while data.time < end_time:
            was_seated = self.release is None
            self.step(model, data, bent_angles, start_time)
            positions.append(data.geom_xpos[ball].copy())
            if was_seated and self.release is not None:
                release_frame = len(positions) - 1
            if self.exit_start is not None and self.landing is None:
                gaps.append(
                    min(
                        mujoco.mj_geomDistance(model, data, geom, ball, 0.1, None)
                        for geom in bucket
                    )
                )
        velocity_change = None
        if release_frame is not None and 0 < release_frame < len(positions) - 1:
            before, at, after = positions[release_frame - 1 : release_frame + 2]
            velocity_change = float(
                np.linalg.norm((after - at) - (at - before)) / model.opt.timestep
            )
        result = self.report()
        result.update(
            min_wall_clearance_mm=min(gaps) * 1000 if gaps else None,
            release_velocity_change_over_1_step_m_s=velocity_change,
            clean_exit=bool(
                gaps
                and min(gaps) >= 0
                and velocity_change is not None
                and velocity_change < 0.05
            ),
        )
        return result

    def report(self):
        distance = (
            None if self.landing is None else (self.origin_x - self.landing[0]) * 100
        )
        return {
            "model": "empirical range reconstruction, local MuJoCo",
            "command_delay_s": self.delay,
            "reference": PROFILE["distance_reference"],
            "endpoint": "first floor contact",
            "hardware_distance_cm": self.target_cm,
            "release_xyz_m": None if self.release is None else self.release.tolist(),
            "landing_xyz_m": None if self.landing is None else self.landing.tolist(),
            "simulated_distance_cm": distance,
            "error_cm": None if distance is None else distance - self.target_cm,
            "within_2mm": bool(
                distance is not None and abs(distance - self.target_cm) <= 0.2
            ),
        }

    def readout(self):
        state = "Bucket hold" if self.release is None else "Free flight"
        if self.exit_start is not None and self.release is None:
            state = "Leaving bucket"
        if self.landing is not None:
            state = f"First touch {self.report()['simulated_distance_cm']:.1f} cm"
        return f"Range fit   |   {self.delay:g} s command   |   Bench {self.target_cm:g} cm   |   {state}"
