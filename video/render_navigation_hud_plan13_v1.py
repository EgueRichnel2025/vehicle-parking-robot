#!/usr/bin/env python3
"""Render a truthful localization/trajectory HUD from the saved Plan 13 transport CSV."""
from __future__ import annotations
import csv, json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/"assets/animations/vehicle_transport_plan13_nominal_v1.mp4"
CSV=ROOT/"simulation/results/vehicle_transport_plan13_v1.csv"
OUT=ROOT/"assets/animations/vehicle_transport_plan13_hud_v1.mp4"
BOARD=ROOT/"assets/renders/vehicle_transport_plan13_hud_board_v1.png"
REPORT=ROOT/"video/plan13_hud_report_v1.json"
W,H,FPS=1280,720,30

def font(s,b=False):
    p=Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if b else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    return ImageFont.truetype(str(p),s) if p.exists() else ImageFont.load_default()
F0,F1,F2,F3=font(15,True),font(17),font(22,True),font(27,True)

def read_rows():
    with CSV.open(newline="") as f: return list(csv.DictReader(f))

def interp(rows,t,key):
    ts=np.array([float(r["time_s"]) for r in rows])
    vals=np.array([float(r[key]) for r in rows])
    return float(np.interp(t,ts,vals))

def draw_map(d, x, front, rear, target=1.5):
    x0,y0,x1,y1=930,160,1245,380
    d.rounded_rectangle((x0,y0,x1,y1),radius=12,fill=(15,30,44,255),outline=(67,97,120,255),width=2)
    d.text((x0+16,y0+12),"CARTE DE DÉPLACEMENT",font=F0,fill=(157,205,224,255))
    lane_y=y0+115
    d.rounded_rectangle((x0+24,lane_y-32,x1-24,lane_y+32),radius=9,fill=(51,62,72,255))
    d.line((x0+34,lane_y,x1-34,lane_y),fill=(198,202,197,220),width=2)
    start=x0+38; end=x1-38
    px=start+(max(0,min(target,x))/target)*(end-start)
    tx=end
    d.line((start,lane_y+58,end,lane_y+58),fill=(65,185,202,255),width=2)
    for label,xx in [("DÉPART",start),("CIBLE",end)]:
        d.ellipse((xx-4,lane_y+54,xx+4,lane_y+62),fill=(70,195,210,255))
        d.text((xx-28,lane_y+68),label,font=font(10,True),fill=(169,193,207,255))
    # vehicle marker and paired axle platforms are positioned from the recorded travel.
    d.rounded_rectangle((px-30,lane_y-20,px+30,lane_y+20),radius=7,fill=(54,139,185,255),outline=(210,236,248,255),width=2)
    d.line((px-18,lane_y-12,px-18,lane_y+12),fill=(236,243,247,255),width=2)
    d.line((px+18,lane_y-12,px+18,lane_y+12),fill=(236,243,247,255),width=2)
    d.text((x0+16,y1-24),f"Progression mesurée : {x:.2f} / {target:.2f} m",font=font(14,True),fill=(232,243,248,255))

def draw_chart(d, rows, t):
    x0,y0,x1,y1=930,400,1245,625
    d.rounded_rectangle((x0,y0,x1,y1),radius=12,fill=(15,30,44,255),outline=(67,97,120,255),width=2)
    d.text((x0+16,y0+12),"TRAJECTOIRE — CONSIGNE / MESURE",font=F0,fill=(157,205,224,255))
    l,t0,r,b=x0+28,y0+55,x1-18,y1-42
    d.line((l,b,r,b),fill=(110,135,151,255),width=1)
    d.line((l,t0,l,b),fill=(110,135,151,255),width=1)
    max_t=float(rows[-1]["time_s"])
    def xy(tt,v): return (l+(tt/max_t)*(r-l),b-(v/1.6)*(b-t0))
    planned=0.0; last_t=float(rows[0]["time_s"]); points_plan=[xy(last_t,0.0)]
    for row in rows[1:]:
        tt=float(row["time_s"]); vv=float(row["commanded_platform_speed_m_s"])
        pv=float(rows[max(0,rows.index(row)-1)]["commanded_platform_speed_m_s"])
        planned += (tt-last_t)*(pv+vv)/2
        points_plan.append(xy(tt,min(1.6,planned))); last_t=tt
    points_actual=[xy(float(row["time_s"]),float(row["vehicle_dx_m"])) for row in rows]
    d.line(points_plan,fill=(63,187,212,255),width=3)
    d.line(points_actual,fill=(241,170,83,255),width=3)
    cursor=xy(t,interp(rows,t,"vehicle_dx_m"))
    d.ellipse((cursor[0]-5,cursor[1]-5,cursor[0]+5,cursor[1]+5),fill=(255,248,235,255),outline=(232,151,63,255),width=2)
    d.text((l,b+12),"0 s",font=font(10),fill=(150,171,185,255))
    d.text((r-28,b+12),f"{max_t:.0f} s",font=font(10),fill=(150,171,185,255))
    d.text((x0+18,y1-23),"— consigne",font=font(11,True),fill=(63,187,212,255))
    d.text((x0+152,y1-23),"— mesuré",font=font(11,True),fill=(241,170,83,255))

def main():
    rows=read_rows()
    cap=cv2.VideoCapture(str(SRC))
    if not cap.isOpened(): raise RuntimeError(f"Cannot open {SRC}")
    n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); fps=cap.get(cv2.CAP_PROP_FPS)
    writer=cv2.VideoWriter(str(OUT),cv2.VideoWriter_fourcc(*"mp4v"),FPS,(W,H))
    if not writer.isOpened(): raise RuntimeError("Cannot create HUD video")
    samples=[]
    idx=0
    while True:
        ok,frame=cap.read()
        if not ok: break
        t=idx/FPS
        # Preserve the underlying 3D transport image in the main panel.
        bg=Image.new("RGB",(W,H),(9,20,31))
        img=Image.fromarray(cv2.cvtColor(cv2.resize(frame,(860,484)),cv2.COLOR_BGR2RGB))
        bg.paste(img,(28,132))
        d=ImageDraw.Draw(bg,"RGBA")
        d.rounded_rectangle((18,18,W-18,108),radius=13,fill=(10,25,40,240),outline=(60,98,124,255),width=1)
        d.text((40,30),"VEHICLE PARKING ROBOT  |  PLAN 13",font=F2,fill=(245,249,251,255))
        d.text((40,70),"POSE SIMULÉE  •  NAVIGATION ET SYNCHRONISATION",font=F0,fill=(117,203,222,255))
        vals={
            "dx":interp(rows,t,"vehicle_dx_m"),
            "front":interp(rows,t,"front_dx_m"),
            "rear":interp(rows,t,"rear_dx_m"),
            "v":interp(rows,t,"commanded_platform_speed_m_s"),
            "sync":interp(rows,t,"platform_sync_error_mm"),
            "slip":interp(rows,t,"vehicle_platform_slip_mm"),
            "gap":interp(rows,t,"obstacle_gap_m"),
            "roll":interp(rows,t,"vehicle_roll_deg"),
            "pitch":interp(rows,t,"vehicle_pitch_deg")
        }
        # Main 3D scene and synchronized map/telemetry.
        d.rounded_rectangle((910,120,1260,640),radius=14,fill=(10,25,40,245),outline=(60,98,124,255),width=2)
        d.text((932,134),"ÉTAT DE MISSION",font=F0,fill=(157,205,224,255))
        d.text((932,160),"TRANSPORT NOMINAL",font=F2,fill=(115,220,183,255))
        d.line((930,198,1238,198),fill=(65,95,118,255),width=1)
        items=[
            ("Déplacement véhicule",f"{vals['dx']:.3f} m"),
            ("Vitesse commandée",f"{vals['v']:.3f} m/s"),
            ("Écart plateformes",f"{vals['sync']:.4f} mm"),
            ("Glissement véhicule",f"{vals['slip']:.4f} mm"),
            ("Marge obstacle",f"{vals['gap']:.3f} m"),
            ("Roulis / tangage",f"{vals['roll']:.3f}° / {vals['pitch']:.3f}°")
        ]
        yy=214
        for label,value in items:
            d.text((932,yy),label,font=font(13),fill=(162,183,197,255))
            d.text((932,yy+20),value,font=font(19,True),fill=(245,248,250,255))
            yy+=57
        d.text((40,630),"SOURCE : TRAJECTOIRE MuJoCo • MESURES DE POSITION, VITESSE ET SYNCHRONISATION",font=F0,fill=(171,197,210,255))
        draw_map(d,vals["dx"],vals["front"],vals["rear"])
        draw_chart(d,rows,t)
        # Transparent, truthful note: the source scenario does not record LiDAR point clouds.
        d.rounded_rectangle((28,558,888,612),radius=10,fill=(10,25,40,230))
        d.text((46,574),"LiDAR / perception caméra : non enregistrés dans ce scénario",font=font(15,True),fill=(255,208,158,255))
        out=cv2.cvtColor(np.asarray(bg),cv2.COLOR_RGB2BGR)
        writer.write(out)
        if idx in (0,n//2,n-1): samples.append(Image.fromarray(cv2.cvtColor(out,cv2.COLOR_BGR2RGB)))
        idx+=1
    cap.release(); writer.release()
    # Decode complete output.
    c=cv2.VideoCapture(str(OUT)); decoded=0
    while True:
        ok,_=c.read()
        if not ok: break
        decoded+=1
    outfps=c.get(cv2.CAP_PROP_FPS); w=int(c.get(cv2.CAP_PROP_FRAME_WIDTH)); h=int(c.get(cv2.CAP_PROP_FRAME_HEIGHT)); c.release()
    qa=decoded==idx and abs(outfps-FPS)<.1 and (w,h)==(W,H)
    board=Image.new("RGB",(1740,1040),(235,240,245)); d=ImageDraw.Draw(board)
    d.text((30,20),"PLAN 13 — HUD DE LOCALISATION ET TRANSPORT",font=font(30,True),fill=(24,42,58))
    for i,im in enumerate(samples):
        im.thumbnail((550,420)); board.paste(im,(25+i*575,90))
    d.text((36,550),"Mesures issues du CSV de simulation : déplacement, vitesse, écart avant/arrière, glissement et marge obstacle.",font=font(18),fill=(35,57,72))
    d.text((36,592),"Aucun nuage LiDAR ni détection caméra n'est inventé : ces données ne sont pas présentes dans le scénario source.",font=font(18,True),fill=(164,86,42))
    board.save(BOARD)
    report={"output":str(OUT.relative_to(ROOT)),"frames":decoded,"fps":outfps,"resolution":[w,h],
        "duration_s":decoded/outfps if outfps else None,"qa_passed":qa,
        "data_source":"simulation/results/vehicle_transport_plan13_v1.csv",
        "sensor_limitation":"No LiDAR point-cloud or camera-detection stream exists in the source data; the HUD explicitly states this."}
    REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(report,indent=2,ensure_ascii=False))
    if not qa: raise SystemExit(2)

if __name__=="__main__": main()
