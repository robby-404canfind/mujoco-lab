from math import acos, atan2, cos, hypot, sin

A, B = 0.25, 0.20
BASE = (-0.26, 0.0)


def solve(x, y):
    dx, dy = x - BASE[0], y - BASE[1]
    radius = hypot(dx, dy)
    if not 0.05 <= radius <= 0.45:
        return None
    c = (radius**2 - A**2 - B**2) / (2 * A * B)
    elbow = acos(max(-1.0, min(1.0, c)))
    offset = atan2(B * sin(elbow), A + B * cos(elbow))
    shoulder = atan2(dy, dx) - offset
    wrist = -(shoulder + elbow)
    return check_limits(shoulder, elbow, wrist)


def check_limits(shoulder, elbow, wrist):
    # Planning limits selected for this exercise, in radians.
    if (abs(shoulder) <= 2.5 and 0 <= elbow <= 2.8
            and abs(wrist) <= 3.0):
        return shoulder, elbow, wrist
    return None
