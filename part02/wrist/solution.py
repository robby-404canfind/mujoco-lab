"""손목의 방향을 일정하게 유지하는 네 축의 목표를 정합니다."""


def targets(shoulder, elbow, height):
    return shoulder, elbow, height, -(shoulder + elbow)
