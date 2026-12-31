"""Run one controlled comparison. All files go to the named runs volume."""
import argparse
import csv
import json
import os
from pathlib import Path

import mujoco as mj

HERE = Path(__file__).resolve().parent
RUNS = Path(os.environ.get("LAB_RUNS", "/runs")) / "part03"
parser = argparse.ArgumentParser()
parser.add_argument("lesson", choices=["axis", "transfer", "ramp", "gate"])
parser.add_argument("--answer", action="store_true", help="Use the supplied reference solution")
parser.add_argument("--own", action="store_true", help="Use your completed Part 2 contact/arm.xml")
parser.add_argument("--data", action="store_true", help="Write CSV files only")
args = parser.parse_args()
out = RUNS / args.lesson
out.mkdir(exist_ok=True, parents=True)
trials = []


def save(case, label, names, rows, result, stride=1):
    print(label, result, sep="   ")
    names = names.split()
    with (out / (case + ".csv")).open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(names)
        writer.writerows(rows)
    trials.append(dict(case=case, label=label, result=result,
                       rows=[dict(zip(names, r)) for r in rows[::stride]]))


def axis():
    if args.answer:
        from axis.answer_measure import measure, settled
        from axis.answer_setting import trial_kv
    else:
        from axis.measure import measure, settled
        from axis.setting import trial_kv
    for name, kv in [("reference", .70), ("trial", trial_kv)]:
        model = mj.MjModel.from_xml_path(str(HERE.parent / "part01/models/first.xml"))
        model.actuator_biasprm[0, 2] = -kv
        d = mj.MjData(model)
        target = .60
        d.ctrl[0] = target
        rows = []
        for i in range(501):
            mj.mj_forward(model, d)
            rows.append([round(d.time, 4), target, float(d.qpos[0]), float(d.qvel[0]),
                         float(d.actuator_force[0]), float(d.qfrc_actuator[0])])
            if i < 500:
                mj.mj_step(model, d)
        times, _, angles, *_ = zip(*rows)
        peak = measure(angles, target)
        t = settled(times, angles, target, .01)
        stay = "outside at end" if t is None else f"settled {t:.3f} s"
        save(name, f"kv = {kv:.2f}", "time_s target angle speed requested torque",
             rows, f"over {peak:.4f} rad | {stay}")


def transfer():
    from transfer.scene import run
    if args.answer:
        from transfer.answer import inspect
    else:
        from transfer.report import inspect
    names = "case limit time_s command actuator L_touch R_touch table x y z error tip"
    for name, limit in [("light", .45), ("firm", 1.)]:
        rows = run(name, limit, out, not args.data, .05)
        loss, final = inspect([dict(zip(names.split(), row)) for row in rows])
        event = f"lost {loss['time_s']:.2f} s" if loss else "no loss"
        save(name, f"{limit:.2f} N", names, rows,
             f"{event} | end XY error {final['error']*1000:.2f} mm")
        print(f"    end x {final['x']:.4f} m   y {final['y']:.4f} m")


def ramp():
    from ramp.scene import run
    from ramp.fetch import files, root, check
    if args.answer:
        from ramp.answer import cases
    else:
        from ramp.surface import cases
    for item in files.items():
        check(item)
    for name, mu, priority in cases:
        rows = run(root, out, name, mu, priority, not args.data)
        save(name, f"{name}   floor {mu:.2f} / p{priority}",
             "case floor priority time_s mu feet height downhill foot_motion", rows,
             f"contact {rows[-1][4]} | base {rows[-1][7]*100:.2f} cm")


def gate():
    from gate.scene import assemble, run
    if args.answer:
        from gate import answer as rule
    else:
        from gate import rule
    source = HERE.parent / "part02/contact" / ("arm.xml" if args.own else "solution.xml")
    model = assemble(source, "answer.xml" if args.answer else "sensors.xml")
    for case, limit in [("normal", 3.), ("weak", .45)]:
        rows, peak, approved = run(model, rule, case, limit, out, not args.data)
        verdict = f"LIFT {approved/1000:.3f} s" if approved is not None else "RETREAT"
        save(case, f"{case} {limit:.2f} N", "case time_s left right count permit z_mm", rows,
             f"{verdict} | streak {peak} | z {rows[-1][-1]:.1f} mm", 20)


if __name__ == "__main__":
    {"axis": axis, "transfer": transfer, "ramp": ramp, "gate": gate}[args.lesson]()
    if not args.data:
        temp = out / "temp.json"
        temp.write_text(json.dumps(trials, allow_nan=False))
        temp.replace(out / "data.json")
        print("http://localhost:8765/part03/#" + args.lesson)
