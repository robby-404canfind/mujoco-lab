"""Add a work surface and local touch sites to the arm from Part 2."""
from pathlib import Path
import xml.etree.ElementTree as ET
import mujoco as mj
from PIL import Image

HERE = Path(__file__).parent


def assemble(path, sensors):
    xml = ET.parse(path).getroot()
    xml.find("compiler").set("meshdir", str((path.parent / "../parts").resolve()))
    for inc in xml.iter("include"):
        inc.set("file", str((path.parent / inc.get("file")).resolve()))
    world = xml.find("worldbody")
    ET.SubElement(world, "geom", type="plane", size="0 0 .1", group="3", name="table")
    xml.find(".//body[@name='piece']").set("pos", ".190 0 .0201")
    for side, name in zip("LR", ("left", "right")):
        finger = xml.find(".//body[@name='" + name + "']")
        ET.SubElement(finger, "site", name="zone" + side, type="box",
                      size=".017 .007 .019", rgba="0 0 0 0")
    xml.append(ET.parse(HERE / sensors).getroot())
    model = mj.MjModel.from_xml_string(ET.tostring(xml, encoding="unicode"))
    if model.nsensor != 2:
        raise ValueError("Connect zoneL and zoneR in gate/sensors.xml")
    assert abs(model.opt.timestep - .001) < 1e-9
    return model


def smooth(t):
    u = min(1, max(0, t))
    return u*u*(3-2*u)


def run(model, rule, case, limit, out, render):
    d = mj.MjData(model)
    model.actuator_forcerange[4:6] = [-limit, limit]
    if render:
        renderer = mj.Renderer(model, 342, 608)
        cam = mj.MjvCamera()
        mj.mjv_defaultCamera(cam)
        cam.lookat[:] = [.19, 0, .083]
        cam.distance, cam.azimuth, cam.elevation = .40, 168, -14
        opt = mj.MjvOption()
        opt.geomgroup[3] = 0
    count = peak = 0
    approved = None
    rows = []
    for i in range(3601):
        z = -.103 * (smooth((i-800)/1050) - smooth((i-3000)/520))
        grip = .024 * smooth((i-2400)/180)
        if approved is None:
            grip *= 1 - smooth((i-2800)/180)
        d.ctrl[:] = [0, 0, z, 0, grip, grip]
        mj.mj_forward(model, d)
        left, right = [float(d.sensor(s+"_force").data[0]) for s in ("left","right")]
        if 2500 <= i < 2800:
            count = rule.count_hold(count, left, right)
            peak = max(peak, count)
            if approved is None and rule.ready(count):
                approved = i
        rows.append([case, i/1000, round(left, 5), round(right, 5), count,
                     int(approved is not None), round(d.body("piece").xpos[2]*1000, 3)])
        if render and i % 20 == 0:
            renderer.update_scene(d, camera=cam, scene_option=opt)
            Image.fromarray(renderer.render()).save(out/f"{case}-{i}.jpg", quality=88)
        if i < 3600:
            mj.mj_step(model, d)
    if render:
        renderer.close()
    return rows, peak, approved
