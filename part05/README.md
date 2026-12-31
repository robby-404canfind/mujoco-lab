# Part 5 · Walking and climbing with a Unitree Go2

Use the [English notes](https://aidenrobotics.notion.site/mujoco-basic) and the Docker setup from Part 1. Stop the previous project before starting this checkout. Keep your work in one folder for all seven labs. Work only in simulation.

```bash
docker compose up -d --build
docker compose exec lab python part03/ramp/fetch.py
docker compose exec lab python -m unittest discover -s tests -v
```

The Go2 files are obtained separately from [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/0b8773ab17a2472e819ac366cd9f73d4df352435/unitree_go2). Review the [model licence](https://github.com/google-deepmind/mujoco_menagerie/blob/0b8773ab17a2472e819ac366cd9f73d4df352435/unitree_go2/LICENSE) before using the assets. The downloader verifies 18 hashes. Keep the files in the Docker volume. The controls use position targets and a PD law with the original motor limits.

Fill the indicated functions. Use `docker compose exec lab python part05/lab.py map` and replace the last word for each exercise. Open the printed address or reload it. Follow the exercise order. The optional `--answer` flag selects all reference functions. The tests check those functions. The `--novideo` option runs the numerical checks in a separate folder.

| Command | Your file | What to inspect |
| --- | --- | --- |
| map | legs.py | Read actuator transmissions. Change only the left front calf. |
| walk | swing.py | In-place cycle, reference trot and shorter stride. |
| edge | scene.py | Keep the steps. Change only the planner height. |
| low | tread.py | Assign a landing height to each foot. |
| pool | rank.py | Sort the last generation. Compare one and four CPU workers. |
| judge | audit.py | Check both body contacts and the last 250 samples. |
| stress | stress.py | Vary initial position and terrain friction separately. |

A frame represents 40 ms. The CSV samples every 2 ms. FL, FR, RL and RR are ordered front left to rear right. −1 means no qualifying support, 0 is the floor, and 1 to 3 are treads. Normal forces must exceed 1 N and the absolute vertical normal component must exceed 0.95 for support. Each foot must visit each level. The strict test also checks distance, tilt, returns, final velocity and non-foot contacts. A return follows at least 20 missing samples. Feet positions are sphere centres. The lift columns are planned height contributions above the initial floor, before inverse kinematics. Positions and contacts use the start of a step and speed uses its end. The two candidate replays hold the last frame of the shorter run.

### Optional search

`reference/cem12.csv` contains 672 original rows. Columns are zero-based generation, score, final XYZ, quaternion WXYZ, then period, clear, H, stride, lean, tilt, wide, duty, advance and rise. The zero-based row index is the ID. The original clearance interval was 0.025–0.110 m. The eight-run check reuses the saved parameters. Changing bounds affects only a new search. The search samples clipped normal distributions, updates them from eight elites and uses a proxy score. No neural network is trained. The separate strict replay adds a 0.60 s hold. The terrain geometry is given to the planner.

```bash
docker compose exec lab python part05/search.py /runs/unitree_go2 0.12 /runs/new-search.csv
```

Do not mix IDs between searches. The reference start offsets and friction cases are in `reference/stress.csv`. The offset changes the initial body position with the same joint targets. Material trials reset the offset, set all four terrain priorities to 2 and keep their other contact settings fixed. Tests cover only those cases. Stop the lab with `docker compose stop`.
