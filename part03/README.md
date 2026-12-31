# Part 3 · Torque and contact

Run the [lab](../README.md) first. All examples below start in the project root. Edit the starters in your editor. Run these commands after each change. Open the printed local link and refresh after each run. Select a green result strip to download its CSV.

```bash
docker compose exec lab python part03/lab.py axis
docker compose exec lab python part03/lab.py transfer
docker compose exec lab python part03/ramp/fetch.py
docker compose exec lab python part03/lab.py ramp
docker compose exec lab python part03/gate/test_rule.py
docker compose exec lab python part03/lab.py gate
```

| Lab | Edit | Check |
| --- | --- | --- |
| Joint | axis/setting.py and axis/measure.py | Compare 0.70 and 0.15. Find positive overshoot and the start of the last continuous stay within ±0.01 rad. |
| Transfer | transfer/report.py | Check both pad flags after pickup and before release. Record the first sample with neither contact, then check final XY error. |
| Go2 | ramp/surface.py | Add C with floor 0.08 and priority 2. Compare the active foot contact coefficient and the downhill displacement of the floating base at one second. |
| Touch | gate/sensors.xml and gate/rule.py | Connect left_force to zoneL and right_force to zoneR. Count consecutive bilateral samples above 1 N. Reset on any failure. |

For a reference run append `--answer` to any `lab.py` command. Without changes, joint and transfer intentionally report placeholder values, ramp runs two cases, and touch requires both missing sensors. The tests in `tests/` exercise the supplied solutions. Use `--data` for CSV only. That option does not refresh the replay.

The touch exercise uses the completed Part 2 model. To test your own version, copy your finished Part 2 contact/arm.xml to the same location in this checkout and add `--own` to the gate command. Keep the same names, geometry, timing and joint order. Touch sites include every eligible contact on their finger, so inspect the pair separately in clutter. The decision latches within [2.500, 2.800) s. The transport starts later. This is an exercise in simulation, not a hardware safety check.

## Go2 inputs

The model is downloaded separately under /runs. Review the [source](https://github.com/google-deepmind/mujoco_menagerie/tree/0b8773ab17a2472e819ac366cd9f73d4df352435/unitree_go2) and [license](ramp/GO2-LICENSE.txt) first. The helper verifies every file against ramp/go2-files.json. Without network access read the supplied A.csv, B.csv and C.csv in ramp/. These are reference measurements. No locomotion policy is involved.

## Further reading

[Actuators and touch sensors](https://mujoco.readthedocs.io/en/stable/XMLreference.html) · [Contact parameters](https://mujoco.readthedocs.io/en/stable/modeling.html#contact-parameters) · [Contact force query](https://mujoco.readthedocs.io/en/stable/APIreference/APIfunctions.html#mj-contactforce)
