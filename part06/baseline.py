"""Assess the existing velocity policy with a fixed approach, with only height changing."""

import json, sys
from pathlib import Path
import xml.etree.ElementTree as ET
import mujoco as mj
import numpy as np
import yaml

from walk import WalkingPolicy, scene
from fetch import verify


def steps(xml, h, edge, tread):
    world = xml.find("worldbody")
    if h:
        for i in range(3):
            size = tread if i < 2 else 4.0
            z = (i + 1) * h
            ET.SubElement(
                world,
                "geom",
                name=f"step{i+1}",
                type="box",
                size=f"{size/2} 1.0 {z/2}",
                pos=f"{edge+i*tread+size/2} 0 {z/2}",
                rgba=".18 .47 .54 1",
            )


def extend_toes(xml):
    # Extend each foot with two small contacts at the visible toe.
    for b in xml.iter("body"):
        if b.get("name", "").endswith("_ankle_roll_link"):
            for side in (1, -1):
                ET.SubElement(
                    b,
                    "geom",
                    type="sphere",
                    pos=f".141 {side*.012} -.0295",
                    size=".005",
                    priority="1",
                    friction=".6",
                    condim="3",
                    group="3",
                )


def trial(folder, h, edge=0.80, tread=0.30, toes=False):
    cfg = yaml.safe_load((folder / "deploy.yaml").read_text())
    policy = WalkingPolicy(folder, cfg)

    def stage(xml, floor):
        steps(xml, h, edge, tread)
        if toes:
            extend_toes(xml)

    m = scene(folder, cfg, stage)
    d = mj.MjData(m)
    feet = [m.body(name + "_ankle_roll_link").id for name in ("left", "right")]
    probes = [
        i
        for i in range(m.ngeom)
        if m.geom_type[i] == mj.mjtGeom.mjGEOM_SPHERE and m.geom_bodyid[i] in feet
    ]
    d.qpos[7 + policy.order] = policy.rest
    mj.mj_forward(m, d)
    d.qpos[2] += 0.001 - np.min(d.geom_xpos[probes, 2] - m.geom_size[probes, 0])
    poses = []
    bad = set()
    f = np.zeros(6)
    supported = 0
    first = None
    maxgap = 0.0
    for i in range(3750):
        if i % 10 == 0:
            policy.update(d, np.array([0.60 if 400 <= i < 2650 else 0.0, 0.0, 0.0]))
        if i % 20 == 0:
            poses.append(d.qpos.copy())
        mj.mj_step(m, d)
        if i < 950:
            maxgap = max(
                maxgap,
                max(
                    min(
                        d.geom_xpos[p, 2] - 0.005
                        for p in probes
                        if m.geom_bodyid[p] == k
                    )
                    for k in feet
                ),
            )
        touching = set()
        for j, c in enumerate(d.contact):
            a, b = c.geom
            if m.geom_bodyid[b] == 0:
                a, b = b, a
            if m.geom_bodyid[a] != 0:
                continue
            mj.mj_contactForce(m, d, j, f)
            if f[0] <= 1:
                continue
            bid = m.geom_bodyid[b]
            if bid not in feet:
                bad.add(m.body(bid).name)
            if first is None and m.geom(a).name == "step1":
                first = [
                    round(i * 0.002, 3),
                    m.body(bid).name,
                    round(abs(float(c.frame[2])), 3),
                ]
            if (
                m.geom(a).name == ("step3" if h else "ground")
                and abs(c.frame[2]) > 0.95
            ):
                touching.add(bid)
        if i >= 3500 and all(b in touching for b in feet):
            supported += 1
    return (
        dict(
            height_m=h,
            final_x_m=round(float(d.qpos[0]), 3),
            pelvis_z_m=round(float(d.qpos[2]), 3),
            first_step_contact=first,
            other_contacts=sorted(bad),
            both_feet=supported,
            approach_gap_m=round(float(maxgap), 4),
            stable=bool(not bad and supported == 250 and d.qpos[0] > 1.65),
        ),
        np.array(poses),
        m,
    )


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    verify(folder)
    reports = []
    for h in (0.0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.12):
        r, _, _ = trial(folder, h)
        print(
            h,
            r["final_x_m"],
            r["pelvis_z_m"],
            r["stable"],
            r["first_step_contact"],
            flush=True,
        )
        reports.append(r)
    toe_case, _, _ = trial(folder, 0.12, toes=True)
    toe_case["extended_toes"] = True
    reports.append(toe_case)
    Path(sys.argv[2]).write_text(json.dumps(reports, indent=2))
