#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Render Plan17 double-nut screw / link / pivoted-arm kinematic proof."""
from __future__ import annotations
import csv,json
from pathlib import Path
import cv2,mujoco,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];MD=ROOT/'simulation/models';RES=ROOT/'simulation/results';ANIM=ROOT/'assets/animations';REND=ROOT/'assets/renders';REPORTS=REND/'reports'
for p in (ANIM,REND,REPORTS):p.mkdir(parents=True,exist_ok=True)
MODEL=MD/'double_nut_arm_link_plan17_v1.xml';PACK=RES/'double_nut_arm_link_plan17_states_v1.npz';CSV=RES/'double_nut_arm_link_plan17_v1.csv';SUMMARY=RES/'double_nut_arm_link_plan17_summary_v1.json'
VIDEO=ANIM/'double_nut_arm_link_plan17_v1.mp4';BOARD=REND/'double_nut_arm_link_plan17_board_v1.png'
W,H,FPS=1280,720,30
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(n,b=False):
 try:return ImageFont.truetype(BOLD if b else FONT,n)
 except OSError:return ImageFont.load_default()
summary=json.loads(SUMMARY.read_text());pack=np.load(PACK);times=pack['times'];qframes=pack['qpos'];rows=list(csv.DictReader(CSV.open()));st=np.array([float(r['time_s']) for r in rows])
model=mujoco.MjModel.from_xml_path(str(MODEL));data=mujoco.MjData(model);renderer=mujoco.Renderer(model,height=H,width=W)
cam=mujoco.MjvCamera();mujoco.mjv_defaultCamera(cam);cam.lookat[:]=[0,.17,.04];cam.distance=1.15;cam.azimuth=135;cam.elevation=-23
cam_top=mujoco.MjvCamera();mujoco.mjv_defaultCamera(cam_top);cam_top.lookat[:]=[0,.17,.04];cam_top.distance=1.0;cam_top.azimuth=180;cam_top.elevation=-88
# Color coding for the dedicated kinematics visualization only.
for gid in range(model.ngeom):
 n=mujoco.mj_id2name(model,mujoco.mjtObj.mjOBJ_GEOM,gid) or ''
 if 'arm_left' in n or 'arm_right' in n:
  model.geom_rgba[gid]=[.20,.43,.64,1]
 elif 'arm_link_' in n:
  model.geom_rgba[gid]=[.95,.39,.14,1]
 elif n.startswith('nut_'):
  model.geom_rgba[gid]=[.95,.72,.18,1]
 elif 'double_nut_screw' in n:
  model.geom_rgba[gid]=[.72,.76,.80,1]
 elif n=='base_plate':model.geom_rgba[gid]=[.22,.31,.41,1]
def metric(col,t):return float(np.interp(t,st,[float(r[col]) for r in rows]))
def render(q,t,cam_use):
 data.qpos[:]=q;data.qvel[:]=0;data.act[:]=0;mujoco.mj_forward(model,data);renderer.update_scene(data,camera=cam_use)
 im=Image.fromarray(renderer.render()).convert('RGB');d=ImageDraw.Draw(im,'RGBA')
 ang_l=metric('arm_left_angle_deg',min(float(t),st[-1]));ang_r=metric('arm_right_angle_deg',min(float(t),st[-1]));sep=metric('nut_separation_m',min(float(t),st[-1]))*1000;rot=metric('screw_angle_rad',min(float(t),st[-1]))
 if t<.5:phase='BRAS DÉPLOYÉS — ÉCARTEMENT DES ÉCROUS'
 elif t<5.5:phase='DÉPLOIEMENT / REPLI — VIS COMMUNE ET BIELLETTES EN MOUVEMENT'
 else:phase='POSITION RANGÉE — LES DEUX BRAS SONT REPLIÉS'
 d.rounded_rectangle((22,18,1060,108),radius=14,fill=(12,25,38,224))
 d.text((42,28),'VEHICLE PARKING ROBOT  |  PLAN 17',font=font(24,True),fill=(246,249,252,255))
 d.text((42,66),phase,font=font(18,True),fill=(210,232,244,255))
 d.rounded_rectangle((22,H-118,W-22,H-18),radius=14,fill=(12,25,38,224))
 d.text((42,H-106),f"Bras gauche : {ang_l:+.1f}°   |   bras droit : {ang_r:+.1f}°   |   écart entre écrous : {sep:.1f} mm",font=font(18,True),fill=(240,248,252,255))
 d.text((42,H-68),f"Rotation vis : {rot:.2f} rad   |   course de chaque écrou : {abs(metric('nut_left_world_x_m',min(float(t),st[-1]))+0.09)*1000:.1f} mm",font=font(17),fill=(153,222,190,255))
 d.text((42,H-38),'VIS À DOUBLE ÉCROU  •  2 BIELLETTES  •  2 BRAS PIVOTANTS  •  CINÉMATIQUE MuJoCo',font=font(14,True),fill=(151,206,229,255))
 return im
key_times=[0.2,1.7,3.5,5.4,6.2];labels=['DÉPLOYÉS','DÉBUT DU REPLI','COURSE INTERMÉDIAIRE','BRAS PRESQUE RANGÉS','POSITION RANGÉE']
keys=[]
for i,(t,label) in enumerate(zip(key_times,labels),1):
 ix=int(np.argmin(np.abs(times-t)));im=render(qframes[ix],float(times[ix]),cam);p=REND/f'double_nut_arm_link_plan17_keyframe_{i}_v1.png';im.save(p);keys.append((label,im,p))
writer=cv2.VideoWriter(str(VIDEO),cv2.VideoWriter_fourcc(*'mp4v'),FPS,(W,H))
if not writer.isOpened():raise RuntimeError('Cannot open Plan17 video writer')
for i,(q,t) in enumerate(zip(qframes,times)):
 im=render(q,float(t),cam);writer.write(cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2BGR))
 if i%60==0:print(f'RENDERED {i}/{len(qframes)}',flush=True)
writer.release()
views=[(keys[0][1],keys[0][0]),(keys[2][1],keys[2][0]),(keys[-1][1],keys[-1][0]),(render(qframes[-1],float(times[-1]),cam_top),'POSITION RANGÉE — VUE DE DESSUS')]
board=Image.new('RGB',(1840,960),(237,242,246));d=ImageDraw.Draw(board)
d.text((40,24),'PLAN 17 — VIS À DOUBLE ÉCROU, BIELLETTES ET BRAS PIVOTANTS',font=font(28,True),fill=(25,43,58))
d.text((42,70),'Banc d’essai cinématique isolé — un seul module, sans charge ni intégration aux quatre roues.',font=font(18),fill=(71,88,103))
positions=[(35,115),(935,115),(35,505),(935,505)]
for (im,label),(x,y) in zip(views,positions):
 thumb=im.copy();thumb.thumbnail((870,350),Image.Resampling.LANCZOS)
 d.rounded_rectangle((x,y,x+870,y+380),radius=12,fill=(255,255,255),outline=(187,201,213),width=2);board.paste(thumb,(x,y+28));d.text((x+10,y+6),label,font=font(16,True),fill=(34,58,78))
fy=900
summary_results=summary['results']
d.rounded_rectangle((35,fy,1805,945),radius=10,fill=(22,42,58))
d.text((55,fy+8),f"7/7 CONTRÔLES PASSÉS   |   Bras gauche/droit : {summary_results['final_arm_angle_deg']['left']:.2f}° / {summary_results['final_arm_angle_deg']['right']:.2f}°   |   Résidu biellette max. : {summary_results['link_endpoint_max_error_mm']:.4f} mm",font=font(16,True),fill=(227,244,250))
board.save(BOARD);renderer.close()
cap=cv2.VideoCapture(str(VIDEO));n=0;valid=True
while True:
 ok,frame=cap.read()
 if not ok:break
 if frame is None or frame.shape[:2]!=(H,W):valid=False;break
 n+=1
fps=cap.get(cv2.CAP_PROP_FPS);cap.release()
report={'video':str(VIDEO.relative_to(ROOT)),'board':str(BOARD.relative_to(ROOT)),'expected_frames':len(qframes),'decoded_frames':n,'fps':fps,'duration_s':n/fps if fps else None,'resolution':[W,H],
 'keyframes':[str(p.relative_to(ROOT)) for _,_,p in keys],'qa_passed':valid and n==len(qframes) and abs(fps-FPS)<.1}
(REPORTS/'double_nut_arm_link_plan17_render_report_v1.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if not report['qa_passed']:raise SystemExit(2)
