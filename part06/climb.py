"""Simulate G1 stairs. Only the startup code sets the floating base. SI units."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import mujoco as mj

from planner import model, motion, DT
from baseline import verify, trial

FPS = 25
EVERY = round(1 / FPS / DT)
LEVELS = ["ground", "step1", "step2", "step3"]
COLS = "t,x,y,z,tilt_deg,speed_m_s,L_x,L_y,L_z,R_x,R_y,R_z,L0,L1,L2,L3,R0,R1,R2,R3"


def simulate(folder, h=0.12, offset=0.0, correct=True, sw=0.8, ds=0.74):
    m = model(folder, h)
    x, controls, q = motion(m, h=h, sw=sw, ds=ds)
    assert m.opt.timestep == DT and np.all(m.actuator_forcelimited)
    d = mj.MjData(m)
    d.qpos[:] = x[1 : 1 + m.nq]
    d.qpos[0] += offset
    feet = [m.body(l + "_ankle_roll_link").id for l in ["left", "right"]]
    sites = [m.site(l + "_foot").id for l in ["left", "right"]]
    world = {m.geom(g).id: i for i, g in enumerate(LEVELS)}
    rows = []
    frames = []
    hits = {}
    f = np.zeros(6)
    max_torque = np.zeros(29)
    worst_limit = 0.0
    for j, v in enumerate(controls):
        # At 250 Hz, correct small pelvis roll and pitch errors at both ankles.
        if j % 2 == 0:
            d.ctrl[:] = v
            if correct:
                r = (2 * d.qpos[4:6] * 220 + d.qvel[3:5] * 30) / 1800
                d.ctrl[[5, 11]] += r[0]
                d.ctrl[[4, 10]] += r[1]
        if j % EVERY == 0:
            frames.append(d.qpos.copy())
        speed = np.linalg.norm(d.qvel[:3])
        mj.mj_step(m, d)
        loads = np.zeros((2, 4))
        for n, c in enumerate(d.contact):
            a, b = c.geom
            if b in world:
                a, b = b, a
            if a not in world:
                continue
            mj.mj_contactForce(m, d, n, f)
            if f[0] <= 1.0:
                continue
            bid = m.geom_bodyid[b]
            level = world[a]
            if bid in feet and abs(c.frame[2]) > 0.95:
                loads[feet.index(bid), level] += f[0]
            else:
                key = LEVELS[level] + " / " + m.body(bid).name
                hits.setdefault(key, round(j * DT, 3))
        tilt = np.rad2deg(np.arccos(np.clip(d.xmat[1, 8], -1.0, 1.0)))
        max_torque = np.maximum(max_torque, abs(d.actuator_force))
        worst_limit = max(
            worst_limit,
            (m.jnt_range[1:, 0] - d.qpos[7:]).max(),
            (d.qpos[7:] - m.jnt_range[1:, 1]).max(),
        )
        rows.append(
            [
                j * DT,
                *d.xpos[1],
                tilt,
                speed,
                *d.site_xpos[sites].ravel(),
                *loads.ravel(),
            ]
        )
        if d.qpos[2] < 0.45:
            break
    rows = np.array(rows)
    frames = np.array(frames)
    assert np.allclose(frames[:, :3], rows[::EVERY, 1:4])
    support = rows[:, 12:].reshape(-1, 2, 4)
    # Require consecutive support by each foot on each step, not just a touch.
    durations = []
    firsts = []
    for level in range(1, 4):
        first = []
        longest = []
        for side in (0, 1):
            on = support[:, side, level] > 30
            a, b = np.where(np.diff(np.r_[0, on, 0]))[0].reshape(-1, 2).T
            longest.append(round(float(max(b - a, default=0) * DT), 3))
            ids = a[(b - a) >= 50]
            first.append(round(float(ids[0] * DT), 3) if len(ids) else None)
        durations.append(longest)
        firsts.append(first)
    end = rows[-250:]
    top = support[-250:, :, 3]
    rise = rows[-1, 3] - rows[0, 3]
    ratio = max(max_torque / m.actuator_forcerange[:, 1])
    success = bool(
        not hits
        and np.min(durations) >= 0.10
        and len(top) == 250
        and top.min() > 50
        and end[:, 5].max() < 0.04
        and rows[:, 4].max() < 20
        and abs(rise - 3 * h) < 0.015
        and rows[-1, 1] > 1.7
        and ratio <= 1.00001
        and worst_limit < 0.01
    )
    result = dict(
        height_m=h,
        offset_m=offset,
        ankle_feedback=correct,
        swing_s=sw,
        transfer_s=ds,
        passed=success,
        seconds=round(len(rows) * DT, 3),
        forward_m=round(float(rows[-1, 1] - rows[0, 1]), 4),
        final_xy_m=rows[-1, 1:3].round(4).tolist(),
        pelvis_rise_m=round(float(rise), 4),
        max_tilt_deg=round(float(rows[:, 4].max()), 3),
        bad_contacts=hits,
        step_first_support_s_LR=firsts,
        longest_support_s_LR=durations,
        final_min_N=top.min(axis=0).round(2).tolist(),
        final_peak_speed=round(float(end[:, 5].max()), 5),
        torque_peak_fraction=round(float(ratio), 5),
        joint_limit_excess_rad=round(float(worst_limit), 6),
    )
    return result, rows, frames


def main():
    p = argparse.ArgumentParser()
    p.add_argument("assets", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument(
        "--height", type=float, default=0.12, choices=(0.08, 0.10, 0.12, 0.14, 0.15)
    )
    p.add_argument("--offset-mm", type=float, default=0.0)
    p.add_argument("--no-feedback", action="store_true")
    p.add_argument("--video", action="store_true")
    p.add_argument("--preview", action="store_true")
    args = p.parse_args()
    verify(args.assets)
    r, rows, frames = simulate(
        args.assets, args.height, args.offset_mm / 1000, not args.no_feedback
    )
    args.out.mkdir(exist_ok=True, parents=True)
    np.savetxt(
        args.out / "climb.csv",
        rows,
        fmt="%.6f",
        delimiter=",",
        header=COLS,
        comments="",
    )
    summary = json.dumps(r, indent=2)
    print(summary, flush=True)
    (args.out / "report.json").write_text(summary + "\n")
    if args.preview or args.video:
        from stair_movie import render

        render(args.assets, args.out, r, rows, frames, args.preview)


if __name__ == "__main__":
    main()
