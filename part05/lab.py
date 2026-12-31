"""Measure every 2 ms. Render at 25 Hz. Distances in metres unless specified."""

import argparse
import csv
import json
import os
from runpy import run_path
import time
from importlib import import_module
from pathlib import Path
import numpy as np
import mujoco as mj
from PIL import Image
from plan import DT, model, plan, smooth
from search import ranges, batch, score
from judge import one

ROOT = Path(__file__).resolve().parent
REF = ROOT / "reference"
RUNS = Path(os.environ.get("LAB_RUNS", "/runs"))
ASSETS = RUNS / "unitree_go2"
NAMES = ["FL", "FR", "RL", "RR"]
pool = np.loadtxt(REF / "cem12.csv", delimiter=",")


def params(i):
    return dict(zip(ranges, pool[i, 9:]))


def save(path, header, rows):
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header.split())
        writer.writerows(rows)


def verify():
    # Keep the ramp's scene.py out of the import path for student modules.
    fetch = run_path(str(ROOT.parent / "part03" / "ramp" / "fetch.py"))
    for item in fetch["files"].items():
        fetch["check"](item)


def renderer(m, key):
    cam = mj.MjvCamera()
    mj.mjv_defaultCamera(cam)
    cam.azimuth = 72 if key != "pulse" else 121
    cam.elevation = -16 if key != "pulse" else -19
    cam.distance = 1.53 if key != "pulse" else 1.13
    if key == "replay":
        cam.azimuth = 90
        cam.distance = 1.13
    data = mj.MjData(m)
    ren = mj.Renderer(m, 404, 720)

    def draw(j, q):
        data.qpos[:] = q
        mj.mj_forward(m, data)
        x = q[0] + (0.12 if key != "pulse" else 0.035)
        cam.lookat[:] = [x, 0, max(0.22, q[2] - 0.043)]
        ren.update_scene(data, camera=cam)
        Image.fromarray(ren.render()).save(dest / f"{key}-{j * 2}.jpg", quality=89)

    return draw, ren


def run(key, label, h, ph, p=None, offset=0.0, mu=None, show=True):
    p = {} if p is None else dict(p)
    if topic not in ("map", "pool"):
        p["trajectory"] = swing.arc
        if topic in ("low", "judge", "stress"):
            p["levels_fn"] = tread.elevation
    c, z = plan(ph, targets=True, **p)
    if key == "pulse":
        c = np.tile(c[0], (601, 1))
        z = np.zeros((len(c), 4))
    c = np.pad(c, ((0, 300), (0, 0)), mode="edge")
    if key == "pulse":
        t = np.arange(len(c)) * DT
        c[:, idx] = c[0, idx] - 0.20 * (
            smooth((t - 0.45) / 0.2) - smooth((t - 1.05) / 0.20)
        )
    z = np.pad(z, ((0, 300), (0, 0)), mode="edge")
    m = model(ASSETS, h, show and not args.novideo)
    if mu is not None:
        for s in ("floor", "step1", "step2", "step3"):
            g = m.geom(s)
            g.priority[0] = 2
            g.friction[:] = [mu, 0.02, 0.01]
            g.condim[0] = 6
            g.solimp[:] = m.geom("FL").solimp
    frames = []
    if show and not args.novideo:
        draw, ren = renderer(m, key)

    def capture(j, q, steps, forces, hits):
        if not args.novideo:
            draw(j, q)
        frames.append(
            [
                j * 2,
                steps,
                forces.round(1).tolist(),
                np.round(z[j] * 1000).astype(int).tolist(),
                round(float(q[0] - offset), 3),
                list(hits),
            ]
        )

    try:
        tr, r, d = one(
            m,
            c,
            h,
            offset,
            capture if show else None,
            audit if topic in ["judge", "stress"] else None,
        )
    finally:
        if show and not args.novideo:
            ren.close()
    if show:
        fields = "ms x y z tilt_deg speed FL FR RL RR"
        fields += " " + " ".join(
            f"{name}_{unit}" for unit in ["x", "z", "N", "lift"] for name in NAMES
        )
        save(
            dest / (key + ".csv"),
            fields,
            np.column_stack([np.arange(len(r)) * 2, r[:, 1:], d, z]).round(7),
        )
        save(dest / (key + "hits.csv"), "ms body level normal_N", tr["events"])
    if key == "pulse":
        for j in (200, 400, 800):
            print(
                j * 2,
                "ms | FL x",
                round(d[j, 0] * 1000, 2),
                "mm | N",
                d[j, 8:].round(1),
            )
    print(key, tr["distance_m"], "m | returns", *tr["support_returns"])
    print("Top", tr["top_samples"], "/ 250 | max", tr["max_end_speed"], "m/s")
    if tr["events"]:
        print("First hit", *tr["events"][0])
    if topic in ["low", "judge", "stress"]:
        print("Feet", tr["feet_per_level"], "PASS" if tr["pass"] else "FAIL")
    return dict(key=key, label=label, frames=frames, metrics=tr)


def parallel():
    scores = pool[-56:, 1]
    ids = 616 + rank.elite(scores)
    assert len(ids) == 8
    p = [params(i) for i in ids]
    m = model(ASSETS, 0.12, False)
    results = []
    dur = []
    for workers in [1, 4]:
        data = [mj.MjData(m) for _ in range(workers)]
        start = time.perf_counter()
        results.append(batch(m, p, 0.12, data))
        dur.append(round(time.perf_counter() - start, 4))
    delta = max(float(np.max(np.abs(a - b))) for a, b in zip(*results))
    assert delta < 1e-9 and len({id(d) for d in data}) == 4
    best = int(pool[:, 1].argmax())
    print("One / four workers", *dur, "s | max delta", delta)
    print("Last generation", ids.tolist())
    print("All 672 | highest score", best)
    print("Next clearance bounds (m)", rank.bounds)
    rows = [
        [
            int(i),
            round(float(pool[i, 1]), 5),
            round(float(score(out, 0.12)), 5),
            round(float(pool[i, 10]) * 1000, 2),
        ]
        for i, out in zip(ids, results[-1])
    ]
    save(dest / "elite.csv", "id saved fresh clear_mm", rows)
    return dict(rows=rows, best=best, durations=dur, delta=delta, bounds=rank.bounds)


def lesson():
    global idx
    if topic == "map":
        m = model(ASSETS, 0, False)
        groups = legs.groups(m)
        assert list(groups) == NAMES
        for name, g in groups.items():
            print(name, *(i for i, _ in g), *(joint for _, joint in g))
        idx = groups["FL"][2][0]
        print("Changed channel", idx, m.actuator(idx).name)
        return [run("pulse", "Left front calf", 0, 0)]
    if topic == "walk":
        return [
            run("place", "One cycle in place", 0, 0, dict(stride=0, count=2)),
            run("flat", "Stride scale 1.00", 0, 0),
            run("short", "Stride scale 0.85", 0, 0, dict(stride=0.85), show=False),
        ]
    if topic == "edge":
        return [
            run(
                ["replay", "aware"][i],
                f"Scene {100 * h:.0f} cm / plan {100 * ph:.0f} cm",
                h,
                ph,
            )
            for i, (h, ph) in enumerate(scene.cases)
        ]
    if topic == "low":
        spec = json.loads((REF / "eight.json").read_text())
        return [run("low", "604 · 8 cm", 0.08, 0.08, spec["parameters"])]
    if topic == "pool":
        return parallel()
    if topic == "judge":
        return [
            run(key, str(i) + " · 12 cm", 0.12, 0.12, params(i))
            for key, i in [("winner", 609), ("strict", 558)]
        ]
    checks = []
    for j, v in enumerate(stress.starts_mm):
        checks.append(
            run(
                "shift" + chr(97 + j),
                f"Start {v:+} mm",
                0.12,
                0.12,
                params(558),
                offset=v / 1000,
                show=j < 2,
            )
        )
    for j, v in enumerate(stress.friction):
        checks.append(
            run(
                "grip" + chr(97 + j),
                f"Friction {v:.2f}",
                0.12,
                0.12,
                params(558),
                mu=v,
                show=j < 2,
            )
        )
    return checks


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "topic", choices=["map", "walk", "edge", "low", "pool", "judge", "stress"]
    )
    parser.add_argument("--answer", action="store_true")
    parser.add_argument(
        "--novideo",
        action="store_true",
        help="Measure without rendering into a separate checks directory",
    )
    args = parser.parse_args()
    topic = args.topic
    dest = RUNS / ("checks" if args.novideo else "part05") / topic
    dest.mkdir(parents=True, exist_ok=True)
    verify()
    legs, swing, scene, tread, rank, audit, stress = [
        import_module(("answers." if args.answer else "") + x)
        for x in ["legs", "swing", "scene", "tread", "rank", "audit", "stress"]
    ]
    data = lesson()
    (dest / "temp.json").write_text(json.dumps(data, allow_nan=False))
    (dest / "temp.json").replace(dest / "data.json")
    if not args.novideo:
        print("http://localhost:8765/part05/#" + topic)
