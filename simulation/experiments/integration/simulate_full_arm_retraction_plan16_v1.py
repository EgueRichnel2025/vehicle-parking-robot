#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Plan 16: restore all eight arm assemblies, telescope them, retract roller carriages, withdraw platforms."""
from __future__ import annotations
import copy,csv,json,math,xml.etree.ElementTree as ET
from pathlib import Path
import mujoco,numpy as np
ROOT=Path(__file__).resolve().parents[3]; MD=ROOT/'simulation/models'; RES=ROOT/'simulation/results'
BASE_XML=MD/'platform_withdrawal_plan15_v1.xml'
FULL_CAD_XML=MD/'four_wheel_vehicle_lift_v1.xml'
START_XML=MD/'vehicle_deposit_plan14_v1.xml'
START_STATES=RES/'vehicle_deposit_plan14_states_v1.npz'
MODEL=MD/'full_arm_retraction_plan16_v1.xml'
CSV=RES/'full_arm_retraction_plan16_v1.csv'; SUMMARY=RES/'full_arm_retraction_plan16_summary_v1.json'; STATES_OUT=RES/'full_arm_retraction_plan16_states_v1.npz'
DT=.001; SETTLE=.5; CARRIAGE_RETRACT=.400; ARM_RETRACT=.368
RETRACT_SPEED=CARRIAGE_RETRACT/5.0; ARM_SPEED=ARM_RETRACT/5.0; ARM_SERVO_KV=45.0; ARM_SERVO_DAMPING=0.20; ARM_SPEED_CMD=ARM_SPEED*(ARM_SERVO_KV+ARM_SERVO_DAMPING)/ARM_SERVO_KV
DIST=1.50; VMAX=.12; ACC=.10; HOLD=2.0; FPS=30
TACC=VMAX/ACC; DACC=.5*ACC*TACC*TACC; TCRUISE=(DIST-2*DACC)/VMAX; TMOVE=2*TACC+TCRUISE
RETRACT_TIME=5.0; TOTAL=SETTLE+RETRACT_TIME+TMOVE+HOLD; WHEEL_R=.045

STATIC_ARM_TOKENS=('arm_pivot_','arm_root_gusset_','support_arm_main_')
MOVING_ARM_TOKENS=('support_arm_telescopic_','telescopic_wear_strip_','arm_tip_clevis_',
                   'fixed_guide_anchor_','vertical_guide_','mechanical_lock_clevis_','mechanical_lock_pin_')

def speed(t):
    if t<=0:return 0.0
    if t<TACC:return ACC*t
    if t>TMOVE-TACC:return max(0.0,ACC*(TMOVE-t))
    return VMAX

def id_by_name(model,kind,name):
    value=mujoco.mj_name2id(model,kind,name)
    if value<0:raise KeyError(f'MuJoCo {kind} not found: {name}')
    return int(value)
def joint_qpos(model,name):
    j=id_by_name(model,mujoco.mjtObj.mjOBJ_JOINT,name)
    return int(model.jnt_qposadr[j])
def body_id(model,name):return id_by_name(model,mujoco.mjtObj.mjOBJ_BODY,name)
def geom_id(model,name):return id_by_name(model,mujoco.mjtObj.mjOBJ_GEOM,name)
def joint_nq(jtype):return {0:7,1:4,2:1,3:1}[int(jtype)]

def build_model():
    tree=ET.parse(BASE_XML); root=tree.getroot()
    full=ET.parse(FULL_CAD_XML).getroot()
    actuator=root.find('actuator')
    if actuator is None:actuator=ET.SubElement(root,'actuator')
    restored={'static_geoms':0,'moving_geoms':0,'arm_joints':0}
    # Remove the four arm sets retained in the two shared chassis structures.
    # They will be reinserted below under a common, explicit per-module arm host.
    for key in ('fr','fl','rr','rl'):
        module=root.find(f".//body[@name='module_root_{key}']")
        source_root=full.find(f".//body[@name='module_root_{key}']")
        source_structure=source_root.find(f"body[@name='{key}_robot_fixed_structure']") if source_root is not None else None
        if module is None or source_structure is None:raise RuntimeError(f'Missing module or full CAD arm source for {key}')
        shared_structure=root.find(f".//body[@name='{key}_robot_fixed_structure']")
        if shared_structure is not None:
            for geom in list(shared_structure.findall('geom')):
                name=geom.get('name','')
                if any(token in name for token in STATIC_ARM_TOKENS+MOVING_ARM_TOKENS):
                    shared_structure.remove(geom)
        arm_host=ET.SubElement(module,'body',{'name':f'{key}_arm_host','pos':'0 0 0','quat':'1 0 0 0'})
        for arm_index in (0,1):
            moving_names=[]
            for geom in source_structure.findall('geom'):
                name=geom.get('name','')
                arm_tag=f'_1_{arm_index}'
                is_arm_geom=any(token in name for token in STATIC_ARM_TOKENS+MOVING_ARM_TOKENS)
                if not (is_arm_geom and arm_tag in name):continue
                clone=copy.deepcopy(geom)
                if any(token in name for token in STATIC_ARM_TOKENS):
                    arm_host.append(clone);restored['static_geoms']+=1
                else:
                    moving_names.append(clone)
            if not moving_names:raise RuntimeError(f'No moving telescopic geometry found for {key} arm {arm_index}')
            beam=next((g for g in moving_names if f'{key}_support_arm_telescopic_1_{arm_index}' in g.get('name','')),None)
            if beam is None:raise RuntimeError(f'Telescopic beam missing for {key} arm {arm_index}')
            x,y,z=[float(v) for v in beam.get('pos').split()]
            body_name=f'{key}_telescopic_arm_1_{arm_index}'
            joint_name=f'{body_name}_slide'
            arm_body=ET.SubElement(arm_host,'body',{'name':body_name,'pos':f'{x:.9f} {y:.9f} {z:.9f}'})
            ET.SubElement(arm_body,'joint',{'name':joint_name,'type':'slide','axis':'0 -1 0',
                'range':f'0 {ARM_RETRACT:.6f}','limited':'true','damping':f'{ARM_SERVO_DAMPING:.6f}','armature':'0.02'})
            ET.SubElement(arm_body,'inertial',{'pos':'0 0 0','mass':'0.85','diaginertia':'0.012 0.012 0.002'})
            for geom in moving_names:
                pos=[float(v) for v in geom.get('pos','0 0 0').split()]
                geom.set('pos',f'{pos[0]-x:.9f} {pos[1]-y:.9f} {pos[2]-z:.9f}')
                # All arm beams, clevises and guide hardware remain visual CAD
                # proxies in this pass; the slide DOF and commanded travel are real.
                geom.set('contype','0');geom.set('conaffinity','0')
                arm_body.append(geom);restored['moving_geoms']+=1
            ET.SubElement(actuator,'velocity',{'name':f'{body_name}_retract_velocity','joint':joint_name,
                'kv':f'{ARM_SERVO_KV:.3f}','ctrllimited':'true','ctrlrange':f'0 {ARM_SPEED_CMD:.6f}',
                'forcelimited':'true','forcerange':'-900 900'})
            restored['arm_joints']+=1
    if restored['arm_joints']!=8:raise RuntimeError(f'Expected 8 articulated arms, got {restored}')
    # Keep the roller carriage retraction and the withdrawal-only roller collision margin.
    for key in ('fr','fl','rr','rl'):
        carriage=root.find(f".//body[@name='{key}_lift_carriage']")
        if carriage is None:raise KeyError(f'Missing carriage {key}')
        name=f'{key}_carriage_retract_y'
        if carriage.find(f"joint[@name='{name}']") is None:
            ET.SubElement(carriage,'joint',{'name':name,'type':'slide','axis':'0 -1 0',
                'range':f'0 {CARRIAGE_RETRACT:.3f}','limited':'true','damping':'2','armature':'0.05'})
            ET.SubElement(actuator,'velocity',{'name':f'{key}_carriage_retract_velocity','joint':name,
                'kv':'80','ctrllimited':'true','ctrlrange':f'0 {RETRACT_SPEED:.6f}',
                'forcelimited':'true','forcerange':'-1000 1000'})
    for geom in root.findall('.//geom'):
        if 'tread_support_roller_' in (geom.get('name') or ''):geom.set('margin','0')
    ET.indent(root,space='  ');tree.write(MODEL,encoding='unicode',xml_declaration=True)
    return restored

def main():
    restored=build_model()
    model=mujoco.MjModel.from_xml_path(str(MODEL));data=mujoco.MjData(model)
    old_model=mujoco.MjModel.from_xml_path(str(START_XML)); oldq=np.load(START_STATES)['qpos'][-1]
    base_x={'front':1.36,'rear':-1.36}
    # Copy all existing generalized coordinates by name. The two platform free
    # joints are mapped to the longitudinal/vertical slide coordinates.
    for oj in range(old_model.njnt):
        name=mujoco.mj_id2name(old_model,mujoco.mjtObj.mjOBJ_JOINT,oj)
        oldadr=int(old_model.jnt_qposadr[oj])
        if name in ('platform_front_free','platform_rear_free'):
            axle='front' if 'front' in name else 'rear'
            jx=id_by_name(model,mujoco.mjtObj.mjOBJ_JOINT,f'platform_{axle}_slide_x')
            jz=id_by_name(model,mujoco.mjtObj.mjOBJ_JOINT,f'platform_{axle}_slide_z')
            data.qpos[int(model.jnt_qposadr[jx])]=float(oldq[oldadr])-base_x[axle]
            data.qpos[int(model.jnt_qposadr[jz])]=float(oldq[oldadr+2])
            continue
        newj=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,name)
        if newj<0:continue
        newadr=int(model.jnt_qposadr[newj]);n=joint_nq(old_model.jnt_type[oj])
        data.qpos[newadr:newadr+n]=oldq[oldadr:oldadr+n]
    data.qvel[:]=0;data.act[:]=0;data.ctrl[:]=0
    # Plan14 ends with the car deposited and all four lift locks released.
    for key in ('fr','fl','rr','rl'):
        for suffix in ('lock_carriage_raised','lock_wedge_left','lock_wedge_right'):
            eid=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_EQUALITY,f'{key}_{suffix}')
            if eid>=0:data.eq_active[eid]=False
        aid=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_ACTUATOR,f'{key}_lift_pair_drive')
        if aid>=0:model.actuator_gainprm[aid,:]=0;model.actuator_biasprm[aid,:]=0
    mujoco.mj_forward(model,data)
    vehicle=body_id(model,'vehicle_chassis');platforms={a:body_id(model,f'platform_{a}') for a in ('front','rear')}
    free_q=joint_qpos(model,'vehicle_free');start={k:data.xpos[b].copy() for k,b in platforms.items()};vehicle_start=data.xpos[vehicle].copy()
    retract_act={k:id_by_name(model,mujoco.mjtObj.mjOBJ_ACTUATOR,f'{k}_carriage_retract_velocity') for k in ('fr','fl','rr','rl')}
    retract_joint={k:id_by_name(model,mujoco.mjtObj.mjOBJ_JOINT,f'{k}_carriage_retract_y') for k in ('fr','fl','rr','rl')}
    arm_act={};arm_joint={};arm_start_q={}
    for key in ('fr','fl','rr','rl'):
        for a in (0,1):
            name=f'{key}_telescopic_arm_1_{a}'
            j=id_by_name(model,mujoco.mjtObj.mjOBJ_JOINT,f'{name}_slide')
            arm_joint[name]=j;arm_start_q[name]=float(data.qpos[int(model.jnt_qposadr[j])])
            arm_act[name]=id_by_name(model,mujoco.mjtObj.mjOBJ_ACTUATOR,f'{name}_retract_velocity')
    wheel_act={a:[] for a in ('front','rear')};wheel_geoms={a:set() for a in ('front','rear')};wheel_start_q={}
    for a in ('front','rear'):
        for sx in (-1,1):
            for sy in (-1,1):
                base=f'{a}_drive_{sx}_{sy}'
                wheel_act[a].append(id_by_name(model,mujoco.mjtObj.mjOBJ_ACTUATOR,f'{base}_velocity'))
                wheel_geoms[a].add(geom_id(model,f'{base}_tire'))
                j=id_by_name(model,mujoco.mjtObj.mjOBJ_JOINT,f'{base}_hinge')
                wheel_start_q[f'{base}_hinge']=(int(model.jnt_qposadr[j]),float(data.qpos[int(model.jnt_qposadr[j])]))
    tires={k:geom_id(model,f'tire_geom_{k}') for k in ('fr','fl','rr','rl')}
    rollers={k:{geom_id(model,f'{k}_tread_support_roller_1_{a}_{i}') for a in (0,1) for i in range(3)} for k in tires}
    tire_key={g:k for k,g in tires.items()};roller_key={g:k for k,gs in rollers.items() for g in gs}
    ground=geom_id(model,'ground')
    # Body IDs allow endpoint world-coordinate checks for all eight arms.
    arm_bodies={name:body_id(model,name) for name in arm_joint}
    carriage_bodies={k:body_id(model,f'{k}_lift_carriage') for k in retract_act}
    # Initial settle at the deposited state.
    for _ in range(int(SETTLE/DT)):mujoco.mj_step(model,data)
    rows=[];frames=[];frame_times=[];frame_step=int(round(1/(FPS*DT)));nsteps=int(TOTAL/DT)
    max_vehicle_drift=0.;max_roll=max_pitch=0.;max_platform_sync=0.;max_unexpected=0
    min_tire_ground={k:999 for k in tires};final_tire_ground={k:0 for k in tires}
    min_wheel_ground={a:999 for a in ('front','rear')};final_wheel_ground={a:0 for a in ('front','rear')}
    max_roller_pairs={k:0 for k in tires};final_roller_pairs={k:0 for k in tires}
    max_carriage_retract={k:0. for k in retract_act};max_arm_retract={k:0. for k in arm_joint}
    min_tire_ground_after_retract={k:999 for k in tires}
    for step in range(nsteps):
        t=step*DT;rt=t-SETTLE
        car_cmd=RETRACT_SPEED if 0<=rt<RETRACT_TIME else 0.0
        arm_cmd=ARM_SPEED_CMD if 0<=rt<RETRACT_TIME else 0.0
        for k,aid in retract_act.items():data.ctrl[aid]=car_cmd
        for name,aid in arm_act.items():data.ctrl[aid]=arm_cmd
        move_t=t-SETTLE-RETRACT_TIME;v=speed(move_t) if move_t>0 else 0.0
        for axle in ('front','rear'):
            signed=v if axle=='front' else -v
            for aid in wheel_act[axle]:data.ctrl[aid]=signed/WHEEL_R
        mujoco.mj_step(model,data)
        vehicle_pos=data.xpos[vehicle].copy();vehicle_drift=float(np.linalg.norm(vehicle_pos-vehicle_start));max_vehicle_drift=max(max_vehicle_drift,vehicle_drift)
        disp={k:float(data.xpos[b][0]-start[k][0]) for k,b in platforms.items()}
        max_platform_sync=max(max_platform_sync,abs(disp['front']-disp['rear']))
        qw,xq,yq,zq=map(float,data.qpos[free_q+3:free_q+7])
        roll=math.degrees(math.atan2(2*(qw*xq+yq*zq),1-2*(xq*xq+yq*yq)))
        pitch=math.degrees(math.asin(max(-1,min(1,2*(qw*yq-zq*xq)))))
        max_roll=max(max_roll,abs(roll));max_pitch=max(max_pitch,abs(pitch))
        if step%50==0 or step==nsteps-1:
            tire_ground={k:0 for k in tires};roller_pairs={k:set() for k in tires};wheel_ground={a:0 for a in ('front','rear')};unexpected=0
            for ci in range(data.ncon):
                c=data.contact[ci];g1,g2=int(c.geom1),int(c.geom2);hit=False
                if g1 in tire_key and g2==ground:tire_ground[tire_key[g1]]+=1;hit=True
                elif g2 in tire_key and g1==ground:tire_ground[tire_key[g2]]+=1;hit=True
                elif g1 in tire_key and g2 in roller_key and tire_key[g1]==roller_key[g2]:roller_pairs[tire_key[g1]].add(tuple(sorted((g1,g2))));hit=True
                elif g2 in tire_key and g1 in roller_key and tire_key[g2]==roller_key[g1]:roller_pairs[tire_key[g2]].add(tuple(sorted((g1,g2))));hit=True
                for axle in ('front','rear'):
                    if (g1==ground and g2 in wheel_geoms[axle]) or (g2==ground and g1 in wheel_geoms[axle]):wheel_ground[axle]+=1;hit=True
                if not hit:
                    names=[mujoco.mj_id2name(model,mujoco.mjtObj.mjOBJ_GEOM,g) or '' for g in (g1,g2)]
                    if any('drive_' in n or n.startswith('tire_geom_') for n in names):unexpected+=1
            max_unexpected=max(max_unexpected,unexpected)
            for k in tires:
                min_tire_ground[k]=min(min_tire_ground[k],tire_ground[k]);final_tire_ground[k]=tire_ground[k]
                max_roller_pairs[k]=max(max_roller_pairs[k],len(roller_pairs[k]));final_roller_pairs[k]=len(roller_pairs[k])
                if t>=SETTLE+RETRACT_TIME:min_tire_ground_after_retract[k]=min(min_tire_ground_after_retract[k],tire_ground[k])
                qadr=int(model.jnt_qposadr[retract_joint[k]]);max_carriage_retract[k]=max(max_carriage_retract[k],float(data.qpos[qadr]))
            for axle in wheel_ground:min_wheel_ground[axle]=min(min_wheel_ground[axle],wheel_ground[axle]);final_wheel_ground[axle]=wheel_ground[axle]
            arm_values={}
            for name,j in arm_joint.items():
                qadr=int(model.jnt_qposadr[j]);qv=float(data.qpos[qadr]);max_arm_retract[name]=max(max_arm_retract[name],qv);arm_values[name]=qv
            row={'time_s':t,'commanded_arm_retract_m_s':arm_cmd,'commanded_carriage_retract_m_s':car_cmd,
                'commanded_platform_speed_m_s':v,'vehicle_dx_m':float(vehicle_pos[0]-vehicle_start[0]),'vehicle_drift_mm':vehicle_drift*1000,
                'front_platform_dx_m':disp['front'],'rear_platform_dx_m':disp['rear'],'platform_separation_gain_m':disp['front']-disp['rear'],
                'vehicle_z_m':float(vehicle_pos[2]),'roll_deg':roll,'pitch_deg':pitch,'unexpected_contacts':unexpected}
            for k in tires:row[f'{k}_tire_ground_contacts']=tire_ground[k];row[f'{k}_roller_pairs']=len(roller_pairs[k]);row[f'{k}_carriage_retract_m']=float(data.qpos[int(model.jnt_qposadr[retract_joint[k]])])
            for axle in wheel_ground:row[f'{axle}_wheel_ground_contacts']=wheel_ground[axle]
            for name,qv in arm_values.items():row[f'{name}_retract_m']=qv
            rows.append(row)
        if step%frame_step==0:frames.append(data.qpos.copy());frame_times.append(t)
    with CSV.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    np.savez_compressed(STATES_OUT,qpos=np.asarray(frames),times=np.asarray(frame_times),frame_rate=np.asarray([FPS]))
    final_disp={k:float(data.xpos[b][0]-start[k][0]) for k,b in platforms.items()}
    arm_final={name:float(data.qpos[int(model.jnt_qposadr[j])]) for name,j in arm_joint.items()}
    arm_tip_world={}
    for name,b in arm_bodies.items():
        # Original tip plane is local y=0.796 m from the module origin.
        local=np.array([0.0,0.234,0.0]);world=np.asarray(data.xpos[b])+np.asarray(data.xmat[b]).reshape(3,3)@local
        arm_tip_world[name]=world.tolist()
    wheel_roll={name:(1 if name.startswith('front') else -1)*WHEEL_R*(float(data.qpos[qadr])-q0) for name,(qadr,q0) in wheel_start_q.items()}
    wheel_error={name:abs(abs(dist)-abs(final_disp['front' if name.startswith('front') else 'rear'])) for name,dist in wheel_roll.items()}
    carriage_final={k:float(data.qpos[int(model.jnt_qposadr[retract_joint[k]])]) for k in retract_joint}
    # The moving clevis center is 780 mm initially; carriage roller center is 796.5 mm.
    clevis_carriage_offset={name:abs((.780-q)-(.7965-carriage_final[name[:2]])) for name,q in arm_final.items()}
    checks={
      'all_eight_arm_dofs_present':len(arm_joint)==8,
      'all_eight_telescopic_arms_retract_at_least_0_36m':all(q>=.36 for q in arm_final.values()),
      'all_eight_arm_tip_clevises_align_with_carriage_within_25mm':max(clevis_carriage_offset.values())<.025,
      'all_four_roller_carriages_retract_at_least_0_39m':all(q>=.39 for q in carriage_final.values()),
      'roller_tire_contact_released_before_platform_motion':all(row[f'{k}_roller_pairs']==0 for row in rows if row['time_s']>=SETTLE+RETRACT_TIME for k in tires),
      'front_platform_withdraws_at_least_1_4m':final_disp['front']>=1.40,
      'rear_platform_withdraws_at_least_1_4m':final_disp['rear']<=-1.40,
      'vehicle_remains_stationary_within_10mm':max_vehicle_drift<.010,
      'wheel_rotation_matches_platform_travel_within_30mm':max(wheel_error.values())<.030,
      'all_four_tires_remain_grounded_during_withdrawal':all(v>=1 for v in min_tire_ground_after_retract.values()),
      'front_and_rear_platforms_separate_by_at_least_2_8m':final_disp['front']-final_disp['rear']>=2.80,
      'all_platform_drive_wheels_contact_floor_at_end':all(v>=8 for v in final_wheel_ground.values()),
      'all_rollers_clear_of_tires_at_end':all(v==0 for v in final_roller_pairs.values()),
      'vehicle_roll_pitch_below_1deg':max_roll<1 and max_pitch<1,
      'no_unexpected_drive_or_tire_contacts':max_unexpected==0}
    summary={'model':'full_arm_retraction_plan16_v1','description':'restore all eight wheel-support arms, telescope the arms and retract the roller carriages, then withdraw both mobile axle platforms',
      'restored_arm_geometry':restored,
      'trajectory':{'settle_s':SETTLE,'arm_retraction_m':ARM_RETRACT,'arm_target_speed_m_s':ARM_SPEED,'arm_commanded_speed_m_s':ARM_SPEED_CMD,'arm_servo_gain':ARM_SERVO_KV,'arm_joint_damping':ARM_SERVO_DAMPING,'carriage_retraction_m':CARRIAGE_RETRACT,'carriage_retraction_speed_m_s':RETRACT_SPEED,'retraction_s':RETRACT_TIME,'platform_travel_per_side_m':DIST,'platform_speed_m_s':VMAX,'platform_acceleration_m_s2':ACC,'total_duration_s':TOTAL,'timestep_s':DT,'fps':FPS,'frames_saved':len(frames)},
      'results':{'telescopic_arm_retraction_m':arm_final,'carriage_retraction_m':carriage_final,'arm_tip_world_m':arm_tip_world,'arm_clevis_to_carriage_offset_m':clevis_carriage_offset,
        'front_platform_dx_m':final_disp['front'],'rear_platform_dx_m':final_disp['rear'],'platform_separation_gain_m':final_disp['front']-final_disp['rear'],
        'max_vehicle_drift_mm':max_vehicle_drift*1000,'final_tire_ground_contacts':final_tire_ground,'min_tire_ground_contacts_after_retract':min_tire_ground_after_retract,
        'final_platform_wheel_ground_contacts':final_wheel_ground,'final_roller_tire_contacts':final_roller_pairs,'wheel_rolling_error_m':wheel_error,
        'max_vehicle_roll_deg':max_roll,'max_vehicle_pitch_deg':max_pitch,'max_unexpected_contacts':max_unexpected},
      'checks':checks,'all_checks_passed':all(checks.values()),
      'limitations':['The eight telescopic arm slides are kinematic idealized actuators; no deployment screw, double nut, synchronization shaft, backlash, structural bending, guide friction or pin-lock engagement is dynamically modeled.','Arm and guide geometries remain non-colliding visual CAD proxies in this pass; only slide coordinates and carriage/tire contacts are dynamically represented.','Platform translation uses eight ideal wheel velocity servos; electrical motors, gearboxes, current limits and thermal effects are omitted.','Platforms are constrained to longitudinal travel and vertical heave; lateral/holonomic movement and pitch/roll are not represented.','Vehicle and tires are rigid; no suspension compliance or tire deformation. Underbody/CAD collision proxies are provisional. No physical prototype validation.'],
      'files':{'mjcf':str(MODEL.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT)),'summary':str(SUMMARY.relative_to(ROOT)),'states':str(STATES_OUT.relative_to(ROOT))}}
    SUMMARY.write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2));print('CHECKS')
    for k,v in checks.items():print(('PASS' if v else 'FAIL'),k)
    print('ALL_CHECKS_PASSED=',summary['all_checks_passed'])
    if not summary['all_checks_passed']:raise SystemExit(2)

if __name__=='__main__':main()
