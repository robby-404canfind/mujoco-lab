"""Run the station. The reference geometry, rendered camera and controller share one clock."""
import argparse
import csv
import importlib
import json
import math
import os
from pathlib import Path
import sys

import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw

from bench import model
from project import project, verify
from answers import solve as reference, compare as scoring

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "part03"))
from gate.answer import count_hold, ready

GOAL = np.array([.046, .174])
RUNS = Path(os.environ.get("LAB_RUNS", "/runs")) / "part04"


def blend(u):
    u = min(1, max(0, u))
    return u*u*(3-2*u)


def posture(angles):
    a, b, w = angles
    return np.array([a, b, 0, w, 0, 0])


def save_csv(path, names, rows):
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(names.split())
        writer.writerows(rows)


def sample(rgb, tag):
    mask = detect.orange(rgb)
    hit = detect.center(mask)
    if tag:
        im = Image.fromarray(rgb)
        draw = ImageDraw.Draw(im)
        if hit is not None:
            u, v = hit
            for a, b in [(23, 0), (0, 23)]:
                draw.line((u-a, v-b, u+a, v+b), "black", width=6)
                draw.line((u-a, v-b, u+a, v+b), "#59ffcc", width=3)
        im.save(dest / (tag+".png"))
        Image.fromarray(mask.astype("uint8")*255).save(dest / (tag+"mask.png"))
    return hit, int(mask.sum())


def still(name):
    return np.asarray(Image.open(RUNS / "view" / (name+".png")).convert("RGB"))


def run(shift=34, mode="camera", limit=3.0, movie=None, view=False, empty=False):
    # A part far outside the field of view gives us a real empty frame.
    xml = (code / "camera.xml").read_text()
    m = model(2.0 if empty else -.14 + shift/1000, xml)
    d = mj.MjData(m)
    park = posture(reference.solve(-.031, .196))
    drop = posture(reference.solve(*GOAL))
    pickup = park.copy()
    d.qpos[:6] = park
    d.qpos[6] = -.14
    m.actuator_forcerange[4:6] = [-limit, limit]
    count = peak = 0
    approval = None
    action = "wait"
    loss = False
    log, frames, sensors, feed = [], [], [], []
    with mj.Renderer(m, 540, 960, max_geom=1200) as cam:
        main = mj.MjvCamera()
        mj.mjv_defaultCamera(main)
        main.azimuth, main.elevation, main.distance = 152, -25, 1.07
        main.lookat[:] = [-.068, -.014, .139]
        for j in range(6520):
            t = j / 1000
            if j == 1120:
                mj.mj_forward(m, d)
                rgb = capture.photograph(cam, d)
                if view:
                    tag = "empty" if empty else "inspection"
                    Image.fromarray(rgb).save(dest / (tag+".png"))
                else:
                    hit, area = sample(rgb, None)
                    if mode == "fixed":
                        angles = solve.solve(.052, -.17)
                    else:
                        angles = control.plan(hit, project, solve.solve)
                    if angles is None:
                        return {"action":"park", "permit":None, "success":False}
                    pickup = posture(angles)
                    estimate = [.052, -.17] if mode == "fixed" else project(hit)
                    if movie:
                        print(f"Target   {estimate[0]*1000:.2f}, {estimate[1]*1000:.2f} mm")
            if 2500 <= j < 2800:
                count = count_hold(count, *d.sensordata[:2])
                peak = max(peak, count)
                if approval is None and ready(count):
                    approval = j
                sensors.append([j, *d.sensordata[:2], count, int(approval is not None)])
            if j == 2800:
                action = control.next_move(approval is not None)
                if action not in ("transfer", "retreat"):
                    raise ValueError("Unknown next move")
            q = park + (pickup-park)*blend((t-1.16)/.80)
            q[2] = -.103*blend((t-2.02)/.45)
            q[4:] = .024*blend((t-2.49)/.21)
            if action == "transfer":
                q += (drop-pickup)*blend((t-3.51)/1.32)
                q[2] += .103*(blend((t-2.80)/.57)-blend((t-4.95)/.48)+blend((t-5.82)/.50))
                q[4:] -= .024*blend((t-5.51)/.23)
                if 3100 <= j <= 5000 and min(d.sensordata[:2]) < .1:
                    loss = True
            elif action == "retreat":
                q[4:] -= .024*blend((t-2.80)/.23)
                q[2] += .103*blend((t-3.20)/.57)
            d.ctrl[:6] = q
            d.ctrl[6] = -.14 + .192*blend((t-.08)/.94)
            mj.mj_step(m, d)
            if j % 10 == 0:
                # The free body's position is for scoring only.
                log.append([t, *d.body("piece").xpos, *d.site("tcp").xpos,
                            *d.sensordata[:2], float(d.qpos[6])])
                if view:
                    feed.append([j, round(d.qpos[6]*1000, 4), round(d.qvel[6]*1000, 4)])
            if movie and j % 40 == 0:
                cam.update_scene(d, camera=main)
                frame = Image.fromarray(cam.render())
                frame.save(dest / f"{movie}-{j}.jpg", quality=90)
                frames.append([j, *[round(float(x), 3) for x in d.sensordata[:2]],
                               round(d.body("piece").xpos[2]*1000, 2),
                               round(d.qpos[6]*1000, 2), action])
            if view and j == 1120:
                if empty:
                    return
                save_csv(dest / "feed.csv", "ms x_mm speed_mm_s", feed)
                print("Snapshot 1.120 s | feed", feed[-1][1], "mm | velocity", feed[-1][2], "mm/s")
                return dict(label="Shuttle", key=movie, frames=frames, result="Snapshot at 1.12 s")
    a = np.asarray(log)
    err = (compare if topic == "compare" else scoring).errors(a[:, 1:3], GOAL)
    assert err.shape == (20,), "Use all twenty two-dimensional samples"
    passed = bool(approval is not None and action == "transfer" and not loss
                  and err.max() < 10 and abs(a[-20:, 3]-.02).max() < .002
                  and a[-20:, 7:9].max() < .1 and a[-20:, 6].min() > .10)
    if movie:
        save_csv(dest / (movie+".csv"), "t x y z tip_x tip_y tip_z left_N right_N feed_x", log)
        save_csv(dest / (movie+"touch.csv"), "ms left_N right_N count permit", sensors)
        print(f"Peak L/R {max(r[1] for r in sensors):.3f} / {max(r[2] for r in sensors):.3f} N")
        print(f"Permit   {approval} ms | {action} at 2800 ms" if approval else "No permit | open 2800 ms | retreat 3200 ms")
        print(f"End XY   {1000*a[-1,1]:.2f}, {1000*a[-1,2]:.2f} mm")
    return dict(key=movie, label=f"{limit:.2f} N per finger", frames=frames, permit=approval,
                action=action, success=passed, end=round(float(err[-1]), 3),
                worst=round(float(err.max()), 3), streak=peak, result=f"{action.upper()}   |   peak streak {peak}")


def lesson():
    if topic == "view":
        trial = run(movie="feed", view=True)
        run(view=True, empty=True)
        return [trial]
    if topic == "mask":
        result = []
        for name in ("inspection", "empty"):
            hit, n = sample(still(name), name)
            print(name, n, "pixels", "PARK" if hit is None else np.round(hit, 2))
            result.append(dict(name=name, pixel=hit, count=n))
        return result
    if topic == "ik":
        pixel, _ = sample(still("inspection"), None)
        if pixel is None:
            raise ValueError("No target")
        result = []
        for label, xy in [("Camera", project(pixel)), ("Far", (.31, 0)),
                          ("Near", (-.24, 0)), ("Limit", (-.20, 0))]:
            angles = solve.solve(*xy)
            residual = None if angles is None else verify(xy, angles)
            print(label, np.round(xy, 5), "REJECT" if angles is None else np.round(angles, 4))
            if angles is not None:
                print(f"Forward check {residual:.6f} mm")
            result.append(dict(name=label, xy=xy, angles=angles, residual=residual))
        return result
    if topic == "pick":
        check = run(empty=True)
        assert check["action"] == "park"
        print("Empty frame   PARK")
        return [run(movie="pick")]
    if topic == "compare":
        result = []
        for mode, mm in compare.experiments():
            test = run(mm, mode)
            result.append([mode, mm, test["end"], test["worst"], "PASS" if test["success"] else "FAIL"])
            print(f"{mode:7} {mm:+3} mm   end {test['end']:7.3f}   max {test['worst']:7.3f}   {result[-1][-1]}")
        save_csv(dest / "cases.csv", "mode shift_mm end_mm max_mm result", result)
        return result
    return [run(limit=n, movie="strong" if i == 0 else "weak") for i, n in enumerate(grip.limits)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("topic", choices=("view", "mask", "ik", "pick", "compare", "final"))
    parser.add_argument("--answer", action="store_true")
    args = parser.parse_args()
    topic = args.topic
    dest = RUNS / topic
    dest.mkdir(exist_ok=True, parents=True)
    code = ROOT / "answers" if args.answer else ROOT
    capture, detect, solve, control, compare, grip = [
        importlib.import_module(("answers." if args.answer else "") + module)
        for module in ("capture", "detect", "solve", "control", "compare", "grip")]
    data = lesson()
    tmp = dest / "temp.json"
    tmp.write_text(json.dumps(data, allow_nan=False))
    tmp.replace(dest / "data.json")
    print("http://localhost:8765/part04/#" + topic)
