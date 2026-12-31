import json, unittest, sys
from pathlib import Path
import numpy as np
import mujoco as mj
from part06.answers import forces, lift
from part06.fetch import FILES

class G1(unittest.TestCase):
    def test_sources(self):
        self.assertEqual(len(FILES), 39)
        self.assertTrue(all(len(digest)==64 for url,digest in FILES.values()))

    def test_shifts(self):
        self.assertEqual(lift.shifts,(0,1))
        self.assertEqual(lift.zup,.10)

    def test_route(self):
        route=json.loads((Path(__file__).parents[1]/"part06/route.json").read_text())
        self.assertEqual(len(route),6)
        self.assertEqual(sum(x["seconds"] for x in route),24)
        self.assertEqual(route[2]["yaw_rate"],.2)

    def test_support(self):
        m=mj.MjModel.from_xml_string("""<mujoco><worldbody>
        <geom type="plane" size="0 0 .05"/>
        <body pos="0 .1 .049"><freejoint/><geom type="box" size=".1 .05 .05"/></body>
        <body pos="0 -.1 .049"><freejoint/><geom type="box" size=".1 .05 .05"/></body>
        <body pos="0 .5 .049"><freejoint/><geom type="box" size=".1 .05 .05"/></body>
        </worldbody></mujoco>""")
        d=mj.MjData(m)
        mj.mj_forward(m,d)
        self.assertEqual(d.ncon,12)
        got=forces.support(m,d,0,[1,2])
        f=np.empty(6)
        mj.mj_contactForce(m,d,0,f)
        self.assertGreater(f[0],0)
        np.testing.assert_allclose(got,4*f[0])
        d.qpos[9]=1
        mj.mj_forward(m,d)
        self.assertEqual(forces.support(m,d,0,[1,2])[1],0)
