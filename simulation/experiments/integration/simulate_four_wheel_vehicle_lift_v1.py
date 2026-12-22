#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Four-module, rigid-vehicle coordinated lift test built from CAD-aligned V10."""
from __future__ import annotations
import copy, csv, importlib.util, json, math, xml.etree.ElementTree as ET
from pathlib import Path
import mujoco
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
MODEL_DIR=ROOT/'simulation/models'; RESULT_DIR=ROOT/'simulation/results'
BASE_SCRIPT=ROOT/'simulation/experiments/dynamics/cad_aligned_lift_mujoco_v10.py'
XML_OUT=MODEL_DIR/'four_wheel_vehicle_lift_v1.xml'
SUMMARY_OUT=RESULT_DIR/'four_wheel_vehicle_lift_summary_v1.json'
CSV_OUT=RESULT_DIR/'four_wheel_vehicle_lift_v1.csv'
STATES_OUT=RESULT_DIR/'four_wheel_vehicle_lift_states_v1.npz'
RESULT_DIR.mkdir(parents=True,exist_ok=True)

WHEELBASE=2.720
FRONT_TRACK=1.593
REAR_TRACK=1.603
LOCAL_WHEEL_Y=0.7965
TIRE_RADIUS=0.31725
VEHICLE_MASS=1600.0
CHASSIS_MASS=1400.0
TIRE_MASS=50.0
VEHICLE_Z0=0.600
WHEEL_LOCAL_Z=TIRE_RADIUS-VEHICLE_Z0

spec=importlib.util.spec_from_file_location('cad_aligned_lift_v10',BASE_SCRIPT)
base=importlib.util.module_from_spec(spec); spec.loader.exec_module(base)

MODULES=[
    {'key':'fr','label':'front_right','x':WHEELBASE/2,'y':0.0,'yaw':0.0,'track':FRONT_TRACK,'side':'right','axle':'front'},
    {'key':'fl','label':'front_left','x':WHEELBASE/2,'y':0.0,'yaw':math.pi,'track':FRONT_TRACK,'side':'left','axle':'front'},
    {'key':'rr','label':'rear_right','x':-WHEELBASE/2,'y':(REAR_TRACK/2-LOCAL_WHEEL_Y),'yaw':0.0,'track':REAR_TRACK,'side':'right','axle':'rear'},
    {'key':'rl','label':'rear_left','x':-WHEELBASE/2,'y':-(REAR_TRACK/2-LOCAL_WHEEL_Y),'yaw':math.pi,'track':REAR_TRACK,'side':'left','axle':'rear'},
]

MODULE_BODY_NAMES=('robot_fixed_structure','lift_carriage','wedge_0','wedge_1','screw_0','screw_1','line_shaft','sync_shaft')

def prefixed_copy(elem: ET.Element,prefix: str) -> ET.Element:
    out=copy.deepcopy(elem); mapping={}
    for node in out.iter():
        old=node.get('name')
        if old:
            mapping[old]=prefix+old
    reference_attrs={'joint','joint1','joint2','body1','body2','site1','site2','geom1','geom2','tendon1','tendon2'}
    for node in out.iter():
        for key,value in list(node.attrib.items()):
            if key=='name' and value in mapping:
                node.set(key,mapping[value])
            elif value in mapping:
                node.set(key,mapping[value])
            elif key in reference_attrs and value:
                node.set(key,prefix+value)
    return out

def build_xml() -> dict:
    metadata=base.build_model()
    source=ET.parse(base.XML_OUT).getroot()
    source_wb=source.find('worldbody'); source_eq=source.find('equality'); source_act=source.find('actuator')
    if source_wb is None or source_eq is None or source_act is None: raise RuntimeError('Base V10 MJCF incomplete')
    bodies={b.get('name'):b for b in source_wb.findall('body')}
    for n in MODULE_BODY_NAMES:
        if n not in bodies: raise KeyError(f'Missing module body {n}')
    tire_source=source_wb.find("body[@name='tire_wheel']/geom[@name='tire_geom']")
    if tire_source is None: raise KeyError('Missing reference tire geometry')

    root=ET.Element('mujoco',{'model':'four_wheel_vehicle_lift_v1'})
    for tag in ('compiler','option','visual','default','asset'):
        el=source.find(tag)
        if el is not None: root.append(copy.deepcopy(el))
    wb=ET.SubElement(root,'worldbody')
    ET.SubElement(wb,'light',{'pos':'0 -4 7','dir':'0.1 0.2 -1','diffuse':'0.85 0.85 0.85'})
    ET.SubElement(wb,'light',{'pos':'0 4 6','dir':'0 -0.4 -1','diffuse':'0.45 0.45 0.45'})
    ET.SubElement(wb,'geom',{'name':'ground','type':'plane','size':'6 5 0.1','rgba':'0.82 0.85 0.88 1','contype':'1','conaffinity':'2','friction':'1.2 0.01 0.001'})

    # One free chassis rigid body. Four fixed wheel bodies are fused into it;
    # their nominal corner masses sum to 200 kg and the chassis carries 1400 kg.
    vehicle=ET.SubElement(wb,'body',{'name':'vehicle_chassis','pos':f'0 0 {VEHICLE_Z0:.9f}'})
    ET.SubElement(vehicle,'freejoint',{'name':'vehicle_free'})
    ET.SubElement(vehicle,'inertial',{'pos':'0 0 0','mass':str(CHASSIS_MASS),'diaginertia':'620 2650 3000'})
    ET.SubElement(vehicle,'geom',{'name':'vehicle_body_visual','type':'box','pos':'0 0 0','size':'1.78 0.72 0.105','rgba':'0.22 0.28 0.34 1','contype':'0','conaffinity':'0'})
    tire_names={}
    for m in MODULES:
        key=m['key']; side=1 if m['side']=='right' else -1
        track=m['track']; x=m['x']; y=side*track/2
        tire_body=ET.SubElement(vehicle,'body',{'name':f'vehicle_tire_{key}','pos':f'{x:.9f} {y:.9f} {WHEEL_LOCAL_Z:.9f}'})
        ET.SubElement(tire_body,'inertial',{'pos':'0 0 0','mass':str(TIRE_MASS),'diaginertia':'2.0 2.0 1.0'})
        tire=copy.deepcopy(tire_source); tire.set('name',f'tire_geom_{key}'); tire.set('mass','0.001')
        tire_body.append(tire); tire_names[key]=f'tire_geom_{key}'

    module_records={}
    eq_container=ET.SubElement(root,'equality')
    actuator_container=ET.SubElement(root,'actuator')
    for m in MODULES:
        key=m['key']; prefix=f'{key}_'
        quat='0 0 0 1' if abs(m['yaw'])>1e-6 else '1 0 0 0'
        wrapper=ET.SubElement(wb,'body',{'name':f'module_root_{key}','pos':f"{m['x']:.9f} {m['y']:.9f} 0",'quat':quat})
        for name in MODULE_BODY_NAMES:
            wrapper.append(prefixed_copy(bodies[name],prefix))
        for eq in source_eq.findall('joint'):
            eq_container.append(prefixed_copy(eq,prefix))
        for actuator in list(source_act):
            actuator_container.append(prefixed_copy(actuator,prefix))
        module_records[key]={
            'label':m['label'],'tire_geom':tire_names[key],
            'carriage_joint':prefix+'carriage_lift_z','wedge_joints':[prefix+'wedge_left_y',prefix+'wedge_right_y'],
            'line_joint':prefix+'line_shaft_theta','actuator':prefix+'lift_pair_drive',
            'lock_equalities':[prefix+'lock_carriage_raised',prefix+'lock_wedge_left',prefix+'lock_wedge_right'],
            'roller_geoms':[prefix+f'tread_support_roller_1_{a}_{i}' for a in (0,1) for i in range(3)],
            'wedge_geoms':[prefix+f'lift_wedge_1_{a}' for a in (0,1)],
            'pad_geoms':[prefix+f'wedge_follower_pad_1_{a}{dx}' for a in (0,1) for dx in ('__40','_40')],
            'transform':{'translation_m':[m['x'],m['y'],0.0],'yaw_deg':round(math.degrees(m['yaw']),3),
                         'wheel_center_m':[m['x'],(1 if m['side']=='right' else -1)*m['track']/2,TIRE_RADIUS]}}
    ET.indent(root,space='  ')
    XML_OUT.write_text(ET.tostring(root,encoding='unicode')+'\n',encoding='utf-8')
    return {'base_module_metadata':metadata,'modules':module_records,'tire_geom_names':list(tire_names.values()),'xml_path':str(XML_OUT.relative_to(ROOT))}

def jid(m,name):
    i=mujoco.mj_name2id(m,mujoco.mjtObj.mjOBJ_JOINT,name)
    if i<0: raise KeyError(f'Missing joint {name}')
    return int(m.jnt_qposadr[i]),int(m.jnt_dofadr[i])
def gid(m,name):
    i=mujoco.mj_name2id(m,mujoco.mjtObj.mjOBJ_GEOM,name)
    if i<0: raise KeyError(f'Missing geom {name}')
    return i

def euler_roll_pitch(q):
    w,x,y,z=map(float,q)
    roll=math.atan2(2*(w*x+y*z),1-2*(x*x+y*y))
    pitch=math.asin(max(-1.0,min(1.0,2*(w*y-z*x))))
    return math.degrees(roll),math.degrees(pitch)

def smooth(u):
    u=max(0.0,min(1.0,u)); return u*u*(3-2*u)

def simulate(model,metadata):
    d=mujoco.MjData(model); mujoco.mj_resetData(model,d); mujoco.mj_forward(model,d)
    free_id=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,'vehicle_free'); free_q=int(model.jnt_qposadr[free_id])
    vehicle_id=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_BODY,'vehicle_chassis')
    modules={}
    for key,rec in metadata['modules'].items():
        qcar,dcar=jid(model,rec['carriage_joint']); qwl,dwl=jid(model,rec['wedge_joints'][0]); qwr,dwr=jid(model,rec['wedge_joints'][1]); qline,_=jid(model,rec['line_joint'])
        aid=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_ACTUATOR,rec['actuator'])
        eqids=[mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_EQUALITY,n) for n in rec['lock_equalities']]
        if aid<0 or any(i<0 for i in eqids): raise RuntimeError(f'Incomplete actuator/equality for {key}')
        modules[key]={**rec,'qcar':qcar,'qwl':qwl,'qwr':qwr,'qline':qline,'dwl':dwl,'dwr':dwr,'aid':aid,'eqids':eqids,
                      'tire_id':gid(model,rec['tire_geom']),'roller_ids':{gid(model,n) for n in rec['roller_geoms']},
                      'wedge_ids':{gid(model,n) for n in rec['wedge_geoms']},'pad_ids':{gid(model,n) for n in rec['pad_geoms']}}
    ground_id=gid(model,'ground')
    saved={k:(model.actuator_gainprm[v['aid']].copy(),model.actuator_biasprm[v['aid']].copy()) for k,v in modules.items()}
    settle,lift_s,hold,lower_s,final=1.0,8.0,1.0,8.0,3.0
    lift_start=settle; lift_end=settle+lift_s; hold_end=lift_end+hold; lower_end=hold_end+lower_s
    total=settle+lift_s+hold+lower_s+final
    refs={}; locks={k:False for k in modules}; motors_off={k:False for k in modules}
    max_carriage={k:0.0 for k in modules}; max_contacts={k:0 for k in modules}; max_torque={k:0.0 for k in modules}
    max_lock_drift={k:0.0 for k in modules}; max_unexpected=0; max_sync=0.0; max_roll=0.0; max_pitch=0.0
    rows=[]; peak_lift={k:0.0 for k in modules}; hold_floor_clear={k:True for k in modules}; peak_vehicle_rise=0.0
    frame_qpos=[]; frame_times=[]; last_frame=-1; frame_rate=30
    baseline_vehicle_z=None; baseline_wheel_z={}; final_vehicle_z=None; final_wheel_z={}
    sample_steps=set(range(0,int(total/base.SIM_DT),50)); sample_steps.add(int(total/base.SIM_DT)-1)
    for step in range(int(total/base.SIM_DT)):
        t=step*base.SIM_DT
        if t<lift_start: cmd=0.0
        elif t<lift_end: cmd=base.SCREW_END*smooth((t-lift_start)/lift_s)
        elif t<hold_end: cmd=base.SCREW_END
        elif t<lower_end: cmd=base.SCREW_END*(1-smooth((t-hold_end)/lower_s))
        else: cmd=0.0
        for key,v in modules.items():
            if t>=lift_end and not locks[key]:
                if (float(d.qpos[v['qcar']])>=0.0399 and
                    float(d.qpos[v['qwl']])>=base.WEDGE_STROKE*0.999 and
                    float(d.qpos[v['qwr']])>=base.WEDGE_STROKE*0.999 and
                    abs(float(d.qvel[v['dwl']]))<0.05 and abs(float(d.qvel[v['dwr']]))<0.05):
                    # Lock at the measured reached state, not the nominal endpoint.
                    d.eq_active[v['eqids'][0]]=True
                    d.eq_active[v['eqids'][1]]=True; d.eq_active[v['eqids'][2]]=True
                    model.eq_data[v['eqids'][0],0]=float(d.qpos[v['qcar']])
                    model.eq_data[v['eqids'][1],0]=float(d.qpos[v['qwl']])
                    model.eq_data[v['eqids'][2],0]=float(d.qpos[v['qwr']])
                    locks[key]=True; refs[key]=(float(d.qpos[v['qwl']]),float(d.qpos[v['qwr']]))
            if locks[key] and t<hold_end and not motors_off[key]:
                model.actuator_gainprm[v['aid']]=0.0; model.actuator_biasprm[v['aid']]=0.0; motors_off[key]=True
            if t>=hold_end and motors_off[key]:
                d.eq_active[v['eqids']]=False
                model.actuator_gainprm[v['aid']]=saved[key][0]; model.actuator_biasprm[v['aid']]=saved[key][1]; motors_off[key]=False
            d.ctrl[v['aid']]=cmd
            max_carriage[key]=max(max_carriage[key],float(d.qpos[v['qcar']]))
        mujoco.mj_step(model,d)
        frame_index=int(round(t*frame_rate))
        if frame_index < int(total*frame_rate) and frame_index > last_frame:
            frame_qpos.append(d.qpos.copy()); frame_times.append(t); last_frame=frame_index
        for key,v in modules.items():
            max_torque[key]=max(max_torque[key],abs(float(d.actuator_force[v['aid']])))
            if key in refs and t<hold_end:
                max_lock_drift[key]=max(max_lock_drift[key],abs(float(d.qpos[v['qwl']])-refs[key][0])*1000,
                                         abs(float(d.qpos[v['qwr']])-refs[key][1])*1000)
        # Rigid-body attitude and global height.
        roll,pitch=euler_roll_pitch(d.qpos[free_q+3:free_q+7]); max_roll=max(max_roll,abs(roll)); max_pitch=max(max_pitch,abs(pitch))
        vz=float(d.xpos[vehicle_id,2]); peak_vehicle_rise=max(peak_vehicle_rise,(vz-VEHICLE_Z0)*1000)
        # Synchronization across all eight wedge sliders in their local frames.
        all_wedges=[float(d.qpos[v[k]]) for v in modules.values() for k in ('qwl','qwr')]
        max_sync=max(max_sync,(max(all_wedges)-min(all_wedges))*1000)
        if step in sample_steps:
            wheel_lifts={}; ground_counts={}; contact_pairs={k:set() for k in modules}; wedge_pairs={k:set() for k in modules}; unexpected=0
            tire_to_key={v['tire_id']:k for k,v in modules.items()}
            roller_to_key={rid:k for k,v in modules.items() for rid in v['roller_ids']}
            wedge_to_key={wid:k for k,v in modules.items() for wid in v['wedge_ids']}
            pad_to_key={pid:k for k,v in modules.items() for pid in v['pad_ids']}
            for ci in range(d.ncon):
                c=d.contact[ci]; a,b=int(c.geom1),int(c.geom2); pair={a,b}
                hit=False
                # Tire-to-ground supports.
                if ((a in tire_to_key and b==ground_id) or (b in tire_to_key and a==ground_id)):
                    key=tire_to_key[a if a in tire_to_key else b]; ground_counts[key]=ground_counts.get(key,0)+1; hit=True
                # The six roller/tire contact pairs for each corner.
                elif a in tire_to_key and b in roller_to_key and tire_to_key[a]==roller_to_key[b]:
                    key=tire_to_key[a]; contact_pairs[key].add(tuple(sorted(pair))); hit=True
                elif b in tire_to_key and a in roller_to_key and tire_to_key[b]==roller_to_key[a]:
                    key=tire_to_key[b]; contact_pairs[key].add(tuple(sorted(pair))); hit=True
                # Wedge/follower-pad contacts within each module.
                elif a in wedge_to_key and b in pad_to_key and wedge_to_key[a]==pad_to_key[b]:
                    key=wedge_to_key[a]; wedge_pairs[key].add(tuple(sorted(pair))); hit=True
                elif b in wedge_to_key and a in pad_to_key and wedge_to_key[b]==pad_to_key[a]:
                    key=wedge_to_key[b]; wedge_pairs[key].add(tuple(sorted(pair))); hit=True
                if not hit: unexpected+=1
            max_unexpected=max(max_unexpected,unexpected)
            for key,v in modules.items():
                n=len(contact_pairs[key]); max_contacts[key]=max(max_contacts[key],n)
                tire_z=float(d.geom_xpos[v['tire_id'],2])
                wheel_lifts[key]=(tire_z*TIRE_RADIUS*0+ (tire_z-TIRE_RADIUS)*1000)
                peak_lift[key]=max(peak_lift[key],(tire_z-TIRE_RADIUS)*1000)
                gc=ground_counts.get(key,0)
                if lift_end<=t<hold_end and gc>0: hold_floor_clear[key]=False
            if abs(t-settle)<0.0006:
                baseline_vehicle_z=vz
                baseline_wheel_z={k:float(d.geom_xpos[v['tire_id'],2]) for k,v in modules.items()}
            if step==int(total/base.SIM_DT)-1:
                final_vehicle_z=vz; final_wheel_z={k:float(d.geom_xpos[v['tire_id'],2]) for k,v in modules.items()}
            row={'time_s':t,'vehicle_z_m':vz,'vehicle_rise_mm':(vz-VEHICLE_Z0)*1000,'roll_deg':roll,'pitch_deg':pitch,
                 'max_wedge_sync_error_mm':(max(all_wedges)-min(all_wedges))*1000,'unexpected_contacts':unexpected}
            for key,v in modules.items():
                row[f'{key}_carriage_lift_mm']=float(d.qpos[v['qcar']])*1000
                row[f'{key}_wedge_left_mm']=float(d.qpos[v['qwl']])*1000
                row[f'{key}_wedge_right_mm']=float(d.qpos[v['qwr']])*1000
                row[f'{key}_tire_center_z_mm']=float(d.geom_xpos[v['tire_id'],2])*1000
                row[f'{key}_tire_ground_contacts']=ground_counts.get(key,0)
                row[f'{key}_roller_pairs']=len(contact_pairs[key])
                row[f'{key}_wedge_pad_pairs']=len(wedge_pairs[key])
                row[f'{key}_motor_torque_Nm']=float(d.actuator_force[v['aid']])
            rows.append(row)
    with CSV_OUT.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    if baseline_vehicle_z is None: raise RuntimeError('Missing settled baseline sample')
    final_return_error=abs((final_vehicle_z-baseline_vehicle_z)*1000)
    wheel_return={k:abs(final_wheel_z[k]-baseline_wheel_z[k])*1000 for k in modules}
    checks={
        'four_CAD_modules_instantiated':len(modules)==4,
        'all_432_CAD_primitives_retained':metadata['base_module_metadata']['static_geom_count']*4+metadata['base_module_metadata']['carriage_geom_count']*4+metadata['base_module_metadata']['roller_count']*4+sum(metadata['base_module_metadata']['wedge_mesh_and_nut_count'])*4+metadata['base_module_metadata']['screw_count']*4+metadata['base_module_metadata']['rotating_shaft_count']*4==432,
        'all_24_tread_rollers_contact_their_tire':all(max_contacts[k]>=6 for k in modules),
        'all_four_carriages_reach_at_least_38mm':all(max_carriage[k]>=0.038 for k in modules),
        'all_four_wheels_lift_clear_of_ground':all(peak_lift[k]>=38.0 and hold_floor_clear[k] for k in modules),
        'four_module_locks_engage':all(locks.values()),
        'lock_drift_below_0_1mm':max(max_lock_drift.values())<0.1,
        'four_wheel_lift_synchronization_below_0_5mm':max_sync<0.5,
        'vehicle_roll_and_pitch_below_1deg':max_roll<1.0 and max_pitch<1.0,
        'vehicle_returns_within_1mm_of_settled_height':final_return_error<1.0 and all(v<1.0 for v in wheel_return.values()),
        'no_unexpected_collision_contacts':max_unexpected==0,
    }
    summary={'model':'four_wheel_vehicle_lift_v1','source':'four copies of CAD-aligned wheel_lift module V10 plus one rigid vehicle chassis',
      'assumptions':{'vehicle_mass_kg':VEHICLE_MASS,'chassis_mass_kg':CHASSIS_MASS,'corner_mass_kg':TIRE_MASS,'front_track_m':FRONT_TRACK,'rear_track_m':REAR_TRACK,'wheelbase_m':WHEELBASE,'vehicle_initial_body_z_m':VEHICLE_Z0,'wheels_rigidly_attached_to_chassis':True,'suspension_model':'not included; rigid wheel-to-body attachment for first synchronized-lift integration'},
      'model_inventory':{'bodies':model.nbody,'geoms':model.ngeom,'joints':model.njnt,'equalities':model.neq,'actuators':model.nu,'modules':4,'CAD_primitives':432,'tread_rollers':24,'support_arms':8,'wedge_sliders':8,'TR24x5_screw_representations':8},
      'module_transforms':{k:v['transform'] for k,v in metadata['modules'].items()},
      'dynamic_results':{'duration_s':total,'timestep_s':base.SIM_DT,'max_carriage_lift_mm':{k:max_carriage[k]*1000 for k in modules},'peak_tire_lift_mm':peak_lift,
       'max_roller_contact_pairs_per_tire':max_contacts,'locks_engaged':locks,'max_lock_drift_mm':max_lock_drift,'max_wedge_sync_error_mm':max_sync,
       'max_vehicle_roll_deg':max_roll,'max_vehicle_pitch_deg':max_pitch,'max_vehicle_rise_mm':peak_vehicle_rise,
       'settled_baseline_vehicle_z_m':baseline_vehicle_z,'final_vehicle_z_m':final_vehicle_z,'vehicle_return_error_mm':final_return_error,
       'wheel_return_error_mm':wheel_return,'max_unexpected_contacts':max_unexpected,'max_actuator_torque_Nm':max(max_torque.values()),'actuator_torque_per_module_Nm':max_torque,'csv':str(CSV_OUT.relative_to(ROOT))},
      'checks':checks,'all_checks_passed':all(checks.values()),
      'limitations':['Rigid vehicle body and rigid wheel attachments; real suspension articulation is not modeled.','Four module loads are not equal by assumption in a flexible vehicle; no structural compliance or load-cell validation.','Shafts, gearboxes and TR24x5 screw transmissions remain ideal equality constraints.','Mechanical lock is an ideal positional equality, not a physical pin shear/bearing model.','CAD collision proxies and 420/400 kg corner-load assumptions are provisional; no tire deformation, contact pressure, chassis stress, fatigue, tolerance, manufacturing or physical validation.','The four modules are coordinated by one synchronized numerical command; no real-time bus, communication latency or fault-tolerant controller is modeled.'],
      'files':{'script':str((ROOT/'simulation/experiments/integration/simulate_four_wheel_vehicle_lift_v1.py').relative_to(ROOT)),'mjcf':str(XML_OUT.relative_to(ROOT)),'summary':str(SUMMARY_OUT.relative_to(ROOT)),'csv':str(CSV_OUT.relative_to(ROOT))}}
    np.savez_compressed(STATES_OUT,qpos=np.asarray(frame_qpos),times=np.asarray(frame_times),frame_rate=np.asarray([frame_rate]))
    summary['files']['states']=str(STATES_OUT.relative_to(ROOT))
    summary['dynamic_results']['render_frames']=len(frame_qpos)
    SUMMARY_OUT.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    return summary

def main():
    metadata=build_xml()
    model=mujoco.MjModel.from_xml_path(str(XML_OUT))
    print('Built model:',model.nbody,'bodies,',model.ngeom,'geoms,',model.njnt,'joints,',model.neq,'equalities,',model.nu,'actuators')
    summary=simulate(model,metadata)
    print('\nDYNAMIC RESULTS'); print(json.dumps(summary['dynamic_results'],indent=2))
    print('\nCHECKS')
    for name,passed in summary['checks'].items(): print(('PASS' if passed else 'FAIL'),name)
    print('ALL_CHECKS_PASSED=',summary['all_checks_passed'])
    if not summary['all_checks_passed']: raise SystemExit(2)
if __name__=='__main__': main()
