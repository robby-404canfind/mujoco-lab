#!/bin/sh
# Use a temporary container to keep CAD libraries out of the regular lab.
set -eu
python -m venv /tmp/cad
/tmp/cad/bin/python -m pip install --no-cache-dir cadquery==2.8.0
/tmp/cad/bin/python part02/cad/export_step.py --out /runs/cad
