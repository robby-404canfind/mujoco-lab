"""Add the dial and the background to the browser model only."""

import io
import math
from pathlib import Path
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def decorate(root, plane):
    ET.SubElement(root, "visual").append(ET.fromstring(
        '<headlight ambient=".44 .46 .49" diffuse=".52 .55 .58" specular=".26 .26 .26"/>'))
    bank = root.find("asset")
    if bank is None:
        bank = ET.SubElement(root, "asset")
    bank.extend(ET.fromstring("""<asset>
        <texture type="skybox" builtin="gradient" rgb1=".048 .10 .18" rgb2=".32 .42 .53" width="256" height="256"/>
        <texture name="tiles" type="2d" builtin="checker" mark="edge" rgb1=".15 .21 .28"
                 rgb2=".17 .23 .31" markrgb=".33 .41 .49" width="512" height="512"/>
        <material name="tiles_m" texture="tiles" texrepeat="4 4" texuniform="true"/>
        </asset>"""))
    plane.set("material", "tiles_m")
    ET.SubElement(root.find("worldbody"), "light", type="directional", pos="2 -3 5",
                  dir="-.3 .4 -1", diffuse=".55 .54 .51")


def axis_model():
    # Preserve the source joint, inertia, actuator, and contacts. Add only visual details.
    root = ET.parse(ROOT / "part01/models/first.xml").getroot()
    world = root.find("worldbody")
    body = world.find("body")
    def visual(parent, kind, pos, size, color, **attrs):
        return ET.SubElement(parent, "geom", type=kind, pos=pos, size=size, rgba=color,
                             contype="0", conaffinity="0", group="2", mass="0", **attrs)
    steel, ink, light = ".38 .49 .59 1", ".10 .16 .22 1", ".84 .91 .95 1"
    teal, amber = ".06 .76 .66 1", "1 .62 .13 1"
    decorate(root, visual(world, "plane", "0 0 0", "0 0 .01", "1 1 1 1"))
    visual(world,"cylinder","0 0 .017",".342 .016",ink)
    visual(world,"cylinder","0 0 .034",".337 .004",steel)
    visual(world,"cylinder","0 0 .039",".331 .003",ink)
    for i in range(-9,10):
        t = i * np.pi / 18
        w = ".022" if i % 3 == 0 else ".011"
        visual(world, "box", f"{.301*np.cos(t)} {.301*np.sin(t)} .043", f"{w} .002 .001",
               amber if i == 0 else light, euler=f"0 0 {t}")
    for z,r,h,color in [(.064,.105,.022,steel),(.097,.087,.011,ink),(.145,.075,.037,light),
                        (.19,.072,.012,teal),(.207,.071,.005,ink)]:
        visual(world, "cylinder", f"0 0 {z}", f"{r} {h}", color)
    visual(body,"cylinder","0 0 .001",".058 .029",teal)
    visual(body,"cylinder","0 0 .032",".044 .004",ink)
    visual(body,"cylinder","0 0 .037",".022 .003",steel)
    visual(body,"box",".147 0 .021",".082 .023 .002",light)
    visual(body,"cylinder",".25 0 0",".037 .025",ink)
    visual(body,"cylinder",".25 0 .027",".027 .004",amber)
    visual(body,"cylinder",".25 0 -.08",".012 .065",steel)
    visual(body,"cylinder",".25 0 -.154",".011 .011",amber)
    return mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))


class Lab:
    def __init__(self):
        self.renderer = None

    def close(self):
        if self.renderer is not None:
            self.renderer.close()
            self.renderer = None

    def load(self):
        self.close()
        self.model = axis_model()
        self.data = mj.MjData(self.model)
        self.model.vis.global_.offwidth = 800
        self.model.vis.global_.offheight = 450
        self.model.vis.quality.offsamples = 1
        self.model.vis.quality.shadowsize = 1024
        self.renderer = mj.Renderer(self.model, height=450, width=800)

    def frame(self, req):
        def bounded(name, low, high):
            number = float(req[name])
            if not math.isfinite(number):
                raise ValueError(name)
            return max(low, min(high, number))

        if self.renderer is None or req.get("reload"):
            self.load()
        model, data = self.model, self.data
        if req.get("reset"):
            mj.mj_resetData(model, data)
        data.ctrl[0] = bounded("target", -1.45, 1.45)
        steps = int(bounded("steps", 0, 500))
        if steps:
            mj.mj_step(model, data, nstep=steps)
        mj.mj_forward(model, data)
        info = dict(t=round(data.time, 4), q=float(data.qpos[0]), v=float(data.qvel[0]))

        camera = mj.MjvCamera()
        mj.mjv_defaultCamera(camera)
        camera.lookat[:] = (.06, 0, .14)
        camera.distance = .98 * bounded("zoom", .55, 2.3)
        camera.azimuth = 136 + bounded("az", -360, 360)
        camera.elevation = max(-86, min(-2, -34 + bounded("el", -90, 90)))
        self.renderer.update_scene(data, camera=camera)
        buf = io.BytesIO()
        Image.fromarray(self.renderer.render()).save(buf, format="JPEG", quality=85)
        return info, buf.getvalue()
