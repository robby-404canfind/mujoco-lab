"""Known-step planning with flat feet on landing and a toe pivot on push-off."""

import numpy as np
import mujoco as mj

from pathlib import Path

from baseline import steps, extend_toes
import xml.etree.ElementTree as et

DT = 0.002


def model(assets, h=0.12, edge=0.80, tread=0.30, k=1800, decor=None):
    folder = Path(assets) / "g1"
    xml = et.parse(folder / "g1.xml").getroot()
    xml.find("compiler").set("meshdir", str(folder / "assets"))
    et.SubElement(
        xml.find("worldbody"), "geom", name="ground", type="plane", size="0 0 .05"
    )
    steps(xml, h, edge, tread)
    extend_toes(xml)
    if decor:
        decor(xml)
    m = mj.MjModel.from_xml_string(et.tostring(xml, encoding="unicode"))
    m.actuator_gainprm[:15, 0] = k
    m.actuator_biasprm[:15, 1] = -k
    m.actuator_biasprm[:15, 2] = -np.array([44, 44, 22, 38, 18, 15] * 2 + [35] * 3)
    return m


def smooth(x):
    x = np.clip(x, 0, 1)
    return x**3 * (10 - 15 * x + 6 * x * x)


def schedule(
    h=0.12,
    dx=0.30,
    sw=0.80,
    ds=0.74,
    width=0.071,
    height=0.735,
    shift=0.022,
    clear=0.065,
    tau=0.27,
    sp=0.02,
    toe=0.48,
    flat=0.68,
    xf=0.2,
    foot_angle=0.09,
):
    # Coordinates are expressed in metres relative to the starting ankle line.
    tasks = [(xf, 0), (2 * xf, 0), (3 * xf, 0), (3 * xf, 0)]
    for k in range(3):
        tasks.extend([(dx * (k + 1 + 2), h * (k + 1))] * 2)
    tasks.extend([(dx * 5 + xf * k, h * 3) for k in (1, 2, 3, 3)])
    t = np.arange(0, 1.6 + 6 * (sw + ds) + ds + 8 * flat * 1.65 + 0.001, sp)
    feet = np.zeros((len(t), 2, 3))
    feet[:, :, 1] = [width, -width]
    feet[:, :, 2] = 0.035
    rot = np.zeros((len(t), 2))
    load = np.full(len(t), 0.5)
    z = np.full(len(t), height)
    start = 0.6
    ts = sw
    td = ds
    for n, (x, up) in enumerate(tasks):
        f = (n + 1) % 2
        isflat = n < 4 or n >= 10
        sw, ds = (flat, 0.65 * flat) if isflat else (ts, td)
        transfer = smooth((t - start) / ds)
        load += (2 * f - 1) * transfer * (1.0 if n else 0.5)
        start += ds
        old = feet[-1, f, 2] - 0.035
        a = (t - start) / sw
        rise = up - old
        bump = 0.055 if isflat else clear + rise
        feet[:, f, 0] += (x - feet[-1, f, 0]) * smooth((a - 0.21) / 0.63)
        feet[:, f, 2] += bump * smooth(a / 0.45) - (bump - rise) * smooth(
            (a - 0.61) / 0.39
        )
        if n % 2 == 1 or isflat and n > 0:
            z += rise * smooth(a / 0.77)
            angle = (foot_angle if isflat else toe) * (
                smooth((t - start + 0.57 * ds) / (0.57 * ds))
                - smooth((a - 0.32) / 0.36)
            )
            rot[:, f] = rot[:, f] + angle
            feet[:, f, 0] += 0.141 * (1 - np.cos(angle)) + 0.035 * np.sin(angle)
            feet[:, f, 2] += 0.035 * (np.cos(angle) - 1) + 0.141 * np.sin(angle)
        start += sw
    load += 0.5 * smooth((t - start) / td)
    # Smooth the support reference with a symmetric preview kernel.
    p = feet[:, 0, :2] * load[:, None] + feet[:, 1, :2] * (1 - load[:, None])
    p[:, 0] += shift
    r = int(np.ceil(2 / sp))
    w = np.exp(-np.abs(np.arange(-r, r + 1)) * sp / tau)
    w /= sum(w)
    com = np.stack([np.convolve(np.pad(x, r, "edge"), w, "valid") for x in p.T], 1)
    return t, feet, load, com, z, rot


def motion(m, sp=0.02, lean=0.10, **kw):
    t, feet, load, com, z, rot = schedule(sp=sp, **kw)
    d = mj.MjData(m)
    mj.mj_resetDataKeyframe(m, d, 0)
    d.qpos[7:19] = [-0.4, 0, 0, 0.8, -0.4, 0] * 2
    d.qpos[21] = lean
    d.qpos[23] = 0.30
    d.qpos[30] = -0.30
    # Fit both sole poses and the horizontal centre of mass with the pelvis and leg joints.
    ix = np.r_[0:2, 7:19]
    iv = np.r_[0:2, 6:18]
    J = np.zeros((15, m.nv))
    qs = []
    cmd = []
    probes = [m.site(l + "_foot").id for l in ["left", "right"]]
    err = 0
    for i, tm in enumerate(t):
        d.qpos[2] = z[i]
        for it in range(12):
            mj.mj_forward(m, d)
            res = []
            for j, site in enumerate(probes):
                s = d.site(site)
                q = np.empty(4)
                delta = np.empty(3)
                mj.mju_mat2Quat(q, s.xmat)
                mj.mju_quat2Vel(delta, q, 1.0)
                res.extend(feet[i, j] - s.xpos)
                delta[1] -= rot[i, j]
                res.extend(-delta)
                mj.mj_jacSite(
                    m, d, J[j * 6 : j * 6 + 3], J[j * 6 + 3 : j * 6 + 6], site
                )
            res.extend(com[i] - d.subtree_com[1, :2])
            mj.mj_jacSubtreeCom(m, d, J[12:15], 1)
            if np.max(np.abs(res)) < 1e-6:
                break
            d.qpos[ix] += np.clip(np.linalg.solve(J[:14, iv], res), -0.13, 0.13)
        err = max(err, np.max(np.abs(res)))
        qs.append(d.qpos.copy())
        f = np.zeros(12)
        for j, w in enumerate([load[i], 1 - load[i]]):
            f[6 * j + 2] = m.body_subtreemass[1] * 9.81 * w
            f[6 * j + 4] = -kw.get("shift", 0.022) * f[6 * j + 2]
        # Feedforward gravity compensation with the planned load on each foot.
        torque = d.qfrc_bias[6:] - J[:12, 6:].T @ f
        cmd.append(d.qpos[7:] + torque / m.actuator_gainprm[:, 0])

    qs = np.array(qs)
    if err > 0.0001:
        raise ValueError(f"IK did not converge, maximum residual {err}")
    cmd = np.array(cmd)
    times = np.arange(0, len(t) - 1, DT / sp)
    u = np.stack([np.interp(times, np.arange(len(t)), v) for v in cmd.T], axis=1)
    return np.r_[0.0, qs[0], np.zeros(m.nv)], u, qs
