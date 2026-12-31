"""Get third-party assets separately and check the pinned file contents."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import os
import urllib.request

root = Path(os.environ.get("LAB_RUNS", "/runs")) / "unitree_go2"
url = "https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/0b8773ab17a2472e819ac366cd9f73d4df352435/unitree_go2/"
files = json.loads(Path(__file__).with_name("go2-files.json").read_text())


def check(item, online=False):
    name, digest = item
    path = root / name
    if root.resolve() not in path.resolve().parents:
        raise ValueError(name)
    if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
        return
    if not online:
        raise SystemExit("Run python part03/ramp/fetch.py first. Missing or changed: " + name)
    with urllib.request.urlopen(url + name, timeout=90) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(name)
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_bytes(data)


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda item: check(item, True), files.items()))
    print(len(files), "Go2 files verified. License:", root / "LICENSE")
