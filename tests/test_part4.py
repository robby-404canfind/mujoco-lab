import unittest
import numpy as np
from part04.answers import compare, control, detect, solve
from part04.project import project, verify


class TestStation(unittest.TestCase):
    def test_guard_and_order(self):
        mask = np.zeros((18, 36), dtype=bool)
        mask[1:11, 20:30] = True
        self.assertEqual(detect.center(mask), (24.5, 5.5))
        mask[1, 20] = False
        self.assertIsNone(detect.center(mask))
        self.assertIsNone(control.plan(None, None, None))

    def test_mask(self):
        rgb = np.array([[[255, 90, 10], [255, 255, 255], [255, 0, 160], [118, 10, 2]]], dtype=np.uint8)
        self.assertEqual(detect.orange(rgb).tolist(), [[True, False, False, False]])

    def test_axes(self):
        self.assertEqual(project((479.5, 269.5)), (.055, -.17))
        x, y = project((480.5, 270.5))
        self.assertGreater(x, .055)
        self.assertLess(y, -.17)
        self.assertAlmostEqual(x - .055, -.17 - y)

    def test_reach(self):
        for xy in [(.052, -.17), (.046, .174), (.086, -.17), (-.031, .196)]:
            self.assertLess(verify(xy, solve.solve(*xy)), 1e-6)
        for xy in [(-.24, 0), (.31, 0), (-.2, 0), (np.nan, .2)]:
            self.assertIsNone(solve.solve(*xy))
        self.assertIsNone(control.plan((0, 0), lambda p: (.31, 0), solve.solve))

    def test_decision(self):
        self.assertEqual(control.next_move(True), "transfer")
        self.assertEqual(control.next_move(False), "retreat")

    def test_window(self):
        xy = np.zeros((21, 2))
        xy[0] = (1, 1)
        xy[1] = (.003, .004)
        errors = compare.errors(xy, np.zeros(2))
        self.assertEqual(len(errors), 20)
        self.assertAlmostEqual(max(errors), 5)
        self.assertEqual(errors[-1], 0)
        self.assertEqual(len(set(compare.experiments())), 6)
