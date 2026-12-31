# Part 4 · A camera-guided SCARA station

Start in the root of the **mujoco-vision** checkout of [en-v1.3.0](https://github.com/robby-404canfind/mujoco-lab/tree/en-v1.3.0). Follow [the six exercises](https://aidenrobotics.notion.site/mujoco-basic) in order. Keep your edits for the next lesson.

```bash
docker compose up -d --build
docker compose ps
docker compose exec lab python -m unittest discover -s tests -v
```

## Student edits

| Command suffix | What to complete | What to check |
| --- | --- | --- |
| view | camera.xml and capture.py | Inspect the feed log. Save the 1.12 s snapshot. |
| mask | detect.py | Use the mean column and row. Return None below 100 pixels. |
| ik | solve.py | Reject impossible radii and joint limits. Check the selected branch by forward kinematics. |
| pick | control.py | Park on an empty frame. Use both touch readings to permit a transfer. |
| compare | compare.py | Run six independent trials. Score the largest horizontal error in the last twenty samples. |
| final | grip.py | Compare 3.00 N and 0.45 N per finger at the same +34 mm offset. |

Run `docker compose exec lab python part04/lab.py view` after the first edits. Change just the final word for the other exercises. Follow the printed link and refresh after a new run. The starter files contain deliberate gaps. The tests above check the reference functions. Your simulation uses your files unless you request the reference.

## Reference path

```bash
docker compose exec lab python part04/lab.py view --answer
docker compose exec lab python part04/lab.py mask --answer
docker compose exec lab python part04/lab.py ik --answer
docker compose exec lab python part04/lab.py pick --answer
docker compose exec lab python part04/lab.py compare --answer
docker compose exec lab python part04/lab.py final --answer
docker compose stop
```

The mask and IK labs read the last saved camera frame. Run view once before either one. The transfer trials capture a new image on each reset. Refreshing the browser only reloads saved results. Files live under `/runs/part04` in the Docker volume. Click a green strip to download a log or image. Right-click a replay frame to save it.

## Limits of the experiment

Our camera points straight down with no roll. The projection assumes square pixels, a centred pinhole camera and a flat top 40 mm above the work surface. The RGB thresholds are tuned for this material and lighting. IK uses a single elbow branch with teaching limits chosen in solve.py. A valid endpoint does not establish a collision-free path. The installed arm uses the same nominal link dimensions as Part 2. The actuator gate reuses the Part 3 reference rule.

The controller checks the latest available touch readings at 1 ms intervals. A streak of forty readings above 1 N on both sides must occur in the [2500, 2800) ms window. Permission latches. Closing with no permission leads to opening and retreat. A missed target leaves the tool parked. During the carry, low force is recorded for evaluation and does not replan motion. Only the evaluator uses the simulated part position. A pass also requires no recorded carry loss, XY error below 10 mm, height within 2 mm of 20 mm, both touch readings below 0.1 N and tip height above 100 mm across the final twenty 10 ms samples. These are simulation checks for this station.

Original workbench meshes use millimetres. The station loads them at 0.001 scale. [MuJoCo camera reference](https://mujoco.readthedocs.io/en/stable/XMLreference.html#body-camera)
