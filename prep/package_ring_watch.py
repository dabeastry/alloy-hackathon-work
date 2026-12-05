"""Bundle the read-only Pi tool, its scanner and its frozen detector in a zipapp."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "rpi/ring_watch.py",
    "rpi/lidar.py",
    "prep/bench_range_world.json",
    "prep/train_rim_visibility.py",
    "results/scan-visibility/detector.json",
)

if __name__ == "__main__":
    dest = ROOT / "results/pi-download/ring_watch.pyz"
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp")
    with ZipFile(tmp, "w", compression=ZIP_DEFLATED) as bundle:
        for name in FILES:
            bundle.write(ROOT / name, Path(name).name)
        bundle.writestr("__main__.py", "from ring_watch import main\nmain()\n")
    tmp.replace(dest)
