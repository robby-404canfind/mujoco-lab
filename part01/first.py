"""Ch02-01. 어깨 관절을 1초 동안 움직이고 처음 상태로 돌아갑니다."""

from pathlib import Path

import mujoco as mj

xml = Path(__file__).parent / "models" / "first.xml"
model = mj.MjModel.from_xml_path(str(xml))
data = mj.MjData(model)

data.ctrl[0] = 0.60
mj.mj_step(model, data, nstep=500)
angle = float(data.qpos[0])

mj.mj_resetData(model, data)
print(f"target 0.60 rad, actual {angle:.4f}, reset {data.qpos[0]:.4f}")

if abs(angle - 0.60) > 0.01 or data.qpos[0] != 0.0:
    raise RuntimeError("목표 각도와 초기화 결과를 확인하세요.")
