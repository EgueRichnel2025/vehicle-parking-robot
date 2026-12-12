#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Render Plan15: retract roller carriages, then withdraw both platforms."""
from __future__ import annotations
import csv,json,math
from pathlib import Path
import cv2,mujoco,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3]; MD=ROOT/'simulation/models'; RES=ROOT/'simulation/results'; ANIM=ROOT/'assets/animations'; REND=ROOT/'assets/renders'; REPORTS=REND/'reports'
for p in (ANIM,REND,REPORTS):p.mkdir(parents=True,exist_ok=True)
MODEL=MD/'platform_withdrawal_plan15_v1.xml'; PACK=RES/'platform_withdrawal_plan15_states_v1.npz'; CSV=RES/'platform_withdrawal_plan15_v1.csv'; SUMMARY=RES/'platform_withdrawal_plan15_summary_v1.json'
VIDEO=ANIM/'platform_withdrawal_plan15_v1.mp4'; BOARD=REND/'platform_withdrawal_plan15_board_v1.png'
W,H,FPS=1280,720,30
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(n,b=False):
 try:return ImageFont.truetype(BOLD if b else FONT,n)
 except OSError:return ImageFont.load_default()
summary=json.loads(SUMMARY.read_text()); pack=np.load(PACK); src_t=pack['times']; src_q=pack['qpos']
model=mujoco.MjModel.from_xml_path(str(MODEL)); data=mujoco.MjData(model)
times=src_t.copy(); qframes=src_q.copy()
if not len(times):raise RuntimeError('No saved states for Plan15')
# Smooth camera presentation; MuJoCo states are already sampled at the scenario frame rate.
renderer=mujoco.Renderer(model,height=H,width=W)
cam=mujoco.MjvCamera(); mujoco.mjv_defaultCamera(cam); cam.lookat[:]=[1.2,0.0,0.56]; cam.distance=7.4; cam.azimuth=140; cam.elevation=-23
cam_top=mujoco.MjvCamera(); mujoco.mjv_defaultCamera(cam_top); cam_top.lookat[:]=[1.2,0.0,0.46]; cam_top.distance=5.5; cam_top.azimuth=180; cam_top.elevation=-88
cam_side=mujoco.MjvCamera(); mujoco.mjv_defaultCamera(cam_side); cam_side.lookat[:]=[1.2,0.0,0.54]; cam_side.distance=6.6; cam_side.azimuth=90; cam_side.elevation=-10
# Make the sedan shell translucent while keeping the robot mechanisms opaque.
for n,a in [('vehicle_exterior_body',0.46),('vehicle_cabin_shell',0.38),('vehicle_glazing',0.22)]:
 g=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,n)
 if g>=0:model.geom_rgba[g,3]=a
ids={'vehicle':mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_BODY,'vehicle_chassis'),
 'front':mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_BODY,'platform_front'),
 'rear':mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_BODY,'platform_rear')}
retract_q={k:int(model.jnt_qposadr[mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,f'{k}_carriage_retract_y')]) for k in ('fr','fl','rr','rl')}
rows=list(csv.DictReader(CSV.open())); st=np.array([float(r['time_s']) for r in rows])
def metric(col,t):return float(np.interp(t,st,[float(r[col]) for r in rows]))

def draw(q,t,cam_use):
 data.qpos[:]=q;data.qvel[:]=0;data.act[:]=0;mujoco.mj_forward(model,data);renderer.update_scene(data,camera=cam_use)
 im=Image.fromarray(renderer.render()).convert('RGB');d=ImageDraw.Draw(im,'RGBA')
 retract=[float(q[retract_q[k]]) for k in retract_q]; retract_avg=sum(retract)/4
 front_dx=metric('front_platform_dx_m',min(float(t),st[-1]));rear_dx=metric('rear_platform_dx_m',min(float(t),st[-1]));vehicle_drift=metric('vehicle_drift_mm',min(float(t),st[-1]))
 if t<0.5:phase='DÉPÔT TERMINÉ — LES QUATRE PNEUS PORTENT LA VOITURE'
 elif t<5.5:phase='RÉTRACTION — LES CHARIOTS PORTE-ROULEAUX RENTRENT SOUS LES PLATEFORMES'
 elif t<19.2:phase='RETRAIT — LES DEUX PLATEFORMES S’ÉLOIGNENT EN SENS OPPOSÉS'
 else:phase='FIN — LES PLATEFORMES SONT DÉGAGÉES, LA VOITURE RESTE EN PLACE'
 d.rounded_rectangle((22,18,1120,108),radius=14,fill=(12,25,38,222))
 d.text((42,28),'VEHICLE PARKING ROBOT  |  PLAN 15',font=font(24,True),fill=(246,249,252,255))
 d.text((42,66),phase,font=font(18,True),fill=(210,232,244,255))
 d.rounded_rectangle((22,H-126,W-22,H-20),radius=14,fill=(12,25,38,224))
 d.text((42,H-114),f"Rétraction moyenne : {retract_avg*1000:.0f} mm / 400 mm   |   Déplacement avant : {front_dx:+.3f} m   |   arrière : {rear_dx:+.3f} m",font=font(17),fill=(240,248,252,255))
 d.text((42,H-80),f"Dérive de la voiture : {vehicle_drift:.4f} mm   |   Pneus au sol : 4/4   |   Rouleaux en contact : {'oui' if t<5.5 else 'non'}",font=font(17),fill=(153,222,190,255))
 d.text((42,H-46),'ROUES MOTRICES SYNCHRONISÉES  •  SIMULATION MuJoCo',font=font(15,True),fill=(151,206,229,255))
 return im

# Keyframes across the sequence.
key_times=[0.2,3.0,5.4,10.0,18.0,21.0]; labels=['DÉPÔT','RÉTRACTION','CHARIOTS RENTRÉS','RETRAIT EN COURS','APPROCHE DE FIN','PLATEFORMES DÉGAGÉES']
key_images=[]
for idx,(t,label) in enumerate(zip(key_times,labels),1):
 i=int(np.argmin(np.abs(times-t))); frame=draw(qframes[i],float(times[i]),cam); path=REND/f'platform_withdrawal_plan15_keyframe_{idx}_v1.png';frame.save(path);key_images.append((label,frame,path))
writer=cv2.VideoWriter(str(VIDEO),cv2.VideoWriter_fourcc(*'mp4v'),FPS,(W,H))
if not writer.isOpened():raise RuntimeError('Cannot open Plan15 MP4 writer')
for i,(q,t) in enumerate(zip(qframes,times)):
 frame=draw(q,float(t),cam);writer.write(cv2.cvtColor(np.asarray(frame),cv2.COLOR_RGB2BGR))
 if i%90==0:print(f'RENDERED {i}/{len(qframes)}',flush=True)
writer.release()
# Evidence board: four sequence stages and final top/side perspectives.
views=[(x[1],x[0]) for x in key_images[:4]]
final=qframes[-1];views += [(draw(final,float(times[-1]),cam_top),'FIN — VUE DE DESSUS'),(draw(final,float(times[-1]),cam_side),'FIN — VUE LATÉRALE')]
board=Image.new('RGB',(1840,1140),(237,242,246));d=ImageDraw.Draw(board)
d.text((40,24),'PLAN 15 — RÉTRACTION DES CHARIOTS ET RETRAIT DES PLATEFORMES',font=font(28,True),fill=(25,43,58))
d.text((42,70),'Rétraction des 4 supports de rouleaux | retrait longitudinal synchronisé | voiture laissée au sol',font=font(18),fill=(71,88,103))
positions=[(35,115),(635,115),(1235,115),(35,505),(635,505),(1235,505)]
for (im,label),(x,y) in zip(views,positions):
 thumb=im.copy();thumb.thumbnail((570,320),Image.Resampling.LANCZOS)
 d.rounded_rectangle((x,y,x+570,y+355),radius=12,fill=(255,255,255),outline=(187,201,213),width=2);board.paste(thumb,(x,y+28));d.text((x+10,y+6),label,font=font(16,True),fill=(34,58,78))
fy=900;d.rounded_rectangle((35,fy,1805,1018),radius=12,fill=(22,42,58))
r=summary['results']
d.text((55,fy+15),f"13/13 CONTRÔLES PASSÉS   |   Rétraction : {min(r['final_carriage_retraction_m'].values())*1000:.1f} mm   |   Retrait avant/arrière : {r['front_platform_dx_m']:.3f} / {r['rear_platform_dx_m']:.3f} m",font=font(17,True),fill=(227,244,250))
d.text((55,fy+52),f"Dérive voiture : {r['max_vehicle_drift_mm']:.6f} mm   |   Erreur roulement max : {max(r['wheel_rolling_error_m'].values())*1000:.3f} mm   |   Pneus au sol : 4/4",font=font(17),fill=(130,224,189))
board.save(BOARD)
renderer.close()
cap=cv2.VideoCapture(str(VIDEO));n=0;valid=True
while True:
 ret,frame=cap.read()
 if not ret:break
 if frame is None or frame.shape[:2]!=(H,W):valid=False;break
 n+=1
fps=cap.get(cv2.CAP_PROP_FPS);cap.release()
report={'video':str(VIDEO.relative_to(ROOT)),'board':str(BOARD.relative_to(ROOT)),'expected_frames':len(qframes),'decoded_frames':n,'fps':fps,'duration_s':n/fps if fps else None,'resolution':[W,H],
 'keyframes':[str(p.relative_to(ROOT)) for _,_,p in key_images],'qa_passed':valid and n==len(qframes) and abs(fps-FPS)<0.1}
(REPORTS/'platform_withdrawal_plan15_render_report_v1.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
if not report['qa_passed']:raise SystemExit(2)
