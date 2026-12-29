"""Ch02-03. run_trial 함수의 본문을 완성하고 두 방향의 결과를 비교하세요."""

import csv
import math
from pathlib import Path

import mujoco as mj


def run_trial(model, data, target):
    # 1. 시간과 관절 상태를 초기화합니다.
    # 2. 목표 각도를 첫 구동기에 넣습니다.
    # 3. 1초 동안 계산할 스텝 수를 구합니다.
    # 4. 구한 스텝 수만큼 시뮬레이션을 진행합니다.
    # 5. 시간과 실제 각도를 순서대로 반환합니다.
    raise NotImplementedError("run_trial 함수를 완성하세요.")


def main():
    xml = Path(__file__).parent / "models" / "first.xml"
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
