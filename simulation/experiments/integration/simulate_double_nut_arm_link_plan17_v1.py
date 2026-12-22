#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Plan17: single-module kinematic proof of an opposed double-nut screw deploying two pivoting arms."""
from __future__ import annotations
import csv,json,math
from pathlib import Path
import mujoco,numpy as np
ROOT=Path(__file__).resolve().parents[3];MD=ROOT/'simulation/models';RES=ROOT/'simulation/results'
MODEL=MD/'double_nut_arm_link_plan17_v1.xml';CSV=RES/'double_nut_arm_link_plan17_v1.csv';SUMMARY=RES/'double_nut_arm_link_plan17_summary_v1.json';STATES=RES/'double_nut_arm_link_plan17_states_v1.npz'
DT=.001;SETTLE=.5;MOVE=5.0;HOLD=1.0;FPS=30;TOTAL=SETTLE+MOVE+HOLD
# Parameters are explicitly prototype assumptions until a screw and motor are selected.
PIVOT_X=.220;PIVOT_Y=.128;PIVOT_Z=.025
NUT_X=.090;NUT_Y=.100;NUT_Z=.065
ARM_LINK_RADIUS=.045;SCREW_LEAD=.010
TARGET_ANGLE=math.pi/2
LEFT_DEPLOYED_ANGLE=0.0;RIGHT_DEPLOYED_ANGLE=0.0
LEFT_STOWED_ANGLE=-TARGET_ANGLE;RIGHT_STOWED_ANGLE=TARGET_ANGLE
LEFT_ATTACH_DEPLOYED=np.array([-PIVOT_X,PIVOT_Y+ARM_LINK_RADIUS,PIVOT_Z])
RIGHT_ATTACH_DEPLOYED=np.array([PIVOT_X,PIVOT_Y+ARM_LINK_RADIUS,PIVOT_Z])
NUT_LEFT_DEPLOYED=np.array([-NUT_X,NUT_Y,NUT_Z]);NUT_RIGHT_DEPLOYED=np.array([NUT_X,NUT_Y,NUT_Z])
LINK_LENGTH=float(np.linalg.norm((LEFT_ATTACH_DEPLOYED-NUT_LEFT_DEPLOYED)[:2]))
LEFT_ATTACH_STOWED=np.array([-PIVOT_X+ARM_LINK_RADIUS,PIVOT_Y,PIVOT_Z])
RIGHT_ATTACH_STOWED=np.array([PIVOT_X-ARM_LINK_RADIUS,PIVOT_Y,PIVOT_Z])
NUT_X_STOWED=abs(float(LEFT_ATTACH_STOWED[0]+math.sqrt(LINK_LENGTH**2-(LEFT_ATTACH_STOWED[1]-NUT_Y)**2)))
NUT_TRAVEL=NUT_X-NUT_X_STOWED
SCREW_RAD_PER_M=2*math.pi/SCREW_LEAD
TARGET_SCREW_ANGLE=NUT_TRAVEL*SCREW_RAD_PER_M


def qz(angle):return f'{math.cos(angle/2):.12f} 0 0 {math.sin(angle/2):.12f}'
def build_xml():
    root=__import__('xml.etree.ElementTree',fromlist=['ElementTree']).Element('mujoco',{'model':'double_nut_arm_link_proof'})
    import xml.etree.ElementTree as ET
    ET.SubElement(root,'compiler',{'angle':'radian','autolimits':'true'})
    ET.SubElement(root,'option',{'timestep':str(DT),'gravity':'0 0 -9.81','integrator':'implicitfast','cone':'elliptic'})
    visual=ET.SubElement(root,'visual');ET.SubElement(visual,'global',{'offwidth':'1280','offheight':'720'})
    world=ET.SubElement(root,'worldbody')
    ET.SubElement(world,'geom',{'name':'ground','type':'plane','pos':'0 0 -0.045','size':'2 2 .1','rgba':'0.82 0.85 0.88 1'})
    base=ET.SubElement(world,'body',{'name':'base','pos':'0 0 0'})
    ET.SubElement(base,'geom',{'name':'base_plate','type':'box','pos':'0 0.10 0','size':'.31 .192 .025','rgba':'.28 .37 .46 1','contype':'0','conaffinity':'0'})
    # Shared screw: its axis follows X, parallel to the nut guides.
    screw=ET.SubElement(base,'body',{'name':'deployment_screw','pos':f'0 {NUT_Y} {NUT_Z}'})
    ET.SubElement(screw,'joint',{'name':'screw_hinge','type':'hinge','axis':'1 0 0','damping':'.08','armature':'.01'})
    ET.SubElement(screw,'inertial',{'pos':'0 0 0','mass':'.45','diaginertia':'.002 .002 .002'})
    ET.SubElement(screw,'geom',{'name':'double_nut_screw_visual','type':'cylinder','size':'.008 .18','quat':'0.707106781 0 0.707106781 0','rgba':'.66 .70 .74 1','contype':'0','conaffinity':'0'})
    # Opposed nut sliders; one moves +X, the other -X as the screw rotates.
    for side,sign in [('left',1),('right',-1)]:
        x=-NUT_X if side=='left' else NUT_X
        nut=ET.SubElement(base,'body',{'name':f'nut_{side}','pos':f'{x} {NUT_Y} {NUT_Z}'})
        qr='0 0.07' if sign==1 else '-0.07 0'
        ET.SubElement(nut,'joint',{'name':f'nut_{side}_slide','type':'slide','axis':'1 0 0','range':qr,'limited':'true','damping':'.2','armature':'.01'})
        ET.SubElement(nut,'inertial',{'pos':'0 0 0','mass':'.35','diaginertia':'.0005 .0005 .0005'})
        ET.SubElement(nut,'geom',{'name':f'nut_{side}_visual','type':'box','size':'.022 .015 .014','rgba':'.91 .70 .20 1','contype':'0','conaffinity':'0'})
    # Two hinged lifting arms; local +Y is the deployed direction.
    for side,x in [('left',-PIVOT_X),('right',PIVOT_X)]:
        arm=ET.SubElement(base,'body',{'name':f'arm_{side}','pos':f'{x} {PIVOT_Y} {PIVOT_Z}'})
        lo='-1.57079632679 0' if side=='left' else '0 1.57079632679'
        ET.SubElement(arm,'joint',{'name':f'arm_{side}_hinge','type':'hinge','axis':'0 0 1','range':lo,'limited':'true','damping':'.15','armature':'.02'})
        ET.SubElement(arm,'inertial',{'pos':'0 .31 0','mass':'2.0','diaginertia':'.12 .08 .06'})
        ET.SubElement(arm,'geom',{'name':f'arm_{side}_main','type':'box','pos':'0 .15 0','size':'.035 .15 .016','rgba':'.28 .46 .62 1','contype':'0','conaffinity':'0'})
        ET.SubElement(arm,'geom',{'name':f'arm_{side}_extension','type':'box','pos':'0 .30 0','size':'.031 .15 .0135','rgba':'.92 .40 .14 1','contype':'0','conaffinity':'0'})
    # Rigid arm links pivot on the two nut bodies and connect to each arm at r=45 mm.
    for side,theta,attach in [('left',math.atan2(LEFT_ATTACH_DEPLOYED[1]-NUT_Y,LEFT_ATTACH_DEPLOYED[0]+NUT_X),LEFT_ATTACH_DEPLOYED),
                              ('right',math.atan2(RIGHT_ATTACH_DEPLOYED[1]-NUT_Y,RIGHT_ATTACH_DEPLOYED[0]-NUT_X),RIGHT_ATTACH_DEPLOYED)]:
        link=ET.SubElement(root,'worldbody') if False else None
        nut=base.find(f"body[@name='nut_{side}']")
        # Nut screw axis is 40 mm above the arm pivot plane in the current CAD.
        # A short drop bracket places the link hinge at the arm-pin height.
        linkbody=ET.SubElement(nut,'body',{'name':f'link_{side}','pos':'0 0 -0.040000','quat':qz(theta)})
        ET.SubElement(linkbody,'joint',{'name':f'link_{side}_hinge','type':'hinge','axis':'0 0 1','damping':'.03','armature':'.005'})
        ET.SubElement(linkbody,'inertial',{'pos':f'{LINK_LENGTH/2:.9f} 0 0','mass':'.22','diaginertia':'.0005 .0005 .0005'})
        ET.SubElement(linkbody,'geom',{'name':f'arm_link_{side}_visual','type':'box','pos':f'{LINK_LENGTH/2:.9f} 0 0','size':f'{LINK_LENGTH/2:.9f} .007 .006','rgba':'.95 .46 .16 1','contype':'0','conaffinity':'0'})
    equality=ET.SubElement(root,'equality')
    pitch=SCREW_LEAD/(2*math.pi)
    ET.SubElement(equality,'joint',{'name':'left_nut_screw_coupling','joint1':'nut_left_slide','joint2':'screw_hinge','polycoef':f'0 {pitch:.12f} 0 0 0','solref':'.001 1','solimp':'.999 .9999 .0001'})
    ET.SubElement(equality,'joint',{'name':'right_nut_screw_coupling','joint1':'nut_right_slide','joint2':'screw_hinge','polycoef':f'0 {-pitch:.12f} 0 0 0','solref':'.001 1','solimp':'.999 .9999 .0001'})
    # The anchor is expressed in the model reference frame and is shared by the
    # link endpoint and the corresponding arm pin; this closes the rigid linkage.
    ET.SubElement(equality,'connect',{'name':'left_link_arm_pin','body1':'link_left','body2':'arm_left','anchor':f'{LINK_LENGTH:.12f} 0 0','solref':'.001 1','solimp':'.999 .9999 .0001'})
    ET.SubElement(equality,'connect',{'name':'right_link_arm_pin','body1':'link_right','body2':'arm_right','anchor':f'{LINK_LENGTH:.12f} 0 0','solref':'.001 1','solimp':'.999 .9999 .0001'})
    actuator=ET.SubElement(root,'actuator')
    ET.SubElement(actuator,'position',{'name':'deployment_motor_position','joint':'screw_hinge','kp':'120','kv':'18','ctrllimited':'true','ctrlrange':f'0 {TARGET_SCREW_ANGLE*1.02:.6f}','forcelimited':'true','forcerange':'-60 60'})
    ET.indent(root,space='  ');ET.ElementTree(root).write(MODEL,encoding='unicode',xml_declaration=True)

def main():
    build_xml();model=mujoco.MjModel.from_xml_path(str(MODEL));data=mujoco.MjData(model)
    screw_j=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,'screw_hinge');screw_q=int(model.jnt_qposadr[screw_j]);screw_d=int(model.jnt_dofadr[screw_j]);act=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_ACTUATOR,'deployment_motor_position')
    joint_ids={n:mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,n) for n in ('nut_left_slide','nut_right_slide','arm_left_hinge','arm_right_hinge')}
    body_ids={n:mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_BODY,n) for n in ('arm_left','arm_right','nut_left','nut_right','link_left','link_right')}
    mujoco.mj_forward(model,data)
    rows=[];frames=[];frame_times=[];nsteps=int(TOTAL/DT);frame_step=int(round(1/(FPS*DT)))
    max_connect_error=0.;max_symmetry_error=0.;max_arm_angle_lag=0.;max_nut_screw_error=0.
    initial_nut_sep=2*NUT_X;final_angle={};max_motor_torque=0.
    for step in range(nsteps):
        t=step*DT
        progress=max(0.,min(1.,(t-SETTLE)/MOVE))
        target=TARGET_SCREW_ANGLE*progress
        data.ctrl[act]=target
        mujoco.mj_step(model,data)
        theta=float(data.qpos[screw_q]);nut_l=float(data.qpos[int(model.jnt_qposadr[joint_ids['nut_left_slide']])]);nut_r=float(data.qpos[int(model.jnt_qposadr[joint_ids['nut_right_slide']])])
        arm_l=float(data.qpos[int(model.jnt_qposadr[joint_ids['arm_left_hinge']])]);arm_r=float(data.qpos[int(model.jnt_qposadr[joint_ids['arm_right_hinge']])])
        nut_x_l=-NUT_X+nut_l;nut_x_r=NUT_X+nut_r
        nut_sep=nut_x_r-nut_x_l
        pitch=SCREW_LEAD/(2*math.pi)
        max_nut_screw_error=max(max_nut_screw_error,abs(nut_l-pitch*theta),abs(nut_r+pitch*theta))
        max_symmetry_error=max(max_symmetry_error,abs(arm_l+arm_r))
        max_arm_angle_lag=max(max_arm_angle_lag,abs(arm_l+arm_r))
        # Measure the rigid link endpoint residuals in world space.
        link_errors=[]
        for side in ('left','right'):
            b_link=body_ids[f'link_{side}'];b_arm=body_ids[f'arm_{side}']
            link_end=np.asarray(data.xpos[b_link])+np.asarray(data.xmat[b_link]).reshape(3,3)@np.array([LINK_LENGTH,0,0])
            local=np.array([0,ARM_LINK_RADIUS,0]);arm_pin=np.asarray(data.xpos[b_arm])+np.asarray(data.xmat[b_arm]).reshape(3,3)@local
            err=float(np.linalg.norm(link_end-arm_pin));link_errors.append(err)
        max_connect_error=max(max_connect_error,*link_errors)
        max_motor_torque=max(max_motor_torque,abs(float(data.actuator_force[act])))
        row={'time_s':t,'target_screw_angle_rad':target,'screw_angle_rad':theta,'nut_left_world_x_m':nut_x_l,'nut_right_world_x_m':nut_x_r,'nut_separation_m':nut_sep,
             'nut_screw_error_left_mm':abs(nut_l-pitch*theta)*1000,'nut_screw_error_right_mm':abs(nut_r+pitch*theta)*1000,
             'arm_left_angle_deg':math.degrees(arm_l),'arm_right_angle_deg':math.degrees(arm_r),'arm_symmetry_error_deg':math.degrees(abs(arm_l+arm_r)),
             'left_link_endpoint_error_mm':link_errors[0]*1000,'right_link_endpoint_error_mm':link_errors[1]*1000,
             'motor_torque_command_Nm':float(data.actuator_force[act])}
        rows.append(row)
        if step%frame_step==0:frames.append(data.qpos.copy());frame_times.append(t)
    with CSV.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    np.savez_compressed(STATES,qpos=np.asarray(frames),times=np.asarray(frame_times),frame_rate=np.asarray([FPS]))
    for side in ('left','right'):final_angle[side]=float(data.qpos[int(model.jnt_qposadr[joint_ids[f'arm_{side}_hinge']])])
    final_nut_l=-NUT_X+float(data.qpos[int(model.jnt_qposadr[joint_ids['nut_left_slide']])]);final_nut_r=NUT_X+float(data.qpos[int(model.jnt_qposadr[joint_ids['nut_right_slide']])])
    final_nut_sep=final_nut_r-final_nut_l
    checks={'two_revolute_arms_present':all(v>=0 for v in joint_ids.values()),
      'arms_reach_stowed_angles_within_3deg':abs(final_angle['left']-LEFT_STOWED_ANGLE)<math.radians(3) and abs(final_angle['right']-RIGHT_STOWED_ANGLE)<math.radians(3),
      'two_nuts_move_toward_each_other':final_nut_sep<initial_nut_sep-0.05,
      'nut_screw_helical_coupling_error_below_0_1mm':max_nut_screw_error<0.0001,
      'link_endpoint_residual_below_1mm':max_connect_error<0.001,
      'left_right_arm_symmetry_below_1deg':max_symmetry_error<math.radians(1),
      'nut_separation_final_within_5mm_of_target':abs(final_nut_sep-2*NUT_X_STOWED)<0.005}
    summary={'model':'double_nut_arm_link_plan17_v1','status':'kinematic proof-of-concept for one module; not integrated into full vehicle yet',
      'reference_architecture':'opposed double-nut ball screw, two sliding nuts, two connecting arm links, two hinged lifting arms',
      'prototype_assumptions':{'arm_pivot_mm':[PIVOT_X*1000,PIVOT_Y*1000,PIVOT_Z*1000],'arm_link_attachment_radius_mm':ARM_LINK_RADIUS*1000,
       'nut_axis_y_mm':NUT_Y*1000,'nut_axis_z_mm':NUT_Z*1000,'link_hinge_drop_mm':40.0,'arm_pivot_plane_z_mm':PIVOT_Z*1000,'deployed_nut_x_mm':[-NUT_X*1000,NUT_X*1000],
       'stowed_nut_x_mm':[-NUT_X_STOWED*1000,NUT_X_STOWED*1000],'link_length_mm':LINK_LENGTH*1000,'double_nut_screw_lead_assumed_mm_per_rev':SCREW_LEAD*1000,
       'screw_lead_source':'provisional 10 mm/rev test value; not specified in current CAD report',
       'drive_actuator':'ideal position actuator; 60 N.m force limit; not motor sizing'},
      'trajectory':{'settle_s':SETTLE,'motion_s':MOVE,'hold_s':HOLD,'total_s':TOTAL,'timestep_s':DT,'fps':FPS,'frames_saved':len(frames),'target_screw_angle_rad':TARGET_SCREW_ANGLE},
      'results':{'final_arm_angle_deg':{k:math.degrees(v) for k,v in final_angle.items()},'initial_nut_separation_mm':initial_nut_sep*1000,'final_nut_separation_mm':final_nut_sep*1000,
       'nut_screw_coupling_max_error_mm':max_nut_screw_error*1000,'link_endpoint_max_error_mm':max_connect_error*1000,'max_arm_symmetry_error_deg':math.degrees(max_symmetry_error),'peak_motor_actuator_torque_Nm':max_motor_torque},
      'checks':checks,'all_checks_passed':all(checks.values()),
      'limitations':['This is one module only; not yet connected to the full vehicle or to the roller carriage.','The 154 mm link length and 45 mm arm-link attachment radius are geometry hypotheses chosen to close the current anchor spacing; confirm against detailed production CAD.','The 10 mm/rev screw lead is a provisional test parameter because no deployment screw lead is declared in the current CAD source.','Double-nut screw thread and nut travel are imposed by ideal equality constraints; no ball/roller contact, friction, backlash, bearing compliance, motor electrical model, gear reduction or thermal limits.','No load-bearing contact, arm bending, pin shear, screw buckling, fatigue, tolerance or physical prototype validation.'],
      'files':{'mjcf':str(MODEL.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT)),'summary':str(SUMMARY.relative_to(ROOT)),'states':str(STATES.relative_to(ROOT))}}
    SUMMARY.write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2));print('CHECKS')
    for k,v in checks.items():print(('PASS' if v else 'FAIL'),k)
    print('ALL_CHECKS_PASSED=',summary['all_checks_passed'])
    if not summary['all_checks_passed']:raise SystemExit(2)

if __name__=='__main__':main()
