"""Vertical pinhole camera. Distances in metres. Pixel indices start at zero."""
from math import tan, radians, sin, cos, hypot


def project(pixel, width=960, height=540):
    u, v = pixel
    scale = 2 * (0.620 - 0.040) * tan(radians(19)) / height
    x = 0.055 + (u + 0.5 - width / 2) * scale
    y = -0.170 - (v + 0.5 - height / 2) * scale
    return x, y


def verify(xy, angles):
    shoulder, elbow, wrist = angles
    x = -0.26 + 0.25*cos(shoulder) + 0.20*cos(shoulder + elbow)
    y = 0.25*sin(shoulder) + 0.20*sin(shoulder + elbow)
    assert abs(shoulder + elbow + wrist) < 1e-8
    return 1000 * hypot(x - xy[0], y - xy[1])
