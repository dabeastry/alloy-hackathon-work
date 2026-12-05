"""Stream repeated middle-finger flexion on NVIDIA's tuned Inspire hand."""

import math
from pathlib import Path

import antioch

DT = 1 / 120
PERIOD = 3.0
ASSET_PATH = "Isaac/Samples/Rigging/Inspire/module_5_end-checkpoint_3/inspire_hand.usda"
ATTACHMENT = Path(__file__).with_name("assets") / "robot-finger-attachment.stl"
# Measured on the RH56DFX distal mesh, in the right_middle_2 link frame.
ATTACHMENT_CONTACT_M = (0.00063, 0.02860, 0.00172)
ATTACHMENT_DORSAL_AXIS = (-0.93930, 0.31126, -0.14432)
DISTAL_CENTERLINE = (0.29825168, 0.94870144, 0.10493576)


def attachment_axes():
    import numpy as np

    longitudinal = np.asarray(DISTAL_CENTERLINE)
    longitudinal /= np.linalg.norm(longitudinal)
    dorsal = np.asarray(ATTACHMENT_DORSAL_AXIS)
    outward = dorsal - np.dot(dorsal, longitudinal) * longitudinal
    outward /= np.linalg.norm(outward)
    return np.array([np.cross(outward, longitudinal), outward, longitudinal])


def mount_attachment(stage, hand_path):
    import struct

    import numpy as np
    from pxr import Gf, UsdGeom, Vt

    raw = ATTACHMENT.read_bytes()
    count = struct.unpack_from("<I", raw, 80)[0]
    triangle = np.dtype([("normal", "<f4", 3), ("vertices", "<f4", (3, 3)), ("attribute", "<u2")])
    facets = np.frombuffer(raw, dtype=triangle, offset=84, count=count)
    points, faces = np.unique(facets["vertices"].reshape(-1, 3), axis=0, return_inverse=True)
    points *= 0.001  # The CAD coordinates are in millimeters.

    distal_path = hand_path.AppendChild("right_middle_2")
    contact = Gf.Vec3d(*ATTACHMENT_CONTACT_M)
    axes = attachment_axes()
    direction = Gf.Vec3d(*axes[1].tolist())
    mount = UsdGeom.Xform.Define(stage, distal_path.AppendChild("FingerAttachment"))
    mount.AddTranslateOp().Set(contact - float(points[:, 1].min()) * direction)
    rotation = Gf.Matrix3d(*axes.reshape(-1).tolist()).ExtractRotation()
    mount.AddOrientOp(UsdGeom.XformOp.PrecisionDouble).Set(rotation.GetQuat())
    mesh = UsdGeom.Mesh.Define(stage, mount.GetPath().AppendChild("Geometry"))
    mesh.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(points))
    mesh.CreateFaceVertexCountsAttr(Vt.IntArray([3] * count))
    mesh.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(faces.reshape(-1).astype(np.int32)))
    mesh.CreateExtentAttr([Gf.Vec3f(*bound.tolist()) for bound in (points.min(axis=0), points.max(axis=0))])
    mesh.CreateSubdivisionSchemeAttr(UsdGeom.Tokens.none)
    mesh.CreateDoubleSidedAttr(True)
    mesh.CreateDisplayColorAttr([Gf.Vec3f(0.09, 0.66, 0.57)])
    applied_axis = rotation.TransformDir(Gf.Vec3d(0, 1, 0))
    axis_dot = Gf.Dot(applied_axis, Gf.Vec3d(*axes[2].tolist()))
    angle = math.degrees(math.acos(max(-1.0, min(1.0, axis_dot))))
    return str(mesh.GetPath()), count, angle


def orient_cup_up(stage, hand, mesh_path):
    from pxr import Gf, UsdGeom, UsdPhysics

    mesh = stage.GetPrimAtPath(mesh_path)
    world_transform = UsdGeom.XformCache().GetLocalToWorldTransform(mesh)
    cup_axis = world_transform.TransformDir(Gf.Vec3d(0, 1, 0))
    rotation = Gf.Rotation(cup_axis, Gf.Vec3d(0, 0, 1))
    UsdGeom.Xformable(hand).AddOrientOp(UsdGeom.XformOp.PrecisionDouble, "cupUp").Set(rotation.GetQuat())

    # The fixed joint's body0 is the world, so rotate that frame with the hand.
    anchor = UsdPhysics.FixedJoint.Get(stage, hand.GetPath().AppendPath("Physics/FixedJoint"))
    position = rotation.TransformDir(Gf.Vec3d(anchor.GetLocalPos0Attr().Get()))
    orientation = rotation.GetQuat() * Gf.Quatd(anchor.GetLocalRot0Attr().Get())
    anchor.GetLocalPos0Attr().Set(Gf.Vec3f(position))
    anchor.GetLocalRot0Attr().Set(Gf.Quatf(orientation))


@antioch.scenario(
    tags=["hand", "inspire", "viewer"],
    capture=False,
    config=antioch.SimulationConfig(physics_dt=DT, render_dt=DT, viewport_updates=True),
)
def inspire_middle_live(
    run: antioch.ScenarioRun,
    view_seconds: int = antioch.param(300, ge=10, le=600),
    attach_stl: bool = True,
    curl_finger: bool = True,
    cup_up: bool = False,
) -> None:
    """Show the middle finger and its attachment in the selected pose."""
    from time import monotonic, sleep

    import numpy as np
    from isaacsim.core.experimental.prims import Articulation, RigidPrim
    from isaacsim.core.experimental.utils.stage import add_reference_to_stage
    from isaacsim.core.utils.viewports import set_camera_view
    from isaacsim.storage.native import get_assets_root_path
    from pxr import Gf, Usd, UsdGeom, UsdLux, UsdPhysics

    asset_root = get_assets_root_path()
    if not asset_root:
        raise RuntimeError("Could not resolve NVIDIA's asset library")
    asset = f"{asset_root.rstrip('/')}/{ASSET_PATH}"
    world = antioch.world()
    stage = antioch.stage()
    hand = add_reference_to_stage(usd_path=asset, path="/World/InspireHand")
    hand.GetVariantSets().GetVariantSet("Physics").SetVariantSelection("physx")
    for prim in list(Usd.PrimRange(hand)):
        if prim.IsA(UsdPhysics.Scene):
            prim.SetActive(False)
    roots = [str(p.GetPath()) for p in Usd.PrimRange(hand) if p.HasAPI(UsdPhysics.ArticulationRootAPI)]
    if len(roots) != 1:
        raise RuntimeError(f"Expected one Inspire articulation root, found {roots}")
    if attach_stl:
        mesh_path, triangle_count, angle = mount_attachment(stage, hand.GetPath())
        if cup_up:
            orient_cup_up(stage, hand, mesh_path)
        run.add_results(
            {
                "attachment_prim": mesh_path,
                "attachment_triangles": triangle_count,
                "attachment_contact_m": list(ATTACHMENT_CONTACT_M),
                "attachment_angle_deg": angle,
            }
        )
        run.check("attachment mesh on distal middle link", triangle_count > 0)
        run.check("attachment axis perpendicular to distal segment", abs(angle - 90) < 1e-6)

    UsdLux.DomeLight.Define(stage, "/World/InspireLight").CreateIntensityAttr(1200)
    world.reset()
    robot = Articulation(roots[0])
    distal_link = (
        RigidPrim(str(hand.GetPath().AppendChild("right_middle_2"))) if cup_up and attach_stl else None
    )
    names = list(robot.dof_names)
    middle = names.index("right_middle_1_joint")
    follower = names.index("right_middle_2_joint")
    still = [i for i, name in enumerate(names) if "_middle_" not in name]
    lower, upper = (float(q.numpy()[0, middle]) for q in robot.get_dof_limits())
    opened = max(lower, 0.0)
    curled = min(upper, math.radians(55))
    if curled - opened < math.radians(25):
        raise RuntimeError(f"Insufficient middle-finger travel [{lower}, {upper}] rad")

    if not curl_finger:
        curled = opened

    if cup_up:
        bounds = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render])
        center = bounds.ComputeWorldBound(hand).ComputeAlignedRange().GetMidpoint()
        set_camera_view(eye=list(center + Gf.Vec3d(0.26, -0.31, 0.28)), target=list(center))
    else:
        set_camera_view(eye=[-0.44, -0.25, 0.22], target=[-0.02, 0.005, 0.13])
    run.add_results(
        {
            "asset": asset,
            "driven_joint": names[middle],
            "mimic_joint": names[follower],
            "target_range_deg": [math.degrees(opened), math.degrees(curled)],
            "period_s": PERIOD,
        }
    )
    start = monotonic()
    samples = []
    for tick in range(round(view_seconds / DT)):
        run.raise_if_cancelled()
        t = tick * DT
        curl = (1 - math.cos(math.tau * t / PERIOD)) / 2
        if tick % 2 == 0:
            robot.set_dof_position_targets([[opened + curl * (curled - opened)]], dof_indices=[middle])
        render = tick % 4 == 0
        world.step(render=render)
        if render:
            if t < 9:
                samples.append(robot.get_dof_positions().numpy()[0].copy())
            if tick == round(9 / DT):
                measurements = np.degrees(np.asarray(samples))
                if curl_finger:
                    span = np.ptp(measurements, axis=0)
                    run.add_results(
                        {
                            "middle_proximal_span_deg": float(span[middle]),
                            "middle_follower_span_deg": float(span[follower]),
                            "other_joint_max_span_deg": float(max(span[still])),
                        }
                    )
                    run.check("middle finger curled and uncurled", float(span[middle]) > 25)
                    run.check("middle mimic joint followed", float(span[follower]) > 10)
                    run.check("other fingers stayed still", float(max(span[still])) < 8)
                else:
                    settled = measurements[-1, [middle, follower]]
                    run.add_result("straight_middle_angles_deg", settled.tolist())
                    run.check("both middle joints held straight", bool(np.max(np.abs(settled)) < 5))
                if distal_link is not None:
                    _, orientation = distal_link.get_world_poses()
                    w, x, y, z = orientation.numpy()[0].tolist()
                    rotation = Gf.Rotation(Gf.Quatd(w, Gf.Vec3d(x, y, z)))
                    axis = rotation.TransformDir(Gf.Vec3d(*attachment_axes()[1].tolist())).GetNormalized()
                    tilt = math.degrees(math.acos(max(-1.0, min(1.0, axis[2]))))
                    run.add_result("cup_tilt_from_world_up_deg", tilt)
                    if curl_finger:
                        run.check("cup returns to world up", tilt < 3)
                    else:
                        run.check("cup faces world up", tilt < 1)
            sleep(max(0.0, start + (tick + 4) * DT - monotonic()))
