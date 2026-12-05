"""Project the release-pinned NVIDIA Inspire hand visuals onto the measured uHand rig."""

import hashlib
import json
import struct
import subprocess
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

CACHE = Path(__file__).resolve().parents[1] / ".checkouts" / "inspire-visual"
ASSET_URL = (
    "https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.0/"
    "Isaac/Samples/Rigging/Inspire/module_5_end-checkpoint_3/payloads/"
)
DIGESTS = {
    "base.usda": "8ae2f8a7bc1575fc21537aaa6a9948cb97321a06bb3b368e57c43e05bad354d6",
    "geometries.usd": "b58625538928bfc5a679cd0ae1fc461bb54a4f61a6ad48ab23d2f5664ed33bfb",
    "instances.usda": "31d99ef99b5e527e11d860b753433c7259ee82a48d30c6c4e4133ab63f9e451f",
    "materials.usda": "8e8b3a756fb788033e6c4361070e5afe4e9d3cbd7aa3abf73b605ec471c82bb9",
    "robot.usda": "036969c0428d32d6e169ed0cddaa52d97364630652621faa97b100e4032b017b",
}
# Bump when the conversion or registration changes.
EXPORT = CACHE / "registered-v1"


def _layers():
    layers = CACHE / "payloads"
    layers.mkdir(parents=True, exist_ok=True)
    for name, expected in DIGESTS.items():
        path = layers / name
        if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == expected:
            continue
        with urllib.request.urlopen(ASSET_URL + name, timeout=45) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"Unexpected NVIDIA USD content for {name}")
        path.write_bytes(data)
    return layers / "base.usda"


def _write_stl(path, vertices, indices):
    tris = vertices[indices]
    norms = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    lengths = np.linalg.norm(norms, axis=1)
    valid = lengths > 1e-14
    facets = np.zeros(
        valid.sum(),
        dtype=[("normal", "<f4", 3), ("points", "<f4", (3, 3)), ("attr", "<u2")],
    )
    facets["normal"] = norms[valid] / lengths[valid, None]
    facets["points"] = tris[valid]
    path.write_bytes(
        b"Isaac 6.0 Inspire RH56DFX".ljust(80, b"\0")
        + struct.pack("<I", len(facets))
        + facets.tobytes()
    )


def _convert():
    from pxr import Usd, UsdGeom

    stage = Usd.Stage.Open(str(_layers()))
    root = stage.GetDefaultPrim()
    transforms = UsdGeom.XformCache()

    def translation(name):
        return np.asarray(transforms.GetLocalToWorldTransform(root.GetChild(name)))[
            3, :3
        ]

    proximal = translation("right_middle_1")
    distal = translation("right_middle_2")
    tip = translation("right_middle_tip")
    # The shipped asset is upright. Rotate the dorsal surface down and the extended
    # finger forward, anchored at the measured rig's middle knuckle.
    fixed_axes = np.array([[0, 0, 1], [0, -1, 0], [1, 0, 0]])
    manifest = []
    EXPORT.mkdir(exist_ok=True)
    for prim in Usd.PrimRange(root, Usd.TraverseInstanceProxies()):
        if not prim.IsA(UsdGeom.Mesh):
            continue
        mesh = UsdGeom.Mesh(prim)
        if mesh.ComputePurpose() == UsdGeom.Tokens.guide:
            continue
        name = prim.GetPath().pathString.split("/")[2]
        matrix = np.asarray(transforms.GetLocalToWorldTransform(prim))
        points = np.asarray(mesh.GetPointsAttr().Get()) @ matrix[:3, :3] + matrix[3, :3]
        if name.startswith("right_middle_"):
            # Fit the original two Inspire shells to the first two simulated hinge spans.
            # The third, blue uHand distal link is left visible at the bucket mount.
            lower = name in ("right_middle_1", "right_middle_rubber_1")
            target = "middle_proximal" if lower else "middle_middle"
            start, end = (proximal, distal) if lower else (distal, tip)
            forward = (end - start) / np.linalg.norm(end - start)
            y = np.cross([1, 0, 0], forward)
            y /= np.linalg.norm(y)
            z = np.cross(forward, y)
            points = (points - start) @ np.column_stack((forward, y, z))
            points[:, 0] *= (0.037 if lower else 0.025) / np.linalg.norm(end - start)
        else:
            target = "mount"
            points = (points - proximal) @ fixed_axes + [0.037, -0.009, 0]
        if not np.all(np.asarray(mesh.GetFaceVertexCountsAttr().Get()) == 3):
            raise ValueError(f"Non-triangular mesh in the pinned asset: {name}")
        indices = np.asarray(mesh.GetFaceVertexIndicesAttr().Get()).reshape(-1, 3)
        with tempfile.NamedTemporaryFile(
            dir=EXPORT, suffix=".stl", delete=False
        ) as handle:
            temp = Path(handle.name)
        _write_stl(temp, points, indices)
        temp.replace(EXPORT / f"{name}.stl")
        manifest.append([name, target])
    if not {"r_base_link", "palm", "right_middle_1", "right_middle_2"} <= {
        part for part, _ in manifest
    }:
        raise ValueError("Could not find the complete Inspire hand")
    (EXPORT / "manifest.json").write_text(json.dumps(manifest) + "\n")


def apply_inspire_visual(scene, mount):
    """Stand all five digits upright at their original knuckles, preserving the dorsal mount."""
    manifest = EXPORT / "manifest.json"
    if not manifest.exists():
        subprocess.run(
            [
                "uv",
                "run",
                "--no-project",
                "--with",
                "usd-core==26.11",
                "--with",
                "numpy",
                "python",
                __file__,
            ],
            check=True,
        )
    assets = scene.find("asset")
    if assets is None:
        assets = ET.SubElement(scene, "asset")
    import mujoco

    mount.remove(mount.find("geom[@name='palm_box']"))
    finger_transforms = {}
    # In the source digit frame +X runs along the finger. At rest it must
    # point up; keep the dorsal mounting side opposite the direction of curl.
    upright = np.array([0.0, 1.0, 0.0, 1.0]) / np.sqrt(2.0)
    for proximal in mount.findall("body"):
        digit = proximal.get("name").removesuffix("_proximal")
        origin = np.fromstring(proximal.get("pos", "0 0 0"), sep=" ")
        original = np.fromstring(proximal.get("quat", "1 0 0 0"), sep=" ")
        rest = np.empty(4)
        mujoco.mju_mulQuat(rest, original, upright)
        proximal.set("quat", " ".join(map(str, rest)))
        # Unactuated Inspire meshes use absolute mount-frame coordinates.
        # Apply the same orientation change about their individual knuckles.
        inverse_original = original * [1, -1, -1, -1]
        delta = np.empty(4)
        mujoco.mju_mulQuat(delta, rest, inverse_original)
        rotation = np.empty(9)
        mujoco.mju_quat2Mat(rotation, delta)
        finger_transforms[digit] = {
            "quat": " ".join(map(str, delta)),
            "pos": " ".join(map(str, origin - rotation.reshape(3, 3) @ origin)),
        }
    for geom in mount.iter("geom"):
        name = geom.get("name", "")
        if name.endswith("_shell") and name != "middle_distal_shell":
            geom.set("group", "3")
            geom.set("rgba", "0 0 0 0")
    for name, body in json.loads(manifest.read_text()):
        if name in {"r_base_link", "palm"}:
            continue
        filename = EXPORT / f"{name}.stl"
        geom_name = "inspire_" + name
        ET.SubElement(assets, "mesh", name=geom_name, file=str(filename))
        parent = mount if body == "mount" else mount.find(f".//body[@name='{body}']")
        transform = finger_transforms[name.split("_")[1]] if body == "mount" else {}
        rubber = "rubber" in name or name.endswith(("_tip", "_pad")) or name == "palm"
        color = ".17 .20 .23 1" if rubber else ".77 .81 .84 1"
        if body != "mount" and not rubber:
            color = ".19 .60 .76 1"
        ET.SubElement(
            parent,
            "geom",
            name=geom_name,
            type="mesh",
            mesh=geom_name,
            mass="0",
            rgba=color,
            group="2",
            contype="0",
            conaffinity="0",
            **transform,
        )


if __name__ == "__main__":
    _convert()
