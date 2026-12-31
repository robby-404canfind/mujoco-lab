def plan(pixel, project, solve):
    if pixel is None:
        return None
    return solve(*project(pixel))


def next_move(permitted):
    return "transfer" if permitted else "retreat"
