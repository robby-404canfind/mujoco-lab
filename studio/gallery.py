"""Part 2에서 직접 만든 PNG만 브라우저에 표시합니다."""
from pathlib import Path
import re

RESULTS = Path("/runs/part02")
LESSONS = {
    "links": "두 링크와 손끝 위치",
    "wrist": "승강축과 손목 방향",
    "gripper": "두 손가락의 이동 방향",
    "cad": "CAD 외장의 크기와 위치",
    "contact": "외장과 충돌 형상",
    "urdf": "URDF와 구동기",
}
FILE = re.compile(r"(links|wrist|gripper|cad|contact|urdf)-[a-z0-9-]{1,70}\.png")


def valid(name):
    file = RESULTS / name
    return (FILE.fullmatch(name) and not RESULTS.is_symlink()
            and not file.is_symlink() and file.is_file())


def overview():
    groups = []
    for key, title in LESSONS.items():
        frames = [f for f in sorted(RESULTS.glob(key + "-*.png")) if valid(f.name)]
        if frames:
            groups.append({"id": key, "title": title, "files": [f.name for f in frames],
                           "time": max(f.stat().st_mtime for f in frames)})
    return sorted(groups, key=lambda g: g["time"], reverse=True)
