def measure(angles, target):
    return max(0.0, max(angles) - target)


def settled(times, angles, target, tolerance):
    # Find the last sample outside the band. The next sample starts the final stay.
    outside = [i for i, q in enumerate(angles) if abs(q - target) > tolerance]
    start = outside[-1] + 1 if outside else 0
    return times[start] if start < len(times) else None
