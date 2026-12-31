"""Part 2 checks using the supplied references."""

import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import mujoco as mj
import numpy as np

from part02.parts.make_guard import make_guard
from part02.wrist.solution import targets

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "part02"


def load(stage, name="solution"):
    return mj.MjModel.from_xml_path(str(HERE / stage / (name + ".xml")))


class Part2Test(unittest.TestCase):
    def test_link_rotations(self):
        model = load("links")
        data = mj.MjData(model)
        for a, b in [(0, 0), (.3, -.7), (-1.2, 1.5), (math.pi/2, 0)]:
            with self.subTest(shoulder=a, elbow=b):
                data.qpos[:] = [a, b]
                mj.mj_forward(model, data)
                x = -.26 + .25 * math.cos(a) + .2 * math.cos(a + b)
                y = .25 * math.sin(a) + .2 * math.sin(a + b)
                np.testing.assert_allclose(data.site("tcp").xpos, [x, y, .308], atol=1e-8)

    def test_wrist_directions(self):
        model = load("wrist")
        data = mj.MjData(model)
        for a, b in [(-1, 1.5), (1.1, -1.7), (.37, -.25)]:
            data.qpos[:] = targets(a, b, -.08)
            mj.mj_forward(model, data)
            np.testing.assert_allclose(data.body("wrist").xmat.reshape(3, 3),
                                       np.eye(3), atol=1e-8)
            self.assertAlmostEqual(data.site("tcp").xpos[2], .044)

    def test_two_identical_finger_commands(self):
        for variant, midpoint, gap in [("solution", 0, .032), ("fault", -.024, .080)]:
            model = load("gripper", variant)
            data = mj.MjData(model)
            data.ctrl[4:] = [.024, .024]
            mj.mj_step(model, data, nstep=1000)
            mj.mj_forward(model, data)
            left, right = (data.geom(name).xpos[1] for name in ["padL", "padR"])
            self.assertAlmostEqual((left + right) / 2, midpoint, places=5)
            self.assertAlmostEqual(left - right - .012, gap, places=5)

    def test_shells_do_not_change_link_mass(self):
        for stage in ("gripper", "cad", "contact"):
            model = load(stage)
            for body, kg in [("arm", .85), ("link2", .55), ("wrist", .20), ("left", .04), ("right", .04)]:
                self.assertAlmostEqual(model.body(body).mass[0], kg)
        self.assertGreater(load("contact", "fault").body("wrist").mass[0], .2)

    def test_visual_guard_and_collision_pads(self):
        for variant, travel, expected in [
            ("fault", 0, {"guard_shell"}),
            ("solution", 0, set()),
            ("solution", .019, set()),
            ("solution", .0201, {"padL", "padR"}),
        ]:
            with self.subTest(variant=variant, travel=travel):
                model = load("contact", variant)
                data = mj.MjData(model)
                for joint in ("L", "R"):
                    data.joint(joint).qpos[0] = travel
                mj.mj_forward(model, data)
                seen = set()
                for c in data.contact:
                    names = {model.geom(index).name for index in c.geom}
                    if "payload" in names:
                        seen.update(names - {"payload"})
                self.assertEqual(seen, expected)

    def test_urdf_actuator_matches_first_joint(self):
        imported = load("urdf")
        first = mj.MjModel.from_xml_path(str(ROOT / "part01/models/first.xml"))
        a, b = mj.MjData(imported), mj.MjData(first)
        for angle in (.60, -.40):
            a.ctrl[0] = b.ctrl[0] = angle
            for _ in range(20):
                mj.mj_step(imported, a, nstep=25)
                mj.mj_step(first, b, nstep=25)
                np.testing.assert_allclose(a.qpos, b.qpos, atol=1e-8)
                np.testing.assert_allclose(a.qvel, b.qvel, atol=1e-8)

    def run_check(self, lesson, mode, output):
        result = subprocess.run(
            [sys.executable, str(HERE / "check.py"), lesson, mode,
             "--no-images", "--out", str(output)], text=True,
            capture_output=True, timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def test_cli_and_imported_models(self):
        with TemporaryDirectory(dir="/runs" if ROOT == Path("/lab") else None) as work:
            out = Path(work)
            for lesson in ("links", "wrist", "gripper", "cad", "contact", "urdf"):
                with self.subTest(lesson=lesson):
                    msg = self.run_check(lesson, "--solution", out)
                    self.assertIn("PASS " + lesson, msg)
            for variant, count in [("default", 1), ("keep", 2)]:
                saved = mj.MjModel.from_xml_path(str(out / (variant + ".xml")))
                self.assertEqual((saved.njnt, saved.ngeom, saved.nu), (1, count, 0))

    def test_controlled_failures(self):
        with TemporaryDirectory(dir="/runs" if ROOT == Path("/lab") else None) as work:
            for name, detail in [("gripper", "center=-24.0"), ("cad", "lower_shell pos"),
                                 ("contact", "payload touches guard_shell")]:
                with self.subTest(lesson=name):
                    msg = self.run_check(name, "--fault", work)
                    self.assertIn("Fault reproduced", msg)
                    self.assertIn(detail, msg)
                    self.assertNotIn("PASS", msg)

    def test_generated_guard(self):
        with TemporaryDirectory(dir="/runs" if ROOT == Path("/lab") else None) as work:
            exported = Path(work) / "guard.stl"
            make_guard(exported)
            self.assertEqual(exported.read_bytes(), (HERE / "parts/guard.stl").read_bytes())


if __name__ == "__main__":
    unittest.main()
