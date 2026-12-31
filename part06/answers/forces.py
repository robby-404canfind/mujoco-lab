import mujoco as mj
import numpy as np


def support(model, data, floor, feet):
    loads = np.zeros(2)
    force = np.zeros(6)
    for i, contact in enumerate(data.contact):
        a, b = contact.geom
        if b == floor:
            a, b = b, a
        foot = model.geom_bodyid[b]
        if a == floor and foot in feet:
            mj.mj_contactForce(model, data, i, force)
            loads[feet.index(foot)] += force[0]
    return loads
