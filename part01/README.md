# Part 1 · Getting Started with MuJoCo

Start the [lab](../README.md) and open one [browser tab](http://127.0.0.1:8765/).

1. Press **+0.60**. Read the measured angle and the time.
2. Drag to orbit, then choose **Home view**. Check that the angle stays the same.
3. Press **0.00**. Compare the clock with **Reset**.
4. Open [first.xml](models/first.xml) beside [first.py](first.py). Follow the shoulder from the joint definition to the position actuator.

Run the first trial from the project root.

```bash
docker compose exec lab python part01/first.py
```

Later you will complete `run_trial` in [repeat.py](repeat.py) and compare both directions with the [reference](solutions/repeat.py).

```bash
docker compose exec lab python part01/repeat.py
docker compose cp lab:/runs/trials.csv ./trials.csv
```

Start both trials at time zero. Each row should end at 1.000 s. If the second row ends at 2.000 s, check the reset inside the function.
