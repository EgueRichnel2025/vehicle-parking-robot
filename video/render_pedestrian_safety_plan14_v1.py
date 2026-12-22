#!/usr/bin/env python3
"""3D pedestrian safety visualization synchronized with the transport stop scenario."""
from __future__ import annotations
import csv, json, math, xml.etree.ElementTree as ET
from pathlib import Path
import cv2, mujoco, numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
MD=ROOT/"simulation/models"; RES=ROOT/"simulation/results"
ANIM=ROOT/"assets/animations"; RENDER=ROOT/"assets/renders"; VIDEO=ROOT/"video"
SOURCE_XML=MD/"vehicle_transport_obstacle_stop_v1.xml"
STATES=RES/"vehicle_transport_obstacle_stop_states_v1.npz"
STOP_SUMMARY=RES/"vehicle_transport_obstacle_stop_summary_v1.json"
NOMINAL_VIDEO=ANIM/"vehicle_transport_plan13_nominal_v1.mp4"
NOMINAL_CSV=RES/"vehicle_transport_plan13_v1.csv"
XML=MD/"vehicle_transport_pedestrian_safety_v1.xml"
OUT=ANIM/"vehicle_transport_pedestrian_safety_plan14_v1.mp4"
BOARD=RENDER/"vehicle_transport_pedestrian_safety_plan14_board_v1.png"
REPORT=VIDEO/"plan14_pedestrian_safety_report_v1.json"
W,H,FPS=1280,720,30
RESUME_FROM_NOMINAL_S=7.25
RESUME_DURATION_S=4.0

def font(s,b=False):
    p=Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if b else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    return ImageFont.truetype(str(p),s) if p.exists() else ImageFont.load_default()
F0,F1,F2=font(17,True),font(21,True),font(15)

def build_scene_xml():
    tree=ET.parse(SOURCE_XML); root=tree.getroot(); world=root.find("worldbody")
    if world is None: raise RuntimeError("worldbody missing in transport stop XML")
    obstacle=world.find("geom[@name='transport_safety_obstacle']")
    if obstacle is not None:
        obstacle.set("rgba","0.85 0.25 0.12 0.0")
    # Amber safety perimeter, visual only, offset around the pedestrian's side-walk position.
    px,py=4.05,1.42
    z=.014; halfx=1.02; halfy=.88
    def box(name,x,y,sx,sy):
        ET.SubElement(world,"geom",{"name":name,"type":"box","pos":f"{x:.5f} {y:.5f} {z:.5f}",
            "size":f"{sx/2:.5f} {sy/2:.5f} .006","rgba":".96 .55 .12 .75",
            "contype":"0","conaffinity":"0"})
    box("pedestrian_zone_front",px,py+halfy,2*halfx,.025)
    box("pedestrian_zone_rear",px,py-halfy,2*halfx,.025)
    box("pedestrian_zone_left",px-halfx,py,.025,2*halfy)
    box("pedestrian_zone_right",px+halfx,py,.025,2*halfy)
    # Simple but unmistakable 3D pedestrian avatar as a mocap body.
    avatar=ET.SubElement(world,"body",{"name":"pedestrian_safety_avatar","mocap":"true",
        "pos":"4.70 2.50 0","quat":"1 0 0 0"})
    ET.SubElement(avatar,"geom",{"name":"pedestrian_torso","type":"capsule",
        "fromto":"0 0 .78 0 0 1.22","size":".12","rgba":".12 .40 .72 1",
        "contype":"0","conaffinity":"0"})
    ET.SubElement(avatar,"geom",{"name":"pedestrian_head","type":"sphere",
        "pos":"0 0 1.42","size":".105","rgba":".82 .63 .48 1",
        "contype":"0","conaffinity":"0"})
    ET.SubElement(avatar,"geom",{"name":"pedestrian_waist","type":"box",
        "pos":"0 0 .76","size":".16 .12 .12","rgba":".10 .18 .27 1",
        "contype":"0","conaffinity":"0"})
    ET.SubElement(avatar,"geom",{"name":"pedestrian_leg_left","type":"capsule",
        "fromto":"-.09 0 .69 -.13 0 .10","size":".065","rgba":".12 .18 .25 1",
        "contype":"0","conaffinity":"0"})
    ET.SubElement(avatar,"geom",{"name":"pedestrian_leg_right","type":"capsule",
        "fromto":".09 0 .69 .13 0 .10","size":".065","rgba":".12 .18 .25 1",
        "contype":"0","conaffinity":"0"})
    ET.SubElement(avatar,"geom",{"name":"pedestrian_arm_left","type":"capsule",
        "fromto":"-.14 0 1.18 -.24 0 .90","size":".045","rgba":".82 .63 .48 1",
        "contype":"0","conaffinity":"0"})
    ET.SubElement(avatar,"geom",{"name":"pedestrian_arm_right","type":"capsule",
        "fromto":".14 0 1.18 .24 0 .90","size":".045","rgba":".82 .63 .48 1",
        "contype":"0","conaffinity":"0"})
    ET.indent(root,space="  "); tree.write(XML,encoding="unicode",xml_declaration=True)

def ease(u):
    u=max(0.0,min(1.0,u))
    return u*u*(3-2*u)

def pedestrian_pose(t):
    # Enter from the protected sidewalk, remain well clear of the vehicle,
    # then return to the protected edge after the coordinated stop.
    if t<2.5: return np.array([4.72,2.48,0.0]), 0.0
    if t<4.0:
        u=ease((t-2.5)/1.5)
        return np.array([4.72-.67*u,2.48-1.05*u,0.0]), -0.18
    if t<9.4:
        bob=.012*math.sin((t-4)*3.5)
        return np.array([4.05,1.43,bob]), -0.18
    if t<11.2:
        u=ease((t-9.4)/1.8)
        return np.array([4.05+.67*u,1.43+1.05*u,0.0]), 0.12
    bob=.008*math.sin((t-11.2)*2)
    return np.array([4.72,2.48,bob]), 0.0

def overlay(frame,t,trigger,cleared):
    im=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)).convert("RGBA")
    veil=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(veil)
    d.rounded_rectangle((20,18,900,104),radius=13,fill=(10,25,40,225))
    d.text((42,29),"VEHICLE PARKING ROBOT  |  PLAN 14",font=F1,fill=(246,249,252,255))
    d.text((42,68),"PIÉTON — ZONE DE PRUDENCE",font=F0,fill=(255,191,118,255))
    if cleared:
        label="ZONE LIBRE — REPRISE AUTORISÉE"
        color=(116,228,180,255)
    elif trigger is not None and t>=trigger:
        label="ARRÊT COORDONNÉ — PERSONNE À PROXIMITÉ"
        color=(255,172,137,255)
    else:
        label="SURVEILLANCE ACTIVE — ZONE DE PRUDENCE OCCUPÉE"
        color=(255,211,131,255)
    d.rounded_rectangle((20,H-100,W-20,H-20),radius=13,fill=(10,25,40,225))
    d.text((42,H-88),label,font=F0,fill=color)
    d.text((42,H-55),"Zone piétonne séparée • arrêt simulé par seuil de distance • reprise après libération",font=F2,fill=(212,228,237,255))
    return cv2.cvtColor(np.asarray(Image.alpha_composite(im,veil).convert("RGB")),cv2.COLOR_RGB2BGR)

def main():
    VIDEO.mkdir(exist_ok=True); RENDER.mkdir(parents=True,exist_ok=True)
    stop=json.loads(STOP_SUMMARY.read_text())
    trigger=float(stop["braking"]["trigger_time_s"])
    build_scene_xml()
    model=mujoco.MjModel.from_xml_path(str(XML)); data=mujoco.MjData(model)
    pack=np.load(STATES); qposes=pack["qpos"]; times=pack["times"]
    avatar_id=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_BODY,"pedestrian_safety_avatar")
    mocap_id=int(model.body_mocapid[avatar_id])
    # Re-render exact precomputed platform/vehicle positions; the avatar is a visual safety storyboard actor.
    cam=mujoco.MjvCamera(); mujoco.mjv_defaultCamera(cam)
    cam.type=mujoco.mjtCamera.mjCAMERA_FREE
    cam.lookat[:]=[1.0,0.35,.58]; cam.distance=7.8; cam.azimuth=140; cam.elevation=-20
    renderer=mujoco.Renderer(model,height=H,width=W)
    writer=cv2.VideoWriter(str(OUT),cv2.VideoWriter_fourcc(*"mp4v"),FPS,(W,H))
    if not writer.isOpened(): raise RuntimeError("Cannot create pedestrian safety MP4")
    main_samples=[]; nstop=0
    for t,q in zip(times,qposes):
        data.qpos[:]=q; data.qvel[:]=0; data.act[:]=0
        pos,yaw=pedestrian_pose(float(t))
        data.mocap_pos[mocap_id]=pos
        data.mocap_quat[mocap_id]=[math.cos(yaw/2),0,0,math.sin(yaw/2)]
        mujoco.mj_forward(model,data)
        renderer.update_scene(data,camera=cam)
        rgb=renderer.render()
        clear=float(t)>=11.2
        frame=overlay(cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR),float(t),trigger,clear)
        writer.write(frame); nstop+=1
        if abs(t-3.5)<.02 or abs(t-trigger)<.02 or abs(t-8.0)<.02 or abs(t-11.2)<.02:
            main_samples.append((float(t),Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))))
    renderer.close(); writer.release()

    # Continue after the person returns to the protected sidewalk. The nominal
    # trajectory begins at almost the same vehicle displacement as the stopped state.
    nom_rows=list(csv.DictReader(NOMINAL_CSV.open()))
    nom_cap=cv2.VideoCapture(str(NOMINAL_VIDEO))
    start_idx=int(round(RESUME_FROM_NOMINAL_S*FPS))
    end_idx=int(round((RESUME_FROM_NOMINAL_S+RESUME_DURATION_S)*FPS))
    nom_cap.set(cv2.CAP_PROP_POS_FRAMES,start_idx)
    resume_count=0
    while resume_count<end_idx-start_idx:
        ok,fr=nom_cap.read()
        if not ok: break
        # Add a compact authorization cue; source simulation frame contains the resumed motion.
        im=Image.fromarray(cv2.cvtColor(fr,cv2.COLOR_BGR2RGB))
        d=ImageDraw.Draw(im,"RGBA")
        d.rounded_rectangle((22,18,820,96),radius=12,fill=(8,26,39,225))
        d.text((42,34),"ZONE LIBRE  •  REPRISE DU TRANSPORT AUTORISÉE",font=F1,fill=(118,229,182,255))
        writer_frame=cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2BGR)
        # append to already closed video is impossible; accumulate resume frames for final remux below.
        resume_frames.append(writer_frame) if False else None
        resume_count+=1
    nom_cap.release()
    # Rebuild final video with rendered stop section followed by the exact nominal continuation.
    writer2=cv2.VideoWriter(str(OUT.with_name(OUT.stem+"_resume_tmp.mp4")),
                            cv2.VideoWriter_fourcc(*"mp4v"),FPS,(W,H))
    # Copy stop video frames unchanged into the final stream.
    c=cv2.VideoCapture(str(OUT))
    while True:
        ok,fr=c.read()
        if not ok: break
        writer2.write(fr)
    c.release()
    nom_cap=cv2.VideoCapture(str(NOMINAL_VIDEO)); nom_cap.set(cv2.CAP_PROP_POS_FRAMES,start_idx)
    resume_count=0
    while resume_count<end_idx-start_idx:
        ok,fr=nom_cap.read()
        if not ok: break
        im=Image.fromarray(cv2.cvtColor(fr,cv2.COLOR_BGR2RGB))
        d=ImageDraw.Draw(im,"RGBA")
        d.rounded_rectangle((22,18,900,96),radius=12,fill=(8,26,39,225))
        d.text((42,34),"ZONE LIBRE  •  REPRISE DU TRANSPORT AUTORISÉE",font=F1,fill=(118,229,182,255))
        writer2.write(cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2BGR))
        resume_count+=1
    nom_cap.release(); writer2.release()
    temp=OUT.with_name(OUT.stem+"_resume_tmp.mp4"); temp.replace(OUT)

    # Compare exact stop pose and nominal splice pose for continuity.
    stop_dx=float(stop["braking"]["final_vehicle_dx_m"])
    match_row=min(nom_rows,key=lambda r:abs(float(r["time_s"])-RESUME_FROM_NOMINAL_S))
    nominal_dx=float(match_row["vehicle_dx_m"])
    splice_error_mm=abs(stop_dx-nominal_dx)*1000.0

    cap=cv2.VideoCapture(str(OUT)); decoded=0; actual_samples=[]
    while True:
        ok,fr=cap.read()
        if not ok: break
        if decoded in (100,190,240,320,450,600): actual_samples.append((decoded,Image.fromarray(cv2.cvtColor(fr,cv2.COLOR_BGR2RGB))))
        decoded+=1
    fps=cap.get(cv2.CAP_PROP_FPS); w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)); cap.release()
    duration=decoded/fps if fps else 0; qa=abs(fps-FPS)<.1 and (w,h)==(W,H) and decoded==nstop+resume_count
    board=Image.new("RGB",(1820,1200),(235,240,245)); d=ImageDraw.Draw(board)
    d.text((32,20),"PLAN 14 — PIÉTON EN ZONE DE PRUDENCE / ARRÊT / REPRISE",font=font(29,True),fill=(25,43,58))
    for i,(tm,im) in enumerate(main_samples):
        im.thumbnail((420,300)); x=25+i*445; y=90
        board.paste(im,(x,y)); d.text((x+5,y+304),f"t={tm:.1f} s",font=font(17,True),fill=(35,56,72))
    d.rounded_rectangle((30,470,1790,1135),radius=16,fill=(23,42,58))
    lines=[
        f"Entrée de l'avatar dans la zone : avant le déclenchement de l'arrêt à t={trigger:.3f} s.",
        f"Arrêt réel du scénario source : immobilisation en {stop['braking']['time_to_rest_s']:.3f} s.",
        f"Marge finale à l'obstacle de référence : {stop['obstacle']['final_gap_m']:.3f} m.",
        f"Après retour de l'avatar sur le trottoir, le transport reprend sur une trajectoire nominale.",
        f"Raccord stop → nominal : écart de déplacement longitudinal {splice_error_mm:.3f} mm.",
        "Limite : l'avatar est une animation mocap visuelle synchronisée au seuil d'arrêt existant ;",
        "la détection réelle d'une personne par caméra/LiDAR n'est pas modélisée."
    ]
    yy=505
    for line in lines:
        d.text((60,yy),line,font=font(19),fill=(241,247,251)); yy+=48
    board.save(BOARD)
    report={
        "output":str(OUT.relative_to(ROOT)),"frames":decoded,"fps":fps,"resolution":[w,h],
        "duration_s":duration,"qa_passed":qa,
        "pedestrian":{"type":"mocap 3D avatar","entry_window_s":[2.5,4.0],"zone_occupied_s":[4.0,9.4],"clear_at_s":11.2},
        "stop_event":{"source":"vehicle_transport_obstacle_stop_v1","trigger_time_s":trigger,
            "time_to_rest_s":stop["braking"]["time_to_rest_s"],"final_gap_m":stop["obstacle"]["final_gap_m"]},
        "resume":{"source":"vehicle_transport_plan13_nominal_v1","source_start_s":RESUME_FROM_NOMINAL_S,
            "resume_duration_s":resume_count/FPS,"stop_to_nominal_position_error_mm":splice_error_mm},
        "limitations":["The pedestrian is a mocap visual actor; not included in the contact/obstacle sensing dynamics.",
            "The stop phase replays the already simulated threshold-stop states; the resume phase splices to the nominal trajectory at a position-matched state.",
            "No LiDAR/camera pedestrian detector or communications delay is simulated."]
    }
    REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(report,indent=2,ensure_ascii=False))
    if not qa: raise SystemExit(2)

if __name__=="__main__": main()
