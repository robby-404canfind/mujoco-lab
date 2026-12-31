"""Optional exercise. Export the STEP parts as binary STL with CadQuery."""

import argparse
from pathlib import Path

import cadquery as cq

PARTS = Path(__file__).resolve().parents[1] / "parts"


def export(name, output):
    solid = cq.importers.importStep(str(PARTS / f"{name}.step")).val()
    if not solid.isValid():
        raise ValueError(f"Check the shape in {name}.step.")
    path = output / f"{name}.stl"
    if not solid.exportStl(str(path), tolerance=.12, angularTolerance=.18, relative=False):
        raise OSError(f"Could not export {path}.")
    print(f"{name}: {solid.BoundingBox().xlen:.1f} mm, saved {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("runs/part02"))
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    for part in ("proximal", "distal"):
        export(part, args.out)
