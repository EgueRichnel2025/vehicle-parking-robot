#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""MuJoCo physical lift module with 8-degree wedges and twin TR24x5 screws."""
from pathlib import Path
import csv, json, math
import numpy as np
import mujoco
from PIL import Image

ROOT=Path(__file__).resolve().parents[3]
MODEL_DIR=ROOT/"simulation/models"
OUT=ROOT/"simulation/results"
FRAMES=OUT/"wedge_screw_mujoco_frames_v3"
RENDERS=ROOT/"assets/renders"
ANIM=ROOT/"assets/animations"
for p in (OUT,FRAMES,RENDERS,ANIM): p.mkdir(parents=True,exist_ok=True)

# Mechanism design inputs — metres, radians, SI units.
ANGLE=math.radians(8.0)
LIFT=0.040
WEDGE_HEIGHT=LIFT
WEDGE_STROKE=WEDGE_HEIGHT/math.tan(ANGLE)
SCREW_LEAD=0.005
SCREW_MEAN_DIAMETER=0.021
THREAD_MU=0.12
THREAD_HALF_ANGLE=math.radians(15.0)
THREAD_LEAD_ANGLE=math.atan(SCREW_LEAD/(math.pi*SCREW_MEAN_DIAMETER))
THREAD_FRICTION_ANGLE=math.atan(THREAD_MU/math.cos(THREAD_HALF_ANGLE))
SCREW_RATIO=SCREW_LEAD/(2*math.pi)
SCREW_ROTATION_END=WEDGE_STROKE/SCREW_RATIO
BASE_Z=0.075
TIRE_RADIUS=0.31725
TIRE_WIDTH=0.195
TIRE_MASS=18.0
KNUCKLE_MASS=2.0
QUARTER_SPRUNG_MASS=400.0
SPRING_K=60000.0
SPRING_PRELOAD=QUARTER_SPRUNG_MASS*9.81/SPRING_K
ROLLER_RADIUS=0.015
TIRE_ROLLER_X=0.2303
TIRE_ROLLER_Z=0.07776728141680034
CARRIAGE_ROLLER_Z=TIRE_ROLLER_Z-BASE_Z
FOLLOWER_RADIUS=0.008
FOLLOWER_CONTACT_X=-0.005
FOLLOWER_X=FOLLOWER_CONTACT_X+FOLLOWER_RADIUS*math.sin(ANGLE)
FOLLOWER_Z=abs(FOLLOWER_CONTACT_X)*math.tan(ANGLE)+FOLLOWER_RADIUS*math.cos(ANGLE)
WEDGE_Y=(-0.140,0.140)
WEDGE_WIDTH=0.070
WEDGE_THICKNESS=0.015
RAMP_HORIZONTAL_RUN=WEDGE_STROKE+0.010
RAMP_LENGTH=RAMP_HORIZONTAL_RUN/math.cos(ANGLE)
WEDGE_BODY_X0=-RAMP_HORIZONTAL_RUN/2-math.sin(ANGLE)*WEDGE_THICKNESS/2
WEDGE_BODY_Z0=math.sin(ANGLE)*RAMP_LENGTH/2-math.cos(ANGLE)*WEDGE_THICKNESS/2
WEDGE_QUAT_W=math.cos(ANGLE/2)
WEDGE_QUAT_Y=math.sin(ANGLE/2)
SIM_DT=0.001
SETTLE_S=1.0
LIFT_S=8.0
PIN_INSERT_S=1.5
LOCK_HOLD_S=1.0
PIN_RELEASE_S=0.5
LOWER_S=8.0
FINAL_SETTLE_S=3.0
TOTAL_S=SETTLE_S+LIFT_S+PIN_INSERT_S+LOCK_HOLD_S+PIN_RELEASE_S+LOWER_S+FINAL_SETTLE_S
PIN_TRAVEL=0.225
DISTURBANCE_N=150.0

def smooth(u):
    u=min(1.0,max(0.0,u))
    return u*u*(3.0-2.0*u)

def write_wedge_obj(path):
    L=WEDGE_STROKE; h=WEDGE_HEIGHT; w=WEDGE_WIDTH/2
    verts=[(-L,-w,0),(0,-w,0),(-L,-w,h),
           (-L,w,0),(0,w,0),(-L,w,h)]
    faces=[(1,2,5),(1,5,4),      # bottom
           (2,3,6),(2,6,5),      # inclined top
           (1,3,6),(1,6,4),      # rear vertical face
           (1,2,3),(4,6,5)]      # two triangular ends
    lines=["# 8 degree triangular wedge; dimensions in metres"]
    lines += [f"v {x:.9f} {y:.9f} {z:.9f}" for x,y,z in verts]
    lines += ["f "+" ".join(map(str,f)) for f in faces]
    path.write_text("\n".join(lines)+"\n",encoding="utf-8")

def build_xml():
    roller_bodies=[]
    for side,yy in zip(("left","right"),WEDGE_Y):
        roller_bodies.append(f"""
        <body name="wedge_follower_{side}" pos="{FOLLOWER_X:.8f} {yy:.6f} {FOLLOWER_Z:.8f}">
          <joint name="follower_spin_{side}" type="hinge" axis="0 1 0" damping="0.015" armature="0.0001"/>
          <inertial pos="0 0 0" mass="0.45" diaginertia="0.00004 0.00001 0.00004"/>
          <geom name="follower_geom_{side}" type="cylinder" size="{FOLLOWER_RADIUS:.6f} 0.015"
                quat="0.70710678 0.70710678 0 0" rgba="0.90 0.57 0.14 1"
                friction="0.12 0.005 0.0001" condim="4" margin="0.00002" solref="0.003 1" solimp="0.95 0.99 0.001"/>
        </body>""")
    tire_rollers=[]
    for arm,xx in (("left",-TIRE_ROLLER_X),("right",TIRE_ROLLER_X)):
        for i,yy in enumerate((-0.065,0.0,0.065)):
            tire_rollers.append(f"""
        <body name="tire_roller_{arm}_{i}" pos="{xx:.7f} {yy:.6f} {CARRIAGE_ROLLER_Z:.8f}">
          <joint name="tire_roller_spin_{arm}_{i}" type="hinge" axis="0 1 0" damping="0.015" armature="0.0001"/>
          <inertial pos="0 0 0" mass="0.20" diaginertia="0.00009 0.00002 0.00009"/>
          <geom name="tire_roller_geom_{arm}_{i}" type="cylinder" size="{ROLLER_RADIUS:.6f} 0.0325"
                quat="0.70710678 0.70710678 0 0" rgba="0.70 0.75 0.80 1"
                friction="1.2 0.01 0.001" condim="4" solref="0.006 1" solimp="0.95 0.99 0.001"/>
        </body>""")
    return f'''<mujoco model="tr24x5_8deg_wedge_physical_lift_v3">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="{SIM_DT}" gravity="0 0 -9.81" integrator="implicitfast"
          solver="Newton" iterations="120" cone="elliptic"/>
  <visual><global offwidth="1100" offheight="800"/></visual>
  <default>
    <joint damping="2" armature="0.001"/>
    <geom friction="0.12 0.005 0.0001" condim="4" solref="0.006 1" solimp="0.95 0.99 0.001"/>
  </default>
  <worldbody>
    <light pos="1 -2 3" dir="-0.2 0.3 -1" diffuse="0.8 0.8 0.8"/>
    <geom name="ground" type="plane" size="2 2 0.1" rgba="0.82 0.85 0.88 1"
          friction="1.2 0.01 0.001" condim="4"/>
    <body name="robot_base" pos="0 0 {BASE_Z:.6f}">
      <geom name="base_plate" type="box" pos="0 0 -0.025" size="0.31 0.19 0.025"
            rgba="0.16 0.27 0.36 1" contype="0" conaffinity="0"/>
      <body name="lift_carriage">
        <joint name="carriage_lift_z" type="slide" axis="0 0 1" range="0 {LIFT:.5f}"
               solreflimit="0.001 1" solimplimit="0.999 0.9999 0.0001"
               stiffness="18000" springref="0"
               damping="1600" armature="0.08"/>
        <inertial pos="0 0 0.05" mass="15" diaginertia="0.18 0.18 0.12"/>
        <geom name="carriage_visual" type="box" pos="0 0 0.055" size="0.29 0.17 0.015"
              rgba="0.27 0.41 0.53 1" contype="0" conaffinity="0"/>
        {''.join(roller_bodies)}
        {''.join(tire_rollers)}
      </body>
      <body name="wedge_left" pos="{WEDGE_BODY_X0:.9f} {WEDGE_Y[0]:.6f} {WEDGE_BODY_Z0:.9f}">
        <joint name="wedge_left_x" type="slide" axis="1 0 0" range="0 {WEDGE_STROKE:.8f}"
               solreflimit="0.001 1" solimplimit="0.999 0.9999 0.0001"
               damping="2" frictionloss="5" armature="0.02"/>
        <inertial pos="0 0 0" mass="4.0" diaginertia="0.004 0.032 0.032"/>
        <geom name="wedge_left_geom" type="box" size="{RAMP_LENGTH/2:.9f} {WEDGE_WIDTH/2:.6f} {WEDGE_THICKNESS/2:.6f}"
              quat="{WEDGE_QUAT_W:.9f} 0 {WEDGE_QUAT_Y:.9f} 0" rgba="0.80 0.37 0.20 1"
              friction="0.12 0.005 0.0001" condim="4" margin="0.00002" solref="0.003 1" solimp="0.95 0.99 0.001"/>
        <geom name="left_nut_visual" type="box" pos="0 -0.005 0.015"
              size="0.028 0.018 0.018" rgba="0.48 0.54 0.61 1" contype="0" conaffinity="0"/>
      </body>
      <body name="wedge_right" pos="{WEDGE_BODY_X0:.9f} {WEDGE_Y[1]:.6f} {WEDGE_BODY_Z0:.9f}">
        <joint name="wedge_right_x" type="slide" axis="1 0 0" range="0 {WEDGE_STROKE:.8f}"
               solreflimit="0.001 1" solimplimit="0.999 0.9999 0.0001"
               damping="2" frictionloss="5" armature="0.02"/>
        <inertial pos="0 0 0" mass="4.0" diaginertia="0.004 0.032 0.032"/>
        <geom name="wedge_right_geom" type="box" size="{RAMP_LENGTH/2:.9f} {WEDGE_WIDTH/2:.6f} {WEDGE_THICKNESS/2:.6f}"
              quat="{WEDGE_QUAT_W:.9f} 0 {WEDGE_QUAT_Y:.9f} 0" rgba="0.80 0.37 0.20 1"
              friction="0.12 0.005 0.0001" condim="4" margin="0.00002" solref="0.003 1" solimp="0.95 0.99 0.001"/>
        <geom name="right_nut_visual" type="box" pos="0 0.005 0.015"
              size="0.028 0.018 0.018" rgba="0.48 0.54 0.61 1" contype="0" conaffinity="0"/>
      </body>
      <body name="screw_left" pos="{-WEDGE_STROKE/2:.8f} -0.145 0.018">
        <joint name="screw_left_theta" type="hinge" axis="1 0 0"
               range="0 {SCREW_ROTATION_END:.6f}" limited="true" damping="0.02" armature="0.004"/>
        <inertial pos="0 0 0" mass="0.65" diaginertia="0.006 0.006 0.006"/>
        <geom name="screw_left_visual" type="cylinder" size="0.012 0.17"
              quat="0.70710678 0 0.70710678 0" rgba="0.72 0.75 0.79 1"
              contype="0" conaffinity="0"/>
      </body>
      <body name="screw_right" pos="{-WEDGE_STROKE/2:.8f} 0.145 0.018">
        <joint name="screw_right_theta" type="hinge" axis="1 0 0"
               range="0 {SCREW_ROTATION_END:.6f}" limited="true" damping="0.02" armature="0.004"/>
        <inertial pos="0 0 0" mass="0.65" diaginertia="0.006 0.006 0.006"/>
        <geom name="screw_right_visual" type="cylinder" size="0.012 0.17"
              quat="0.70710678 0 0.70710678 0" rgba="0.72 0.75 0.79 1"
              contype="0" conaffinity="0"/>
      </body>
      <body name="cross_lock_pin" pos="0 -0.30 0.020">
        <joint name="lock_pin_slide" type="slide" axis="0 1 0" range="0 {PIN_TRAVEL:.5f}"
               solreflimit="0.001 1" solimplimit="0.999 0.9999 0.0001" damping="80" armature="0.02"/>
        <inertial pos="0 0 0" mass="0.25" diaginertia="0.0004 0.0004 0.0004"/>
        <geom name="lock_pin_visual" type="cylinder" size="0.006 0.18"
              quat="0.70710678 0.70710678 0 0" rgba="0.84 0.78 0.32 1"
              contype="0" conaffinity="0"/>
      </body>
    </body>
    <body name="tire_wheel" pos="0 0 {TIRE_RADIUS:.6f}">
      <joint name="vehicle_corner_lift_z" type="slide" axis="0 0 1" range="-0.02 0.10"
             solreflimit="0.001 1" solimplimit="0.999 0.9999 0.0001"
             armature="0.08"/>
      <inertial pos="0 0 0.45" mass="{QUARTER_SPRUNG_MASS+TIRE_MASS+KNUCKLE_MASS:.1f}"
                diaginertia="90 90 30"/>
      <geom name="tire_geom" type="cylinder" size="{TIRE_RADIUS:.6f} {TIRE_WIDTH/2:.6f}"
            quat="0.70710678 0.70710678 0 0" rgba="0.08 0.10 0.12 1"
            friction="1.2 0.01 0.001" condim="4" solref="0.006 1" solimp="0.95 0.99 0.001"/>
    </body>
  </worldbody>
  <equality>
    <joint name="thread_left_tr24x5" joint1="wedge_left_x" joint2="screw_left_theta"
           polycoef="0 {SCREW_RATIO:.12f} 0 0 0" solref="0.002 1" solimp="0.99 0.999 0.0001"/>
    <joint name="thread_right_tr24x5" joint1="wedge_right_x" joint2="screw_right_theta"
           polycoef="0 {SCREW_RATIO:.12f} 0 0 0" solref="0.002 1" solimp="0.99 0.999 0.0001"/>
    <joint name="lock_wedge_left" joint1="wedge_left_x"
           polycoef="{WEDGE_STROKE:.9f} 0 0 0 0" active="false" solref="0.002 1" solimp="0.99 0.999 0.0001"/>
    <joint name="lock_wedge_right" joint1="wedge_right_x"
           polycoef="{WEDGE_STROKE:.9f} 0 0 0 0" active="false" solref="0.002 1" solimp="0.99 0.999 0.0001"/>
  </equality>
  <actuator>
    <position name="left_tr24_drive" joint="screw_left_theta" kp="20" kv="2"
              ctrlrange="0 {SCREW_ROTATION_END:.6f}" forcerange="-60 60"/>
    <position name="right_tr24_drive" joint="screw_right_theta" kp="20" kv="2"
              ctrlrange="0 {SCREW_ROTATION_END:.6f}" forcerange="-60 60"/>
    <position name="lock_pin_drive" joint="lock_pin_slide" kp="16000" kv="700"
              ctrlrange="0 {PIN_TRAVEL:.5f}" forcerange="-2500 2500"/>
  </actuator>
</mujoco>'''

def obj_contacts(model,data,geom_a,geom_b):
    a=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,geom_a)
    b=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,geom_b)
    total=0.0; n=0
    for i in range(data.ncon):
        c=data.contact[i]
        if {int(c.geom1),int(c.geom2)}=={a,b}:
            f=np.zeros(6); mujoco.mj_contactForce(model,data,i,f)
            total+=max(0.0,float(f[0])); n+=1
    return total,n

def main():
    obj_path=MODEL_DIR/"assets/mechanical/wedge_8deg_prism_v1.obj"
    obj_path.parent.mkdir(parents=True,exist_ok=True)
    xml_path=MODEL_DIR/"tr24x5_wedge_lift_mujoco_v3.xml"
    write_wedge_obj(obj_path)
    xml_path.write_text(build_xml(),encoding="utf-8")
    model=mujoco.MjModel.from_xml_path(str(xml_path))
    data=mujoco.MjData(model)

    def joint_adr(name,kind):
        jid=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,name)
        return jid,int(model.jnt_qposadr[jid]),int(model.jnt_dofadr[jid])
    jl,ql,dl=joint_adr("wedge_left_x","slide")
    jr,qr,dr=joint_adr("wedge_right_x","slide")
    js1,qs1,ds1=joint_adr("screw_left_theta","hinge")
    js2,qs2,ds2=joint_adr("screw_right_theta","hinge")
    jc,qc,dc=joint_adr("carriage_lift_z","slide")
    jp,qp,dp=joint_adr("lock_pin_slide","slide")
    jw,qw,dw=joint_adr("vehicle_corner_lift_z","slide")
    tire_body=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_BODY,"tire_wheel")
    tire_geom_id=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,"tire_geom")
    wedge_geom_ids={mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,n)
                    for n in ("wedge_left_geom","wedge_right_geom")}
    follower_geom_ids={mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,n)
                       for n in ("follower_geom_left","follower_geom_right")}
    tire_roller_geom_ids={mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,
                         f"tire_roller_geom_{a}_{i}")
                         for a in ("left","right") for i in range(3)}
    actuator_ids=[mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_ACTUATOR,n)
                  for n in ("left_tr24_drive","right_tr24_drive")]
    pin_act=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_ACTUATOR,"lock_pin_drive")
    lock_ids=[mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_EQUALITY,n)
              for n in ("lock_wedge_left","lock_wedge_right")]
    saved_gain=model.actuator_gainprm[actuator_ids].copy()
    saved_bias=model.actuator_biasprm[actuator_ids].copy()

    rows=[]; snapshots=[]; max_motor_torque=[0.0,0.0]
    lock_enabled=False; motors_disabled=False
    lock_start=SETTLE_S+LIFT_S+PIN_INSERT_S
    hold_end=lock_start+LOCK_HOLD_S
    unlock_start=hold_end
    lower_end=unlock_start+PIN_RELEASE_S+LOWER_S
    sample_every=50
    steps=int(TOTAL_S/SIM_DT)
    lock_start_pos=None
    for step in range(steps+1):
        t=step*SIM_DT
        data.qfrc_applied[:]=0.0

        # State machine: settle -> screw-driven lift -> pin in -> mechanical lock
        # -> disturbed locked hold -> unlock -> controlled lowering -> rest.
        if t<SETTLE_S:
            theta_cmd=0.0; pin_cmd=0.0; phase="SETTLE"
        elif t<SETTLE_S+LIFT_S:
            u=(t-SETTLE_S)/LIFT_S
            theta_cmd=SCREW_ROTATION_END*smooth(u); pin_cmd=0.0; phase="SCREW_LIFT"
        elif t<lock_start:
            theta_cmd=SCREW_ROTATION_END; pin_cmd=PIN_TRAVEL*smooth((t-(SETTLE_S+LIFT_S))/PIN_INSERT_S)
            phase="PIN_INSERT"
        elif t<hold_end:
            theta_cmd=SCREW_ROTATION_END; pin_cmd=PIN_TRAVEL; phase="LOCKED_HOLD"
            data.qfrc_applied[dl]=-DISTURBANCE_N
            data.qfrc_applied[dr]=-DISTURBANCE_N
        elif t<lower_end:
            theta_cmd=SCREW_ROTATION_END*(1.0-smooth((t-unlock_start-PIN_RELEASE_S)/LOWER_S))
            pin_cmd=PIN_TRAVEL*(1.0-smooth((t-unlock_start)/PIN_RELEASE_S))
            phase="SCREW_LOWER"
        else:
            theta_cmd=0.0; pin_cmd=0.0; phase="REST"

        if t>=lock_start and not lock_enabled:
            # Activate two ideal locking constraints only after the physical pin
            # has been commanded fully through the aligned clevis positions.
            for eid in lock_ids: data.eq_active[eid]=1
            lock_enabled=True
            lock_start_pos=(float(data.qpos[ql]),float(data.qpos[qr]))
        if t>=lock_start and t<hold_end and not motors_disabled:
            model.actuator_gainprm[actuator_ids]=0.0
            model.actuator_biasprm[actuator_ids]=0.0
            motors_disabled=True
        if t>=hold_end and lock_enabled:
            for eid in lock_ids: data.eq_active[eid]=0
            lock_enabled=False
            model.actuator_gainprm[actuator_ids]=saved_gain
            model.actuator_biasprm[actuator_ids]=saved_bias
            motors_disabled=False

        data.ctrl[actuator_ids]=theta_cmd
        data.ctrl[pin_act]=pin_cmd
        mujoco.mj_step(model,data)

        tq=[float(data.actuator_force[i]) for i in actuator_ids]
        for i in range(2): max_motor_torque[i]=max(max_motor_torque[i],abs(tq[i]))
        tire_roll_n=0.0; tire_contact_n=0
        tire_id=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,"tire_geom")
        floor_id=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,"ground")
        tire_roll_ids={mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,f"tire_roller_geom_{a}_{i}")
                       for a in ("left","right") for i in range(3)}
        floor_n=0.0; floor_contacts=0
        follower_n=0.0; follower_vertical_n=0.0; base_wedge_n=0.0
        follower_contacts=0; base_wedge_contacts=0; forbidden_interference_contacts=0
        for ci in range(data.ncon):
            c=data.contact[ci]; pair={int(c.geom1),int(c.geom2)}
            f=np.zeros(6); mujoco.mj_contactForce(model,data,ci,f)
            normal=max(0.0,float(f[0]))
            if tire_id in pair and pair.intersection(tire_roll_ids):
                tire_roll_n+=normal; tire_contact_n+=1
            if tire_id in pair and floor_id in pair:
                floor_n+=normal; floor_contacts+=1
            if pair.intersection(follower_geom_ids) and pair.intersection(wedge_geom_ids):
                follower_n+=normal; follower_contacts+=1
                world_force=c.frame.reshape(3,3).T@f[:3]
                follower_vertical_n+=abs(float(world_force[2]))
            if ((tire_geom_id in pair and
                 (pair.intersection(wedge_geom_ids) or pair.intersection(follower_geom_ids))) or
                (pair.intersection(tire_roller_geom_ids) and pair.intersection(wedge_geom_ids))):
                forbidden_interference_contacts+=1
            if pair.intersection({
                mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,"wedge_left_geom"),
                mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,"wedge_right_geom")}) and (
                mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,"base_plate") in pair):
                base_wedge_n+=normal; base_wedge_contacts+=1

        if step%sample_every==0 or step==steps:
            row={"time_s":round(float(data.time),3),"phase":phase,
              "wedge_left_mm":round(float(data.qpos[ql])*1000,3),
              "wedge_right_mm":round(float(data.qpos[qr])*1000,3),
              "carriage_lift_mm":round(float(data.qpos[qc])*1000,3),
              "wheel_center_z_mm":round(float(data.xpos[tire_body,2])*1000,3),
              "vehicle_corner_lift_mm":round(float(data.qpos[qw])*1000,3),
              "screw_left_turns":round(float(data.qpos[qs1])/(2*math.pi),4),
              "screw_right_turns":round(float(data.qpos[qs2])/(2*math.pi),4),
              "screw_left_torque_Nm":round(tq[0],4),"screw_right_torque_Nm":round(tq[1],4),
              "screw_left_thread_reaction_torque_Nm":round(float(data.qfrc_constraint[ds1]),4),
              "screw_right_thread_reaction_torque_Nm":round(float(data.qfrc_constraint[ds2]),4),
              "pin_insertion_mm":round(float(data.qpos[qp])*1000,3),
              "tire_roller_normal_N":round(tire_roll_n,2),"tire_roller_contacts":tire_contact_n,
              "tire_ground_normal_N":round(floor_n,2),"tire_ground_contacts":floor_contacts,
              "follower_wedge_normal_N":round(follower_n,2),
              "follower_wedge_vertical_force_N":round(follower_vertical_n,2),
              "follower_wedge_contacts":follower_contacts,
              "forbidden_interference_contacts":forbidden_interference_contacts,
              "wedge_base_normal_N":round(base_wedge_n,2),"wedge_base_contacts":base_wedge_contacts,
              "lock_enabled":int(lock_enabled),"lock_motor_disabled":int(motors_disabled)}
            rows.append(row)

        if step%int(2.0/SIM_DT)==0 or step==steps or abs(t-lock_start)<SIM_DT/2 or abs(t-hold_end)<SIM_DT/2:
            snapshots.append((float(data.time),data.qpos.copy(),data.qvel.copy(),data.act.copy(),phase))

    # Restore actuator model arrays after the locked test for reproducibility.
    model.actuator_gainprm[actuator_ids]=saved_gain
    model.actuator_biasprm[actuator_ids]=saved_bias

    csv_path=OUT/"tr24x5_wedge_lift_physics_v3.csv"
    with csv_path.open("w",newline="",encoding="utf-8") as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)

    lift_rows=[r for r in rows if r["phase"]=="SCREW_LIFT"]
    hold_rows=[r for r in rows if r["phase"]=="LOCKED_HOLD"]
    lower_rows=[r for r in rows if r["phase"]=="SCREW_LOWER"]
    def peak(seq,key): return max(abs(float(r[key])) for r in seq) if seq else 0.0
    def mean(seq,key): return sum(abs(float(r[key])) for r in seq)/len(seq) if seq else 0.0
    lift_screw_angle=SCREW_ROTATION_END
    end=rows[-1]
    locked_stable_rows=[r for r in hold_rows if float(r["time_s"]) >= lock_start+0.20]
    lock_drift=max(
      max(abs(float(r["wedge_left_mm"])-WEDGE_STROKE*1000) for r in locked_stable_rows),
      max(abs(float(r["wedge_right_mm"])-WEDGE_STROKE*1000) for r in locked_stable_rows))
    locked_end=hold_rows[-1]
    lift_peak_left=max(float(r["wedge_left_mm"]) for r in lift_rows)
    lift_peak_right=max(float(r["wedge_right_mm"]) for r in lift_rows)
    controller_effort_each=mean(lift_rows,"screw_left_torque_Nm")
    thread_reaction_torque_each=mean(lift_rows,"screw_left_thread_reaction_torque_Nm")
    friction_multiplier=math.tan(THREAD_LEAD_ANGLE+THREAD_FRICTION_ANGLE)/math.tan(THREAD_LEAD_ANGLE)
    corrected_torque_each=thread_reaction_torque_each*friction_multiplier
    ideal_axial_each=thread_reaction_torque_each/SCREW_RATIO
    # A roller follows the wedge by rolling, not by sliding as a block.
    # Use the ideal frictionless ramp component for the independent static check;
    # account for assumed thread friction separately.
    static_supported_mass=(QUARTER_SPRUNG_MASS+TIRE_MASS+KNUCKLE_MASS+15.0+6*0.20+2*0.45)
    static_vertical_per_wedge=(static_supported_mass*9.81)/2
    static_horizontal_per_wedge=static_vertical_per_wedge*math.tan(ANGLE)
    static_thread_torque_each=static_horizontal_per_wedge*(SCREW_MEAN_DIAMETER/2)*math.tan(THREAD_LEAD_ANGLE+THREAD_FRICTION_ANGLE)
    checks={
      "both_wedges_reach_99_percent_stroke":float(locked_end["wedge_left_mm"])>=0.99*WEDGE_STROKE*1000 and float(locked_end["wedge_right_mm"])>=0.99*WEDGE_STROKE*1000,
      "carriage_lift_reaches_38mm":max(float(r["carriage_lift_mm"]) for r in lift_rows+hold_rows)>=38.0,
      "six_tire_support_contacts_at_lock":max(int(r["tire_roller_contacts"]) for r in hold_rows)>=6,
      "tire_ground_contact_lost_when_locked":min(int(r["tire_ground_contacts"]) for r in hold_rows)==0,
      "lock_pin_fully_inserted_before_hold_end":float(locked_end["pin_insertion_mm"])>=0.99*PIN_TRAVEL*1000,
      "wedge_position_held_under_reverse_disturbance":lock_drift<0.10,
      "mechanism_returns_to_floor_after_lowering":float(end["carriage_lift_mm"])<2.0 and float(end["wedge_left_mm"])<2.0 and abs(float(end["wheel_center_z_mm"])-TIRE_RADIUS*1000)<1.0,
      "tire_returns_within_1mm_of_floor":abs(float(end["wheel_center_z_mm"])-TIRE_RADIUS*1000)<1.0,
      "screw_pitch_relation_consistent":abs(float(locked_end["wedge_left_mm"])/1000-SCREW_RATIO*float(locked_end["screw_left_turns"])*2*math.pi)<0.0001,
      "no_tire_wedge_follower_or_roller_interference":max(int(r["forbidden_interference_contacts"]) for r in rows)==0
    }
    if not all(checks.values()):
        raise RuntimeError("TR24x5 wedge simulation checks failed: "+repr(checks))

    # Analytical thread friction is applied to the force/torque transmitted by the
    # ideal helical equality constraint; it is not a resolved helical thread mesh.
    summary={
      "engine":"MuJoCo "+mujoco.__version__,
      "model":"rigid loaded tyre assembly (420 kg total corner payload) plus dual inclined-box wedge sliders, two rotating TR24x5 lead screws, six tyre rollers, two ramp followers and a pin-activated mechanical lock constraint",
      "mechanism":{"wedge_angle_deg":8.0,"vertical_lift_mm":40.0,
        "ramp_body_geometry":"rigid inclined slab of 15 mm thickness; top face is the 8 degree drive ramp",
        "ramp_horizontal_run_mm":round(RAMP_HORIZONTAL_RUN*1000,3),
        "follower_contact_point_offset_from_ramp_toe_mm":round(abs(FOLLOWER_CONTACT_X)*1000,3),
        "wedge_horizontal_stroke_mm":round(WEDGE_STROKE*1000,3),
        "screw_type":"TR24x5 (nominal designation)","lead_mm_per_revolution":5.0,
        "mean_thread_diameter_assumed_mm":21.0,"thread_friction_coefficient_assumed":THREAD_MU,
        "thread_half_angle_deg":15.0,"screw_rotation_deg":round(math.degrees(SCREW_ROTATION_END),2),
        "screw_revolutions":round(lift_screw_angle/(2*math.pi),3),
        "average_screw_speed_rpm":round((lift_screw_angle/(2*math.pi))*60/LIFT_S,2),
        "lead_angle_deg":round(math.degrees(THREAD_LEAD_ANGLE),3),
        "thread_friction_angle_deg":round(math.degrees(THREAD_FRICTION_ANGLE),3),
        "thread_self_locking_under_assumed_friction":THREAD_FRICTION_ANGLE>THREAD_LEAD_ANGLE,
        "two_screws_position_controlled_with_equal_reference":True,
        "mechanically_coupled_by_common_shaft":False},
      "simulation":{"timestep_s":SIM_DT,"duration_s":TOTAL_S,
        "lift_time_s":LIFT_S,"nominal_vertical_speed_mm_s":LIFT*1000/LIFT_S,
        "pin_insertion_travel_mm":PIN_TRAVEL*1000,"locked_hold_disturbance_N_per_wedge":DISTURBANCE_N,
        "rigid_supported_corner_mass_kg":QUARTER_SPRUNG_MASS+TIRE_MASS+KNUCKLE_MASS,
        "corner_load_N":(QUARTER_SPRUNG_MASS+TIRE_MASS+KNUCKLE_MASS)*9.81},
      "results":{"max_carriage_lift_mm":round(max(float(r["carriage_lift_mm"]) for r in rows),3),
        "end_carriage_lift_mm":float(end["carriage_lift_mm"]),
        "end_wedge_left_mm":float(end["wedge_left_mm"]),"end_wedge_right_mm":float(end["wedge_right_mm"]),
        "lock_wedge_left_mm":float(locked_end["wedge_left_mm"]),"lock_wedge_right_mm":float(locked_end["wedge_right_mm"]),
        "peak_wedge_left_mm":round(lift_peak_left,3),"peak_wedge_right_mm":round(lift_peak_right,3),
        "final_vehicle_corner_lift_mm":float(end["vehicle_corner_lift_mm"]),
        "final_tire_clearance_above_floor_mm":round(float(end["wheel_center_z_mm"])-TIRE_RADIUS*1000,3),
        "mean_position_controller_effort_each_during_lift_Nm":round(controller_effort_each,3),
        "peak_position_controller_effort_each_during_lift_Nm":round(peak(lift_rows,"screw_left_torque_Nm"),3),
        "mean_ideal_thread_load_reaction_torque_each_Nm":round(thread_reaction_torque_each,3),
        "peak_ideal_thread_load_reaction_torque_each_Nm":round(peak(lift_rows,"screw_left_thread_reaction_torque_Nm"),3),
        "peak_thread_friction_corrected_load_torque_each_Nm":round(peak(lift_rows,"screw_left_thread_reaction_torque_Nm")*friction_multiplier,3),
        "mean_ideal_thread_load_reaction_torque_pair_Nm":round(2*thread_reaction_torque_each,3),
        "thread_friction_torque_multiplier":round(friction_multiplier,3),
        "mean_thread_friction_corrected_load_torque_each_Nm":round(corrected_torque_each,3),
        "mean_thread_friction_corrected_load_torque_pair_Nm":round(2*corrected_torque_each,3),
        "mean_ideal_axial_load_each_screw_N":round(ideal_axial_each,1),
        "analytical_static_supported_mass_kg":round(static_supported_mass,2),
        "analytical_static_horizontal_force_each_wedge_N":round(static_horizontal_per_wedge,1),
        "analytical_static_thread_torque_each_screw_Nm":round(static_thread_torque_each,3),
        "corrected_dynamic_to_static_thread_torque_ratio":round(corrected_torque_each/static_thread_torque_each,2),
        "estimated_thread_input_power_pair_W":round(2*corrected_torque_each*(lift_screw_angle/LIFT_S),1),
        "max_lock_drift_mm":round(lock_drift,4),
        "pin_insertion_at_hold_mm":max(float(r["pin_insertion_mm"]) for r in hold_rows),
        "tire_roller_contacts_at_lock":max(int(r["tire_roller_contacts"]) for r in hold_rows),
        "tire_ground_contacts_at_lock_min":min(int(r["tire_ground_contacts"]) for r in hold_rows),
        "follower_wedge_contact_normal_peak_N":round(peak(lift_rows,"follower_wedge_normal_N"),2),
        "follower_wedge_vertical_force_peak_N":round(peak(lift_rows,"follower_wedge_vertical_force_N"),2),
        "forbidden_interference_contacts_peak":max(int(r["forbidden_interference_contacts"]) for r in rows),
        "wedge_base_contact_normal_peak_N":round(peak(lift_rows,"wedge_base_normal_N"),2)},
      "checks":checks,"all_checks_passed":all(checks.values()),
      "limitations":["One loaded wheel/corner only; the 420 kg corner payload is rigidly associated with the tyre to isolate the lift mechanism. No suspension or full chassis dynamics in this experiment.",
        "The lead screw pitch is enforced by an ideal helical equality constraint between a rotating hinge and a translating wedge. The screw threads, nut engagement and helical contact are not meshed.",
        "Thread friction torque is computed analytically from the assumed TR24 mean diameter, friction coefficient and flank half-angle; it is not resolved as physical thread contact in MuJoCo.",
        "The position-actuator output is the effort of a closed-loop position/velocity controller and includes trajectory-tracking and rotor-acceleration effects; it is reported separately and is not interpreted as the load torque at the screw.",
        "The ideal screw load torque is estimated from the reaction torque at the screw hinge generated by the helical equality constraint. The actual TR24 thread friction is then added analytically using assumed mean diameter, friction coefficient and flank angle.",
        "The wedge is a rigid inclined slab with a 15 mm nominal thickness, guided horizontally by an ideal prismatic joint; its lower face/guide rail friction is represented by joint frictionloss, not by a detailed rail contact model.",
        "The two wedge ramps and follower roller contacts are rigid; tyre deformability and contact pressure are not represented.",
        "V3 moves the two wedge/follower tracks to y=+/-140 mm, outside the 195 mm-wide tyre envelope; runtime checks reject any tyre-wedge, tyre-follower or tyre-roller-wedge interference.",
        "V3 removes the vertical tire-to-world spring and damper: the 420 kg corner payload is a rigid load, consistent with the stated no-suspension scope. The carriage's own compliance element remains.",
        "The lock pin is a 225 mm translating placeholder. Its command gates two ideal wedge-position equality constraints; actual clevis geometry, pin-hole contact, pin shear and bending are not solved.",
        "No full arm telescoping, welds, local stress, fatigue, floor unevenness or production tolerances.",
        "The 420 kg rigid corner mass, thread friction, contact friction and material properties are model assumptions, not verified vehicle data."],
      "outputs":{"xml":"simulation/models/tr24x5_wedge_lift_mujoco_v3.xml",
        "wedge_obj":"simulation/models/assets/mechanical/wedge_8deg_prism_v1.obj",
        "csv":"simulation/results/tr24x5_wedge_lift_physics_v3.csv",
        "summary":"simulation/results/tr24x5_wedge_lift_physics_summary_v3.json",
        "animation":"assets/animations/tr24x5_wedge_lift_physics_mujoco_v3.gif",
        "lift_plot":"assets/renders/tr24x5_wedge_lift_displacement_mujoco_v3.png",
        "torque_plot":"assets/renders/tr24x5_screw_torque_mujoco_v3.png"}}

    # Charts.
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        tt=[r["time_s"] for r in rows]
        fig,ax=plt.subplots(figsize=(10,5.5))
        ax.plot(tt,[r["wedge_left_mm"] for r in rows],label="Course cale")
        ax.plot(tt,[r["carriage_lift_mm"] for r in rows],label="Levée chariot")
        ax.plot(tt,[r["wheel_center_z_mm"] for r in rows],label="Centre de roue (hauteur absolue)")
        ax.set(xlabel="Temps (s)",ylabel="Déplacement / hauteur (mm)",title="TR24×5 + cale 8° — course et levage")
        ax.grid(True);ax.legend();fig.tight_layout()
        fig.savefig(RENDERS/"tr24x5_wedge_lift_displacement_mujoco_v3.png",dpi=170);plt.close(fig)
        fig,ax=plt.subplots(figsize=(10,5.5))
        ax.plot(tt,[r["screw_left_torque_Nm"] for r in rows],label="Vis gauche — couple dynamique idéal")
        ax.plot(tt,[r["screw_right_torque_Nm"] for r in rows],label="Vis droite — couple dynamique idéal")
        ax.set(xlabel="Temps (s)",ylabel="Couple moteur (N·m)",title="Couple dynamique transmis par les deux vis")
        ax.grid(True);ax.legend();fig.tight_layout()
        fig.savefig(RENDERS/"tr24x5_screw_torque_mujoco_v3.png",dpi=170);plt.close(fig)
    except Exception as e: print("PLOT_WARNING",repr(e),flush=True)

    # Render selected physical states.
    render_files=[]
    try:
        renderer=mujoco.Renderer(model,height=720,width=1000)
        cam=mujoco.MjvCamera();mujoco.mjv_defaultCamera(cam)
        cam.lookat[:]=np.array([0.0,0.0,0.48]);cam.distance=2.05
        cam.azimuth=210;cam.elevation=-14
        for idx,(snap_t,qpos,qvel,act,phase) in enumerate(snapshots):
            data.qpos[:]=qpos;data.qvel[:]=qvel;data.act[:]=act
            mujoco.mj_forward(model,data);renderer.update_scene(data,camera=cam)
            p=FRAMES/f"tr24x5_{idx:02d}_{phase.lower()}.png"
            Image.fromarray(renderer.render()).save(p);render_files.append(p)
        renderer.close()
        ims=[Image.open(p).convert("RGB") for p in render_files]
        if ims: ims[0].save(ANIM/"tr24x5_wedge_lift_physics_mujoco_v3.gif",
                           save_all=True,append_images=ims[1:],duration=650,loop=0,optimize=True)
    except Exception as e: print("RENDER_WARNING",repr(e),flush=True)

    summary_path=OUT/"tr24x5_wedge_lift_physics_summary_v3.json"
    summary["outputs"]["render_frames"]=[str(p.relative_to(ROOT)) for p in render_files]
    summary_path.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps(summary,indent=2,ensure_ascii=False),flush=True)
    print("TR24X5_WEDGE_PHYSICS_COMPLETE",flush=True)

if __name__=="__main__": main()
