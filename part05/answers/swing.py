def arc(u, old, to, lo, hi, clear, rise, smooth):
    dx = smooth(u) * (to - old)
    up = smooth(u / rise) * (clear + hi - lo)
    down = smooth((u - 1 + rise) / rise) * clear
    return dx, up - down
