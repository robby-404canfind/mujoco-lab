def count_hold(count, left, right):
    return count + 1 if left > 1.0 and right > 1.0 else 0


def ready(count):
    return count >= 40
