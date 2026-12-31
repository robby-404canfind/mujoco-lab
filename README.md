# MuJoCo Fundamentals and Applications

[Course exercises](https://aidenrobotics.notion.site/mujoco-basic) · [Ubuntu setup](docs/ubuntu.md) · [Project layout](docs/project.md) · [Part 1](part01/README.md)

Start with one joint. Set its target, watch it move, then open the model and run the same experiment from Python. Next, assemble a SCARA robot arm in [Part 2](part02/README.md). Explore torque and contact in [Part 3](part03/README.md). Build the camera-guided station in [Part 4](part04/README.md). Walk, climb and assess the Go2 in [Part 5](part05/README.md). Explore G1 balance, policy inference and stairs in [Part 6](part06/README.md).

## Start the lab

On Ubuntu 26.04 LTS, follow the [Docker installation steps](docs/ubuntu.md). Run the following commands from a folder where you want to keep your work.

```bash
git clone --branch en-v1.5.0 https://github.com/robby-404canfind/mujoco-lab.git mujoco-biped
cd mujoco-biped
docker compose up -d --build
docker compose ps
```

If you already have this version, start at the third command in the folder containing `compose.yaml`. If Git says “detached HEAD”, you are on the course tag. Run `git switch -c my-lab` before committing your own changes.

When `lab` is healthy, visit [MuJoCo Lab](http://127.0.0.1:8765/). Click **+0.60** and read the angle at 1.00 s. Now try the same experiment in the terminal.

```bash
docker compose exec lab python part01/first.py
```

```text
target 0.60 rad, actual 0.6000, reset 0.0000
```

## Where do I make changes?

- [Robot model](part01/models/first.xml) sets the physical dimensions, joint and actuator.
- [Python experiment](part01/first.py) sets the target, advances time and reads the result.
- [Browser interface](studio/) lets you inspect the motion and change the viewing angle.
- [Tests](tests/) check the model and example programs.

```bash
docker compose exec lab python -m unittest discover -s tests -v
docker compose stop
```

To resume, run `docker compose up -d`. Your local files stay in the project folder. Results written to `/runs` stay in a named Docker volume. Use one copy of the lab at a time. The Korean and English versions use the same Compose project name and port.
