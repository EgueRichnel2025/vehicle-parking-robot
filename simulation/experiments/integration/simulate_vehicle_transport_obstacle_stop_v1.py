#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fault-injection test: coordinated stop when an obstacle enters the transfer corridor."""
from __future__ import annotations
import importlib.util, csv, json, math
from pathlib import Path
import mujoco, numpy as np
ROOT=Path(__file__).resolve().parents[3]
MD=ROOT/'simulation/models'; RES=ROOT/'simulation/results'
PLAN=ROOT/'simulation/experiments/integration/simulate_vehicle_transport_plan13_v1.py'
spec=importlib.util.spec_from_file_location('transport_plan13',PLAN); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
mod.XML_OUT=MD/'vehicle_transport_obstacle_stop_v1.xml'; mod.OBSTACLE_NEAR_X=3.90
mod.build_model()
model=mujoco.MjModel.from_xml_path(str(mod.XML_OUT)); data=mujoco.MjData(model)
source=mujoco.MjModel.from_xml_path(str(mod.SOURCE_XML)); pack=np.load(mod.SOURCE_STATES)
idx=int(np.argmin(np.abs(pack['times']-9.2))); oldq=pack['qpos'][idx]
mujoco.mj_resetData(model,data)
for oj in range(source.njnt):
    name=mujoco.mj_id2name(source,mujoco.mjtObj.mjOBJ_JOINT,oj); nj=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,name)
    if nj<0: continue
    n=mod.nq_for(source.jnt_type[oj]); oa=int(source.jnt_qposadr[oj]); na=int(model.jnt_qposadr[nj]); data.qpos[na:na+n]=oldq[oa:oa+n]
for axle,x in [('front',1.36),('rear',-1.36)]:
    _,qa,_=mod.joint_ids(model,f'platform_{axle}_free'); data.qpos[qa:qa+7]=[x,0,0,1,0,0,0]
locks={}; lift_a=[]
for key in ('fr','fl','rr','rl'):
    _,qc,_=mod.joint_ids(model,f'{key}_carriage_lift_z'); _,qwl,_=mod.joint_ids(model,f'{key}_wedge_left_y'); _,qwr,_=mod.joint_ids(model,f'{key}_wedge_right_y')
    names=[f'{key}_lock_carriage_raised',f'{key}_lock_wedge_left',f'{key}_lock_wedge_right']
    eids=[mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_EQUALITY,n) for n in names]
    for eid,q in zip(eids,[qc,qwl,qwr]): model.eq_data[eid,0]=float(data.qpos[q]); data.eq_active[eid]=True
    locks[key]={'eqids':eids,'qwl':qwl,'qwr':qwr,'ref':(float(data.qpos[qwl]),float(data.qpos[qwr]))}
    aid=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_ACTUATOR,f'{key}_lift_pair_drive'); lift_a.append(aid)
for aid in lift_a: model.actuator_gainprm[aid]=0; model.actuator_biasprm[aid]=0
wheel_acts={a:[] for a in ('front','rear')}
for axle in wheel_acts:
    for sx in (-1,1):
        for sy in (-1,1):
            aid=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_ACTUATOR,f'{axle}_drive_{sx}_{sy}_velocity'); wheel_acts[axle].append(aid)
for _ in range(500):
    for a in wheel_acts:
        for aid in wheel_acts[a]: data.ctrl[aid]=0
    mujoco.mj_step(model,data)
vid=mod.body_id(model,'vehicle_chassis'); fbid=mod.body_id(model,'platform_front'); rbid=mod.body_id(model,'platform_rear')
base_x={'vehicle':float(data.xpos[vid,0]),'front':float(data.xpos[fbid,0]),'rear':float(data.xpos[rbid,0])}
qfree=int(model.jnt_qposadr[mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,'vehicle_free')])
obstacle=mod.geom_id(model,'transport_safety_obstacle'); ground=mod.geom_id(model,'ground')
wheel_geoms={a:[mod.geom_id(model,f'{a}_drive_{sx}_{sy}_tire') for sx in (-1,1) for sy in (-1,1)] for a in ('front','rear')}
tire_ids={k:mod.geom_id(model,f'tire_geom_{k}') for k in ('fr','fl','rr','rl')}
roller_ids={k:{mod.geom_id(model,f'{k}_tread_support_roller_1_{ax}_{i}') for ax in (0,1) for i in range(3)} for k in ('fr','fl','rr','rl')}
roller_key={g:k for k,gs in roller_ids.items() for g in gs}; tire_key={g:k for k,g in tire_ids.items()}
wheel_q={}
for a in ('front','rear'):
    for sx in (-1,1):
        for sy in (-1,1):
            _,qa,da=mod.joint_ids(model,f'{a}_drive_{sx}_{sy}_hinge'); wheel_q[f'{a}_{sx}_{sy}']={'q':qa,'d':da}
# Obstacle near face at 3.90 m; detection margin is 0.80 m; controlled braking 0.30 m/s^2.
TRIGGER_GAP=0.80; BRAKE_DECEL=0.30; SETTLE=0.5; STOP_HOLD=3.0; MAX_RUN=SETTLE+mod.T_MOVE+STOP_HOLD
trigger_t=None; trigger_speed=None; stop_rest_t=None; min_gap=999; max_sync=0; max_vehicle_slip=0; max_roll=0; max_pitch=0
lock_drift={k:0.0 for k in locks}; min_rollers={k:999 for k in roller_ids}; wheel_floor={a:0 for a in ('front','rear')}; unexpected_max=0
rows=[]; qframes=[]; frame_times=[]; start_qwheel={k:float(data.qpos[v['q']]) for k,v in wheel_q.items()}
for step in range(int(MAX_RUN/mod.DT)):
    t=step*mod.DT; move_t=t-SETTLE
    vx=float(data.qvel[qfree]); current_gap=mod.OBSTACLE_NEAR_X-(float(data.xpos[vid,0])+2.338); min_gap=min(min_gap,current_gap)
    if move_t<0: vcmd=0.0
    elif trigger_t is None:
        planned=mod.smooth_speed(move_t)
        if current_gap<=TRIGGER_GAP:
            trigger_t=t; trigger_speed=planned; vcmd=planned
        else: vcmd=planned
    else:
        vcmd=max(0.0,float(trigger_speed)-BRAKE_DECEL*(t-trigger_t))
    if trigger_t is not None and stop_rest_t is None and t>trigger_t and abs(vx)<0.01:
        stop_rest_t=t
    target=vcmd/mod.WHEEL_R
    for a in ('front','rear'):
        for aid in wheel_acts[a]: data.ctrl[aid]=target
    mujoco.mj_step(model,data)
    fx=float(data.xpos[fbid,0]); rx=float(data.xpos[rbid,0]); vxpos=float(data.xpos[vid,0])
    fd=fx-base_x['front']; rd=rx-base_x['rear']; vd=vxpos-base_x['vehicle']
    max_sync=max(max_sync,abs(fd-rd)); max_vehicle_slip=max(max_vehicle_slip,abs(vd-(fd+rd)/2))
    w,x,y,z=map(float,data.qpos[qfree+3:qfree+7])
    roll=math.degrees(math.atan2(2*(w*x+y*z),1-2*(x*x+y*y))); pitch=math.degrees(math.asin(max(-1,min(1,2*(w*y-z*x)))))
    max_roll=max(max_roll,abs(roll)); max_pitch=max(max_pitch,abs(pitch))
    for k,v in locks.items():
        lock_drift[k]=max(lock_drift[k],abs(float(data.qpos[v['qwl']])-v['ref'][0])*1000,abs(float(data.qpos[v['qwr']])-v['ref'][1])*1000)
    if step%50==0 or step==int(MAX_RUN/mod.DT)-1:
        contact_roll={k:set() for k in roller_ids}; ground_wheels={a:0 for a in ('front','rear')}; tire_ground={k:0 for k in tire_ids}; unexpected=0
        for ci in range(data.ncon):
            c=data.contact[ci]; a,b=int(c.geom1),int(c.geom2); hit=False
            for axle in ('front','rear'):
                if (a==ground and b in wheel_geoms[axle]) or (b==ground and a in wheel_geoms[axle]): ground_wheels[axle]+=1; hit=True
            if a in tire_key and b in roller_key and tire_key[a]==roller_key[b]: contact_roll[tire_key[a]].add(tuple(sorted((a,b)))); hit=True
            elif b in tire_key and a in roller_key and tire_key[b]==roller_key[a]: contact_roll[tire_key[b]].add(tuple(sorted((a,b)))); hit=True
            elif a in tire_key and b==ground: tire_ground[tire_key[a]]+=1; hit=True
            elif b in tire_key and a==ground: tire_ground[tire_key[b]]+=1; hit=True
            if not hit:
                names=[mujoco.mj_id2name(model,mujoco.mjtObj.mjOBJ_GEOM,g) or '' for g in (a,b)]
                if any('drive_' in n or n.startswith('tire_geom_') for n in names): unexpected+=1
        unexpected_max=max(unexpected_max,unexpected)
        for axle in wheel_floor: wheel_floor[axle]=max(wheel_floor[axle],ground_wheels[axle])
        for k in min_rollers: min_rollers[k]=min(min_rollers[k],len(contact_roll[k]))
        row={'time_s':t,'vehicle_x_m':vxpos,'vehicle_dx_m':vd,'front_platform_dx_m':fd,'rear_platform_dx_m':rd,
             'vehicle_speed_m_s':vx,'commanded_speed_m_s':vcmd,'obstacle_gap_m':mod.OBSTACLE_NEAR_X-(vxpos+2.338),
             'front_rear_sync_error_mm':abs(fd-rd)*1000,'vehicle_platform_slip_mm':abs(vd-(fd+rd)/2)*1000,
             'roll_deg':roll,'pitch_deg':pitch,'front_ground_wheel_contacts':ground_wheels['front'],'rear_ground_wheel_contacts':ground_wheels['rear'],
             'emergency_stop_triggered':trigger_t is not None,'unexpected_contacts':unexpected}
        for k in min_rollers: row[f'{k}_roller_tire_pairs']=len(contact_roll[k]); row[f'{k}_tire_ground_contacts']=tire_ground[k]
        rows.append(row)
    if step%int(round(1/(mod.FPS*mod.DT)))==0:
        qframes.append(data.qpos.copy()); frame_times.append(t)
with (RES/'vehicle_transport_obstacle_stop_v1.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
np.savez_compressed(RES/'vehicle_transport_obstacle_stop_states_v1.npz',qpos=np.asarray(qframes),times=np.asarray(frame_times),frame_rate=np.asarray([mod.FPS]))
final_vx=float(data.qvel[qfree]); final_gap=mod.OBSTACLE_NEAR_X-(float(data.xpos[vid,0])+2.338)
checks={'obstacle_triggered_emergency_stop':trigger_t is not None,'platforms_stop_before_obstacle_margin':min_gap>=0.5 and final_gap>=0.5,
 'vehicle_speed_below_0_01m_s_after_stop':stop_rest_t is not None and stop_rest_t-trigger_t<=0.8 and abs(final_vx)<0.01,
 'front_rear_platform_sync_within_20mm':max_sync<0.020,'vehicle_follows_platforms_within_20mm':max_vehicle_slip<0.020,
 'vehicle_roll_pitch_below_1deg':max_roll<1 and max_pitch<1,'lift_lock_drift_below_0_1mm':max(lock_drift.values())<0.1,
 'six_roller_contacts_per_tire_maintained':all(v>=6 for v in min_rollers.values()),'all_platform_drive_wheels_contact_ground':all(v>=4 for v in wheel_floor.values()),
 'no_tire_returns_to_ground':all(row[f'{k}_tire_ground_contacts']==0 for row in rows for k in tire_ids),'no_unexpected_contacts':unexpected_max==0}
summary={'model':'vehicle_transport_obstacle_stop_v1','scenario':'obstacle enters the transfer corridor; both axle platforms execute a coordinated controlled stop',
 'obstacle':{'near_face_x_m':mod.OBSTACLE_NEAR_X,'trigger_gap_m':TRIGGER_GAP,'minimum_measured_gap_m':min_gap,'final_gap_m':final_gap},
 'braking':{'brake_deceleration_command_m_s2':BRAKE_DECEL,'trigger_time_s':trigger_t,'trigger_speed_m_s':trigger_speed,'time_to_rest_s':(stop_rest_t-trigger_t) if stop_rest_t else None,'final_vehicle_speed_m_s':final_vx,'final_vehicle_dx_m':float(data.xpos[vid,0])-base_x['vehicle']},
 'results':{'max_front_rear_sync_error_mm':max_sync*1000,'max_vehicle_platform_slip_mm':max_vehicle_slip*1000,'max_roll_deg':max_roll,'max_pitch_deg':max_pitch,'max_lock_drift_mm':lock_drift,'minimum_roller_pairs':min_rollers,'max_drive_wheel_ground_contacts':wheel_floor,'unexpected_contacts':unexpected_max,'frames_saved':len(qframes)},
 'checks':checks,'all_checks_passed':all(checks.values()),
 'files':{'mjcf':'simulation/models/vehicle_transport_obstacle_stop_v1.xml','csv':'simulation/results/vehicle_transport_obstacle_stop_v1.csv','states':'simulation/results/vehicle_transport_obstacle_stop_states_v1.npz','summary':'simulation/results/vehicle_transport_obstacle_stop_summary_v1.json'},
 'limitations':['The obstacle stop is driven by a software distance threshold and idealized velocity servos; no real lidar/camera sensor model or communication delay.','Drive motors use ideal velocity actuators, not electrical/motor thermal models.','Vehicle is rigid with no suspension articulation; wheels and tires remain rigid.','Mechanical locks and screw transmissions retain idealized equality constraints.']}
(RES/'vehicle_transport_obstacle_stop_summary_v1.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2)); print('\nCHECKS')
for k,v in checks.items(): print(('PASS' if v else 'FAIL'),k)
print('ALL_CHECKS_PASSED=',summary['all_checks_passed'])
if not summary['all_checks_passed']: raise SystemExit(2)
