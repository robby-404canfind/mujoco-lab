"""Obtain pinned model and policy files. Resume safely after interrupted downloads."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

REV = '4960b84732b0c2ec593dccbfe963fda1bcd7b1e3'
BASE = f'https://raw.githubusercontent.com/unitreerobotics/unitree_rl_lab/{REV}/deploy/robots/g1_29dof/config/policy/velocity/v0/'
MENAGERIE = 'https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/0b8773ab17a2472e819ac366cd9f73d4df352435/unitree_g1/'
FILES = {
    'policy.onnx': (BASE+'exported/policy.onnx', '610c27e463a8f666aa50a06346678c00b4df3859f10b54bcc1f817c28251406f'),
    'deploy.yaml': (BASE+'params/deploy.yaml', '64b04c0596a7010f39f8ac6e9ec46dc750141063cdcf2d42c83ecc444e57bc63')
}
for name, fingerprint in json.loads(Path(__file__).with_name('g1-files.json').read_text()).items():
    if not name.startswith('g1/') or '..' in Path(name).parts:
        raise ValueError(name)
    FILES[name] = MENAGERIE + name[3:], fingerprint


def matches(path, expected):
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == expected


def verify(folder):
    for name, (_, expected) in FILES.items():
        if not matches(folder / name, expected):
            raise ValueError(f'File missing or inconsistent: {name}. Run fetch.py again.')


def get(folder, name):
    url, expected = FILES[name]
    dst = folder / name
    if matches(dst, expected):
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(4):
        with tempfile.TemporaryDirectory(dir=dst.parent) as temp:
            part = Path(temp) / 'download'
            job = subprocess.run(['curl','-fsSL','--connect-timeout','12',
                                  '--max-time','90', url, '-o', str(part)])
            if job.returncode == 0 and matches(part, expected):
                if dst.exists():
                    raise FileExistsError(f'{dst} differs from the upstream file. Choose another folder.')
                part.rename(dst)
                print('Downloaded', name, flush=True)
                return True
        if attempt < 3:
            time.sleep(2**attempt)
    raise RuntimeError(f'Could not fetch {name}. Run fetch.py again to resume.')


if __name__ == '__main__':
    root = Path(sys.argv[1]).resolve()
    root.mkdir(exist_ok=True, parents=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        downloaded = sum(pool.map(lambda key: get(root,key),FILES))
    verify(root)
    print(f'Downloaded {downloaded}, reused {len(FILES)-downloaded}, verified {len(FILES)}')
