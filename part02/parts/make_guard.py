"""평행 집게의 U자 보호 덮개를 mm 단위의 이진 STL로 만듭니다."""

import struct
from pathlib import Path
import numpy as np


def make_guard(output):
    # y-z 평면의 ㄷ자 단면을 x축으로 24 mm 돌출합니다.
    outline = [(-66, -61), (-59, -61), (-59, 17), (59, 17),
               (59, -61), (66, -61), (66, 24), (-66, 24)]
    points = np.array([(x, y, z) for x in (-12, 12) for y, z in outline], dtype=float)
    front = [(0, 1, 2), (0, 2, 7), (2, 3, 6), (2, 6, 7), (3, 4, 5), (3, 5, 6)]
    faces = [(a+8, b+8, c+8) for a, b, c in front] + [(c, b, a) for a, b, c in front]
    for start in range(8):
        end = (start + 1) % 8
        faces.extend([(start, end, end+8), (start, end+8, start+8)])
    with output.open("wb") as stream:
        stream.write(struct.pack("<80sI", b"SCARA guard, millimeters", len(faces)))
        for face in faces:
            a, b, c = points[list(face)]
            normal = np.cross(b - a, c - a)
            normal /= np.linalg.norm(normal)
            stream.write(struct.pack("<12fH", *normal, *a, *b, *c, 0))


if __name__ == "__main__":
    make_guard(Path("/runs/guard.stl"))
