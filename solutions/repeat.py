"""Ch02-03. 완성 예제. 각 실행을 같은 초기 상태에서 시작합니다."""

import csv
import math
from pathlib import Path

import mujoco as mj


def run_trial(model, data, target):
    mj.mj_resetData(model, data)
    data.ctrl[0] = target
    steps = round(1.0 / model.opt.timestep)
    mj.mj_step(model, data, nstep=steps)
    return data.time, float(data.qpos[0])


def main():
    xml = Path(__file__).parent.parent / "models" / "first.xml"
    model = mj.MjModel.from_xml_path(str(xml))
    data = mj.MjData(model)
    rows = []

    for target in (0.60, -0.60):
        time_s, actual = run_trial(model, data, target)
        error = abs(actual - target)
        print(f"target {target:+.2f} rad, time {time_s:.3f} s, "
              f"actual {actual:+.4f} rad, error {error:.4f} rad")
        if not math.isclose(time_s, 1.0, abs_tol=1e-9):
            raise ValueError("각 실행은 1초입니다. 초기화 위치와 스텝 수를 확인하세요.")
        if not math.isfinite(error) or error > 0.01:
            raise ValueError("목표 각도와 실제 각도의 차이가 0.01 rad를 넘었습니다.")
        rows.append((f"{target:.2f}", f"{time_s:.3f}", f"{actual:.4f}", f"{error:.4f}"))

    output = Path("/runs/trials.csv")
    with output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["target_rad", "time_s", "actual_rad", "error_rad"])
        writer.writerows(rows)
    print(f"saved {output}")


if __name__ == "__main__":
    main()
