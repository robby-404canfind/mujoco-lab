from math import acos, atan2, cos, hypot, sin

A, B = 0.25, 0.20
BASE = (-0.26, 0.0)


def solve(x, y):
    raise NotImplementedError("TODO solve")


def check_limits(shoulder, elbow, wrist):
    # Planning limits selected for this exercise, in radians.
    if (abs(shoulder) <= 2.5 and 0 <= elbow <= 2.8
            and abs(wrist) <= 3.0):
        return shoulder, elbow, wrist
    return None
