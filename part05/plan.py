"""Torque-limited joint servos, known staircase and alternating diagonal pairs. SI units."""

from pathlib import Path
import numpy as np
import mujoco as mj
from mujoco import rollout

DT = 0.002
D = 0.3868 / 3
ST = 3 * D
EDGE = 4 * D


def model(folder, h=0.08, draw=True, k=170, b=4):
    import xml.etree.ElementTree as et

    xml = et.parse(Path(folder) / "go2.xml").getroot()
    xml.find("compiler").set("meshdir", str((Path(folder) / "assets").resolve()))
    world = xml.find("worldbody")
    if not draw:
        xml.remove(xml.find("asset"))
        for parent in xml.iter("body"):
            for geom in parent.findall("geom"):
                if geom.get("mesh"):
                    parent.remove(geom)
    else:
        xml.append(
            et.fromstring(
                """<visual><global offwidth="1280" offheight="720"/><headlight ambient=".32 .32 .34" diffuse=".51 .52 .54"/><quality shadowsize="1536"/></visual>"""
            )
        )
        asset = xml.find("asset")
        asset.extend(
            et.fromstring("""<asset><texture type="skybox" builtin="gradient" rgb1=".13 .22 .36" rgb2=".40 .49 .53" width="256" height="256"/>
        <texture type="2d" name="grid" builtin="checker" mark="edge" rgb1=".16 .23 .31" rgb2=".19 .26 .34" markrgb=".29 .36 .44" width="512" height="512"/>
        <material name="mat" texture="grid" texrepeat="2 2" texuniform="true"/></asset>""")
        )
        et.SubElement(
            world, "light", pos="1 -2 3", dir="0 .6 -1", diffuse=".55 .55 .55"
        )
    et.SubElement(
        world,
        "geom",
        name="floor",
        type="plane",
        size="0 0 .05",
        **({"material": "mat"} if draw else {}),
    )
    if h > 0:
        for i in range(3):
            width = ST if i < 2 else 1.8
            et.SubElement(
                world,
                "geom",
                name=f"step{i + 1}",
                type="box",
                size=f"{width / 2} .65 {(i + 1) * h / 2}",
                pos=f"{EDGE + ST * i + width / 2} 0 {(i + 1) * h / 2}",
                rgba=[".19 .38 .48 1", ".21 .53 .59 1", ".25 .65 .64 1"][i],
            )
            if draw:
                # contrasting tread edges and side markers are visual only
                for y, half in [(0, 0.65)]:
                    et.SubElement(
                        world,
                        "geom",
                        type="box",
                        pos=f"{EDGE + ST * i + 0.012} {y} {(i + 1) * h + 0.0002}",
                        size=f".012 {half} .0002",
                        rgba=".99 .7 .20 1",
                        contype="0",
                        conaffinity="0",
                    )
                for sign in [-1, 1]:
                    et.SubElement(
                        world,
                        "geom",
                        type="box",
                        pos=f"{EDGE + ST * i + width / 2} {sign * 0.61} {(i + 1) * h + 0.0003}",
                        size=f"{width / 2} .011 .0002",
                        rgba=".95 .93 .8 1",
                        contype="0",
                        conaffinity="0",
                    )
    # Preserve original motor limits, position targets in radians, damping remains at joint.
    m = mj.MjModel.from_xml_string(et.tostring(xml, encoding="unicode"))
    m.actuator_forcerange[:] = m.actuator_ctrlrange
    m.actuator_forcelimited[:] = 1
    m.actuator_ctrllimited[:] = 0
    m.actuator_biastype[:] = int(mj.mjtBias.mjBIAS_AFFINE)
    m.actuator_gainprm[:, 0] = k
    m.actuator_biasprm[:, 1:3] = [-k, -b]
    return m


def smooth(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


def plan(
    h=0.08,
    period=0.52,
    clear=0.062,
    H=0.312,
    stride=1.0,
    lean=0.0,
    tilt=0.65,
    wide=0.01,
    duty=0.80,
    count=16,
    advance=0.0,
    rise=0.36,
    trajectory=None,
    levels_fn=None,
    targets=False,
):
    # Time given in units of one diagonal swing.
    t = np.arange(0, 0.55 + count * period * 0.5 + 0.95, DT)
    s = (t - 0.55) / (period * 0.5)
    offsets = np.array([0.1934, 0.1934, -0.1934, -0.1934])
    x = np.broadcast_to(offsets, (len(s), 4)).copy()
    z = np.zeros_like(x)
    walk = np.zeros_like(x)
    prev = offsets.copy()

    def elev(u):
        if levels_fn:
            return levels_fn(u, EDGE, ST, h)
        return np.clip(1 + np.floor((u - EDGE + 1e-6) / ST), 0, 3) * h

    for j in range(count):
        pair = [0, 3] if j % 2 == 0 else [1, 2]
        to = offsets[pair] + min(j + 1, count - 1) * D
        old = prev[pair]
        lo = elev(old)
        hi = elev(to)
        u = ((s - j - 0.5) / duty + 0.5)[:, None]
        if trajectory:
            dx, dz = trajectory(u, old, to, lo, hi, clear, rise, smooth)
        else:
            dx = smooth(u) * (to - old)
            dz = (
                smooth(u / rise) * (clear + hi - lo)
                - smooth((u - 1 + rise) / rise) * clear
            )
        x[:, pair] += dx
        z[:, pair] += dz
        walk[:, pair] += smooth((s[:, None] - j + 0.2) / 1.4) * (hi - lo)
        prev[pair] = to
    bx = (np.clip(s - 0.5 + advance, 0, count - 1) * D)[:, None] + lean
    rel = (x - offsets - bx) * stride
    front = walk[:, :2].mean(1)
    rear = walk[:, 2:].mean(1)
    levels = np.stack((front, front, rear, rear), axis=-1)
    dz = H - 0.022 + tilt * levels + (1 - tilt) * walk.mean(1, keepdims=True) - z
    # Inverse kinematics of the two sagittal joints with a small abduction angle.
    knee = -2 * np.arccos(np.clip(np.hypot(rel, dz) / 0.426, 0.05, 0.99))
    hip = np.arctan2(-rel, dz) - knee / 2
    abd = np.array([1, -1, 1, -1])[None, :] * wide / dz
    ctrl = np.stack((abd, hip, knee), axis=2).reshape(-1, 12)
    return (ctrl, z) if targets else ctrl


def initial(m, ctrl):
    d = mj.MjData(m)
    d.qpos[7:] = ctrl[0]
    d.qpos[2] = 0.32
    mj.mj_forward(m, d)
    d.qpos[2] += 0.023 - min(d.geom(i).xpos[2] for i in ("FL", "FR", "RL", "RR"))
    return np.r_[0.0, d.qpos, d.qvel]


def test(m, c):
    r, _ = rollout.rollout(m, mj.MjData(m), initial(m, c), c)
    return r[0, :, 1:]
