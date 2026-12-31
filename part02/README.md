# Part 2 · Build a SCARA robot arm

Open the project folder containing `compose.yaml`. If you are switching from an earlier course folder, stop that lab first. Start this one with `docker compose up -d --build` and check `docker compose ps`. Wait for `healthy`.

Edit the starter files below. Each lesson starts from its own model. Use the [practice pages](https://aidenrobotics.notion.site/mujoco-basic) for the individual changes.

| Lesson | Folder | Edit | What to check |
| --- | --- | --- | --- |
| Ch01-02 | links | arm.xml | Reach of 0.450 m, then rotate one joint at a time |
| Ch01-03 | wrist | arm.xml and targets.py | Keep the heading fixed and lower the tip 80 mm |
| Ch01-04 | gripper | arm.xml | Reduce the opening from 80 to 32 mm without moving its center |
| Ch02-01 | cad | arm.xml | Space the axes 250 and 200 mm apart |
| Ch02-02 | contact | arm.xml | See which surfaces touch first |
| Ch02-03 | urdf | first.xml | Add one actuator and check the angle after one second |

Run the matching command from the project root. For example, after editing the first model, run

```bash
docker compose exec lab python part02/check.py links
```

Use the folder name in place of `links` for each subsequent lesson. Add `--solution` to check the supplied answer. Use `--fault` to reproduce an error in gripper, cad or contact. Refresh the [results gallery](http://127.0.0.1:8765/part02/) after each successful run. If a check stops early, an earlier image can still be present.

The optional STEP export uses a temporary container. See the [export script](cad/export.sh) and [conversion code](cad/export_step.py). The provided STL files let you do the entire assembly without this extra download.

When you finish, run `docker compose stop`.
