"""Import the primitive uHand and export one flattened USD artifact."""

from pathlib import Path

import antioch


@antioch.scenario(
    tags=["uhand"],
    capture=False,
    config=antioch.SimulationConfig(extensions=["isaacsim.asset.importer.urdf"]),
)
def uhand_convert(run: antioch.ScenarioRun) -> None:
    from tempfile import TemporaryDirectory

    from isaacsim.asset.importer.urdf import URDFImporter, URDFImporterConfig
    from pxr import Usd, UsdPhysics

    with TemporaryDirectory() as folder:
        config = URDFImporterConfig(
            urdf_path=str(Path(__file__).with_name("uhand.urdf").resolve()),
            usd_path=folder,
            fix_base=True,
            joint_drive_type="force",
            joint_target_type="position",
            run_asset_transformer=False,
        )
        source = Usd.Stage.Open(URDFImporter(config).import_urdf())
        joints = [prim.GetName() for prim in source.Traverse() if prim.IsA(UsdPhysics.RevoluteJoint)]
        run.add_result("joints", joints)
        run.check("15 articulated joints", len(joints) == 15)
        output = Path(folder) / "uhand-flat.usd"
        if not source.Export(str(output)):
            raise RuntimeError("USD export failed")
        run.add_artifact(output, name="uhand.usd")
