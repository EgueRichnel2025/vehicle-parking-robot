#!/usr/bin/env python3
"""Render a closing aerial parking shot with the vehicle in the previously empty stall."""
from __future__ import annotations
import json, math
from pathlib import Path
import cv2, mujoco, numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
WORLD=ROOT/"simulation/worlds/parking_surface_scene_v1.xml"
OUT=ROOT/"assets/animations/final_parking_aerial_plan20_v1.mp4"
STILL=ROOT/"assets/renders/final_parking_aerial_plan20_v1.png"
BOARD=ROOT/"assets/renders/final_parking_aerial_plan20_board_v1.png"
REPORT=ROOT/"video/plan20_aerial_report_v1.json"
W,H,FPS=1280,720,30
DURATION=8.0

def font(size,bold=False):
    p=Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    return ImageFont.truetype(str(p),size) if p.exists() else ImageFont.load_default()

def overlay(rgb,t):
    im=Image.fromarray(rgb).convert("RGBA")
    lay=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay)
    a=min(1.0,t/.5,(DURATION-t)/.6)
    alpha=int(220*max(0.0,a))
    d.rounded_rectangle((24,22,760,100),radius=14,fill=(10,25,39,alpha))
    d.text((46,33),"VEHICLE PARKING ROBOT  |  PLAN 20",font=font(23,True),fill=(247,250,252,alpha))
    d.text((47,66),"LE VÉHICULE EST STATIONNÉ",font=font(16,True),fill=(119,219,194,alpha))
    d.rounded_rectangle((25,H-67,W-25,H-20),radius=11,fill=(10,25,39,alpha))
    text="Prototype numérique — validation physique à venir"
    d.text((W-510,H-56),text,font=font(16),fill=(243,247,250,alpha))
    return np.asarray(Image.alpha_composite(im,lay).convert("RGB"))

def main():
    model=mujoco.MjModel.from_xml_path(str(WORLD))
    data=mujoco.MjData(model)
    jid=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,"main_vehicle_free")
    if jid<0: raise RuntimeError("main_vehicle_free joint missing in parking scene")
    adr=int(model.jnt_qposadr[jid])
    # North central bay is the only vacant space in the reference scene.
    data.qpos[adr:adr+7]=[0.0,3.70,0.0,math.cos(math.pi/4),0.0,0.0,math.sin(math.pi/4)]
    mujoco.mj_forward(model,data)
    renderer=mujoco.Renderer(model,height=H,width=W)
    cam=mujoco.MjvCamera(); mujoco.mjv_defaultCamera(cam)
    cam.type=mujoco.mjtCamera.mjCAMERA_FREE
    cam.lookat[:]=[0.0,-0.6,0.4]
    writer=cv2.VideoWriter(str(OUT),cv2.VideoWriter_fourcc(*"mp4v"),FPS,(W,H))
    if not writer.isOpened(): raise RuntimeError("Cannot create Plan20 aerial MP4")
    key=[]
    n=int(DURATION*FPS)
    for i in range(n):
        t=i/FPS; u=t/DURATION; s=u*u*(3-2*u)
        cam.distance=28.0-5.0*s
        cam.azimuth=112.0+42.0*s
        cam.elevation=-61.0+10.0*s
        cam.lookat[:]=[0.0,-0.6,0.4]
        renderer.update_scene(data,camera=cam)
        rgb=renderer.render()
        composed=overlay(rgb,t)
        writer.write(cv2.cvtColor(composed,cv2.COLOR_RGB2BGR))
        if i in (0,60,120,180,239): key.append((t,Image.fromarray(composed)))
    writer.release(); renderer.close()
    cap=cv2.VideoCapture(str(OUT)); decoded=0; last=None
    while True:
        ok,fr=cap.read()
        if not ok: break
        last=fr.copy(); decoded+=1
    fps=cap.get(cv2.CAP_PROP_FPS); w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)); cap.release()
    qa=decoded==n and abs(fps-FPS)<.1 and (w,h)==(W,H)
    if last is not None: cv2.imwrite(str(STILL),last)
    board=Image.new("RGB",(1640,760),(235,240,245)); d=ImageDraw.Draw(board)
    d.text((30,18),"PLAN 20 — VUE AÉRIENNE FINALE",font=font(29,True),fill=(25,43,58))
    for i,(t,im) in enumerate(key):
        im.thumbnail((310,220)); x=22+i*323
        board.paste(im,(x,70)); d.text((x+4,300),f"t = {t:.1f} s",font=font(16,True),fill=(35,56,72))
    d.text((30,365),"Même scène de parking que le début du film • emplacement central précédemment libre • caméra aérienne animée.",font=font(18),fill=(35,57,72))
    d.text((30,405),"La voiture est positionnée dans la baie pour le plan final ; cette vue est un rendu de storyboard, pas un nouvel essai de stationnement dynamique.",font=font(18,True),fill=(164,86,42))
    board.save(BOARD)
    report={"output":str(OUT.relative_to(ROOT)),"duration_s":decoded/fps if fps else None,
        "frames":decoded,"fps":fps,"resolution":[w,h],"qa_passed":qa,
        "vehicle_final_pose":{"x_m":0.0,"y_m":3.70,"yaw_deg":90.0,"stall":"north central previously vacant bay"},
        "method":"static final pose in the existing MuJoCo parking scene with an animated aerial camera",
        "limitations":["The final pose is placed kinematically in the vacant stall; this is not a new parking dynamics simulation.",
            "The parking scene uses the existing parametric vehicle and parked-car envelopes."]}
    REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(report,indent=2,ensure_ascii=False))
    if not qa: raise SystemExit(2)

if __name__=="__main__": main()
