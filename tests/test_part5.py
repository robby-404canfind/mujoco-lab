import unittest
from pathlib import Path
import numpy as np
from part05.answers import audit, rank, tread, legs, swing, scene, stress
from part05.plan import plan, ST, EDGE


class TestGait(unittest.TestCase):
    def test_import_path(self):
        import subprocess
        import sys
        root = Path(__file__).resolve().parents[1] / "part05"
        subprocess.run(
            [sys.executable, "-c", """
import lab, sys
before = list(sys.path)
try:
    lab.verify()
except SystemExit as err:
    if "Missing or changed" not in str(err):
        raise
import scene
assert sys.path == before
assert scene.cases
assert lab.Path(scene.__file__).resolve() == lab.ROOT / "scene.py"
"""], cwd=root, check=True
        )

    def test_reference(self):
        a = np.loadtxt(
            Path(__file__).resolve().parents[1] / "part05/reference/cem12.csv",
            delimiter=",",
        )
        self.assertEqual(len(a), 672)
        self.assertEqual(int(a[:, 1].argmax()), 609)
        self.assertEqual(
            (616 + rank.elite(a[-56:, 1])).tolist(),
            [637, 654, 653, 620, 655, 630, 617, 629],
        )

    def test_edges(self):
        x = EDGE + ST * np.array([-1.0, 0.0, 0.99, 1.0, 2.0, 7.0])
        np.testing.assert_allclose(
            tread.elevation(x, EDGE, ST, 0.08), [0, 0.08, 0.08, 0.16, 0.24, 0.24]
        )

    def test_arc(self):
        self.assertEqual(scene.cases, [(0.12, 0), (0.12, 0.12)])
        for h in (0, 0.08, 0.12):
            expected = plan(h)
            made = plan(h, trajectory=swing.arc, levels_fn=tread.elevation)
            np.testing.assert_array_equal(expected, made)

    def test_order(self):
        class Stub:
            nu = 2
            actuator_trnid = np.array([[1, 0], [0, 0]])

            def joint(self, i):
                return type(
                    "Joint", (), dict(name=["FR_calf_joint", "FL_hip_joint"][i])
                )

        self.assertEqual(
            legs.groups(Stub()),
            {"FL": [(0, "FL_hip_joint")], "FR": [(1, "FR_calf_joint")]},
        )

    def test_no_other_hits(self):
        self.assertFalse(audit.illegal(2, {2}, 30))
        self.assertFalse(audit.illegal(4, {2}, 1.0))
        self.assertTrue(audit.illegal(4, {2}, 1.01))

    def test_end_window(self):
        a = np.full((250, 4), 3)
        v = np.zeros(250)
        self.assertTrue(audit.still(a, v, 3))
        v[0] = 0.05
        self.assertFalse(audit.still(a, v, 3))
        v[:] = 0
        a[-2, 3] = -1
        self.assertFalse(audit.still(a, v, 3))

    def test_separate_trials(self):
        self.assertEqual(stress.starts_mm, (0, 20))
        self.assertEqual(stress.friction, (0.8, 0.4))
