#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Plan 14: release locks and lower the vehicle onto the ground after transport."""
from __future__ import annotations
import importlib.util,csv,json,math,xml.etree.ElementTree as ET
from pathlib import Path
import mujoco,numpy as np
ROOT=Path(__file__).resolve().parents[3]; MD=ROOT/'simulation/models'; RES=ROOT/'simulation/results'
BASE=ROOT/'simulation/experiments/integration/simulate_vehicle_transport_plan13_v1.py'
spec=importlib.util.spec_from_file_location('plan13',BASE); p13=importlib.util.module_from_spec(spec); spec.loader.exec_module(p13)
SOURCE_MODEL=MD/'vehicle_transport_plan13_v1.xml'; MODEL=MD/'vehicle_deposit_plan14_v1.xml'; STATES=RES/'vehicle_transport_plan13_states_v1.npz'
CSV=RES/'vehicle_deposit_plan14_v1.csv'; SUMMARY=RES/'vehicle_deposit_plan14_summary_v1.json'; STATES_OUT=RES/'vehicle_deposit_plan14_states_v1.npz'
SETTLE=0.5; LOWER=8.0; VERIFY=2.0; DT=p13.DT; FPS=30; TOTAL=SETTLE+LOWER+VERIFY

def smooth(u):
 u=max(0.,min(1.,u)); return u*u*(3-2*u)
def bodyid(m,n): return p13.body_id(m,n)
def main():
 # Calibrate a 1.30 mm vertical tire offset so the four tires actually meet
 # the ground when the rigid chassis returns to its measured settled height.
 tree=ET.parse(SOURCE_MODEL); root=tree.getroot()
 for key in ('fr','fl','rr','rl'):
  body=root.find(f".//body[@name='vehicle_tire_{key}']")
  if body is None: raise KeyError(f'Missing vehicle tire body {key}')
  pos=[float(x) for x in body.get('pos').split()]; pos[2]-=0.00130
  body.set('pos',' '.join(f'{x:.9f}' for x in pos))
 # The first deposit trial showed the roller support sat 1.2 mm above the
 # nominal tire-ground datum. Lower each roller body by the same 1.30 mm so
 # the tire-to-roller geometry is preserved while the whole support transfers
 # the load down to the road plane.
 roller_count=0
 for body in root.findall('.//body'):
  name=body.get('name','')
  if '_roller_1_' in name and name.split('_roller_1_')[-1].count('_')==1:
   pos=[float(x) for x in body.get('pos').split()]; pos[2]-=0.00130
   body.set('pos',' '.join(f'{x:.9f}' for x in pos)); roller_count+=1
 if roller_count!=24: raise RuntimeError(f'Expected 24 tread-roller bodies, found {roller_count}')
 ET.indent(root,space='  '); tree.write(MODEL,encoding='unicode',xml_declaration=True)
 model=mujoco.MjModel.from_xml_path(str(MODEL)); data=mujoco.MjData(model)
 saved=np.load(STATES); data.qpos[:]=saved['qpos'][-1]; data.qvel[:]=0; data.act[:]=0; data.ctrl[:]=0
 # Name-based addresses keep this script independent from future joint ordering changes.
 free_j=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,'vehicle_free'); free_q=int(model.jnt_qposadr[free_j])
 vehicle=bodyid(model,'vehicle_chassis'); platforms={a:bodyid(model,f'platform_{a}') for a in ('front','rear')}
 module={}; lift_act={}; drive_act={a:[] for a in ('front','rear')}
 for key in ('fr','fl','rr','rl'):
  qcar,dcar=p13.joint_ids(model,f'{key}_carriage_lift_z')[1:]
  qwl=p13.joint_ids(model,f'{key}_wedge_left_y')[1]; qwr=p13.joint_ids(model,f'{key}_wedge_right_y')[1]
  names=[f'{key}_lock_carriage_raised',f'{key}_lock_wedge_left',f'{key}_lock_wedge_right']
  eids=[mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_EQUALITY,n) for n in names]
  if any(e<0 for e in eids): raise KeyError(f'Lock equality missing for {key}')
  # Capture exactly the state at which the vehicle arrived at the deposit bay.
  model.eq_data[eids[0],0]=float(data.qpos[qcar]); model.eq_data[eids[1],0]=float(data.qpos[qwl]); model.eq_data[eids[2],0]=float(data.qpos[qwr])
  data.eq_active[eids]=True
  module[key]={'qcar':qcar,'qwl':qwl,'qwr':qwr,'dcar':dcar,'eids':eids,'start_car':float(data.qpos[qcar]),'start_wl':float(data.qpos[qwl]),'start_wr':float(data.qpos[qwr]),'max_lock_drift_mm':0.0}
  aid=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_ACTUATOR,f'{key}_lift_pair_drive'); lift_act[key]=int(aid)
 saved_gain={k:model.actuator_gainprm[a].copy() for k,a in lift_act.items()}; saved_bias={k:model.actuator_biasprm[a].copy() for k,a in lift_act.items()}
 # Keep the raised vehicle locked and the mobile platforms stationary during the settle phase.
 for aid in lift_act.values(): model.actuator_gainprm[aid]=0.; model.actuator_biasprm[aid]=0.
 for axle in ('front','rear'):
  for sx in (-1,1):
   for sy in (-1,1): drive_act[axle].append(mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_ACTUATOR,f'{axle}_drive_{sx}_{sy}_velocity'))
 mujoco.mj_forward(model,data)
 for _ in range(int(SETTLE/DT)): mujoco.mj_step(model,data)
 vehicle_z_start=float(data.xpos[vehicle,2]); platform_start={a:data.xpos[b].copy() for a,b in platforms.items()}
 tire_ids={k:p13.geom_id(model,f'tire_geom_{k}') for k in ('fr','fl','rr','rl')}
 rollers={k:{p13.geom_id(model,f'{k}_tread_support_roller_1_{ax}_{i}') for ax in (0,1) for i in range(3)} for k in tire_ids}
 tire_to_key={g:k for k,g in tire_ids.items()}; roller_to_key={g:k for k,gs in rollers.items() for g in gs}
 drive_geoms={a:{p13.geom_id(model,f'{a}_drive_{sx}_{sy}_tire') for sx in (-1,1) for sy in (-1,1)} for a in ('front','rear')}
 ground=p13.geom_id(model,'ground'); obstacle=p13.geom_id(model,'transport_safety_obstacle')
 initial_wheel_z={k:float(data.geom_xpos[g,2]) for k,g in tire_ids.items()}
 max_roll=max_pitch=0.; max_platform_drift=0.; max_unexpected=0
 min_ground_contacts={k:999 for k in tire_ids}; max_ground_contacts={k:0 for k in tire_ids}
 max_roller_pairs={k:0 for k in tire_ids}; min_roller_pairs={k:999 for k in tire_ids}
 max_drive_ground={a:0 for a in drive_geoms}; min_drive_ground={a:999 for a in drive_geoms}; final_ground_counts={k:0 for k in tire_ids}; final_drive_ground={a:0 for a in drive_geoms}; lock_engaged_at_start={k:bool(np.all(data.eq_active[v['eids']])) for k,v in module.items()}
 rows=[]; frame_q=[]; frame_t=[]; nsteps=int(TOTAL/DT); frame_step=int(round(1/(FPS*DT)))
 released=False
 for step in range(nsteps):
  t=step*DT
  if t>=SETTLE and not released:
   # Release all four idealized positional locks together, then restore their actuators.
   for key,v in module.items():
    data.eq_active[v['eids']]=False
    aid=lift_act[key]; model.actuator_gainprm[aid]=saved_gain[key]; model.actuator_biasprm[aid]=saved_bias[key]
   released=True
  u=max(0.,t-SETTLE)/LOWER; command=p13.base.SCREW_END*(1-smooth(u)) if hasattr(p13,'base') else (2*math.pi*0.284614788895/0.005)*(1-smooth(u))
  if t<SETTLE: command=0.0
  for key,aid in lift_act.items(): data.ctrl[aid]=command
  for axle in ('front','rear'):
   for aid in drive_act[axle]: data.ctrl[aid]=0.0
  mujoco.mj_step(model,data)
  w,x,y,z=map(float,data.qpos[free_q+3:free_q+7])
  roll=math.degrees(math.atan2(2*(w*x+y*z),1-2*(x*x+y*y))); pitch=math.degrees(math.asin(max(-1,min(1,2*(w*y-z*x)))))
  max_roll=max(max_roll,abs(roll)); max_pitch=max(max_pitch,abs(pitch))
  for key,v in module.items():
   if not released:
    v['max_lock_drift_mm']=max(v['max_lock_drift_mm'],abs(float(data.qpos[v['qwl']])-v['start_wl'])*1000,abs(float(data.qpos[v['qwr']])-v['start_wr'])*1000)
  platform_dx={a:float(np.linalg.norm(data.xpos[b]-platform_start[a])) for a,b in platforms.items()}
  max_platform_drift=max(max_platform_drift,*platform_dx.values())
  if step%50==0 or step==nsteps-1:
   ground_count={k:0 for k in tire_ids}; roller_pairs={k:set() for k in tire_ids}; drive_ground={a:0 for a in drive_geoms}; unexpected=0
   for ci in range(data.ncon):
    c=data.contact[ci]; a,b=int(c.geom1),int(c.geom2); hit=False
    if a in tire_to_key and b==ground: ground_count[tire_to_key[a]]+=1; hit=True
    elif b in tire_to_key and a==ground: ground_count[tire_to_key[b]]+=1; hit=True
    elif a in tire_to_key and b in roller_to_key and tire_to_key[a]==roller_to_key[b]: roller_pairs[tire_to_key[a]].add(tuple(sorted((a,b)))); hit=True
    elif b in tire_to_key and a in roller_to_key and tire_to_key[b]==roller_to_key[a]: roller_pairs[tire_to_key[b]].add(tuple(sorted((a,b)))); hit=True
    for axle in ('front','rear'):
     if (a==ground and b in drive_geoms[axle]) or (b==ground and a in drive_geoms[axle]): drive_ground[axle]+=1; hit=True
    if not hit:
     n=[mujoco.mj_id2name(model,mujoco.mjtObj.mjOBJ_GEOM,g) or '' for g in (a,b)]
     if any('drive_' in x or x.startswith('tire_geom_') for x in n): unexpected+=1
   max_unexpected=max(max_unexpected,unexpected)
   for k in tire_ids:
    min_ground_contacts[k]=min(min_ground_contacts[k],ground_count[k]); max_ground_contacts[k]=max(max_ground_contacts[k],ground_count[k])
    min_roller_pairs[k]=min(min_roller_pairs[k],len(roller_pairs[k])); max_roller_pairs[k]=max(max_roller_pairs[k],len(roller_pairs[k]))
   for a in drive_ground:
    max_drive_ground[a]=max(max_drive_ground[a],drive_ground[a]); min_drive_ground[a]=min(min_drive_ground[a],drive_ground[a])
   final_ground_counts=ground_count.copy(); final_drive_ground=drive_ground.copy()
   row={'time_s':t,'lift_command_rad':command,'vehicle_z_m':float(data.xpos[vehicle,2]),'vehicle_drop_mm':(vehicle_z_start-float(data.xpos[vehicle,2]))*1000,
    'roll_deg':roll,'pitch_deg':pitch,'front_platform_drift_mm':platform_dx['front']*1000,'rear_platform_drift_mm':platform_dx['rear']*1000,
    'unexpected_contacts':unexpected}
   for k in tire_ids:
    row[f'{k}_tire_z_mm']=float(data.geom_xpos[tire_ids[k],2])*1000
    row[f'{k}_tire_ground_contacts']=ground_count[k]; row[f'{k}_roller_pairs']=len(roller_pairs[k]); row[f'{k}_carriage_mm']=float(data.qpos[module[k]['qcar']])*1000
   for a in ('front','rear'): row[f'{a}_drive_ground_contacts']=drive_ground[a]
   rows.append(row)
  if step%frame_step==0: frame_q.append(data.qpos.copy()); frame_t.append(t)
 with CSV.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
 np.savez_compressed(STATES_OUT,qpos=np.asarray(frame_q),times=np.asarray(frame_t),frame_rate=np.asarray([FPS]))
 vehicle_z_final=float(data.xpos[vehicle,2]); baseline_vehicle_z=0.6013717233132161
 final_carriages={k:float(data.qpos[v['qcar']])*1000 for k,v in module.items()}
 checks={'all_four_locks_engaged_at_start':all(lock_engaged_at_start.values()),'all_four_locks_released_for_lowering':all(not np.any(data.eq_active[v['eids']]) for v in module.values()),
  'all_four_carriages_fully_lowered_below_2mm':all(v<2.0 for v in final_carriages.values()),'vehicle_returns_to_baseline_height_within_1mm':abs(vehicle_z_final-baseline_vehicle_z)<0.001,
  'all_four_tires_contact_ground_after_deposit':all(final_ground_counts[k]>=1 for k in tire_ids),
  'all_platform_drive_wheels_contact_floor_at_deposit':all(v>=8 for v in final_drive_ground.values()),'platforms_remain_stationary_within_20mm':max_platform_drift<0.020,
  'vehicle_roll_pitch_below_1deg':max_roll<1 and max_pitch<1,'no_unexpected_drive_or_tire_contacts':max_unexpected==0}
 summary={'model':'vehicle_deposit_plan14_v1','description':'release four lift locks and lower the vehicle onto its own tires at the destination',
  'trajectory':{'settle_s':SETTLE,'lower_s':LOWER,'verify_s':VERIFY,'total_s':TOTAL,'timestep_s':DT,'frames_saved':len(frame_q),'fps':FPS},
  'results':{'raised_vehicle_z_m':vehicle_z_start,'final_vehicle_z_m':vehicle_z_final,'baseline_vehicle_z_m':baseline_vehicle_z,'vehicle_height_return_error_mm':abs(vehicle_z_final-baseline_vehicle_z)*1000,
   'vehicle_drop_mm':(vehicle_z_start-vehicle_z_final)*1000,'final_carriage_lift_mm':final_carriages,'tire_ground_contact_min_counts':min_ground_contacts,'tire_ground_contact_max_counts':max_ground_contacts,'final_tire_ground_contacts':final_ground_counts,'min_platform_drive_ground_contacts':min_drive_ground,'final_platform_drive_ground_contacts':final_drive_ground,
   'roller_tire_contact_min_counts_during_lowering':min_roller_pairs,'roller_tire_contact_max_counts':max_roller_pairs,'max_platform_drift_mm':max_platform_drift*1000,'max_roll_deg':max_roll,'max_pitch_deg':max_pitch,'max_unexpected_contacts':max_unexpected},
  'checks':checks,'all_checks_passed':all(checks.values()),'files':{'mjcf':str(MODEL.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT)),'summary':str(SUMMARY.relative_to(ROOT)),'states':str(STATES_OUT.relative_to(ROOT))},
  'limitations':['Vehicle wheels remain rigidly attached to a rigid chassis; suspension compliance and tire deformation are not modeled.','Screw drive and mechanical locks remain idealized MuJoCo position/equality representations, not real thread or pin mechanics.','Vehicle mass, inertia and load distribution remain provisional; no structural stress, fatigue, contact pressure or physical prototype validation.']}
 SUMMARY.write_text(json.dumps(summary,indent=2)+'\n')
 print(json.dumps(summary,indent=2)); print('CHECKS')
 for k,v in checks.items(): print(('PASS' if v else 'FAIL'),k)
 print('ALL_CHECKS_PASSED=',summary['all_checks_passed'])
 if not summary['all_checks_passed']: raise SystemExit(2)

if __name__=='__main__': main()
