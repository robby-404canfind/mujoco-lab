import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "part03"))
from axis.answer_measure import measure, settled
from transfer.answer import inspect
from gate import answer, scene


class TestContact(unittest.TestCase):
    def test_settling(self):
        self.assertEqual(measure([0, .7], .8), 0)
        self.assertAlmostEqual(measure([0, .7, .3], .6), .1)
        self.assertEqual(settled([0,1,2], [.6,.7,.6], .6, .01), 2)
        self.assertIsNone(settled([0,1], [.6,.7], .6, .01))
        self.assertEqual(settled([0], [.6], .6, .01), 0)

    def test_transfer(self):
        rows = [dict(time_s=t, L_touch=l, R_touch=r) for t,l,r in
                [(0,0,0), (1.5,1,1), (1.6,0,1), (1.72,0,0), (3.4,0,0)]]
        self.assertIs(inspect(rows)[0], rows[3])
        self.assertIsNone(inspect(rows[:3]+rows[-1:])[0])

    def test_streak(self):
        self.assertFalse(answer.ready(39))
        self.assertTrue(answer.ready(answer.count_hold(39, 2, 2)))
        for pair in [(1,2),(2,1),(0,2),(2,0)]:
            self.assertEqual(answer.count_hold(39,*pair), 0)

    def test_gate(self):
        m = scene.assemble(scene.HERE.parents[1]/"part02/contact/solution.xml","answer.xml")
        rows, peak, t = scene.run(m, answer, "normal", 3, None, False)
        self.assertGreaterEqual(peak,40)
        self.assertTrue(2500 <= t < 2800)
        self.assertGreater(rows[-1][-1],100)
        rows, peak, t = scene.run(m, answer, "weak", .45, None, False)
        self.assertLess(peak,40)
        self.assertIsNone(t)
        self.assertLess(rows[-1][-1],21)
