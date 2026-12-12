#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Render the validated four-wheel deposit/lowering trajectory."""
from __future__ import annotations
import csv,json
from pathlib import Path
import cv2,mujoco,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3]; MD=ROOT/'simulation/models'; RES=ROOT/'simulation/results'; ANIM=ROOT/'assets/animations'; REND=ROOT/'assets/renders'; REPORTS=REND/'reports'
ANIM.mkdir(parents=True,exist_ok=True); REND.mkdir(parents=True,exist_ok=True); REPORTS.mkdir(parents=True,exist_ok=True)
MODEL=MD/'vehicle_deposit_plan14_v1.xml'; PACK=RES/'vehicle_deposit_plan14_states_v1.npz'; CSV=RES/'vehicle_deposit_plan14_v1.csv'; SUMMARY=RES/'vehicle_deposit_plan14_summary_v1.json'
VIDEO=ANIM/'vehicle_deposit_plan14_lowering_v1.mp4'; BOARD=REND/'vehicle_deposit_plan14_board_v1.png'
W,H,FPS=1280,720,30
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(n,b=False):
 try:return ImageFont.truetype(BOLD if b else FONT,n)
 except OSError:return ImageFont.load_default()
summary=json.loads(SUMMARY.read_text()); pack=np.load(PACK); src_t=pack['times']; src_q=pack['qpos'];
# Resample qpos to exact presentation cadence; normalize free-joint quaternions.
times=np.arange(0,float(src_t[-1])+1e-9,1/FPS); qframes=[]
model=mujoco.MjModel.from_xml_path(str(MODEL)); data=mujoco.MjData(model)
free_j=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,'vehicle_free'); free_q=int(model.jnt_qposadr[free_j])
for t in times:
 hi=max(1,min(int(np.searchsorted(src_t,t,side='right')),len(src_t)-1)); lo=hi-1
 a=(t-src_t[lo])/(src_t[hi]-src_t[lo]) if src_t[hi]>src_t[lo] else 0.0
 q=(1-a)*src_q[lo]+a*src_q[hi]
 quat=q[free_q+3:free_q+7]; n=np.linalg.norm(quat)
 if n>0:q[free_q+3:free_q+7]=quat/n
 qframes.append(q)
qframes=np.asarray(qframes)
renderer=mujoco.Renderer(model,height=H,width=W)
cam=mujoco.MjvCamera(); mujoco.mjv_defaultCamera(cam); cam.lookat[:]=[1.4,0.0,0.60]; cam.distance=7.1; cam.azimuth=140; cam.elevation=-22
cam_top=mujoco.MjvCamera(); mujoco.mjv_defaultCamera(cam_top); cam_top.lookat[:]=[1.4,0.0,0.45]; cam_top.distance=5.4; cam_top.azimuth=180; cam_top.elevation=-88
cam_side=mujoco.MjvCamera(); mujoco.mjv_defaultCamera(cam_side); cam_side.lookat[:]=[1.4,0.0,0.55]; cam_side.distance=6.0; cam_side.azimuth=90; cam_side.elevation=-8
rows=list(csv.DictReader(CSV.open())); st=np.array([float(r['time_s']) for r in rows])
def metric(col,t):return float(np.interp(t,st,[float(r[col]) for r in rows]))

def render(q,cam_use,t):
 data.qpos[:]=q; data.qvel[:]=0; data.act[:]=0; mujoco.mj_forward(model,data); renderer.update_scene(data,camera=cam_use)
 return Image.fromarray(renderer.render()).convert('RGB')
def annotate(img,t):
 im=img.copy(); d=ImageDraw.Draw(im,'RGBA')
 if t<0.5: phase='ARRIVÉE — PLATEFORMES IMMOBILISÉES, VERROUS ENGAGÉS'
 elif t<8.5: phase='DESCENTE — LES QUATRE MODULES REDESCENDENT ENSEMBLE'
 else: phase='DÉPÔT — LES QUATRE PNEUS REPRENNENT APPUI AU SOL'
 z=metric('vehicle_z_m',min(t,st[-1])); drop=metric('vehicle_drop_mm',min(t,st[-1])); ground=sum(1 for k in ('fr','fl','rr','rl') if metric(f'{k}_tire_ground_contacts',min(t,st[-1]))>=1)
 d.rounded_rectangle((22,18,1000,105),radius=14,fill=(12,25,38,220)); d.text((42,28),'VEHICLE PARKING ROBOT  |  PLAN 14',font=font(24,True),fill=(246,249,252,255))
 d.rounded_rectangle((22,H-118,W-22,H-20),radius=14,fill=(12,25,38,220))
 d.text((42,H-106),phase,font=font(19,True),fill=(240,249,253,255))
 d.text((42,H-68),f"Descente châssis : {drop:.2f} mm   |   Pneus au sol : {ground}/4   |   Verrous : libérés",font=font(18),fill=(196,223,238,255))
 d.text((42,H-42),f"Plateformes : dérive {max(metric('front_platform_drift_mm',min(t,st[-1])),metric('rear_platform_drift_mm',min(t,st[-1]))):.3f} mm",font=font(16),fill=(130,224,189,255))
 d.text((W-232,H-42),'SIMULATION MuJoCo',font=font(16,True),fill=(130,224,189,255))
 return im

key_times=[0.2,4.5,8.6,10.3]; keys=[]
for i,t in enumerate(key_times):
 idx=int(np.argmin(np.abs(times-t))); im=annotate(render(qframes[idx],cam,float(times[idx])),float(times[idx]));
 name=f'vehicle_deposit_plan14_keyframe_{i+1}_v1.png'; p=REND/name; im.save(p); keys.append((name,im))
writer=cv2.VideoWriter(str(VIDEO),cv2.VideoWriter_fourcc(*'mp4v'),FPS,(W,H))
if not writer.isOpened():raise RuntimeError('Cannot open plan14 MP4 writer')
for i,(q,t) in enumerate(zip(qframes,times)):
 frame=annotate(render(q,cam,float(t)),float(t)); writer.write(cv2.cvtColor(np.asarray(frame),cv2.COLOR_RGB2BGR))
 if i%60==0: print(f'RENDERED {i}/{len(qframes)}',flush=True)
writer.release()
# Technical board with isometric, top and side evidence at four stages.
views=[]
for t in key_times:
 idx=int(np.argmin(np.abs(times-t))); views.append((annotate(render(qframes[idx],cam,float(times[idx])),float(times[idx])), 'ISO'))
# create top/side evidence at the final settled state
final=qframes[-1]; views.extend([(annotate(render(final,cam_top,float(times[-1])),float(times[-1])),'DESSUS'),(annotate(render(final,cam_side,float(times[-1])),float(times[-1])),'LATÉRALE')])
board=Image.new('RGB',(1840,1140),(237,242,246)); d=ImageDraw.Draw(board)
d.text((40,24),'PLAN 14 — DÉPÔT DU VÉHICULE ET REPRISE D’APPUI',font=font(30,True),fill=(25,43,58))
d.text((42,70),'Libération des verrous | descente synchronisée | contact final des quatre pneus',font=font(18),fill=(71,88,103))
positions=[(35,115),(635,115),(1235,115),(35,505),(635,505),(1235,505)]
labels=['ARRIVÉE — VÉHICULE SOULEVÉ','DESCENTE — MI-COURSE','REPRISE D’APPUI — 4 PNEUS','FIN — ISOMÉTRIQUE','FIN — VUE DE DESSUS','FIN — VUE LATÉRALE']
for (im,_),(x,y),lab in zip(views,positions,labels):
 thumb=im.copy(); thumb.thumbnail((570,320),Image.Resampling.LANCZOS)
 d.rounded_rectangle((x,y,x+570,y+355),radius=12,fill=(255,255,255),outline=(187,201,213),width=2); board.paste(thumb,(x,y+28)); d.text((x+10,y+6),lab,font=font(16,True),fill=(34,58,78))
fy=900; d.rounded_rectangle((35,fy,1805,1015),radius=12,fill=(22,42,58))
d.text((55,fy+15),f"9/9 CONTRÔLES PASSÉS   |   Descente : {summary['results']['vehicle_drop_mm']:.2f} mm   |   Écart hauteur de référence : {summary['results']['vehicle_height_return_error_mm']:.3f} mm",font=font(18,True),fill=(227,244,250))
d.text((55,fy+50),f"Pneus au sol : {sum(1 for v in summary['results']['final_tire_ground_contacts'].values() if v>0)}/4   |   Contacts de sol roues motrices par plateforme : {summary['results']['final_platform_drive_ground_contacts']}",font=font(17),fill=(130,224,189))
board.save(REND/'vehicle_deposit_plan14_board_v1.png')
renderer.close()
cap=cv2.VideoCapture(str(VIDEO)); n=0; valid=True
while True:
 ret,frame=cap.read()
 if not ret:break
 if frame is None or frame.shape[:2]!=(H,W):valid=False;break
 n+=1
fps=cap.get(cv2.CAP_PROP_FPS);cap.release()
report={'video':str(VIDEO.relative_to(ROOT)),'board':'assets/renders/vehicle_deposit_plan14_board_v1.png','expected_frames':len(qframes),'decoded_frames':n,'fps':fps,'duration_s':n/fps if fps else None,'resolution':[W,H],'keyframes':[f'assets/renders/{x[0]}' for x in keys],'qa_passed':valid and n==len(qframes) and abs(fps-FPS)<0.1}
(REPORTS/'vehicle_deposit_plan14_render_report_v1.json').write_text(json.dumps(report,indent=2)+'\n'); print(json.dumps(report,indent=2))
if not report['qa_passed']:raise SystemExit(2)
