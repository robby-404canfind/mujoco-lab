"""A velocity-driven G1 in MuJoCo. Run with python walk.py ASSETS --out OUTPUT."""
from pathlib import Path
import argparse
import json
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np
import onnxruntime as ort
import yaml

from fetch import verify

HERE = Path(__file__).resolve().parent
DT = 0.002
CONTROL = 10
FPS = 25
FRAME = round(1 / FPS / DT)
TERMS = ['base_ang_vel', 'projected_gravity', 'velocity_commands',
         'joint_pos_rel', 'joint_vel_rel', 'last_action']
HEADER = 't,x,y,z,yaw_deg,tilt_deg,vxy,left_N,right_N,left_gap_m,right_gap_m,vx_cmd,vy_cmd,yaw_cmd,phase'


def scene(folder, cfg, decorate=None):
    xml = ET.parse(folder / 'g1/g1.xml').getroot()
    xml.find('compiler').set('meshdir', str((folder / 'g1/assets').resolve()))
    floor = ET.SubElement(xml.find('worldbody'), 'geom', name='ground', type='plane', size='0 0 .05')
    if decorate:
        decorate(xml, floor)
    model = mj.MjModel.from_xml_string(ET.tostring(xml, encoding='unicode'))
    assert (model.nq, model.nv, model.nu) == (36, 35, 29)
    assert model.opt.timestep == DT
    assert np.array_equal(model.actuator_trnid[:, 0], np.arange(1, 30))
    assert np.all(model.actuator_forcelimited)
    # Gains in the YAML are already in motor order, unlike the policy outputs.
    model.actuator_gainprm[:, 0] = cfg['stiffness']
    model.actuator_biasprm[:, 1] = -np.asarray(cfg['stiffness'])
    model.actuator_biasprm[:, 2] = -np.asarray(cfg['damping'])
    return model


class WalkingPolicy:
    def __init__(self, folder, cfg):
        options = ort.SessionOptions()
        options.intra_op_num_threads = options.inter_op_num_threads = 1
        self.net = ort.InferenceSession(str(folder / 'policy.onnx'), options,
                                        providers=['CPUExecutionProvider'])
        assert self.net.get_inputs()[0].shape == [1, 480]
        assert self.net.get_outputs()[0].shape == [1, 29]
        assert cfg['step_dt'] == CONTROL * DT
        self.order = np.array(cfg['joint_ids_map'])
        assert sorted(self.order.tolist()) == list(range(29))
        self.rest = np.array(cfg['default_joint_pos'])
        self.scale = np.array(cfg['actions']['JointPositionAction']['scale'])
        self.bias = np.array(cfg['actions']['JointPositionAction']['offset'])
        terms = cfg['observations']
        assert list(terms) == TERMS and all(terms[k]['history_length'] == 5 for k in TERMS)
        self.scales = [np.array(terms[k]['scale']) for k in TERMS]
        self.prev = np.zeros(29)
        self.history = None

    def update(self, d, command):
        rot = np.empty(9)
        mj.mju_quat2Mat(rot, d.qpos[3:7])
        observations = [d.qvel[3:6], -rot[6:9], command, d.qpos[7+self.order] - self.rest,
                        d.qvel[6+self.order], self.prev]
        obs = [x * s for x, s in zip(observations, self.scales)]
        # Each term holds its own five frames, oldest first.
        if self.history is None:
            self.history = [np.tile(x, (5, 1)) for x in obs]
        for h, x in zip(self.history, obs):
            h[:-1] = h[1:]
            h[-1] = x
        obs480 = np.concatenate([h.ravel() for h in self.history]).astype(np.float32)
        self.prev = self.net.run(['actions'], {'obs': obs480[None]})[0][0]
        if not np.isfinite(self.prev).all():
            raise FloatingPointError('Invalid policy output')
        d.ctrl[self.order] = self.bias + self.scale * self.prev


def commands(route, cfg):
    ranges = cfg['commands']['base_velocity']['ranges']
    low, high = np.array([ranges[k] for k in ['lin_vel_x','lin_vel_y','ang_vel_z']]).T
    for phase, segment in enumerate(route):
        cmd = np.array([segment[k] for k in ['vx', 'vy', 'yaw_rate']])
        ticks = round(segment['seconds'] / DT)
        if ticks <= 0 or ticks % CONTROL or not np.isclose(ticks * DT, segment['seconds']):
            raise ValueError('Durations must be positive multiples of 0.02 s')
        if not ((cmd >= low) & (cmd <= high)).all():
            raise ValueError('Velocity command outside deploy.yaml range')
        for _ in range(ticks):
            yield phase, cmd


def run(folder, route):
    verify(folder)
    cfg = yaml.safe_load((folder / 'deploy.yaml').read_text())
    policy = WalkingPolicy(folder, cfg)
    m = scene(folder, cfg)
    d = mj.MjData(m)
    feet = [m.body(s + '_ankle_roll_link').id for s in ('left', 'right')]
    probes = np.array([np.where((m.geom_bodyid == k) &
                     (m.geom_type == mj.mjtGeom.mjGEOM_SPHERE))[0] for k in feet])
    assert probes.shape == (2, 4)
    ground = m.geom('ground').id
    # Set the initial state once, with 1 mm of clearance. The base is free.
    d.qpos[7 + policy.order] = policy.rest
    mj.mj_forward(m, d)
    d.qpos[2] += .001 - np.min(d.geom_xpos[probes, 2] - m.geom_size[probes, 0])
    rows, frames, hits = [], [], set()
    f = np.empty(6)
    for j, (phase, cmd) in enumerate(commands(route, cfg)):
        if j % CONTROL == 0:
            policy.update(d, cmd)
        if j % FRAME == 0:
            frames.append(d.qpos.copy())
        vxy = np.linalg.norm(d.qvel[:2])
        mj.mj_step(m, d)
        # MuJoCo's contact forces and body transforms refer to the pre-integration pose.
        loads = np.zeros(2)
        for i, contact in enumerate(d.contact):
            a, b = contact.geom
            if b == ground:
                a, b = b, a
            if a != ground:
                continue
            mj.mj_contactForce(m, d, i, f)
            link = m.geom_bodyid[b]
            if link in feet:
                loads[feet.index(link)] += f[0]
            elif f[0] > 1:
                hits.add(m.body(link).name)
        gaps = (d.geom_xpos[probes, 2] - m.geom_size[probes, 0]).min(axis=1)
        r = d.xmat[1]
        rows.append([j*DT, *d.xpos[1], np.degrees(np.arctan2(r[3], r[0])),
                     np.degrees(np.arccos(np.clip(r[8], -1, 1))), vxy,
                     *loads, *gaps, *cmd, phase])
    return np.array(rows), np.array(frames), sorted(hits), cfg


def footfalls(rows):
    events = []
    for foot in (0, 1):
        # Swing requires >= 40 ms without load and at least 12 mm ground clearance.
        # A landing requires >= 20 ms of support so noise cannot count as a step.
        contact = rows[:, 7+foot] > 5
        edges = np.flatnonzero(np.diff(np.r_[1, contact, 1]))
        for a, b in edges.reshape(-1,2):
            if b-a < 20 or b+10 > len(rows) or not contact[b:b+10].all():
                continue
            gap = rows[a:b, 9+foot].max()
            if gap > .012:
                events.append(dict(t=round(float(rows[b,0]),3), foot=['L','R'][foot],
                                   clearance_mm=round(float(gap * 1000),2)))
    return sorted(events, key=lambda e:e['t'])


def length(rows):
    # Connect half-second pelvis samples to reduce within-stride sway.
    ix = np.unique(np.r_[np.arange(0, len(rows), 250), len(rows)-1])
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(rows[ix,1:3], axis=0),axis=1))]
    return np.interp(np.arange(len(rows)), ix, arc)


def metrics(rows, hits, route):
    events = footfalls(rows)
    steps = ''.join(x['foot'] for x in events)
    segments = []
    for i, area in enumerate(route):
        s = rows[rows[:,14]==i]
        segments.append(dict(phase=area['phase'], end_s=round(float(s[-1,0]+DT),3),
            xy_m=s[-1,1:3].round(3).tolist(), yaw_deg=round(float(s[-1,4]),2),
            dx_m=round(float(s[-1,1]-s[0,1]),3), dy_m=round(float(s[-1,2]-s[0,2]),3)))
    last = rows[-250:]
    return dict(seconds=round(len(rows)*DT,3), policy_calls=len(rows)//CONTROL,
                travel_m=round(float(length(rows)[-1]),3),
                displacement_m=round(float(np.linalg.norm(rows[-1,1:3]-rows[0,1:3])),3),
                min_pelvis_m=round(float(rows[:,3].min()),3), max_tilt_deg=round(float(rows[:,5].max()),2),
                nonfoot_floor_contacts=hits, left=steps.count('L'), right=steps.count('R'),
                sequence=steps, final_max_speed_m_s=round(float(last[:,6].max()),5),
                final_min_loads_N=last[:,7:9].min(axis=0).round(2).tolist(),
                phases=segments),events


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('assets',type=Path)
    parser.add_argument('--route',type=Path,default=HERE/'route.json')
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--video',action='store_true')
    parser.add_argument('--preview',action='store_true')
    args=parser.parse_args()
    route=json.loads(args.route.read_text())
    rows,frames,hits,cfg=run(args.assets,route)
    report,events=metrics(rows,hits,route)
    args.out.mkdir(parents=True,exist_ok=True)
    np.savetxt(args.out/'trace.csv',rows,delimiter=',',fmt='%.6f',header=HEADER,comments='')
    for filename,data in [('report',report),('landings',events),('commands',route)]:
        (args.out/(filename+'.json')).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(report,indent=2,ensure_ascii=False),flush=True)
    if args.video or args.preview:
        from movie import render
        render(args.assets,cfg,args.out,route,rows,frames,events,args.preview)

if __name__=='__main__':
    main()
