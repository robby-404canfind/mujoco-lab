def lost(row):
    return not row["L_touch"] and not row["R_touch"]


def inspect(rows):
    # Contact before the lift and intentional release are separate events.
    carry = [r for r in rows if 1.50 <= r["time_s"] < 3.40]
    loss = next((r for r in carry if lost(r)), None)
    return loss, rows[-1]
