#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Dynamic kinematic proof of the Plan17 V3 motor/reducer/belt/double-nut chain."""
from __future__ import annotations
import csv, json, math
from pathlib import Path
import xml.etree.ElementTree as ET
import cv2
import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
MD, RES, RENDERS, ANIM = (ROOT / p for p in (
    "simulation/models", "simulation/results", "assets/renders", "assets/animations"))
MODEL = MD / "double_nut_deployment_transmission_v3.xml"
CSV = RES / "double_nut_deployment_transmission_v3.csv"
SUMMARY = RES / "double_nut_deployment_transmission_v3_summary.json"
STATES = RES / "double_nut_deployment_transmission_v3_states.npz"
VIDEO = ANIM / "double_nut_deployment_transmission_v3.mp4"
BOARD = RENDERS / "double_nut_deployment_transmission_v3_board.png"

DT, FPS, SETTLE, MOVE, HOLD = 0.001, 30, 0.5, 10.0, 1.0
TOTAL = SETTLE + MOVE + HOLD
PIVOT_X, PIVOT_Y, PIVOT_Z = 0.220, 0.168, 0.025
NUT_X, NUT_Y, NUT_Z = 0.090, 0.165, 0.090
ARM_PIN_R, ARM_PIN_RISE = 0.045, 0.065
LINK_LENGTH = math.hypot(PIVOT_X-NUT_X, PIVOT_Y+ARM_PIN_R-NUT_Y)
SCREW_LEAD = 0.005
NUT_X_STOWED = abs((-PIVOT_X+ARM_PIN_R) +
    math.sqrt(LINK_LENGTH**2-(PIVOT_Y-NUT_Y)**2))
NUT_TRAVEL = NUT_X-NUT_X_STOWED
SCREW_TARGET = NUT_TRAVEL*2*math.pi/SCREW_LEAD
PLANETARY_RATIO, BELT_RATIO = 10.0, 2.0
TOTAL_RATIO = PLANETARY_RATIO*BELT_RATIO
MOTOR_TARGET = SCREW_TARGET*TOTAL_RATIO
BELT_PITCH=0.005
DRIVE_PD=20*BELT_PITCH/math.pi
DRIVEN_PD=40*BELT_PITCH/math.pi
MOTOR_Y=0.020878784424954915
SCREW_Y=NUT_Y
PULLEY_X=0.300

def qz(a):
    return f"{math.cos(a/2):.12f} 0 0 {math.sin(a/2):.12f}"

def box(parent,name,pos,size,rgba):
    ET.SubElement(parent,"geom",{"name":name,"type":"box",
        "pos":" ".join(f"{v:.9f}" for v in pos),
        "size":" ".join(f"{v:.9f}" for v in size),"rgba":rgba,
        "contype":"0","conaffinity":"0"})

def cyl(parent,name,pos,radius,length,axis,rgba):
    quat="0.707106781 0 0.707106781 0" if axis=="x" else "1 0 0 0"
    ET.SubElement(parent,"geom",{"name":name,"type":"cylinder",
        "pos":" ".join(f"{v:.9f}" for v in pos),
        "size":f"{radius:.9f} {length/2:.9f}","quat":quat,"rgba":rgba,
        "contype":"0","conaffinity":"0"})

def body(parent,name,pos):
    return ET.SubElement(parent,"body",{"name":name,
        "pos":" ".join(f"{v:.9f}" for v in pos)})

def inertial(b,mass,diaginertia):
    ET.SubElement(b,"inertial",{"pos":"0 0 0","mass":str(mass),
        "diaginertia":" ".join(str(v) for v in diaginertia)})

def hinge(b,name,axis="1 0 0",damping="0.05",armature="0.001"):
    ET.SubElement(b,"joint",{"name":name,"type":"hinge","axis":axis,
        "damping":damping,"armature":armature})

def build_xml():
    root=ET.Element("mujoco",{"model":"double_nut_deployment_transmission_v3"})
    ET.SubElement(root,"compiler",{"angle":"radian","autolimits":"true"})
    ET.SubElement(root,"option",{"timestep":str(DT),"gravity":"0 0 -9.81",
        "integrator":"implicitfast","cone":"elliptic"})
    visual=ET.SubElement(root,"visual")
    ET.SubElement(visual,"global",{"offwidth":"1280","offheight":"720"})
    world=ET.SubElement(root,"worldbody")
    ET.SubElement(world,"geom",{"name":"ground","type":"plane",
        "pos":"0 0 -0.045","size":"5 5 .1","rgba":".92 .94 .96 1"})
    ET.SubElement(world,"light",{"name":"studio_key","pos":"1 -1.5 2.5",
        "dir":"-0.2 0.5 -1","directional":"true","diffuse":".95 .95 .95",
        "specular":".35 .35 .35","ambient":".28 .28 .28"})
    ET.SubElement(world,"light",{"name":"studio_fill","pos":"-1 1 1.8",
        "dir":".4 -0.4 -1","directional":"true","diffuse":".55 .62 .72",
        "specular":".18 .18 .18","ambient":".15 .15 .15"})
    base=body(world,"base",(0,0,0))
    box(base,"base_plate",(0,0,.022),(.310,.192,.022),".18 .28 .38 1")
    for sy in (-1,1):
        box(base,f"side_rail_{sy}",(0,sy*.128,.047),(.280,.020,.023),".34 .44 .54 1")
    # Main arm pivots, risers, and the telescopic beam envelopes.
    for side,sx,arange in (("left",-PIVOT_X,"-1.57079632679 0"),
                           ("right",PIVOT_X,"0 1.57079632679")):
        box(base,f"pivot_mount_{side}",(sx,.158,PIVOT_Z),(.064,.010,.023),".36 .46 .55 1")
        a=body(base,f"arm_{side}",(sx,PIVOT_Y,PIVOT_Z))
        ET.SubElement(a,"joint",{"name":f"arm_{side}_hinge","type":"hinge",
            "axis":"0 0 1","range":arange,"limited":"true","damping":".15","armature":".02"})
        inertial(a,2.0,(.12,.08,.06))
        box(a,f"support_arm_main_{side}",(0,.150,0),(.035,.150,.016),".25 .45 .64 1")
        box(a,f"support_arm_telescopic_{side}",(0,.414,.004),(.031,.214,.0135),".68 .73 .77 1")
        box(a,f"arm_pin_riser_{side}",(0,ARM_PIN_R,ARM_PIN_RISE/2),(.012,.016,ARM_PIN_RISE/2),".49 .55 .61 1")
        cyl(a,f"arm_pin_{side}",(0,ARM_PIN_R,ARM_PIN_RISE),.008,.020,"z",".94 .69 .12 1")
    # Screw support bearings and the spindle body.
    for x in (-.150,.150,.250,.266):
        box(base,f"screw_bearing_pedestal_{int(x*1000)}",(x,NUT_Y,.054),(.026,.028,.020),".37 .47 .56 1")
        cyl(base,f"screw_bearing_outer_{int(x*1000)}",(x,NUT_Y,NUT_Z),.0235,.014,"x",".64 .70 .75 1")
        cyl(base,f"screw_bearing_inner_{int(x*1000)}",(x,NUT_Y,NUT_Z),.013,.014,"x",".96 .69 .12 1")
    screw=body(base,"deployment_screw",(0,NUT_Y,NUT_Z))
    hinge(screw,"screw_hinge")
    inertial(screw,.65,(.0008,.0008,.0008))
    cyl(screw,"spindle_core",(0,0,0),.0094,.500,"x",".68 .73 .77 1")
    # Screw pulley is carried by the screw body at the outboard x coordinate.
    cyl(screw,"screw_pulley_40T",(PULLEY_X,0,0),DRIVEN_PD/2+.001,.020,"x",".11 .14 .17 1")
    # Motor stator + rotor. The rotor has a distinct joint so planetary ratio is explicit.
    box(base,"motor_mount_plate",(.170,MOTOR_Y,.050),(.260,.086,.006),".36 .46 .55 1")
    motor_housing=body(base,"motor_housing",(0,0,0))
    cyl(motor_housing,"brushless_motor_stator",(.145,MOTOR_Y,.090),.031,.090,"x",".12 .19 .26 1")
    rotor=body(base,"motor_rotor",(0.145,MOTOR_Y,.090))
    hinge(rotor,"motor_rotor_hinge")
    inertial(rotor,.45,(.00035,.00035,.00035))
    cyl(rotor,"motor_rotor_visual",(0,0,0),.018,.084,"x",".69 .74 .79 1")
    # Fixed gearbox case + rotating planetary output pulley at X=300 mm.
    cyl(base,"planetary_reducer_case",(.225,MOTOR_Y,.090),.029,.056,"x",".38 .48 .56 1")
    output=body(base,"motor_pulley_output",(PULLEY_X,MOTOR_Y,.090))
    hinge(output,"motor_pulley_hinge")
    inertial(output,.12,(.00008,.00008,.00008))
    cyl(output,"motor_pulley_20T",(0,0,0),DRIVE_PD/2+.001,.020,"x",".10 .13 .16 1")
    # Timing belt is a static visual envelope; its exact rotation ratio is an equality constraint.
    box(base,"timing_belt_upper_run",(PULLEY_X,(MOTOR_Y+SCREW_Y)/2,.118),
        (.020,(SCREW_Y-MOTOR_Y),.005),".07 .09 .11 1")
    box(base,"timing_belt_lower_run",(PULLEY_X,(MOTOR_Y+SCREW_Y)/2,.062),
        (.020,(SCREW_Y-MOTOR_Y),.005),".07 .09 .11 1")
    # Twin guide rods and bearing blocks, all aligned with the screw X axis.
    for i,gy in enumerate((.135,.185)):
        cyl(base,f"linear_guide_rod_{i}",(0,gy,.145),.008,.300,"x",".62 .69 .76 1")
        for side,x0,sign in (("left",-NUT_X,1),("right",NUT_X,-1)):
            carriage=body(base,f"nut_{side}_guide_carriage_{i}",(x0,gy,.145))
            ET.SubElement(carriage,"joint",{"name":f"guide_{side}_{i}_slide","type":"slide",
                "axis":"1 0 0","limited":"false","damping":".15","armature":".005"})
            inertial(carriage,.10,(.0001,.0001,.0001))
            box(carriage,f"linear_bearing_{side}_{i}",(0,0,0),(.038,.028,.028),".10 .12 .15 1")
    # Opposed nut blocks; their translations are coupled to the screw lead.
    for side,x0,direction in (("left",-NUT_X,1),("right",NUT_X,-1)):
        nut=body(base,f"nut_{side}",(x0,NUT_Y,NUT_Z))
        rng=(f"0 {NUT_TRAVEL*1.01:.9f}" if direction==1 else f"{-NUT_TRAVEL*1.01:.9f} 0")
        ET.SubElement(nut,"joint",{"name":f"nut_{side}_slide","type":"slide","axis":"1 0 0",
            "range":rng,"limited":"true","damping":".2","armature":".01"})
        inertial(nut,.35,(.0005,.0005,.0005))
        box(nut,f"nut_{side}_visual",(0,0,0),(.022,.015,.014),".95 .70 .18 1")
        link=body(nut,f"link_{side}",(0,0,0))
        angle=math.atan2(PIVOT_Y+ARM_PIN_R-NUT_Y,
            (-PIVOT_X+NUT_X) if side=="left" else (PIVOT_X-NUT_X))
        link.set("quat",qz(angle))
        ET.SubElement(link,"joint",{"name":f"link_{side}_hinge","type":"hinge",
            "axis":"0 0 1","damping":".03","armature":".005"})
        inertial(link,.22,(.0005,.0005,.0005))
        box(link,f"arm_link_{side}",(LINK_LENGTH/2,0,0),(LINK_LENGTH/2,.007,.006),".95 .42 .14 1")

    # Ideal ratios for the planetary reducer and synchronous belt; no tooth contact is modeled.
    eq=ET.SubElement(root,"equality")
    ET.SubElement(eq,"joint",{"name":"planetary_10_to_1","joint1":"motor_pulley_hinge",
        "joint2":"motor_rotor_hinge","polycoef":f"0 {1/PLANETARY_RATIO:.12f} 0 0 0",
        "solref":".001 1","solimp":".999 .9999 .0001"})
    ET.SubElement(eq,"joint",{"name":"belt_20T_40T","joint1":"screw_hinge",
        "joint2":"motor_pulley_hinge","polycoef":f"0 {1/BELT_RATIO:.12f} 0 0 0",
        "solref":".001 1","solimp":".999 .9999 .0001"})
    pitch=SCREW_LEAD/(2*math.pi)
    for side,sgn in (("left",1),("right",-1)):
        ET.SubElement(eq,"joint",{"name":f"nut_{side}_screw_lead","joint1":f"nut_{side}_slide",
            "joint2":"screw_hinge","polycoef":f"0 {sgn*pitch:.12f} 0 0 0",
            "solref":".001 1","solimp":".999 .9999 .0001"})
        ET.SubElement(eq,"connect",{"name":f"{side}_link_arm_pin","body1":f"link_{side}",
            "body2":f"arm_{side}","anchor":f"{LINK_LENGTH:.12f} 0 0",
            "solref":".001 1","solimp":".999 .9999 .0001"})
    actuator=ET.SubElement(root,"actuator")
    ET.SubElement(actuator,"position",{"name":"motor_position_servo",
        "joint":"motor_rotor_hinge","kp":"200","kv":"28","ctrllimited":"true",
        "ctrlrange":f"0 {MOTOR_TARGET*1.02:.8f}","forcelimited":"true","forcerange":"-250 250"})
    ET.indent(root,space="  ")
    ET.ElementTree(root).write(MODEL,encoding="unicode",xml_declaration=True)

def main():
    for p in (RES,RENDERS,ANIM): p.mkdir(parents=True,exist_ok=True)
    build_xml()
    model=mujoco.MjModel.from_xml_path(str(MODEL))
    data=mujoco.MjData(model)
    names=("motor_rotor_hinge","motor_pulley_hinge","screw_hinge","nut_left_slide",
           "nut_right_slide","arm_left_hinge","arm_right_hinge")
    jid={n:mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,n) for n in names}
    qadr={n:int(model.jnt_qposadr[i]) for n,i in jid.items()}
    aid=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_ACTUATOR,"motor_position_servo")
    bid={n:mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_BODY,n)
         for n in ("arm_left","arm_right","link_left","link_right")}
    mujoco.mj_forward(model,data)
    rows,frames,times=[],[],[]
    pitch=SCREW_LEAD/(2*math.pi)
    max_planetary=max_belt=max_screw=max_link=max_sym=max_torque=0.0
    frame_step=int(round(1/(FPS*DT)))
    for step in range(int(round(TOTAL/DT))):
        t=step*DT
        progress=max(0.0,min(1.0,(t-SETTLE)/MOVE))
        data.ctrl[aid]=MOTOR_TARGET*progress
        mujoco.mj_step(model,data)
        qm=float(data.qpos[qadr["motor_rotor_hinge"]])
        qp=float(data.qpos[qadr["motor_pulley_hinge"]])
        qs=float(data.qpos[qadr["screw_hinge"]])
        nl=float(data.qpos[qadr["nut_left_slide"]])
        nr=float(data.qpos[qadr["nut_right_slide"]])
        al=float(data.qpos[qadr["arm_left_hinge"]])
        ar=float(data.qpos[qadr["arm_right_hinge"]])
        eplanet=abs(qp-qm/PLANETARY_RATIO)
        ebelt=abs(qs-qp/BELT_RATIO)
        escrew=max(abs(nl-pitch*qs),abs(nr+pitch*qs))
        max_planetary=max(max_planetary,eplanet)
        max_belt=max(max_belt,ebelt)
        max_screw=max(max_screw,escrew)
        max_sym=max(max_sym,abs(al+ar))
        link_errors=[]
        for side in ("left","right"):
            bl,ba=bid[f"link_{side}"],bid[f"arm_{side}"]
            end=np.asarray(data.xpos[bl])+np.asarray(data.xmat[bl]).reshape(3,3)@np.array([LINK_LENGTH,0,0])
            pinw=np.asarray(data.xpos[ba])+np.asarray(data.xmat[ba]).reshape(3,3)@np.array([0,ARM_PIN_R,ARM_PIN_RISE])
            link_errors.append(float(np.linalg.norm(end-pinw)))
        max_link=max(max_link,*link_errors)
        torque=float(data.actuator_force[aid])
        max_torque=max(max_torque,abs(torque))
        xl=-NUT_X+nl; xr=NUT_X+nr
        rows.append({"time_s":t,"motor_angle_rad":qm,"planetary_output_angle_rad":qp,
            "screw_angle_rad":qs,"nut_left_x_mm":xl*1000,"nut_right_x_mm":xr*1000,
            "nut_separation_mm":(xr-xl)*1000,"arm_left_angle_deg":math.degrees(al),
            "arm_right_angle_deg":math.degrees(ar),"planetary_ratio_error_rad":eplanet,
            "belt_ratio_error_rad":ebelt,"screw_lead_error_mm":escrew*1000,
            "link_closure_error_mm":max(link_errors)*1000,
            "motor_servo_torque_Nm":torque})
        if step%frame_step==0:
            frames.append(data.qpos.copy()); times.append(t)
    with CSV.open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)
    np.savez_compressed(STATES,qpos=np.asarray(frames),times=np.asarray(times),
                        frame_rate=np.asarray([FPS]))
    qfinal={n:float(data.qpos[qadr[n]]) for n in names}
    final_l=qfinal["arm_left_hinge"]; final_r=qfinal["arm_right_hinge"]
    final_nl=-NUT_X+qfinal["nut_left_slide"]
    final_nr=NUT_X+qfinal["nut_right_slide"]
    final_gap=(final_nr-final_nl)*1000-44.0
    checks={
        "planetary_ratio_error_below_0_05rad":max_planetary<.05,
        "belt_ratio_error_below_0_05rad":max_belt<.05,
        "screw_lead_error_below_0_1mm":max_screw<.0001,
        "link_closure_error_below_1mm":max_link<.001,
        "arms_reach_90deg_within_3deg":abs(final_l+math.pi/2)<math.radians(3) and abs(final_r-math.pi/2)<math.radians(3),
        "arms_remain_symmetric_within_1deg":max_sym<math.radians(1),
        "opposed_nuts_reach_stowed_positions":abs(final_nl+NUT_X_STOWED)<.005 and abs(final_nr-NUT_X_STOWED)<.005,
        "stowed_nut_housings_do_not_overlap":final_gap>0,
        "total_reduction_is_20_to_1":abs(TOTAL_RATIO-20)<1e-9,
        "motor_rotation_is_20x_screw_rotation":abs(qfinal["motor_rotor_hinge"]/qfinal["screw_hinge"]-20)<.02,
    }

    renderer=mujoco.Renderer(model,height=720,width=1280)
    cam=mujoco.MjvCamera(); mujoco.mjv_defaultCamera(cam)
    cam.type=mujoco.mjtCamera.mjCAMERA_FREE
    cam.lookat[:]=[0.0,.125,.085]; cam.distance=1.05; cam.azimuth=140; cam.elevation=-42
    video=cv2.VideoWriter(str(VIDEO),cv2.VideoWriter_fourcc(*"mp4v"),FPS,(1280,720))
    if not video.isOpened(): raise RuntimeError("Could not open video writer")
    keyframes=[]
    for i,q in enumerate(frames):
        data.qpos[:]=q; mujoco.mj_forward(model,data)
        renderer.update_scene(data,camera=cam)
        rgb=renderer.render()
        video.write(cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR))
        if i in {0,45,75,105,135,len(frames)-1}:
            keyframes.append((times[i],Image.fromarray(rgb.copy())))
    video.release(); renderer.close()
    cap=cv2.VideoCapture(str(VIDEO)); decoded=0
    while True:
        ok,_=cap.read()
        if not ok: break
        decoded+=1
    width=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); height=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps=cap.get(cv2.CAP_PROP_FPS); cap.release()
    render_ok=decoded==len(frames) and width==1280 and height==720 and abs(fps-FPS)<.1
    checks["render_decodes_all_frames"]=render_ok

    board=Image.new("RGB",(1920,1120),(238,242,246)); d=ImageDraw.Draw(board)
    try: ft=ImageFont.truetype("DejaVuSans-Bold.ttf",24)
    except OSError: ft=ImageFont.load_default()
    d.text((30,18),"PLAN 17 — MOTOR / REDUCTION / BELT / DOUBLE-NUT KINEMATICS",font=ft,fill=(26,43,60))
    for i,(tm,im) in enumerate(keyframes):
        x=20+(i%3)*635; y=58+(i//3)*520
        im.thumbnail((605,460)); board.paste(im,(x,y+30))
        d.text((x+8,y+5),f"t = {tm:.2f} s",font=ft,fill=(26,43,60))
    board.save(BOARD)
    summary={
        "model":"double_nut_deployment_transmission_v3",
        "scope":"dynamic ideal-gear kinematic proof; the belt is represented by an ideal ratio constraint, not tooth contact or belt elasticity",
        "geometry":{"nut_travel_each_mm":NUT_TRAVEL*1000,"screw_lead_mm_rev":SCREW_LEAD*1000,
            "planetary_ratio":PLANETARY_RATIO,"belt_ratio":BELT_RATIO,"total_reduction":TOTAL_RATIO,
            "motor_target_angle_rad":MOTOR_TARGET,"screw_target_angle_rad":SCREW_TARGET,
            "motor_revolutions":MOTOR_TARGET/(2*math.pi),"screw_revolutions":SCREW_TARGET/(2*math.pi)},
        "results":{"final_angles_deg":{"motor":math.degrees(qfinal["motor_rotor_hinge"]),
            "planetary_output":math.degrees(qfinal["motor_pulley_hinge"]),
            "screw":math.degrees(qfinal["screw_hinge"]),
            "arm_left":math.degrees(final_l),"arm_right":math.degrees(final_r)},
            "max_planetary_ratio_error_rad":max_planetary,"max_belt_ratio_error_rad":max_belt,
            "max_screw_lead_error_mm":max_screw*1000,"max_link_closure_error_mm":max_link*1000,
            "max_arm_symmetry_error_deg":math.degrees(max_sym),
            "final_nut_spacing_mm":(final_nr-final_nl)*1000,"final_nut_face_gap_mm":final_gap,
            "peak_servo_torque_Nm":max_torque},
        "render":{"video":str(VIDEO.relative_to(ROOT)),"board":str(BOARD.relative_to(ROOT)),
            "decoded_frames":decoded,"fps":fps,"width":width,"height":height,
            "duration_s":decoded/fps if fps else None,"qa_passed":render_ok},
        "checks":checks,"all_checks_passed":all(checks.values()),
        "limitations":[
            "Planetary and timing-belt ratios use ideal equality constraints. Belt stretch, tooth engagement, backlash and efficiency are not modeled.",
            "The servo torque is an ideal model result, not motor selection or a loaded torque requirement.",
            "The 5 mm/rev opposed-hand spindle lead is provisional; no supplier geometry or thread contact is modeled.",
            "Guide bearings are represented as simplified visual bodies and do not yet constrain the nut carriage with actual bushing contact.",
            "This is a single paired-arm module only, not the four-wheel vehicle integration.",
            "No motor thermal, gearbox service factor, belt tensile rating, shaft torsion, bearing life, structural fatigue or physical prototype validation."
        ],
        "files":{"mjcf":str(MODEL.relative_to(ROOT)),"csv":str(CSV.relative_to(ROOT)),
            "summary":str(SUMMARY.relative_to(ROOT)),"states":str(STATES.relative_to(ROOT))}
    }
    SUMMARY.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(summary,indent=2,ensure_ascii=False))
    print("CHECKS")
    for k,v in checks.items(): print(("PASS" if v else "FAIL"),k)
    print("ALL_CHECKS_PASSED=",summary["all_checks_passed"])
    if not summary["all_checks_passed"]: raise SystemExit(2)

if __name__=="__main__": main()
