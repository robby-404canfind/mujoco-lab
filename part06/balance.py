"""Preview controller for moving the COM between the feet. No world anchor or external wrench."""
import csv,math,sys,json
from pathlib import Path
import numpy as np
import mujoco as mj
from mujoco import rollout
out=Path(__file__).parent/'results'
def robot(folder,k=1700):
    xml=(Path(folder)/'g1.xml').read_text().replace('meshdir="assets"',f'meshdir="{Path(folder).resolve()}/assets"')
    xml=xml.replace('<asset>','''<visual><global offwidth="1280" offheight="720"/><headlight ambient=".34 .34 .38" diffuse=".52 .52 .55"/><quality shadowsize="4096"/></visual><asset>
    <texture type="skybox" builtin="gradient" rgb1=".10 .17 .25" rgb2=".29 .36 .42" width="512" height="512"/>
    <texture type="2d" name="tile" builtin="checker" mark="edge" rgb1=".13 .2 .28" rgb2=".16 .23 .31" markrgb=".34 .41 .47" width="512" height="512"/>
    <material name="mat" texture="tile" texrepeat="1 1" texuniform="true"/>''')
    xml=xml.replace('<worldbody>','''<worldbody><light pos="2 -2 3" dir="-.5 .5 -1" diffuse=".48 .48 .48"/>
      <geom name="floor" type="plane" size="0 0 .05" material="mat"/>
      <geom type="box" pos=".03 .118 0" size=".18 .092 .0002" rgba=".03 .6 .55 1" contype="0" conaffinity="0"/>
      <geom type="box" pos=".03 -.118 0" size=".18 .092 .0002" rgba=".96 .59 .15 1" contype="0" conaffinity="0"/>''')
    m=mj.MjModel.from_xml_string(xml)
    m.actuator_gainprm[:15,0]=k
    m.actuator_biasprm[:15,1]=-k
    m.actuator_biasprm[:15,2]=-np.array([45,44,18,34,18,13]*2+[32]*3)
    return m
def snap(m):
    d=mj.MjData(m);mj.mj_resetDataKeyframe(m,d,0);mj.mj_forward(m,d)
    return d
if __name__=='__main__':
    m=robot(sys.argv[1]);d=snap(m)
    print(m.nq,m.nv,d.subtree_com[1],d.site('left_foot').xpos,d.site('left_foot').xmat)
    print(m.actuator_biasprm[:,:])
def smooth(t,a,b):
    x=np.clip((t-a)/(b-a),0,1)
    return x**3*(10-15*x+6*x*x)
def motion(m,shift=1.,zup=.10,xup=.085,kick=0.,duration=1.6):
    d=snap(m); d.qpos[2]=.744;d.qpos[7:19]=[-.4,0,0,.8,-.4,0]*2
    # Pelvis XY, then 6 actuated joints per leg. Keep each foot level.
    ix=np.r_[0:2,7:19];iv=np.r_[0:2,6:18]
    joints=np.zeros((15,m.nv));i0=None;cmd=[];mid=.118506455
    for t in np.arange(0,4.4+2*duration+.001,.02):
        a=smooth(t,.6,.6+duration)-smooth(t,3.45+duration,3.45+duration*2)
        b=smooth(t,.92+duration,1.64+duration)-smooth(t,2.4+duration,3.12+duration)
        d.qpos[23]=.2+.84*a;d.qpos[30]=-.2-.84*a
        y=shift*a*mid
        for it in range(9):
            mj.mj_forward(m,d)
            res=[]
            for j,name in enumerate(('left_foot','right_foot')):
                s=d.site(name);q=np.empty(4);delta=np.empty(3)
                mj.mju_mat2Quat(q,s.xmat);mj.mju_quat2Vel(delta,q,1.)
                res.extend(np.array([j*xup*b,mid*(1-2*j),.035+j*zup*b])-s.xpos)
                res.extend(-delta)
                mj.mj_jacSite(m,d,joints[j*6:j*6+3],joints[j*6+3:j*6+6],s.id)
            res.extend(np.array([.015+kick*b,y])-d.subtree_com[1,:2])
            mj.mj_jacSubtreeCom(m,d,joints[12:15],1)
            if np.max(np.abs(res))<1e-6:break
            d.qpos[ix]+=np.linalg.solve(joints[:14,iv],res)
        if i0 is None:i0=np.r_[0.,d.qpos.copy(),np.zeros(m.nv)]
        # Quasistatic feedforward at approximately 15 mm ahead of the ankle
        f=np.zeros(12)
        f[2]=m.body_subtreemass[1]*9.81*(1+a)*.5;f[8]=m.body_subtreemass[1]*9.81*(1-a)*.5
        f[4]=-.015*f[2];f[10]=-.015*f[8]
        tau=d.qfrc_bias[6:]-joints[:12,6:].T@f
        cmd.append(d.qpos[7:]+tau/m.actuator_gainprm[:,0])
    q=np.array(cmd)
    t=np.arange(0,len(q)-1,.1)
    u=np.stack([np.interp(t,np.arange(len(q)),v) for v in q.T],axis=1)
    return i0,u
