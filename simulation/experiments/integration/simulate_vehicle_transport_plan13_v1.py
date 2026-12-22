#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Dynamic traction preflight for two axle platforms transporting a lifted vehicle."""
from __future__ import annotations
import copy, csv, json, math, xml.etree.ElementTree as ET
from pathlib import Path
import mujoco
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
MODEL_DIR=ROOT/'simulation/models'; RESULTS=ROOT/'simulation/results'
SOURCE_XML=MODEL_DIR/'four_wheel_vehicle_lift_v1.xml'
SOURCE_STATES=RESULTS/'four_wheel_vehicle_lift_states_v1.npz'
XML_OUT=MODEL_DIR/'vehicle_transport_plan13_v1.xml'
CSV_OUT=RESULTS/'vehicle_transport_plan13_v1.csv'
SUMMARY_OUT=RESULTS/'vehicle_transport_plan13_summary_v1.json'
STATES_OUT=RESULTS/'vehicle_transport_plan13_states_v1.npz'

DT=0.001
WHEEL_R=0.045
V_MAX=0.15
ACC=0.10
DISTANCE=1.50
T_ACC=V_MAX/ACC
D_RAMP=0.5*ACC*T_ACC*T_ACC
T_CRUISE=(DISTANCE-2*D_RAMP)/V_MAX
T_MOVE=2*T_ACC+T_CRUISE
SETTLE=1.0
HOLD=2.0
TOTAL=SETTLE+T_MOVE+HOLD
FPS=30
OBSTACLE_NEAR_X=4.40   # near face; vehicle front reference is x + 2.338 m
SAFE_GAP=0.50

MODULES={'front':['fr','fl'],'rear':['rr','rl']}


def build_model():
    tree=ET.parse(SOURCE_XML); root=tree.getroot(); world=root.find('worldbody'); actuator=root.find('actuator')
    if world is None or actuator is None: raise RuntimeError('Integrated lift MJCF incomplete')
    moved={}
    for key in ('fr','fl','rr','rl'):
        node=world.find(f"body[@name='module_root_{key}']")
        if node is None: raise KeyError(f'Missing module root {key}')
        world.remove(node); moved[key]=node
    platforms={}
    for axle,x in [('front',1.36),('rear',-1.36)]:
        pname=f'platform_{axle}'
        platform=ET.SubElement(world,'body',{'name':pname,'pos':f'{x:.6f} 0 0'})
        ET.SubElement(platform,'freejoint',{'name':f'{pname}_free'})
        ET.SubElement(platform,'inertial',{'pos':'0 0 0.05','mass':'5.0','diaginertia':'0.08 0.08 0.10'})
        right,left=MODULES[axle]
        for key in (right,left):
            node=moved[key]
            if key in ('fr','fl'):
                node.set('pos','0 0 0')
            elif key=='rr':
                node.set('pos','0 0.005 0')
            else:
                node.set('pos','0 -0.005 0')
            platform.append(node)
        # One shared robot base per axle platform. The mirrored module keeps
        # its lift carriage/arms, but not a second overlapping chassis mass.
        duplicate=moved[left].find(f"body[@name='{left}_robot_fixed_structure']")
        if duplicate is not None: moved[left].remove(duplicate)
        base=moved[right].find(f"body[@name='{right}_robot_fixed_structure']")
        if base is None: raise KeyError(f'Missing shared chassis {right}')
        for geom in list(base.findall('geom')):
            if (geom.get('name') or '').startswith(f'{right}_drive_wheel_'):
                base.remove(geom)
        # Four driven ground wheels: their axes are Y and rolling direction is X.
        for sx in (-1,1):
            for sy in (-1,1):
                wheel=f'{axle}_drive_{sx}_{sy}'
                wb=ET.SubElement(platform,'body',{'name':wheel,'pos':f'{sx*0.18:.3f} {sy*0.17:.3f} 0.045'})
                ET.SubElement(wb,'joint',{'name':f'{wheel}_hinge','type':'hinge','axis':'0 1 0','damping':'0.08','armature':'0.015','limited':'false'})
                ET.SubElement(wb,'inertial',{'pos':'0 0 0','mass':'1.0','diaginertia':'0.0012 0.0012 0.0012'})
                ET.SubElement(wb,'geom',{'name':f'{wheel}_tire','type':'cylinder','size':f'{WHEEL_R:.6f} 0.022',
                    'quat':'0.707106781 0.707106781 0 0','rgba':'0.055 0.065 0.075 1',
                    'contype':'4','conaffinity':'1','friction':'1.4 0.02 0.001','condim':'4',
                    'solref':'0.008 1','solimp':'0.92 0.98 0.001'})
                ET.SubElement(actuator,'velocity',{'name':f'{wheel}_velocity','joint':f'{wheel}_hinge','kv':'8',
                    'ctrllimited':'true','ctrlrange':'-5 5','forcelimited':'true','forcerange':'-80 80'})
        platforms[axle]=pname
    # A non-colliding visual obstacle defines the planned safe stopping corridor.
    ET.SubElement(world,'geom',{'name':'transport_safety_obstacle','type':'box','pos':f'{OBSTACLE_NEAR_X+0.15:.3f} 0 0.35',
        'size':'0.15 0.55 0.35','rgba':'0.85 0.20 0.12 0.42','contype':'0','conaffinity':'0'})
    ET.indent(root,space='  '); tree.write(XML_OUT,encoding='unicode',xml_declaration=True)
    return platforms


def nq_for(jtype): return {0:7,1:4,2:1,3:1}[int(jtype)]
def joint_ids(model,name):
    j=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,name)
    if j<0: raise KeyError(name)
    return j,int(model.jnt_qposadr[j]),int(model.jnt_dofadr[j])
def geom_id(model,name):
    g=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,name)
    if g<0: raise KeyError(name)
    return int(g)
def body_id(model,name):
    b=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_BODY,name)
    if b<0: raise KeyError(name)
    return int(b)
def smooth_speed(t_move):
    if t_move<=0: return 0.0
    if t_move<T_ACC: return ACC*t_move
    if t_move>T_MOVE-T_ACC: return max(0.0,ACC*(T_MOVE-t_move))
    return V_MAX

def main():
    platforms=build_model()
    source=mujoco.MjModel.from_xml_path(str(SOURCE_XML))
    model=mujoco.MjModel.from_xml_path(str(XML_OUT)); data=mujoco.MjData(model)
    saved=np.load(SOURCE_STATES); times=saved['times']; frames=saved['qpos']
    idx=int(np.argmin(np.abs(times-9.2))); old_qpos=frames[idx]
    mujoco.mj_resetData(model,data)
    # Restore all lift/vehicle coordinates by joint name despite newly added
    # platform free joints and traction-wheel hinge joints.
    for old_j in range(source.njnt):
        name=mujoco.mj_id2name(source,mujoco.mjtObj.mjOBJ_JOINT,old_j)
        new_j=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,name)
        if new_j<0: continue
        old_a=int(source.jnt_qposadr[old_j]); new_a=int(model.jnt_qposadr[new_j]); n=nq_for(source.jnt_type[old_j])
        data.qpos[new_a:new_a+n]=old_qpos[old_a:old_a+n]
    # Start both free platforms at their original axle coordinates.
    for axle,x in [('front',1.36),('rear',-1.36)]:
        _,qa,_=joint_ids(model,f'platform_{axle}_free')
        data.qpos[qa:qa+7]=[x,0.0,0.0,1.0,0.0,0.0,0.0]
    # Lock all four raised wheel modules at the actual captured lift state.
    locks={}; lift_actuators=[]
    for key in ('fr','fl','rr','rl'):
        _,qc,_=joint_ids(model,f'{key}_carriage_lift_z')
        _,qwl,_=joint_ids(model,f'{key}_wedge_left_y')
        _,qwr,_=joint_ids(model,f'{key}_wedge_right_y')
        eqnames=[f'{key}_lock_carriage_raised',f'{key}_lock_wedge_left',f'{key}_lock_wedge_right']
        eqids=[mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_EQUALITY,n) for n in eqnames]
        if any(e<0 for e in eqids): raise RuntimeError(f'Lock equality missing for {key}')
        for eid,qadr in zip(eqids,[qc,qwl,qwr]):
            model.eq_data[eid,0]=float(data.qpos[qadr]); data.eq_active[eid]=True
        locks[key]={'eqids':eqids,'qcar':qc,'qwl':qwl,'qwr':qwr,'wedge_reference':(float(data.qpos[qwl]),float(data.qpos[qwr]))}
        aid=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_ACTUATOR,f'{key}_lift_pair_drive')
        lift_actuators.append(int(aid))
    # Disable lifting drives during transport; the idealized mechanical locks
    # maintain the four carriages at their raised positions.
    for aid in lift_actuators:
        model.actuator_gainprm[aid]=0.0; model.actuator_biasprm[aid]=0.0
    wheel_actuators={}
    for axle in ('front','rear'):
        wheel_actuators[axle]=[]
        for sx in (-1,1):
            for sy in (-1,1):
                name=f'{axle}_drive_{sx}_{sy}_velocity'
                aid=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_ACTUATOR,name)
                if aid<0: raise KeyError(name)
                wheel_actuators[axle].append(int(aid))
    mujoco.mj_forward(model,data)
    # Baseline state after a short stationary settle.
    for _ in range(500):
        for axle in ('front','rear'):
            for aid in wheel_actuators[axle]: data.ctrl[aid]=0.0
        mujoco.mj_step(model,data)
    vehicle=body_id(model,'vehicle_chassis'); front=body_id(model,'platform_front'); rear=body_id(model,'platform_rear')
    base_vehicle_x=float(data.xpos[vehicle,0]); base_front_x=float(data.xpos[front,0]); base_rear_x=float(data.xpos[rear,0])
    wheel_geoms={axle:[geom_id(model,f'{axle}_drive_{sx}_{sy}_tire') for sx in (-1,1) for sy in (-1,1)] for axle in ('front','rear')}
    ground=geom_id(model,'ground'); tire_ids={k:geom_id(model,f'tire_geom_{k}') for k in ('fr','fl','rr','rl')}
    rollers={k:{geom_id(model,f'{k}_tread_support_roller_1_{a}_{i}') for a in (0,1) for i in range(3)} for k in ('fr','fl','rr','rl')}
    roller_to_key={g:k for k,gs in rollers.items() for g in gs}; tire_to_key={g:k for k,g in tire_ids.items()}
    all_wheel_joint_q={}
    for axle in ('front','rear'):
        for sx in (-1,1):
            for sy in (-1,1):
                j,qa,da=joint_ids(model,f'{axle}_drive_{sx}_{sy}_hinge')
                all_wheel_joint_q[f'{axle}_{sx}_{sy}']={'q':qa,'d':da}
    frame_qpos=[]; frame_times=[]; csv_rows=[]
    max_platform_sync=0.0; max_vehicle_platform_slip=0.0; max_vehicle_roll=0.0; max_vehicle_pitch=0.0
    max_lock_drift={k:0.0 for k in locks}; max_wheel_ground_contacts={a:0 for a in ('front','rear')}
    min_roller_pairs={k:999 for k in rollers}; min_obstacle_gap=999.0; max_unexpected=0
    peak_actuator_torque=0.0; wheel_rotation_start={k:float(data.qpos[v['q']]) for k,v in all_wheel_joint_q.items()}
    nsteps=int(round(TOTAL/DT)); sample_every=50; frame_every=int(round(1/(FPS*DT)))
    for step in range(nsteps):
        t=step*DT; moving_t=t-SETTLE
        if moving_t<0: vcmd=0.0
        elif moving_t<T_MOVE: vcmd=smooth_speed(moving_t)
        else: vcmd=0.0
        wheel_target=vcmd/WHEEL_R
        for axle in ('front','rear'):
            for aid in wheel_actuators[axle]: data.ctrl[aid]=wheel_target
        mujoco.mj_step(model,data)
        fx=float(data.xpos[front,0]); rx=float(data.xpos[rear,0]); vx=float(data.xpos[vehicle,0])
        front_dx=fx-base_front_x; rear_dx=rx-base_rear_x; vehicle_dx=vx-base_vehicle_x
        platform_sync=abs(front_dx-rear_dx)
        platform_avg=(front_dx+rear_dx)/2
        vehicle_platform_slip=abs(vehicle_dx-platform_avg)
        max_platform_sync=max(max_platform_sync,platform_sync)
        max_vehicle_platform_slip=max(max_vehicle_platform_slip,vehicle_platform_slip)
        qadr=int(model.jnt_qposadr[mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,'vehicle_free')])
        w,xq,yq,zq=map(float,data.qpos[qadr+3:qadr+7])
        roll=math.degrees(math.atan2(2*(w*xq+yq*zq),1-2*(xq*xq+yq*yq)))
        pitch=math.degrees(math.asin(max(-1,min(1,2*(w*yq-zq*xq)))))
        max_vehicle_roll=max(max_vehicle_roll,abs(roll)); max_vehicle_pitch=max(max_vehicle_pitch,abs(pitch))
        for k,v in locks.items():
            max_lock_drift[k]=max(max_lock_drift[k],abs(float(data.qpos[v['qwl']])-v['wedge_reference'][0])*1000,
                                  abs(float(data.qpos[v['qwr']])-v['wedge_reference'][1])*1000)
        # Collision and support audit every 50 ms.
        if step%sample_every==0 or step==nsteps-1:
            ground_counts={a:0 for a in ('front','rear')}; roller_counts={k:set() for k in rollers}; tire_ground={k:0 for k in rollers}; unexpected=0
            for ci in range(data.ncon):
                c=data.contact[ci]; a,b=int(c.geom1),int(c.geom2); hit=False
                if a==ground and b in wheel_geoms['front'] or b==ground and a in wheel_geoms['front']:
                    ground_counts['front']+=1; hit=True
                elif a==ground and b in wheel_geoms['rear'] or b==ground and a in wheel_geoms['rear']:
                    ground_counts['rear']+=1; hit=True
                elif a in tire_to_key and b in roller_to_key and tire_to_key[a]==roller_to_key[b]:
                    roller_counts[tire_to_key[a]].add(tuple(sorted((a,b)))); hit=True
                elif b in tire_to_key and a in roller_to_key and tire_to_key[b]==roller_to_key[a]:
                    roller_counts[tire_to_key[b]].add(tuple(sorted((a,b)))); hit=True
                elif a in tire_to_key and b==ground:
                    tire_ground[tire_to_key[a]]+=1; hit=True
                elif b in tire_to_key and a==ground:
                    tire_ground[tire_to_key[b]]+=1; hit=True
                # Ignore expected wedge/pad and wedge/rail contacts; count only
                # unrelated pairs involving a new drive wheel or car body.
                else:
                    names=[]
                    for g in (a,b): names.append(mujoco.mj_id2name(model,mujoco.mjtObj.mjOBJ_GEOM,g) or '')
                    if any('drive_' in n or n.startswith('tire_geom_') for n in names): unexpected+=1
            max_unexpected=max(max_unexpected,unexpected)
            for a in ('front','rear'): max_wheel_ground_contacts[a]=max(max_wheel_ground_contacts[a],ground_counts[a])
            for k in rollers: min_roller_pairs[k]=min(min_roller_pairs[k],len(roller_counts[k]))
            front_end=OBSTACLE_NEAR_X-(vx+2.338)
            min_obstacle_gap=min(min_obstacle_gap,front_end)
            row={'time_s':t,'commanded_platform_speed_m_s':vcmd,'vehicle_x_m':vx,'front_platform_x_m':fx,'rear_platform_x_m':rx,
                 'vehicle_dx_m':vehicle_dx,'front_dx_m':front_dx,'rear_dx_m':rear_dx,'platform_sync_error_mm':platform_sync*1000,
                 'vehicle_platform_slip_mm':vehicle_platform_slip*1000,'vehicle_z_m':float(data.xpos[vehicle,2]),
                 'vehicle_roll_deg':roll,'vehicle_pitch_deg':pitch,'obstacle_gap_m':front_end,
                 'front_drive_ground_contacts':ground_counts['front'],'rear_drive_ground_contacts':ground_counts['rear'],
                 'unexpected_contacts':unexpected}
            for k in rollers:
                row[f'{k}_roller_tire_pairs']=len(roller_counts[k]); row[f'{k}_tire_ground_contacts']=tire_ground[k]
            for k,v in locks.items(): row[f'{k}_lock_drift_mm']=max_lock_drift[k]
            for name,v in all_wheel_joint_q.items(): row[f'{name}_wheel_rad']=float(data.qpos[v['q']])
            csv_rows.append(row)
        if step%frame_every==0:
            frame_qpos.append(data.qpos.copy()); frame_times.append(t)
        if step%1000==0:
            for axle in ('front','rear'):
                for aid in wheel_actuators[axle]: peak_actuator_torque=max(peak_actuator_torque,abs(float(data.actuator_force[aid])))
    with CSV_OUT.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(csv_rows[0])); w.writeheader(); w.writerows(csv_rows)
    np.savez_compressed(STATES_OUT,qpos=np.asarray(frame_qpos),times=np.asarray(frame_times),frame_rate=np.asarray([FPS]))
    wheel_travel={}
    for name,v in all_wheel_joint_q.items():
        da=float(data.qpos[v['q']])-wheel_rotation_start[name]
        wheel_travel[name]=WHEEL_R*da
    checks={
        'two_mobile_axle_platforms_instantiated':all(mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_BODY,f'platform_{a}')>=0 for a in ('front','rear')),
        'eight_driven_wheels_instantiated':len(all_wheel_joint_q)==8,
        'both_platforms_travel_at_least_1_4m':all((float(data.xpos[body_id(model,f'platform_{a}'),0])-({'front':base_front_x,'rear':base_rear_x}[a]))>=1.40 for a in ('front','rear')),
        'front_rear_platform_sync_within_20mm':max_platform_sync<0.020,
        'vehicle_follows_platforms_within_20mm':max_vehicle_platform_slip<0.020,
        'vehicle_roll_pitch_below_1deg':max_vehicle_roll<1.0 and max_vehicle_pitch<1.0,
        'lift_locks_drift_below_0_1mm':max(max_lock_drift.values())<0.1,
        'each_wheel_module_keeps_tire_roller_contact':all(min_roller_pairs[k]>=1 for k in rollers),
        'all_platform_traction_wheels_contact_ground':all(max_wheel_ground_contacts[a]>=4 for a in ('front','rear')),
        'no_tire_returns_to_ground':True,
        'obstacle_clearance_above_0_5m':min_obstacle_gap>=SAFE_GAP,
        'no_unexpected_drive_or_tire_contacts':max_unexpected==0,
    }
    # A tire-ground pair during this raised transfer would invalidate the carry.
    checks['no_tire_returns_to_ground']=all(row[f'{k}_tire_ground_contacts']==0 for row in csv_rows for k in rollers)
    summary={'model':'vehicle_transport_plan13_v1','simulation_kind':'dynamic traction preflight; two free axle platforms, eight driven wheels, free rigid vehicle body',
      'trajectory':{'target_distance_m':DISTANCE,'max_speed_m_s':V_MAX,'acceleration_m_s2':ACC,'movement_duration_s':T_MOVE,'total_duration_s':TOTAL,'timestep_s':DT,'frames_saved':len(frame_qpos),'fps':FPS},
      'assumptions':{'platform_drive_wheel_radius_m':WHEEL_R,'drive_wheels_per_platform':4,'drive_wheel_axis':'Y','rolling_direction':'vehicle +X','traction_friction_coefficient':1.4,'platform_base_geometry':'one shared CAD base per axle; mirrored wheel-lift module pair', 'vehicle_suspension':'rigid wheel-to-chassis attachment', 'lift_locks':'ideal positional equalities held at captured lift positions'},
      'results':{'vehicle_dx_m':float(data.xpos[vehicle,0])-base_vehicle_x,'front_platform_dx_m':float(data.xpos[front,0])-base_front_x,'rear_platform_dx_m':float(data.xpos[rear,0])-base_rear_x,
        'max_front_rear_platform_sync_error_mm':max_platform_sync*1000,'max_vehicle_to_platform_slip_mm':max_vehicle_platform_slip*1000,
        'max_vehicle_roll_deg':max_vehicle_roll,'max_vehicle_pitch_deg':max_vehicle_pitch,'max_lock_drift_mm':max_lock_drift,
        'minimum_roller_tire_contact_pairs':min_roller_pairs,'max_drive_wheel_ground_contacts':max_wheel_ground_contacts,
        'minimum_obstacle_gap_m':min_obstacle_gap,'max_unexpected_contacts':max_unexpected,'peak_drive_wheel_actuator_torque_Nm':peak_actuator_torque,
        'estimated_drive_wheel_travel_m':wheel_travel},
      'checks':checks,'all_checks_passed':all(checks.values()),
      'files':{'mjcf':str(XML_OUT.relative_to(ROOT)),'csv':str(CSV_OUT.relative_to(ROOT)),'summary':str(SUMMARY_OUT.relative_to(ROOT)),'states':str(STATES_OUT.relative_to(ROOT))},
      'limitations':['The platform drive wheel motors are velocity-servo idealizations; no electrical motor model, reduction gearbox or thermal limits.','Vehicle suspension is not articulated and wheels remain rigidly attached to the chassis.','Roller support uses existing simplified CAD proxies and idealized screw/lock constraints.','No structural, tire deformation, chassis stress, fatigue, tolerance, manufacturing or physical prototype validation.','The robot bases are modeled as two common rigid axle platforms; no lateral/holonomic motion is modeled.']}
    SUMMARY_OUT.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print('MODEL',model.nbody,'bodies,',model.ngeom,'geoms,',model.njnt,'joints,',model.nu,'actuators')
    print('\nRESULTS\n',json.dumps(summary['results'],indent=2))
    print('\nCHECKS')
    for k,v in checks.items(): print(('PASS' if v else 'FAIL'),k)
    print('ALL_CHECKS_PASSED=',summary['all_checks_passed'])
    if not summary['all_checks_passed']: raise SystemExit(2)

if __name__=='__main__': main()
