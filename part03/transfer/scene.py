"""An original, simplified R-R-P-R arm. Equal close targets, variable mass and per-finger force limits."""
from pathlib import Path
import csv, sys, math
import mujoco as mj
import numpy as np
from PIL import Image

def xy(q):
    return np.array([-.26+.25*math.cos(q)+.20*math.cos(q+1.3),.25*math.sin(q)+.20*math.sin(q+1.3)])
start, goal = xy(-.95), xy(.05)
def model_for(limit, mass):
    xml=f'''<mujoco model="Sample station">
    <compiler angle="radian"/>
    <option timestep=".001" integrator="implicitfast" cone="elliptic" impratio="20"/>
    <visual><global offwidth="960" offheight="540"/><headlight ambient=".35 .35 .35" diffuse=".45 .45 .45"/></visual>
    <asset>
      <texture type="2d" name="floor" builtin="checker" mark="edge" rgb1=".125 .18 .245" rgb2=".165 .225 .295" markrgb=".25 .34 .41" width="512" height="512"/>
      <material name="grid" texture="floor" texrepeat="4 4" texuniform="true"/>
      <material name="shell" rgba=".87 .90 .94 1"/>
      <material name="steel" rgba=".19 .26 .33 1"/>
      <material name="accent" rgba=".05 .68 .65 1"/>
    </asset>
    <default><joint damping=".1" armature=".005"/><geom material="shell" friction=".65 .002 .0001" solref=".005 1"/></default>
    <worldbody>
      <light pos=".8 -.45 1.4" dir="-.5 .28 -1"/>
      <geom name="table" type="plane" size="0 0 .05" material="grid"/>
      <site type="box" size=".05 .05 .0001" pos="{goal[0]} {goal[1]} .0001" rgba=".04 .8 .62 .8" name="target"/>
      <site type="box" size=".05 .05 .0001" pos="{start[0]} {start[1]} .0001" rgba=".35 .55 .7 .7" name="source"/>
      <geom pos="-.26 0 .016" type="cylinder" size=".083 .016" material="steel"/>
      <geom pos="-.26 0 .128" type="cylinder" size=".046 .098"/>
      <geom pos="-.26 0 .235" type="cylinder" size=".046 .009" material="accent"/>
      <body pos="-.26 0 .265">
        <joint name="shoulder" axis="0 0 1"/>
        <geom pos=".125 0 0" type="box" size=".125 .034 .02" mass=".55"/>
        <geom type="cylinder" size=".046 .02" mass=".16"/>
        <geom pos=".25 0 0" type="cylinder" size=".034 .021" material="steel" mass=".14"/>
        <body pos=".25 0 .043">
          <joint name="elbow" axis="0 0 1"/>
          <geom pos=".1 0 0" type="box" size=".1 .029 .02" mass=".36"/>
          <geom type="cylinder" size=".033 .021" material="accent" mass=".11"/>
          <geom pos=".20 0 0" type="cylinder" size=".03 .025" material="steel" mass=".08"/>
          <body pos=".20 0 -.143">
            <joint name="z" type="slide" axis="0 0 1" range="-.12 .005"/>
            <joint name="wrist" axis="0 0 1"/>
            <geom type="cylinder" pos="0 0 .115" size=".012 .115" mass=".09" material="steel"/>
            <geom type="box" size=".025 .053 .016" mass=".11" material="accent"/>
            <site name="tcp" pos="0 0 -.041" size=".002" rgba="1 1 1 0"/>
            <body pos="0 .046 -.041"><joint name="left" type="slide" axis="0 -1 0" range="0 .035"/>
              <geom name="L" type="box" size=".016 .006 .018" mass=".035"/>
              <geom type="box" pos="0 0 .021" size=".011 .005 .005" material="steel" mass=".005"/></body>
            <body pos="0 -.046 -.041"><joint name="right" type="slide" axis="0 1 0" range="0 .035"/>
              <geom name="R" type="box" size=".016 .006 .018" mass=".035"/>
              <geom type="box" pos="0 0 .021" size=".011 .005 .005" material="steel" mass=".005"/></body>
          </body>
        </body>
      </body>
      <body name="sample" pos="{start[0]} {start[1]} .0201"><freejoint/>
        <geom name="sample" type="box" size=".020 .020 .020" mass="{mass}" rgba="1 .43 .06 1"/></body>
    </worldbody>
    <actuator>
      <position joint="shoulder" kp="350" kv="16"/>
      <position joint="elbow" kp="150" kv="6"/>
      <position joint="z" kp="7000" kv="110"/>
      <position joint="wrist" kp="20" kv="1"/>
      <position joint="left" kp="1400" kv="13" forcerange="-{limit} {limit}"/>
      <position joint="right" kp="1400" kv="13" forcerange="-{limit} {limit}"/>
    </actuator></mujoco>'''
    return mj.MjModel.from_xml_string(xml)

def cmd(t):
    def blend(a,b):
        s=max(0,min(1,(t-a)/(b-a)))
        return s*s*(3-2*s)
    q=-.95+blend(1.6,2.65)
    z=-.103*(blend(.1,.6)-blend(1,1.5)+blend(2.8,3.3)-blend(3.8,4.3))
    c=.024*(blend(.65,.86)-blend(3.4,3.6))
    return [q,1.3,z,-q-1.3,c,c]

def run(case,limit,out,render,mass=.1):
    m=model_for(limit,mass)
    d=mj.MjData(m)
    d.qpos[:6]=cmd(0.)
    rows=[]
    if render:
        renderer=mj.Renderer(m,342,608)
        cam=mj.MjvCamera()
        mj.mjv_defaultCamera(cam)
        cam.azimuth=154
        cam.elevation=-24
        cam.lookat[:]=[-.083,0,.15]
        cam.distance=.85
    for i in range(4501):
        d.ctrl[:]=cmd(i*.001)
        if i%20==0:
            mj.mj_forward(m,d)
            pos=d.body("sample").xpos
            pair=set()
            for con in d.contact:
                if m.geom("sample").id in con.geom:
                    pair.update(m.geom(int(g)).name for g in con.geom)
            rows.append([case,limit,round(d.time,4),round(d.ctrl[4],5),round(d.actuator_force[4],6),int('L' in pair),int('R' in pair),int('table' in pair),*[round(x,6) for x in pos],round(np.linalg.norm(pos[:2]-goal),6),round(d.site("tcp").xpos[2],6)])
            if render:
                renderer.update_scene(d,camera=cam)
                Image.fromarray(renderer.render()).save(out/f'{case}-{i}.jpg',quality=88)
        if i<4500: mj.mj_step(m,d)
    if render: renderer.close()

    return rows
