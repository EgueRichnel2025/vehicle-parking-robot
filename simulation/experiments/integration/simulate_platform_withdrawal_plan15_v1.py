#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Plan15: withdraw both axle platforms in opposite longitudinal directions after deposit."""
from __future__ import annotations
import csv,json,math,xml.etree.ElementTree as ET
from pathlib import Path
import mujoco,numpy as np
ROOT=Path(__file__).resolve().parents[3]; MD=ROOT/'simulation/models'; RES=ROOT/'simulation/results'
SOURCE_MODEL=MD/'vehicle_deposit_plan14_v1.xml'; MODEL=MD/'platform_withdrawal_plan15_v1.xml'; STATES=RES/'vehicle_deposit_plan14_states_v1.npz'
CSV=RES/'platform_withdrawal_plan15_v1.csv'; SUMMARY=RES/'platform_withdrawal_plan15_summary_v1.json'; STATES_OUT=RES/'platform_withdrawal_plan15_states_v1.npz'
DT=.001; SETTLE=.5; RETRACT_DIST=.40; RETRACT_SPEED=.08; RETRACT_TIME=RETRACT_DIST/RETRACT_SPEED; DIST=1.50; VMAX=.12; ACC=.10; HOLD=2.0; FPS=30
TACC=VMAX/ACC; DACC=.5*ACC*TACC*TACC; TCRUISE=(DIST-2*DACC)/VMAX; TMOVE=2*TACC+TCRUISE; TOTAL=SETTLE+RETRACT_TIME+TMOVE+HOLD

def jid(m,n):
 j=mujoco.mj_name2id(m,mujoco.mjtObj.mjOBJ_JOINT,n)
 if j<0:raise KeyError(n)
 return int(m.jnt_qposadr[j]),int(m.jnt_dofadr[j])
def gid(m,n):
 x=mujoco.mj_name2id(m,mujoco.mjtObj.mjOBJ_GEOM,n)
 if x<0:raise KeyError(n)
 return int(x)
def bid(m,n):
 x=mujoco.mj_name2id(m,mujoco.mjtObj.mjOBJ_BODY,n)
 if x<0:raise KeyError(n)
 return int(x)
def speed(t):
 if t<=0:return 0.
 if t<TACC:return ACC*t
 if t>TMOVE-TACC:return max(0.,ACC*(TMOVE-t))
 return VMAX

def main():
 # Constrain each platform chassis to longitudinal X translation. This prevents
 # unloaded four-wheel bases from pitching and losing ground contact during retreat.
 tree=ET.parse(SOURCE_MODEL); root=tree.getroot()
 base_x={'front':1.36,'rear':-1.36}
 for axle in ('front','rear'):
  body=root.find(f".//body[@name='platform_{axle}']")
  if body is None: raise KeyError(f'Missing platform body {axle}')
  old=body.find(f"freejoint[@name='platform_{axle}_free']")
  if old is None: raise KeyError(f'Missing free joint for {axle}')
  body.remove(old)
  ET.SubElement(body,'joint',{'name':f'platform_{axle}_slide_x','type':'slide','axis':'1 0 0','range':'-3 3','limited':'true','damping':'8','armature':'0.3'})
  ET.SubElement(body,'joint',{'name':f'platform_{axle}_slide_z','type':'slide','axis':'0 0 1','range':'-0.10 0.10','limited':'true','damping':'2','armature':'0.10'})
 # A bounded longitudinal velocity-servo represents the high-level mobile-base
 # drive command. Wheel joints are simultaneously commanded at matching rolling speed.
 actuator=root.find('actuator')
 if actuator is None: actuator=ET.SubElement(root,'actuator')
 for key in ('fr','fl','rr','rl'):
  carriage=root.find(f".//body[@name='{key}_lift_carriage']")
  if carriage is None: raise KeyError(f'Missing lift carriage {key}')
  ET.SubElement(carriage,'joint',{'name':f'{key}_carriage_retract_y','type':'slide','axis':'0 -1 0','range':f'0 {RETRACT_DIST:.3f}','limited':'true','damping':'2','armature':'0.05'})
  ET.SubElement(actuator,'velocity',{'name':f'{key}_carriage_retract_velocity','joint':f'{key}_carriage_retract_y','kv':'80','ctrllimited':'true','ctrlrange':f'0 {RETRACT_SPEED:.3f}','forcelimited':'true','forcerange':'-1000 1000'})
 # The deposited tires are grounded with a measured ~0.98 mm geometric
 # clearance to each tread roller. Remove only the numerical collision margin
 # from the rollers in this withdrawal-only model, so a positive physical gap
 # is not turned into a spurious solver contact.
 for geom in root.findall('.//geom'):
  if (geom.get('name') or '').endswith('tread_support_roller') or 'tread_support_roller_' in (geom.get('name') or ''):
   geom.set('margin','0')
 ET.indent(root,space='  '); tree.write(MODEL,encoding='unicode',xml_declaration=True)
 old_model=mujoco.MjModel.from_xml_path(str(SOURCE_MODEL))
 model=mujoco.MjModel.from_xml_path(str(MODEL)); data=mujoco.MjData(model)
 # A lightly loaded deposited platform needs extra breakaway torque to overcome
 # static tire-floor friction. Keep the same wheel speed cap and 80 N.m torque limit.
 for axle in ('front','rear'):
  for sx in (-1,1):
   for sy in (-1,1):
    aid=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_ACTUATOR,f'{axle}_drive_{sx}_{sy}_velocity')
    model.actuator_gainprm[aid,0]=8.0; model.actuator_biasprm[aid,2]=-8.0
 pack=np.load(STATES); oldq=pack['qpos'][-1]
 def nq(jt): return {0:7,1:4,2:1,3:1}[int(jt)]
 for oj in range(old_model.njnt):
  name=mujoco.mj_id2name(old_model,mujoco.mjtObj.mjOBJ_JOINT,oj); oldadr=int(old_model.jnt_qposadr[oj])
  if name in ('platform_front_free','platform_rear_free'):
   axle='front' if 'front' in name else 'rear'; new_name=f'platform_{axle}_slide_x'; nj=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,new_name)
   nz=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,f'platform_{axle}_slide_z')
   data.qpos[int(model.jnt_qposadr[nj])]=float(oldq[oldadr])-base_x[axle]
   data.qpos[int(model.jnt_qposadr[nz])]=float(oldq[oldadr+2])
   continue
  nj=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,name)
  if nj<0: continue
  na=int(model.jnt_qposadr[nj]); n=nq(old_model.jnt_type[oj]); data.qpos[na:na+n]=oldq[oldadr:oldadr+n]
 data.qvel[:]=0; data.act[:]=0; data.ctrl[:]=0
 retract_act={k:mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_ACTUATOR,f'{k}_carriage_retract_velocity') for k in ('fr','fl','rr','rl')}
 retract_joint={k:mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,f'{k}_carriage_retract_y') for k in ('fr','fl','rr','rl')}
 mujoco.mj_forward(model,data)
 vehicle=bid(model,'vehicle_chassis'); platforms={a:bid(model,f'platform_{a}') for a in ('front','rear')}
 free_j=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,'vehicle_free'); free_q=int(model.jnt_qposadr[free_j])
 start={k:data.xpos[b].copy() for k,b in platforms.items()}; vehicle_start=data.xpos[vehicle].copy()
 wheel_joint_q={}; wheel_start_q={}
 wheel_act={a:[] for a in ('front','rear')}; wheel_geoms={a:[] for a in ('front','rear')}
 for a in ('front','rear'):
  for sx in (-1,1):
   for sy in (-1,1):
    name=f'{a}_drive_{sx}_{sy}'
    wheel_act[a].append(mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_ACTUATOR,f'{name}_velocity'))
    wheel_geoms[a].append(gid(model,f'{name}_tire'))
    joint_name=f'{name}_hinge'; jid=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,joint_name); qadr=int(model.jnt_qposadr[jid]); wheel_joint_q[joint_name]=qadr; wheel_start_q[joint_name]=float(data.qpos[qadr])
 tire_ids={k:gid(model,f'tire_geom_{k}') for k in ('fr','fl','rr','rl')}
 roller_ids={k:{gid(model,f'{k}_tread_support_roller_1_{ax}_{i}') for ax in (0,1) for i in range(3)} for k in tire_ids}
 tire_to_key={g:k for k,g in tire_ids.items()}; roller_to_key={g:k for k,gs in roller_ids.items() for g in gs}
 ground=gid(model,'ground')
 # Lift locks remain released after Plan14. The car tires should already support the car on the floor.
 nsteps=int(TOTAL/DT); frame_step=int(round(1/(FPS*DT))); frames=[]; frame_times=[]; rows=[]
 min_tire_ground={k:999 for k in tire_ids}; final_tire_ground={k:0 for k in tire_ids}
 final_drive_ground={a:0 for a in wheel_geoms}; min_drive_ground={a:999 for a in wheel_geoms}
 max_vehicle_drift=0.; max_roll=max_pitch=0.; max_platform_sync=0.; max_unexpected=0
 max_roller_pairs={k:0 for k in tire_ids}; min_roller_pairs={k:999 for k in tire_ids}; final_roller_pairs={k:0 for k in tire_ids}; max_retract={k:0.0 for k in tire_ids}; min_tire_ground_after_retract={k:999 for k in tire_ids}
 for step in range(nsteps):
  t=step*DT
  retract_t=t-SETTLE
  # First pull all four roller carriages inwards from the tire treads.
  retract_cmd=RETRACT_SPEED if 0 <= retract_t < RETRACT_TIME else 0.0
  for k in retract_act: data.ctrl[retract_act[k]]=retract_cmd
  move_t=t-SETTLE-RETRACT_TIME
  v=speed(move_t) if move_t>0 else 0.0
  # After the rollers have cleared the tires, withdraw both platforms outward.
  for a in ('front','rear'):
   signed_v=(v if a=='front' else -v)
   cmd=signed_v/.045
   for aid in wheel_act[a]:data.ctrl[aid]=cmd
  mujoco.mj_step(model,data)
  pos={k:data.xpos[b].copy() for k,b in platforms.items()}; veh=data.xpos[vehicle].copy()
  displacement={k:float(pos[k][0]-start[k][0]) for k in platforms}
  vehicle_drift=float(np.linalg.norm(veh-vehicle_start)); max_vehicle_drift=max(max_vehicle_drift,vehicle_drift)
  sync=max(abs(displacement['front']-DIST),abs(displacement['rear']+DIST)); max_platform_sync=max(max_platform_sync,sync)
  w,x,y,z=map(float,data.qpos[free_q+3:free_q+7]); roll=math.degrees(math.atan2(2*(w*x+y*z),1-2*(x*x+y*y))); pitch=math.degrees(math.asin(max(-1,min(1,2*(w*y-z*x)))))
  max_roll=max(max_roll,abs(roll)); max_pitch=max(max_pitch,abs(pitch))
  if step%50==0 or step==nsteps-1:
   tg={k:0 for k in tire_ids}; rg={k:set() for k in tire_ids}; dg={a:0 for a in ('front','rear')}; unexpected=0
   for ci in range(data.ncon):
    c=data.contact[ci]; a,b=int(c.geom1),int(c.geom2); hit=False
    if a in tire_to_key and b==ground:tg[tire_to_key[a]]+=1;hit=True
    elif b in tire_to_key and a==ground:tg[tire_to_key[b]]+=1;hit=True
    elif a in tire_to_key and b in roller_to_key and tire_to_key[a]==roller_to_key[b]:rg[tire_to_key[a]].add(tuple(sorted((a,b))));hit=True
    elif b in tire_to_key and a in roller_to_key and tire_to_key[b]==roller_to_key[a]:rg[tire_to_key[b]].add(tuple(sorted((a,b))));hit=True
    for ax in ('front','rear'):
     if (a==ground and b in wheel_geoms[ax]) or (b==ground and a in wheel_geoms[ax]):dg[ax]+=1;hit=True
    if not hit:
     names=[mujoco.mj_id2name(model,mujoco.mjtObj.mjOBJ_GEOM,g) or '' for g in (a,b)]
     if any('drive_' in n or n.startswith('tire_geom_') for n in names):unexpected+=1
   max_unexpected=max(max_unexpected,unexpected)
   for k in tire_ids:
    qadr=int(model.jnt_qposadr[retract_joint[k]]); max_retract[k]=max(max_retract[k],float(data.qpos[qadr]))
    min_tire_ground[k]=min(min_tire_ground[k],tg[k]); final_tire_ground[k]=tg[k]
    if t>=SETTLE+RETRACT_TIME: min_tire_ground_after_retract[k]=min(min_tire_ground_after_retract[k],tg[k])
    min_roller_pairs[k]=min(min_roller_pairs[k],len(rg[k]));max_roller_pairs[k]=max(max_roller_pairs[k],len(rg[k]));final_roller_pairs[k]=len(rg[k])
   for a in dg:min_drive_ground[a]=min(min_drive_ground[a],dg[a]);final_drive_ground[a]=dg[a]
   rows.append({'time_s':t,'commanded_front_speed_m_s':v,'commanded_rear_speed_m_s':-v,
    'front_platform_dx_m':displacement['front'],'rear_platform_dx_m':displacement['rear'],
    'vehicle_dx_m':float(veh[0]-vehicle_start[0]),'vehicle_drift_mm':vehicle_drift*1000,
    'front_rear_separation_error_mm':abs(displacement['front']-displacement['rear']-2*DIST)*1000,
    'vehicle_z_m':float(veh[2]),'roll_deg':roll,'pitch_deg':pitch,**{f'{k}_carriage_retract_m':float(data.qpos[int(model.jnt_qposadr[retract_joint[k]])]) for k in tire_ids},
    'unexpected_contacts':unexpected,**{f'{k}_ground_contacts':tg[k] for k in tire_ids},
    **{f'{k}_roller_pairs':len(rg[k]) for k in tire_ids},**{f'{a}_drive_ground_contacts':dg[a] for a in dg}})
  if step%frame_step==0:frames.append(data.qpos.copy());frame_times.append(t)
 with CSV.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 np.savez_compressed(STATES_OUT,qpos=np.asarray(frames),times=np.asarray(frame_times),frame_rate=np.asarray([FPS]))
 final_disp={k:float(data.xpos[b][0]-start[k][0]) for k,b in platforms.items()}
 wheel_roll_distance={name:(1.0 if name.startswith('front') else -1.0)*0.045*(float(data.qpos[qadr])-wheel_start_q[name]) for name,qadr in wheel_joint_q.items()}
 wheel_roll_error={name:abs(abs(dist)-abs(final_disp['front' if name.startswith('front') else 'rear'])) for name,dist in wheel_roll_distance.items()}
 checks={'all_four_roller_carriages_retract_at_least_0_39m':all(float(data.qpos[int(model.jnt_qposadr[retract_joint[k]])])>=0.39 for k in tire_ids),
  'roller_tire_contact_released_before_platform_motion':all(row[f'{k}_roller_pairs']==0 for row in rows if row['time_s']>=SETTLE+RETRACT_TIME for k in tire_ids),
  'front_platform_withdraws_at_least_1_4m':final_disp['front']>=1.40,
  'rear_platform_withdraws_at_least_1_4m':final_disp['rear']<=-1.40,
  'vehicle_remains_stationary_within_10mm':max_vehicle_drift<0.010,
  'wheel_rotation_matches_platform_travel_within_30mm':max(wheel_roll_error.values())<0.030,
  'all_four_tires_remain_grounded_during_platform_withdrawal':all(v>=1 for v in min_tire_ground_after_retract.values()),
  'front_and_rear_platforms_separate_by_at_least_2_8m':final_disp['front']-final_disp['rear']>=2.80,
  'all_four_car_tires_remain_grounded_at_end':all(v>=1 for v in final_tire_ground.values()),
  'all_platform_drive_wheels_contact_floor_at_end':all(v>=8 for v in final_drive_ground.values()),
  'all_platforms_clear_of_tire_rollers_at_end':all(v==0 for v in final_roller_pairs.values()),
  'vehicle_roll_pitch_below_1deg':max_roll<1 and max_pitch<1,
  'no_unexpected_drive_or_tire_contacts':max_unexpected==0}
 summary={'model':'platform_withdrawal_plan15_v1','description':'after deposit, front and rear mobile platforms retreat in opposite longitudinal directions',
  'trajectory':{'carriage_retract_distance_m':RETRACT_DIST,'carriage_retract_speed_m_s':RETRACT_SPEED,'carriage_retract_s':RETRACT_TIME,'distance_per_platform_m':DIST,'speed_m_s':VMAX,'acceleration_m_s2':ACC,'movement_s':TMOVE,'total_s':TOTAL,'fps':FPS,'frames_saved':len(frames),'timestep_s':DT},
  'results':{'final_carriage_retraction_m':{k:float(data.qpos[int(model.jnt_qposadr[retract_joint[k]])]) for k in tire_ids},'front_platform_dx_m':final_disp['front'],'rear_platform_dx_m':final_disp['rear'],'platform_separation_gain_m':final_disp['front']-final_disp['rear'],
   'max_vehicle_drift_mm':max_vehicle_drift*1000,'final_vehicle_drift_mm':float(np.linalg.norm(data.xpos[vehicle]-vehicle_start))*1000,
   'final_tire_ground_contacts':final_tire_ground,'min_tire_ground_contacts_after_retract':min_tire_ground_after_retract,'final_platform_drive_ground_contacts':final_drive_ground,'wheel_rolling_distance_m':wheel_roll_distance,'wheel_rolling_error_m':wheel_roll_error,
   'final_roller_tire_contacts':final_roller_pairs,'max_vehicle_roll_deg':max_roll,'max_vehicle_pitch_deg':max_pitch,'max_unexpected_contacts':max_unexpected},
  'checks':checks,'all_checks_passed':all(checks.values()),
  'limitations':['Platform chassis are constrained to longitudinal X translation and vertical heave while remaining level; lateral/holonomic motion and pitch/roll articulation are not represented. The roller carriage bodies retract on a slide joint, but the separate main/telescopic arm visual proxies remain non-colliding and are not modeled as physical sliding telescopic members.','Platform translation is produced by eight ideal wheel velocity servos interacting with ground contacts; the wheel actuators are idealized and do not represent an electrical motor, reducer, gearbox, current limits, thermal effects or a real traction controller.','Vehicle chassis and tires are rigid and suspension articulation is omitted.','The CAD proxy and underbody geometry are provisional; no structural or physical prototype validation.'],
  'files':{'mjcf':str(MODEL.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT)),'summary':str(SUMMARY.relative_to(ROOT)),'states':str(STATES_OUT.relative_to(ROOT))}}
 SUMMARY.write_text(json.dumps(summary,indent=2)+'\n')
 print(json.dumps(summary,indent=2));print('CHECKS')
 for k,v in checks.items():print(('PASS' if v else 'FAIL'),k)
 print('ALL_CHECKS_PASSED=',summary['all_checks_passed'])
 if not summary['all_checks_passed']:raise SystemExit(2)

if __name__=='__main__': main()
