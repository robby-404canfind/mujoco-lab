# Part 6 · A humanoid on the stairs

Can the G1 put its weight on one foot, turn a corner and walk up a flight of steps? Test each claim separately. The forward walk uses a pretrained velocity policy. The stairs use our own trajectory planner with known dimensions and ankle feedback. Everything here runs in simulation.

## Start in the repository root

Stop the previous lab from its own folder with `docker compose stop`. Use the Part 1 Docker setup. The new project uses port 8765 and the shared runs volume. Keep that volume between lessons.

```bash
docker compose up -d --build
docker compose ps
docker compose exec lab python part06/fetch.py /runs/g1lab
```

Wait for healthy. The first fetch needs internet access. The script checks all 39 files and resumes interrupted downloads. A changed file is never overwritten. Back up a mismatched file and move it out of the way before retrying.

## Work in order

1. Implement `support` in `forces.py`. Keep both imports. Run `loads`.
2. In `lift.py` set `shifts = (0, 1)`. Run `balance`. Add `--answer` to either command for the supplied solution.
3. Run `route` first. Copy `route.json` to `myroute.json` in part06. Set only the turn phase yaw rate to zero. Compare the heading at the end of phase four. Then try `curb`.
4. Run both 12 cm trials in sequence. Additional heights and starts are optional. The report needs both original 12 cm runs and their preview frames.

```bash
docker compose exec lab python part06/lab.py loads
docker compose exec lab python part06/lab.py balance
docker compose exec lab python part06/lab.py route
docker compose exec lab python part06/lab.py route --route part06/myroute.json
docker compose exec lab python part06/lab.py curb
docker compose exec lab python part06/lab.py stairs
docker compose exec lab python part06/lab.py stairs --no-feedback
docker compose exec lab python part06/lab.py stairs --height 0.15
docker compose exec lab python part06/lab.py stairs --offset-mm -10
docker compose exec lab python part06/lab.py stairs --offset-mm -30
docker compose exec lab python part06/lab.py stairs --offset-mm 30
docker compose exec lab python part06/lab.py report
```

Open the URL printed by each command. Reload an open tab after rerunning. Use the CSV and JSON files for timing. Images sample at 80 ms. The engine integrates every 2 ms. The curb CSV is downsampled. Results stay under `/runs/part06` and a repeat replaces the matching trial. Save your evidence before changing a setting. For numerical checks alone use `--novideo` consistently across all dependent runs. Those outputs go to `/runs/checks/part06`. Finish with `docker compose stop`.

## Sources and limits

- [G1 from MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/0b8773ab17a2472e819ac366cd9f73d4df352435/unitree_g1) including the upstream license.
- [Unitree RL Lab velocity policy and deployment configuration](https://github.com/unitreerobotics/unitree_rl_lab/tree/4960b84732b0c2ec593dccbfe963fda1bcd7b1e3/deploy/robots/g1_29dof/config/policy/velocity/v0). The ONNX network runs inference only.

The model, meshes and trained weights are fetched separately from their sources. Review the respective terms before reuse or redistribution. The stair setup changes the feet and initial conditions. Compare feedback on and off within that setup. Do not use these commands or controller parameters on hardware.
