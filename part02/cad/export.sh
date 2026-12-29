#!/bin/sh
# 임시 컨테이너 안에서만 실행합니다. 일반 실습 이미지에는 CAD 도구를 넣지 않습니다.
set -eu
python -m venv /tmp/cad
/tmp/cad/bin/python -m pip install --no-cache-dir cadquery==2.8.0
/tmp/cad/bin/python part02/cad/export_step.py --out /runs/cad
