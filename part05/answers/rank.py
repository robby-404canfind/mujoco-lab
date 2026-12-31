import numpy as np


def elite(scores):
    return np.argsort(-scores)[:8]

bounds = (0.06, 0.11)
