"""A G1 lab. All trials start in fresh simulation data, without a base constraint."""
import argparse
import json
import os
from pathlib import Path
import numpy as np
import mujoco as mj
import yaml
from PIL import Image
import balance, walk, baseline, climb, planner
from fetch import verify

HERE = Path(__file__).resolve().parent
HOME = Path(os.environ.get("LAB_RUNS", "/runs"))
ASSETS = HOME / "g1lab"
OUT = HOME / "part06"
DT = 0.002
FRAME = 40  # 80 ms between preview frames. All checks use 2 ms samples.


def save(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, allow_nan=False))
    temp.replace(path)


def studio(xml, floor=None):
    from xml.etree.ElementTree import SubElement as add
    visual = add(xml, "visual")
    add(visual, "global", offwidth="800", offheight="480")
    add(visual, "headlight", ambient=".4 .4 .43", diffuse=".54 .54 .55")
    asset = add(xml, "asset")
    add(asset, "texture", type="skybox", builtin="gradient", rgb1=".11 .21 .31",
        rgb2=".39 .52 .61", width="256", height="256")
    add(asset, "texture", name="gym", type="2d", builtin="checker", mark="edge",
        rgb1=".16 .24 .32", rgb2=".19 .28 .36", markrgb=".35 .44 .54", width="256", height="256")
    add(asset, "material", name="groundmat", texture="gym", texrepeat="1 1", texuniform="true")
    w = xml.find("worldbody")
    add(w, "light", pos="2 -2 4", dir="-.36 .36 -1", diffuse=".45 .46 .48")
    w.find("geom[@name='ground']").set("material", "groundmat")
    for i in range(3):
        g = w.find(f"geom[@name='step{i+1}']")
        if g is None:
            continue
        g.set("rgba", [".14 .42 .51 1", ".13 .55 .58 1", ".2 .65 .63 1"][i])
        x, y, z = map(float, g.get("pos").split())
        width = float(g.get("size").split()[0])
        add(w,"geom",type="box",pos=f"{x-width+.009} 0 {2*z+.0006}",size=".009 1 .0004",
            rgba="1 .66 .18 1",contype="0",conaffinity="0",group="2")


def film(m, poses, dest, key, kind, height=0):
    m.vis.quality.shadowsize = 1024
    d = mj.MjData(m)
    cam = mj.MjvCamera()
    mj.mjv_defaultCamera(cam)
    with mj.Renderer(m, 360, 640) as ren:
        for n, pose in enumerate(poses):
            d.qpos[:] = pose
            mj.mj_forward(m, d)
            x, y, z = pose[:3]
            if kind == "lift":
                cam.azimuth, cam.elevation, cam.distance = 155, -12, 2.35
                cam.lookat[:] = [x, y, .62 + .47*(z-.744)]
            elif kind == "route":
                cam.azimuth, cam.elevation, cam.distance = 128, -19, 2.68
                cam.lookat[:] = [x, y, .71]
            else:
                cam.azimuth, cam.elevation, cam.distance = 115, -13, 2.84
                cam.lookat[:] = [x+.27, y, .63+.76*(z-.74)]
            ren.update_scene(d, camera=cam)
            Image.fromarray(ren.render()).save(dest / f"{key}-{n}.jpg", quality=89)


def record(topic, key, label, measure, rows, columns, data, view=None):
    dest = OUT/topic
    dest.mkdir(exist_ok=True, parents=True)
    if rows is not None:
        np.savetxt(dest/(key+".csv"),rows,fmt="%.7g",delimiter=",",header=columns,comments="")
    pack = dict(topic=topic,key=key,label=label,measure=measure,frames=data)
    if view and not args.novideo:
        model, poses, kind = view
        assert len(data)==len(poses)
        film(model(),poses,dest,key,kind)
    save(dest/(key+".json"),pack)
    print(label,flush=True)
    return pack


def lift_trial(shift, zup, topic):
    m = balance.robot(ASSETS/"g1")
    assert m.opt.timestep == DT
    d = mj.MjData(m)
    feet = [m.body(s+"_ankle_roll_link").id for s in ("left","right")]
    pads = np.array([np.where((m.geom_bodyid==b)&(m.geom_type==mj.mjtGeom.mjGEOM_SPHERE))[0] for b in feet])
    assert pads.shape == (2,4)
    init, targets = balance.motion(m, shift=shift, zup=zup)
    d.qpos[:] = init[1:1+m.nq]
    poses, rows, dots = [], [], []
    for n, u in enumerate(targets):
        if n%FRAME==0: poses.append(d.qpos.copy())
        d.ctrl[:] = u
        speed = np.linalg.norm(d.qvel[:3])
        mj.mj_step(m,d)
        loads = forces.support(m,d,m.geom("floor").id,feet)
        if n%FRAME==0:
            padloads = np.zeros((2,4))
            f = np.zeros(6)
            for i,c in enumerate(d.contact):
                a,b=c.geom
                if b==m.geom("floor").id:a,b=b,a
                if a==m.geom("floor").id and b in pads:
                    mj.mj_contactForce(m,d,i,f)
                    padloads[pads==b]+=f[0]
            if not np.allclose(padloads.sum(1), loads, atol=0.01):
                raise ValueError("Check the foot load calculation in forces.py")
            dots.append(padloads.round(2).tolist())
        gaps = (d.geom_xpos[pads,2]-m.geom_size[pads,0]).min(1)
        rows.append([n*DT,d.xpos[1,2],d.subtree_com[1,1],*gaps,*loads,speed])
    a = np.array(rows)
    hold = a[1700:1950]
    end = a[-250:]
    metrics = dict(pads=m.geom_pos[pads,:2].round(5).tolist(),samples=dots,shift=shift,target=zup,minimum=round(a[:,1].min(),4),
        gap_mm=round(hold[:,4].mean()*1000,2),left=round(hold[:,5].mean(),2),
        right=round(hold[:,6].mean(),2),last=end[:,5:7].mean(0).round(2).tolist(),
        minimum_load=end[:,5:7].min(0).round(2).tolist(),peak=round(end[:,7].max(),5))
    print("Lowest pelvis",metrics["minimum"],"m | held gap",metrics["gap_mm"],"mm | mean N",metrics["left"],metrics["right"])
    print("End means",metrics["last"],"minima",metrics["minimum_load"],"peak speed",metrics["peak"])
    return record(topic,"shift" if shift else "early","Shift first" if shift else "Lift first",
        metrics,a,"t,pelvis_z,com_y,L_gap,R_gap,L_N,R_N,speed",a[::FRAME].round(5).tolist(),(lambda:m,poses,"lift"))


def route_trial(file,key):
    course = json.loads(Path(file).read_text())
    a,poses,hits,cfg = walk.run(ASSETS,course)
    m,_ = walk.metrics(a,hits,course)
    print("Travel",m["travel_m"],"m | heading at end of phase 4",m["phases"][3]["yaw_deg"],
          "deg | landings",m["left"],m["right"])
    return record("route",key,"Reference" if key=="turn" else "My route",m,a,walk.HEADER,
        a[::FRAME].round(5).tolist(),(lambda:walk.scene(ASSETS,cfg,studio),poses[::2],"route"))


def approach(h,key):
    m,poses,_ = baseline.trial(ASSETS,h)
    cfg = yaml.safe_load((ASSETS/"deploy.yaml").read_text())
    def decorate(xml,floor):
        baseline.steps(xml,h,.80,.30)
        studio(xml)
    print(int(100*h),"cm | first",m["first_step_contact"],"stable",m["stable"])
    a = np.column_stack([np.arange(len(poses))*.04,poses[:,:3]])
    return record("curb",key,f"Policy · {int(100*h)} cm",m,a,"t,x,y,z",a[::2].round(5).tolist(),
        (lambda:walk.scene(ASSETS,cfg,decorate),poses[::2],"stair"))


def stair_trial(h,mm,feedback,topic,key):
    m,a,poses=climb.simulate(ASSETS,h,mm/1000,feedback)
    print("Support L/R",m["step_first_support_s_LR"])
    print("Rise",m["pelvis_rise_m"],"m | min N",m["final_min_N"],"| max speed",m["final_peak_speed"])
    print("PASS" if m["passed"] else "FAIL",list(m["bad_contacts"].items())[:1])
    label=f"{int(h*100)} cm · {mm:+d} mm · ankles "+("on" if feedback else "off")
    return record(topic,key,label,m,a,climb.COLS,a[::FRAME].round(4).tolist(),
        (lambda:planner.model(ASSETS,h,decor=studio),poses[::2],"stair"))


def read(topic,key):
    path=OUT/topic/(key+".json")
    if not path.is_file():
        raise SystemExit(f"Run {topic} ({key}) first.")
    return json.loads(path.read_text())


def run():
    if args.task=="loads":return "loads",[lift_trial(1,.1,"loads")]
    if args.task=="balance":return "balance",[lift_trial(s,lift.zup,"balance") for s in lift.shifts]
    if args.task=="route":
        if args.route:
            return "route",[read("route","turn"),route_trial(args.route,"straight")]
        return "route",[route_trial(HERE/"route.json","turn")]
    if args.task=="curb":
        return "curb",[approach(h,k) for h,k in zip([.02,.04,.12],["two","four","twelve"])]
    if args.task=="stairs":
        mm=args.offset_mm
        if (args.no_feedback or mm) and args.height != .12 or (args.no_feedback and mm):
            raise SystemExit("Change just one setting.")
        if args.height==.15:
            return "high",[read("stairs","base"),stair_trial(.15,0,True,"high","tall")]
        if mm:
            key={-10:"near",-30:"back",30:"ahead"}[mm]
            stair_trial(.12,mm,True,"starts",key)
            rows=[read("stairs","base")]
            for k in ["near","back","ahead"]:
                if (OUT/"starts"/(k+".json")).exists():rows.append(read("starts",k))
            return "starts",rows
        if args.no_feedback:
            return "stairs",[read("stairs","base"),stair_trial(.12,0,False,"stairs","off")]
        return "stairs",[stair_trial(.12,0,True,"stairs","base")]
    from project import export
    return export(OUT,read,args.novideo)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("task",choices=["loads","balance","route","curb","stairs","report"])
    p.add_argument("--route",type=Path)
    p.add_argument("--no-feedback",action="store_true")
    p.add_argument("--height",type=float,choices=[.12,.15],default=.12)
    p.add_argument("--offset-mm",type=int,choices=[0,-10,-30,30],default=0)
    p.add_argument("--novideo",action="store_true",help="Write to a separate checks folder")
    p.add_argument("--answer",action="store_true")
    args=p.parse_args()
    if args.answer:
        from answers import forces,lift
    else:
        import forces,lift
    verify(ASSETS)
    if args.novideo:OUT=HOME/"checks"/"part06"
    topic,records=run()
    save(OUT/topic/"data.json",records)
    print("http://localhost:8765/part06/#"+topic)
