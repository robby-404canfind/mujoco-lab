import numpy as np


def illegal(geom, feet, force):
    return geom not in feet and force > 1.0


def still(support, speed, top):
    return np.all(support == top) and np.max(speed) < 0.05
