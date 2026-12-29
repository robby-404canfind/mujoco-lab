# A small MuJoCo project

```text
mujoco-lab/
├── compose.yaml          service, port and storage
├── Dockerfile            Ubuntu and rendering libraries
├── requirements.txt      Python dependencies
├── part01/
│   ├── models/first.xml  robot description
│   ├── first.py          one trial
│   ├── repeat.py         your exercise
│   └── solutions/        reference implementation
├── part02/               arm models, meshes and checks
├── studio/               local web server and browser controls
└── tests/                checks you can run after edits
```

Change the model to move a joint axis. Change the Python script to test another target. Keep the rendering controls separate so you can run the experiment without a browser.

Edit the folder in VS Code on Ubuntu. The container sees that folder as `/lab` and can only read it. Write results to `/runs` in the container. To bring a result back to your computer, use `docker compose cp lab:/runs/trials.csv ./trials.csv` after the repeat exercise.

Run Compose commands next to `compose.yaml`. Use `docker compose up -d --build` when dependencies change. Restart a Python experiment after editing that script. Browser control changes may require a refresh or server restart.
