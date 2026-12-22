#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""MuJoCo multibody/contact proof-of-concept: one quarter-car wheel lift."""
from pathlib import Path
import csv, json, math, os
import numpy as np
import mujoco
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[3]
MODEL_DIR=ROOT/"simulation/models"
OUT=ROOT/"simulation/results"; FRAMES=OUT/"quarter_car_mujoco_frames_v1"
RENDERS=ROOT/"assets/renders"; ANIM=ROOT/"assets/animations"
for d in (OUT,FRAMES,RENDERS,ANIM): d.mkdir(parents=True,exist_ok=True)

# Geometry in metres, converted from the preliminary CAD concept.
R_TIRE=0.31725
TIRE_WIDTH=0.195
R_ROLLER=0.015
ROLLER_HALF_LENGTH=0.0325
ROLLER_Y=(-0.065,0.0,0.065)
X_CONTACT=0.2303  # roller centre offset, radial to the 220 mm tread contact point
Z_ROLLER=R_TIRE-math.sqrt((R_TIRE+R_ROLLER)**2-X_CONTACT**2)  # exact circle/circle tangency
LIFT=0.040
SIM_DT=0.001
SETTLE_S=1.0
LIFT_SPEED=0.005
HOLD_S=1.0
QUARTER_LOAD_N=400.0*9.81
SPRING_K=60000.0
SPRING_PRELOAD=QUARTER_LOAD_N/SPRING_K

def build_mjcf():
    # The wheel is a cylinder along Y; the six small rollers have their axes
    # parallel to the wheel axle so their rolling direction follows the tread.
    x= X_CONTACT
    z=Z_ROLLER
    rollers=[]
    for arm,xx in (("left",-x),("right",x)):
        for i,yy in enumerate(ROLLER_Y):
            rollers.append(f"""
          <body name="roller_{arm}_{i}" pos="{xx:.7f} {yy:.7f} {z:.7f}">
            <joint name="roller_hinge_{arm}_{i}" type="hinge" axis="0 1 0" damping="0.015" armature="0.0001"/>
            <inertial pos="0 0 0" mass="0.20" diaginertia="0.00009 0.00002 0.00009"/>
            <geom name="roller_geom_{arm}_{i}" type="cylinder" size="{R_ROLLER:.6f} {ROLLER_HALF_LENGTH:.6f}"
              quat="0.70710678 0.70710678 0 0" rgba="0.92 0.58 0.16 1"
              friction="1.4 0.01 0.001" condim="4" solref="0.006 1" solimp="0.95 0.99 0.001"/>
          </body>""")
    return f'''<mujoco model="vehicle_parking_robot_quarter_car_lift">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="{SIM_DT}" gravity="0 0 -9.81" integrator="implicitfast"
          solver="Newton" iterations="100" cone="elliptic"/>
  <default>
    <joint limited="false" damping="2" armature="0.001"/>
    <geom friction="1.0 0.01 0.001" condim="4" solref="0.006 1" solimp="0.95 0.99 0.001"/>
  </default>
  <visual>
    <global offwidth="1100" offheight="800"/>
    <quality shadowsize="2048"/>
  </visual>
  <worldbody>
    <light pos="1 -2 3" dir="-0.2 0.3 -1" diffuse="0.8 0.8 0.8"/>
    <geom name="ground" type="plane" size="2 2 0.1" rgba="0.82 0.85 0.88 1"
          friction="1.2 0.01 0.001" condim="4"/>
    <body name="robot_base">
      <geom name="robot_base_geom" type="box" pos="0 0 0.025" size="0.31 0.19 0.025"
            rgba="0.18 0.29 0.38 1" contype="0" conaffinity="0"/>
      <body name="lift_carriage">
        <joint name="lift_z" type="slide" axis="0 0 1" range="0 {LIFT:.5f}" damping="100" armature="0.02"/>
        <inertial pos="0 0 0.02" mass="15" diaginertia="0.16 0.16 0.12"/>
        <geom name="carriage_frame" type="box" pos="0 0 0.025" size="0.29 0.17 0.015"
              rgba="0.30 0.43 0.54 1" contype="0" conaffinity="0"/>
        {''.join(rollers)}
      </body>
    </body>
    <body name="quarter_chassis" pos="0 0 0.90">
      <joint name="chassis_heave" type="slide" axis="0 0 1" range="-0.15 0.35" damping="1800" armature="0.5"/>
      <inertial pos="0 0 0" mass="400" diaginertia="80 100 100"/>
      <geom name="quarter_body_visual" type="box" pos="0 0 0" size="0.78 0.60 0.08"
            rgba="0.62 0.77 0.92 0.58" contype="0" conaffinity="0"/>
      <body name="wheel_carrier" pos="0 0 -0.58275">
        <joint name="suspension_z" type="slide" axis="0 0 1" range="-0.15 0.15"
               stiffness="{SPRING_K:.3f}" springref="{-SPRING_PRELOAD:.6f}" damping="1500" armature="0.1"/>
        <inertial pos="0 0 0" mass="2" diaginertia="0.02 0.02 0.02"/>
        <geom name="knuckle_visual" type="box" pos="0 0 0" size="0.09 0.06 0.04"
              rgba="0.22 0.35 0.43 1" contype="0" conaffinity="0"/>
        <body name="tire_wheel">
          <joint name="wheel_spin" type="hinge" axis="0 1 0" damping="0.08" armature="0.03"/>
          <inertial pos="0 0 0" mass="18" diaginertia="0.55 0.91 0.55"/>
          <geom name="tire_geom" type="cylinder" size="{R_TIRE:.6f} {TIRE_WIDTH/2:.6f}"
                quat="0.70710678 0.70710678 0 0" rgba="0.08 0.10 0.12 1"
                friction="1.2 0.01 0.001" condim="4" solref="0.006 1" solimp="0.95 0.99 0.001"/>
          <geom name="tire_tread_visual" type="cylinder" size="{R_TIRE*0.985:.6f} {TIRE_WIDTH/2+0.001:.6f}"
                quat="0.70710678 0.70710678 0 0" rgba="0.10 0.12 0.14 0.35"
                contype="0" conaffinity="0"/>
        </body>
      </body>
    </body>
  </worldbody>
  <actuator>
    <position name="lift_position" joint="lift_z" kp="5000000" kv="9000"
              ctrlrange="0 {LIFT:.5f}" forcerange="-9000 9000"/>
  </actuator>
</mujoco>'''

def name_id(model,obj,name):
    return mujoco.mj_name2id(model,obj,name)

def contact_forces(model,data):
    tire_id=name_id(model,mujoco.mjtObj.mjOBJ_GEOM,"tire_geom")
    ground_id=name_id(model,mujoco.mjtObj.mjOBJ_GEOM,"ground")
    roller_ids={name_id(model,mujoco.mjtObj.mjOBJ_GEOM,f"roller_geom_{arm}_{i}")
                for arm in ("left","right") for i in range(3)}
    roller_geom_names={}
    for arm in ("left","right"):
        for j in range(3):
            gid=name_id(model,mujoco.mjtObj.mjOBJ_GEOM,f"roller_geom_{arm}_{j}")
            roller_geom_names[gid]=f"{arm}_{j}"
    roller_n=ground_n=roller_vertical_n=0.0
    roller_contacts=ground_contacts=0
    per_roller={key:{"normal_N":0.0,"vertical_N":0.0,"contacts":0}
                for key in roller_geom_names.values()}
    for i in range(data.ncon):
        c=data.contact[i]
        f=np.zeros(6,dtype=np.float64)
        mujoco.mj_contactForce(model,data,i,f)
        pair={int(c.geom1),int(c.geom2)}
        touched=pair.intersection(roller_ids)
        if tire_id in pair and touched:
            normal_z=float(c.frame[2])
            normal=max(0.0,float(f[0]))
            vertical=abs(float(f[0])*normal_z)
            roller_n+=normal
            roller_vertical_n+=vertical
            roller_contacts+=1
            gid=next(iter(touched))
            key=roller_geom_names[gid]
            per_roller[key]["normal_N"]+=normal
            per_roller[key]["vertical_N"]+=vertical
            per_roller[key]["contacts"]+=1
        if tire_id in pair and ground_id in pair:
            ground_n+=max(0.0,float(f[0])); ground_contacts+=1
    return roller_n,ground_n,roller_vertical_n,roller_contacts,ground_contacts,per_roller

def main():
    xml=build_mjcf()
    xml_path=MODEL_DIR/"quarter_car_lift_mujoco_v1.xml"
    xml_path.write_text(xml,encoding="utf-8")
    model=mujoco.MjModel.from_xml_string(xml)
    data=mujoco.MjData(model)
    lift_adr=model.jnt_qposadr[name_id(model,mujoco.mjtObj.mjOBJ_JOINT,"lift_z")]
    susp_adr=model.jnt_qposadr[name_id(model,mujoco.mjtObj.mjOBJ_JOINT,"suspension_z")]
    chassis_adr=model.jnt_qposadr[name_id(model,mujoco.mjtObj.mjOBJ_JOINT,"chassis_heave")]
    tire_body=name_id(model,mujoco.mjtObj.mjOBJ_BODY,"tire_wheel")
    carriage_body=name_id(model,mujoco.mjtObj.mjOBJ_BODY,"lift_carriage")
    chassis_body=name_id(model,mujoco.mjtObj.mjOBJ_BODY,"quarter_chassis")
    target_id=0

    rows=[]; snapshots=[]; max_actuator_force=0.0
    total_time=SETTLE_S+LIFT/LIFT_SPEED+HOLD_S
    steps=int(total_time/SIM_DT)
    sample_every=100
    for step in range(steps+1):
        t=step*SIM_DT
        if t<=SETTLE_S:
            target=0.0
        else:
            target=min(LIFT,max(0.0,(t-SETTLE_S)*LIFT_SPEED))
        data.ctrl[target_id]=target
        mujoco.mj_step(model,data)
        actuator_force=float(data.actuator_force[0])
        max_actuator_force=max(max_actuator_force,abs(actuator_force))
        roller_n,ground_n,roller_vertical_n,roller_ncon,ground_ncon,per_roller=contact_forces(model,data)
        if step%sample_every==0 or step==steps:
            row={"time_s":round(float(data.time),4),
              "lift_target_mm":round(target*1000,3),
              "carriage_z_mm":round(float(data.qpos[lift_adr])*1000,3),
              "wheel_center_z_mm":round(float(data.xpos[tire_body,2])*1000,3),
              "chassis_z_mm":round(float(data.xpos[chassis_body,2])*1000,3),
              "suspension_travel_mm":round(float(data.qpos[susp_adr])*1000,3),
              "roller_tire_normal_N":round(roller_n,2),
              "roller_tire_vertical_component_N":round(roller_vertical_n,2),
              "ground_tire_normal_N":round(ground_n,2),
              "roller_tire_contacts":roller_ncon,"ground_tire_contacts":ground_ncon,
              "actuator_force_N":round(actuator_force,2)}
            for key,val in per_roller.items():
                row[f"roller_{key}_normal_N"]=round(val["normal_N"],2)
                row[f"roller_{key}_vertical_N"]=round(val["vertical_N"],2)
                row[f"roller_{key}_contacts"]=val["contacts"]
            rows.append(row)
        # Save deterministic states for rendering without retaining all 10k states.
        if step % int(1.0/SIM_DT)==0 or step==steps:
            snapshots.append((float(data.time),data.qpos.copy(),data.qvel.copy(),data.act.copy()))

    csv_path=OUT/"quarter_car_lift_physics_v1.csv"
    with csv_path.open("w",newline="",encoding="utf-8") as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)

    roller_names=("left_0","left_1","left_2","right_0","right_1","right_2")
    roller_final={key:round(float(rows[-1][f"roller_{key}_normal_N"]),2) for key in roller_names}

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        times=[r["time_s"] for r in rows]
        fig,ax=plt.subplots(figsize=(10,5.5))
        ax.plot(times,[r["wheel_center_z_mm"] for r in rows],label="Centre de roue")
        ax.plot(times,[r["chassis_z_mm"] for r in rows],label="Caisse quart de véhicule")
        ax.plot(times,[317.25+r["carriage_z_mm"] for r in rows],label="Position verticale du chariot + décalage")
        ax.set(xlabel="Temps simulé (s)",ylabel="Hauteur (mm)",
          title="Quart de véhicule MuJoCo — déplacement vertical et levage")
        ax.grid(True); ax.legend(); fig.tight_layout()
        fig.savefig(RENDERS/"quarter_car_lift_heights_mujoco_v1.png",dpi=170); plt.close(fig)
        fig,ax=plt.subplots(figsize=(10,5.5))
        ax.plot(times,[r["roller_tire_normal_N"] for r in rows],label="Contacts rouleaux / pneu")
        ax.plot(times,[r["ground_tire_normal_N"] for r in rows],label="Contact pneu / sol")
        ax.set(xlabel="Temps simulé (s)",ylabel="Force normale totale (N)",
          title="Répartition des forces normales — contact multibody")
        ax.grid(True); ax.legend(); fig.tight_layout()
        fig.savefig(RENDERS/"quarter_car_contact_forces_mujoco_v1.png",dpi=170); plt.close(fig)
        roller_names=("left_0","left_1","left_2","right_0","right_1","right_2")
        roller_values=[roller_final[name] for name in roller_names]
        fig,ax=plt.subplots(figsize=(9,5.2))
        ax.bar(roller_names,roller_values)
        ax.set(xlabel="Rouleau (trois sur chaque bras)",ylabel="Force normale (N)",
          title="Charge normale individuelle des six rouleaux — fin de levage")
        ax.grid(True,axis="y"); fig.tight_layout()
        fig.savefig(RENDERS/"quarter_car_individual_roller_loads_mujoco_v1.png",dpi=170); plt.close(fig)
    except Exception as e:
        print("PLOT_WARNING",repr(e),flush=True)

    render_files=[]
    try:
        renderer=mujoco.Renderer(model,height=720,width=1000)
        cam=mujoco.MjvCamera(); mujoco.mjv_defaultCamera(cam)
        cam.lookat[:]=np.array([0.0,0.0,0.53]); cam.distance=1.95
        cam.azimuth=190; cam.elevation=-12
        for idx,(snap_t,qpos,qvel,act) in enumerate(snapshots):
            data.qpos[:]=qpos; data.qvel[:]=qvel; data.act[:]=act
            mujoco.mj_forward(model,data)
            renderer.update_scene(data,camera=cam)
            image=Image.fromarray(renderer.render())
            p=FRAMES/f"quarter_car_{idx:02d}.png"; image.save(p); render_files.append(p)
        renderer.close()
        ims=[Image.open(p).convert("RGB") for p in render_files]
        if ims:
            ims[0].save(ANIM/"quarter_car_lift_physics_mujoco_v1.gif",
                save_all=True,append_images=ims[1:],duration=650,loop=0,optimize=True)
    except Exception as e:
        print("RENDER_WARNING",repr(e),flush=True)

    def peak(key): return max(float(x[key]) for x in rows)
    def last(key): return float(rows[-1][key])
    baseline=min(rows,key=lambda x:abs(x["time_s"]-(SETTLE_S+0.001)))
    wheel_lift_mm=last("wheel_center_z_mm")-baseline["wheel_center_z_mm"]
    chassis_lift_mm=last("chassis_z_mm")-baseline["chassis_z_mm"]
    expected_supported_weight=QUARTER_LOAD_N+(18.0+2.0)*9.81
    vertical_force_error=abs(last("roller_tire_vertical_component_N")-expected_supported_weight)
    roller_final={key:round(last(f"roller_{key}_normal_N"),2)
                  for key in ("left_0","left_1","left_2","right_0","right_1","right_2")}
    roller_min=min(roller_final.values()); roller_max=max(roller_final.values())
    roller_contact_counts={key:int(rows[-1][f"roller_{key}_contacts"])
      for key in ("left_0","left_1","left_2","right_0","right_1","right_2")}
    checks={"carriage_reaches_39mm":last("carriage_z_mm")>=39.0,
      "six_roller_contacts_at_end":int(last("roller_tire_contacts"))==6,
      "each_individual_roller_has_contact":all(v>=1 for v in roller_contact_counts.values()),
      "tire_lifted_clear_of_floor":int(last("ground_tire_contacts"))==0 and last("ground_tire_normal_N")<10.0,
      "wheel_lift_tracks_carriage":abs(wheel_lift_mm-last("carriage_z_mm"))<2.0,
      "vertical_contact_force_balances_sprung_plus_unsprung_weight":vertical_force_error<50.0}
    if not all(checks.values()):
        raise RuntimeError("MuJoCo physical checks failed: "+repr(checks))
    summary={"engine":"MuJoCo "+mujoco.__version__,
      "model":"single wheel + quarter sprung mass + vertical suspension + six rotating support rollers + actuated lift carriage",
      "simulation":{"physics_timestep_s":SIM_DT,"total_time_s":total_time,"settle_s":SETTLE_S,
        "target_lift_mm":40.0,"commanded_lift_speed_mm_s":LIFT_SPEED*1000,
        "quarter_vehicle_static_load_N":QUARTER_LOAD_N,
        "expected_supported_weight_including_wheel_and_carrier_N":expected_supported_weight,
        "suspension_stiffness_N_m":SPRING_K,
        "spring_preload_mm":SPRING_PRELOAD*1000},
      "geometry":{"tire_radius_mm":R_TIRE*1000,"tire_width_mm":TIRE_WIDTH*1000,
        "roller_radius_mm":R_ROLLER*1000,"roller_count":6,"roller_axis":"parallel to wheel axle (Y)",
        "contact_x_mm":X_CONTACT*1000,"roller_center_z_mm":Z_ROLLER*1000},
      "checks":checks,
      "all_checks_passed":all(checks.values()),
      "results":{"final_carriage_lift_mm":last("carriage_z_mm"),
        "final_wheel_center_z_mm":last("wheel_center_z_mm"),
        "wheel_lift_relative_to_settled_mm":round(wheel_lift_mm,3),
        "final_chassis_z_mm":last("chassis_z_mm"),
        "chassis_lift_relative_to_settled_mm":round(chassis_lift_mm,3),
        "max_roller_tire_normal_force_N":peak("roller_tire_normal_N"),
        "final_roller_tire_normal_force_N":last("roller_tire_normal_N"),
        "final_roller_tire_vertical_component_N":last("roller_tire_vertical_component_N"),
        "vertical_force_balance_error_vs_supported_weight_N":round(vertical_force_error,2),
        "individual_roller_normal_forces_N":roller_final,
        "min_individual_roller_normal_force_N":roller_min,
        "max_individual_roller_normal_force_N":roller_max,
        "roller_normal_force_spread_N":round(roller_max-roller_min,2),
        "individual_roller_contact_counts":roller_contact_counts,
        "final_ground_tire_normal_force_N":last("ground_tire_normal_N"),
        "max_actuator_force_N":max_actuator_force,
        "max_roller_tire_contacts":max(x["roller_tire_contacts"] for x in rows),
        "final_roller_tire_contacts":int(last("roller_tire_contacts"))},
      "outputs":{"mjcf":str(xml_path.relative_to(ROOT)),
        "csv":str(csv_path.relative_to(ROOT)),
        "height_plot":"assets/renders/quarter_car_lift_heights_mujoco_v1.png",
        "contact_plot":"assets/renders/quarter_car_contact_forces_mujoco_v1.png",
        "individual_roller_load_plot":"assets/renders/quarter_car_individual_roller_loads_mujoco_v1.png",
        "animation":"assets/animations/quarter_car_lift_physics_mujoco_v1.gif" if render_files else None,
        "render_frames":[str(p.relative_to(ROOT)) for p in render_files]},
      "limitations":["One wheel / one corner of vehicle only; not four-wheel coupled vehicle.",
        "The tire is represented by a rigid cylinder, not a deformable pneumatic tire.",
        "Suspension is a vertical spring-damper degree of freedom; no wishbones, steering, camber or tire compliance.",
        "Rollers, cradle and wedge are simplified; the wedge is represented by a vertical prismatic lift actuator.",
        "The chassis is a quarter-car sprung mass with only vertical heave, not full-body pitch/roll.",
        "No floor unevenness, wheel slip study, structural stress, fatigue or lock-pin strength calculation.",
        "The 400 kg corner load, spring stiffness, preload, friction and actuator limit are model assumptions, not verified vehicle data."]}
    summary_path=OUT/"quarter_car_lift_physics_summary_v1.json"
    summary_path.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps(summary,indent=2,ensure_ascii=False),flush=True)
    print("PHYSICS_RUN_COMPLETE",flush=True)

if __name__=="__main__": main()
