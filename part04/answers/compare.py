import numpy as np


def experiments():
    for mode in ("fixed", "camera"):
        for shift in (-34, 0, 34):
            yield mode, shift


def errors(xy, goal):
    delta = xy[-20:] - goal
    return 1000 * np.linalg.norm(delta, axis=1)
