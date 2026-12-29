"""선택 실습. CadQuery 가상환경에서 STEP 도면을 이진 STL로 내보냅니다."""

import argparse
from pathlib import Path

import cadquery as cq

PARTS = Path(__file__).resolve().parents[1] / "parts"


def export(name, output):
    solid = cq.importers.importStep(str(PARTS / f"{name}.step")).val()
    if not solid.isValid():
        raise ValueError(f"{name}.step 도형을 확인하세요.")
    path = output / f"{name}.stl"
    if not solid.exportStl(str(path), tolerance=.12, angularTolerance=.18, relative=False):
        raise OSError(f"{path} 파일을 내보내지 못했습니다.")
    print(f"{name}: {solid.BoundingBox().xlen:.1f} mm, saved {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("runs/part02"))
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    for part in ("proximal", "distal"):
        export(part, args.out)
