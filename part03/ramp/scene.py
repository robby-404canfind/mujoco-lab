"""Small, independent curriculum probe. Designed inputs, no hardware data."""
from pathlib import Path
import csv, math, sys
import mujoco as mj
import numpy as np
from PIL import Image

def run(folder, out, case, mu, priority, render=False):
    slope = math.radians(12)
    u = np.array([math.cos(slope), 0, math.sin(slope)])
    n = np.array([-math.sin(slope), 0, math.cos(slope)])
    quat = [math.cos(slope/2),0,-math.sin(slope/2),0]
    xml = (folder/'go2.xml').read_text().replace('meshdir="assets"', f'meshdir="{folder.resolve()}/assets"')
    xml = xml.replace('<asset>', '''<visual><global offwidth="960" offheight="540"/>
      <headlight ambient=".28 .28 .28" diffuse=".41 .41 .41"/></visual>
      <asset><texture type="skybox" builtin="gradient" rgb1=".085 .15 .23" rgb2=".28 .38 .45" width="512" height="512"/>
      <texture type="2d" name="floor" builtin="checker" mark="edge" rgb1=".17 .24 .33" rgb2=".21 .30 .38"
       markrgb=".36 .52 .59" width="512" height="512"/>
      <material name="grid" texture="floor" texrepeat="2 2" texuniform="true"/>''')
    xml = xml.replace('<worldbody>',f'''<worldbody>
      <light pos="-1 -1 2" dir="0.4 0.4 -1" diffuse=".5 .5 .5"/>
      <geom name="floor" type="plane" size="0 0 .05" quat="{' '.join(map(str,quat))}" material="grid"
      priority="{priority}" condim="6" solimp="0.015 1 0.022" friction="{mu} 0.02 0.01"/>''')
    model = mj.MjModel.from_xml_string(xml)
    d = mj.MjData(model)
    mj.mj_resetDataKeyframe(model,d,model.key("home").id)
    d.qpos[:3]=.300*n
    d.qpos[3:7]=quat
    target=d.qpos[7:].copy()
    footids=[model.geom(name).id for name in ("FL","FR","RL","RR")]
    floor=model.geom("floor").id
    rows=[]
    dt=model.opt.timestep
    if render:
        renderer=mj.Renderer(model,342,608)
        cam=mj.MjvCamera()
        mj.mjv_defaultCamera(cam)
        cam.azimuth=96
        cam.elevation=-12
        cam.lookat[:]=[-.34,0,.11]
        cam.distance=1.36
    for i in range(round(1/dt)+1):
        d.ctrl[:]=np.clip(115*(target-d.qpos[7:])-3*d.qvel[6:], *model.actuator_ctrlrange.T)
        if i%round(.02/dt)==0:
            mj.mj_forward(model,d)
            contact=[c for c in d.contact if floor in c.geom and any(g in footids for g in c.geom)]
            feet=d.geom_xpos[footids]@u
            if i==0:
                first=feet.copy()
            rows.append([case,mu,priority,round(d.time,4),round(contact[0].friction[0],5) if contact else '',len(set(g for c in contact for g in c.geom if g in footids)),round(d.qpos[:3]@n,6),round(-d.qpos[:3]@u,6),round((first-feet).mean(),6)])
            if render:
                renderer.update_scene(d,camera=cam)
                Image.fromarray(renderer.render()).save(out/f'{case}-{round(d.time*1000)}.jpg',quality=88)
        if i<round(1/dt): mj.mj_step(model,d)
    if render: renderer.close()

    return rows
