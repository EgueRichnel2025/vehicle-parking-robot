#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Render nominal two-platform transport and coordinated obstacle-stop tests."""
from __future__ import annotations
import json, math
from pathlib import Path
import cv2, mujoco, numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3]
MD=ROOT/'simulation/models'; RES=ROOT/'simulation/results'; ANIM=ROOT/'assets/animations'; REND=ROOT/'assets/renders'; REPORTS=REND/'reports'
for p in (ANIM,REND,REPORTS): p.mkdir(parents=True,exist_ok=True)
W,H,FPS=1280,720,30
SCENARIOS=[
 {'key':'nominal','xml':MD/'vehicle_transport_plan13_v1.xml','states':RES/'vehicle_transport_plan13_states_v1.npz','csv':RES/'vehicle_transport_plan13_v1.csv','summary':RES/'vehicle_transport_plan13_summary_v1.json','video':ANIM/'vehicle_transport_plan13_nominal_v1.mp4'},
 {'key':'stop','xml':MD/'vehicle_transport_obstacle_stop_v1.xml','states':RES/'vehicle_transport_obstacle_stop_states_v1.npz','csv':RES/'vehicle_transport_obstacle_stop_v1.csv','summary':RES/'vehicle_transport_obstacle_stop_summary_v1.json','video':ANIM/'vehicle_transport_plan13_emergency_stop_v1.mp4'}]
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(n,b=False):
 try:return ImageFont.truetype(BOLD if b else FONT,n)
 except OSError:return ImageFont.load_default()
def load_scenario(cfg):
 model=mujoco.MjModel.from_xml_path(str(cfg['xml'])); data=mujoco.MjData(model)
 z=np.load(cfg['states']); q=z['qpos']; ts=z['times']; times=np.arange(0,float(ts[-1])+1e-8,1/FPS)
 # Resample saved physics snapshots to an exact 30 fps presentation timeline.
 joints=[]
 for j in range(model.njnt):
  if int(model.jnt_type[j])==0: joints.append(int(model.jnt_qposadr[j]))
 qnew=[]
 for t in times:
  hi=int(np.searchsorted(ts,t,side='right')); hi=max(1,min(hi,len(ts)-1)); lo=hi-1
  alpha=(t-ts[lo])/(ts[hi]-ts[lo]) if ts[hi]>ts[lo] else 0.0
  v=(1-alpha)*q[lo]+alpha*q[hi]
  for a in joints:
   quat=v[a+3:a+7]; norm=np.linalg.norm(quat)
   if norm>0: v[a+3:a+7]=quat/norm
  qnew.append(v)
 qnew=np.asarray(qnew)
 cam=mujoco.MjvCamera(); mujoco.mjv_defaultCamera(cam)
 cam.lookat[:]=[1.0,0.0,0.58]; cam.distance=7.1; cam.azimuth=140; cam.elevation=-22
 renderer=mujoco.Renderer(model,height=H,width=W)
 for n,a in [('vehicle_exterior_body',0.42),('vehicle_cabin_shell',0.37),('vehicle_glazing',0.20)]:
  g=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,n)
  if g>=0: model.geom_rgba[g,3]=a
 ids={n:mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_BODY,n) for n in ('vehicle_chassis','platform_front','platform_rear')}
 return model,data,renderer,cam,times,qnew,ids

def draw_overlay(img,cfg,t,metrics):
 im=img.copy(); d=ImageDraw.Draw(im,'RGBA'); stop=cfg['key']=='stop' and t>=cfg['summary_data']['braking']['trigger_time_s']
 d.rounded_rectangle((22,18,880,105),radius=14,fill=(12,25,38,220))
 d.text((42,28),'VEHICLE PARKING ROBOT  |  PLAN 13',font=font(24,True),fill=(246,249,252,255))
 title='TRANSPORT NOMINAL — DEUX PLATEFORMES SYNCHRONISÉES'
 if cfg['key']=='stop': title='TEST DE SÉCURITÉ — ARRÊT SUR OBSTACLE' if stop else 'TRANSPORT — SURVEILLANCE DU COULOIR'
 d.rounded_rectangle((22,H-118,W-22,H-20),radius=14,fill=(12,25,38,220))
 color=(255,190,145,255) if stop else (240,249,253,255)
 d.text((42,H-106),title,font=font(21,True),fill=color)
 d.text((42,H-68),f"Véhicule ΔX : {metrics['vehicle_dx_m']:.3f} m   |   Avant/arrière : {metrics['platform_sync_mm']:.3f} mm   |   Vitesse : {metrics['speed_m_s']:.3f} m/s",font=font(17),fill=(198,223,238,255))
 if cfg['key']=='stop':
  d.text((42,H-42),f"Obstacle : {metrics['gap_m']:.3f} m   |   {'ARRÊT COMMANDÉ' if stop else 'SURVEILLANCE ACTIVE'}",font=font(16,True),fill=(255,174,142,255) if stop else (130,224,189,255))
 else:
  d.text((42,H-42),f"Couloir libre : marge minimale vérifiée {cfg['summary_data']['results']['minimum_obstacle_gap_m']:.3f} m",font=font(16),fill=(130,224,189,255))
 d.text((W-242,H-42),'SIMULATION MuJoCo',font=font(16,True),fill=(130,224,189,255))
 return im

rendered={}
combined=ANIM/'vehicle_transport_plan13_combined_v1.mp4'
combined_writer=cv2.VideoWriter(str(combined),cv2.VideoWriter_fourcc(*'mp4v'),FPS,(W,H))
if not combined_writer.isOpened(): raise RuntimeError('Cannot create combined transport video')
for cfg in SCENARIOS:
 if cfg['key']=='stop':
  card=Image.new('RGB',(W,H),(15,28,41)); cd=ImageDraw.Draw(card)
  cd.text((70,275),'PLAN 13 — TRANSPORT ET SÉCURITÉ',font=font(40,True),fill=(242,248,252))
  cd.text((70,345),'Deuxième essai : arrêt coordonné sur obstacle',font=font(25),fill=(159,211,231))
  for _ in range(int(1.5*FPS)): combined_writer.write(cv2.cvtColor(np.asarray(card),cv2.COLOR_RGB2BGR))
 cfg['summary_data']=json.loads(cfg['summary'].read_text()); model,data,renderer,cam,times,qposes,ids=load_scenario(cfg)
 csv_rows=list(__import__('csv').DictReader(cfg['csv'].open()))
 csv_t=np.array([float(r['time_s']) for r in csv_rows])
 def metric(name,t): return float(np.interp(t,csv_t,[float(r[name]) for r in csv_rows]))
 writer=cv2.VideoWriter(str(cfg['video']),cv2.VideoWriter_fourcc(*'mp4v'),FPS,(W,H))
 if not writer.isOpened(): raise RuntimeError(f"Cannot create {cfg['key']} video")
 still_indices=[int(np.argmin(np.abs(times-t))) for t in ((0.8,6.0,14.0) if cfg['key']=='nominal' else (1.0,6.4,8.0))]
 keyframe_count=0
 for i,(t,q) in enumerate(zip(times,qposes)):
  data.qpos[:]=q; data.qvel[:]=0; data.act[:]=0; mujoco.mj_forward(model,data)
  renderer.update_scene(data,camera=cam); img=Image.fromarray(renderer.render()).convert('RGB')
  sync_col='platform_sync_error_mm' if cfg['key']=='nominal' else 'front_rear_sync_error_mm'
  m={'vehicle_dx_m':metric('vehicle_dx_m',min(t,csv_t[-1])),
     'platform_sync_mm':metric(sync_col,min(t,csv_t[-1])),
     'speed_m_s':metric('commanded_platform_speed_m_s',min(t,csv_t[-1])) if cfg['key']=='nominal' else metric('commanded_speed_m_s',min(t,csv_t[-1])),
     'gap_m':metric('obstacle_gap_m',min(t,csv_t[-1])) if cfg['key']=='stop' else cfg['summary_data']['results']['minimum_obstacle_gap_m']}
  frame=draw_overlay(img,cfg,float(t),m); arr=cv2.cvtColor(np.asarray(frame),cv2.COLOR_RGB2BGR)
  writer.write(arr); combined_writer.write(arr)
  if i in still_indices:
   keyframe_count+=1
   name=('nominal' if cfg['key']=='nominal' else 'emergency')+f'_keyframe_{keyframe_count}'
   path=REND/f'vehicle_transport_plan13_{name}_v1.png'; frame.save(path); rendered[name]=str(path.relative_to(ROOT))
 writer.release(); renderer.close()
 cap=cv2.VideoCapture(str(cfg['video'])); n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); fps=cap.get(cv2.CAP_PROP_FPS); cap.release()
 cfg['render_check']={'frames':n,'fps':fps,'width':W,'height':H,'duration_s':n/fps if fps else None,'passed':n==len(times) and abs(fps-FPS)<0.1}
# Combined reel already received its inter-scenario title card before the emergency-stop segment.
combined_writer.release()
# Six-panel technical board.
ims=[]
for key in ('nominal_keyframe_1','nominal_keyframe_2','nominal_keyframe_3','emergency_keyframe_1','emergency_keyframe_2','emergency_keyframe_3'):
 p=REND/f'vehicle_transport_plan13_{key}_v1.png'
 if p.exists(): ims.append((key,Image.open(p).convert('RGB')))
board=Image.new('RGB',(1840,1040),(237,242,246)); d=ImageDraw.Draw(board)
d.text((40,24),'PLAN 13 — TRANSPORT COORDONNÉ ET ARRÊT DE SÉCURITÉ',font=font(30,True),fill=(25,43,58))
d.text((42,70),'Deux plateformes motorisées | huit roues motrices | quatre modules de levage maintenus verrouillés',font=font(18),fill=(71,88,103))
positions=[(35,115),(635,115),(1235,115),(35,505),(635,505),(1235,505)]
labels=['TRANSFERT — DÉPART','TRANSFERT — EN COURS','TRANSFERT — ARRIVÉE','ARRÊT — APPROCHE','ARRÊT — FREINAGE','ARRÊT — IMMOBILISÉ']
for (key,im),(x,y),lab in zip(ims,positions,labels):
 im.thumbnail((570,320),Image.Resampling.LANCZOS); d.rounded_rectangle((x,y,x+570,y+350),radius=12,fill=(255,255,255),outline=(187,201,213),width=2); board.paste(im,(x,y+28)); d.text((x+10,y+6),lab,font=font(16,True),fill=(34,58,78))
fy=900; d.rounded_rectangle((35,fy,1805,1010),radius=12,fill=(22,42,58))
nom=json.loads(SCENARIOS[0]['summary'].read_text()); stop=json.loads(SCENARIOS[1]['summary'].read_text())
d.text((56,fy+14),f"NOMINAL : {nom['results']['vehicle_dx_m']:.3f} m | synchronisation {nom['results']['max_front_rear_platform_sync_error_mm']:.4f} mm | garde obstacle {nom['results']['minimum_obstacle_gap_m']:.3f} m",font=font(17,True),fill=(227,244,250))
d.text((56,fy+48),f"ARRÊT : immobilisation en {stop['braking']['time_to_rest_s']:.3f} s | marge finale {stop['obstacle']['final_gap_m']:.3f} m | 11/11 contrôles",font=font(17,True),fill=(255,197,164))
board_path=REND/'vehicle_transport_plan13_board_v1.png'; board.save(board_path)
# Independently decode each MP4.
for cfg in SCENARIOS:
 cap=cv2.VideoCapture(str(cfg['video'])); count=0; valid=True
 while True:
  ok,frame=cap.read()
  if not ok: break
  if frame is None or frame.shape[:2]!=(H,W): valid=False; break
  count+=1
 fps=cap.get(cv2.CAP_PROP_FPS); cap.release(); cfg['render_check']['decoded_frames']=count; cfg['render_check']['decode_passed']=valid and count==cfg['render_check']['frames'] and abs(fps-FPS)<0.1
report={'videos':[{'key':c['key'],'video':str(c['video'].relative_to(ROOT)),'render_check':c['render_check']} for c in SCENARIOS],
 'combined_video':str(combined.relative_to(ROOT)),'board':str(board_path.relative_to(ROOT)),'keyframes':rendered,
 'all_render_checks_passed':all(c['render_check']['passed'] and c['render_check']['decode_passed'] for c in SCENARIOS)}
(REPORTS/'vehicle_transport_plan13_render_report_v1.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
if not report['all_render_checks_passed']: raise SystemExit(2)
