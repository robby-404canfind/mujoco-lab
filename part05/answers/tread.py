import numpy as np


def elevation(x, edge, depth, height):
    number = 1 + np.floor((x - edge + 1e-6) / depth)
    return np.clip(number, 0, 3) * height
