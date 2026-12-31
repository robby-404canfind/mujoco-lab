from plan import mj, np, DT, initial


def one(m, c, h, offset=0.0, capture=None, audit=None):
    d = mj.MjData(m)
    d.qpos[:] = initial(m, c)[1:20]
    d.qpos[0] += offset
    names = ["FL", "FR", "RL", "RR"]
    ft = {m.geom(n).id: i for i, n in enumerate(names)}
    tiles = [m.geom("floor").id] + (
        [m.geom(f"step{i}").id for i in range(1, 4)] if h > 0 else []
    )
    tile = {g: i for i, g in enumerate(tiles)}
    rows = []
    landings = [set() for _ in range(4)]
    bad = set()
    forces = np.empty(6)
    max_tilt = 0.0
    peak = np.zeros(12)
    n = len(c)
    assert abs(m.opt.timestep - DT) < 1e-8
    events = {}
    details = []
    for j in range(n):
        px = d.qpos.copy()
        d.ctrl[:] = c[j]
        mj.mj_step(m, d)
        # Contacts and kinematics are evaluated at the beginning of this step.
        step = [-1] * 4
        loads = np.zeros(4)
        for k, con in enumerate(d.contact):
            a, b = map(int, con.geom)
            if b in tile:
                a, b = b, a
            if a not in tile:
                continue
            mj.mj_contactForce(m, d, k, forces)
            if (
                audit.illegal(b, ft, forces[0])
                if audit
                else (b not in ft and forces[0] > 1)
            ):
                body = m.body(m.geom_bodyid[b]).name
                bad.add(body)
                if body not in events:
                    events[body] = [j * 2, body, tile[a], round(float(forces[0]), 3)]
            if b in ft and forces[0] > 1 and abs(con.frame[2]) > 0.95:
                loads[ft[b]] += float(forces[0])
                step[ft[b]] = tile[a]
                landings[tile[a]].add(ft[b])
        tilt = np.arccos(np.clip(d.xmat[1, 8], -1, 1)) * 180 / np.pi
        max_tilt = max(max_tilt, float(tilt))
        peak = np.maximum(peak, np.abs(d.actuator_force))
        sp = float(np.linalg.norm(d.qvel[:3]))
        feet = np.array([d.geom(name).xpos for name in names])
        if capture and j % 20 == 0:
            capture(j, px, step, loads, events)
        details.append([*feet[:, 0], *feet[:, 2], *loads])
        rows.append((j * DT, *d.xpos[1], tilt, sp, *step))
    r = np.array(rows)
    end = r[-250:]
    t = 3 if h else 0
    supported = (end[:, 6:] == t).all(1)
    tops = int(supported.sum())
    # Count individual returns to support after at least 40ms without upward support.
    count = []
    for seq in (r[:, 6:] >= 0).T:
        ix = np.flatnonzero(seq)
        count.append(int(np.sum(np.diff(ix) > 20)))
    trace = dict(
        time_s=round(n * DT, 3),
        distance_m=round(float(r[-1, 1] - offset), 4),
        lateral_m=round(float(r[-1, 2]), 4),
        z_m=round(float(r[-1, 3]), 4),
        max_tilt_deg=round(max_tilt, 2),
        max_end_speed=round(float(end[:, 5].max()), 5),
        top_samples=tops,
        other_hits=sorted(bad),
        feet_per_level=[len(gs) for gs in landings][: len(tile)],
        support_returns=count,
        peak_torque_Nm=np.round(peak.reshape(-1, 3).max(0), 2).tolist(),
    )
    trace["pass"] = bool(
        (
            audit.still(end[:, 6:], end[:, 5], t)
            if audit
            else (tops == 250 and end[:, 5].max() < 0.05)
        )
        and not bad
        and max_tilt < 45
        and all(len(gs) == 4 for gs in landings[: len(tile)])
        and r[-1, 1] - offset > 1.25
        and min(count) >= 4
    )
    trace["events"] = list(events.values())
    trace["support"] = [[names[i] for i in sorted(g)] for g in landings[: len(tile)]]
    return trace, r, np.array(details)
