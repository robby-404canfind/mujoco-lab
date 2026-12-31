import numpy as np


def orange(rgb):
    r, g, b = rgb.astype(float).transpose(2, 0, 1)
    return (r > 120) & (r > 1.5 * g) & (r > 2 * b)


def center(mask):
    rows, cols = np.nonzero(mask)
    if len(rows) < 100:
        return None
    return cols.mean(), rows.mean()
