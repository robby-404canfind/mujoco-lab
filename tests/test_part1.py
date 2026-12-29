"""교재와 함께 제공한 예제를 확인합니다. 학생이 채울 repeat.py는 건드리지 않습니다."""

from pathlib import Path
import subprocess
import sys
import unittest

import mujoco as mj

from part01.solutions.repeat import run_trial
from studio.scenes import axis_model

ROOT = Path(__file__).resolve().parents[1] / "part01"


class FirstJointTest(unittest.TestCase):
    def setUp(self):
        self.model = mj.MjModel.from_xml_path(str(ROOT / "models" / "first.xml"))
        self.data = mj.MjData(self.model)

    def test_first_output(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "first.py")],
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertEqual(
            result.stdout.strip(), "target 0.60 rad, actual 0.6000, reset 0.0000"
        )

    def test_first_joint(self):
        self.assertEqual(self.model.nq, 1)
        self.assertEqual(self.model.nu, 1)
        self.assertAlmostEqual(self.model.opt.timestep, 0.002)
        self.assertEqual(self.model.joint("shoulder").id, 0)
        self.assertEqual(self.model.actuator("target").id, 0)

    def test_two_states(self):
        other = mj.MjData(self.model)
        self.data.ctrl[0] = 0.60
        mj.mj_step(self.model, self.data, nstep=20)
        self.assertAlmostEqual(self.data.time, 0.04)
        self.assertGreater(self.data.qpos[0], 0)
        self.assertEqual(other.time, 0)
        self.assertEqual(other.qpos[0], 0)
        self.assertEqual(other.ctrl[0], 0)

    def test_repeat_solution(self):
        for target in (0.60, -0.60, 0.0, 0.30):
            with self.subTest(target=target):
                time_s, angle = run_trial(self.model, self.data, target)
                self.assertAlmostEqual(time_s, 1.0)
                self.assertAlmostEqual(self.data.ctrl[0], target)
                self.assertAlmostEqual(angle, self.data.qpos[0])
                self.assertAlmostEqual(angle, target, delta=0.01)

    def test_changed_timestep(self):
        self.model.opt.timestep = 0.001
        time_s, angle = run_trial(self.model, self.data, 0.60)
        self.assertAlmostEqual(time_s, 1.0)
        self.assertAlmostEqual(angle, 0.60, delta=0.01)

    def test_view_and_script_match(self):
        decorated = axis_model()
        rendered_data = mj.MjData(decorated)
        for target in (0.60, -0.60, 0.0):
            self.data.ctrl[0] = rendered_data.ctrl[0] = target
            for _ in range(25):
                mj.mj_step(self.model, self.data, nstep=20)
                mj.mj_step(decorated, rendered_data, nstep=20)
                self.assertAlmostEqual(self.data.time, rendered_data.time)
                self.assertAlmostEqual(self.data.qpos[0], rendered_data.qpos[0])
                self.assertAlmostEqual(self.data.qvel[0], rendered_data.qvel[0])


if __name__ == "__main__":
    unittest.main()
