"""Choose four targets that keep the tool heading fixed."""


def targets(shoulder, elbow, height):
    return shoulder, elbow, height, -(shoulder + elbow)
