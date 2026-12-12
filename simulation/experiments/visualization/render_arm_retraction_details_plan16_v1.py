#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Close-up inspection plate for the eight Plan16 telescopic arms."""
import json
from pathlib import Path
import mujoco,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[3];MD=ROOT/'simulation/models';RES=ROOT/'simulation/results';REND=ROOT/'assets/renders'
REND.mkdir(parents=True,exist_ok=True)
model=mujoco.MjModel.from_xml_path(str(MD/'full_arm_retraction_plan16_v1.xml')); data=mujoco.MjData(model)
pack=np.load(RES/'full_arm_retraction_plan16_states_v1.npz');ts=pack['times'];qs=pack['qpos']
summary=json.loads((RES/'full_arm_retraction_plan16_summary_v1.json').read_text())
W,H=1280,720
renderer=mujoco.Renderer(model,height=H,width=W)
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(n,b=False):
 try:return ImageFont.truetype(BOLD if b else FONT,n)
 except OSError:return ImageFont.load_default()
# Rendering-only inspection colors. Physical model geometry and dynamics are unchanged.
for gid in range(model.ngeom):
 name=mujoco.mj_id2name(model,mujoco.mjtObj.mjOBJ_GEOM,gid) or ''
 if name=='vehicle_exterior_body':model.geom_rgba[gid,3]=0.08
 elif name=='vehicle_cabin_shell':model.geom_rgba[gid,3]=0.04
 elif name=='vehicle_glazing':model.geom_rgba[gid,3]=0.025
 elif name=='transport_safety_obstacle':model.geom_rgba[gid,3]=0.0
 elif 'support_arm_main_' in name:model.geom_rgba[gid]=[0.30,0.43,0.55,1]
 elif 'support_arm_telescopic_' in name:model.geom_rgba[gid]=[0.95,0.40,0.12,1]
 elif 'telescopic_wear_strip_' in name:model.geom_rgba[gid]=[0.98,0.76,0.18,1]
 elif 'arm_tip_clevis_' in name:model.geom_rgba[gid]=[0.20,0.68,0.78,1]
cam_front=mujoco.MjvCamera();mujoco.mjv_defaultCamera(cam_front);cam_front.lookat[:]=[4.32,0,.20];cam_front.distance=2.65;cam_front.azimuth=115;cam_front.elevation=-16
cam_rear=mujoco.MjvCamera();mujoco.mjv_defaultCamera(cam_rear);cam_rear.lookat[:]=[-1.36,0,.20];cam_rear.distance=2.85;cam_rear.azimuth=295;cam_rear.elevation=-16

def render(t,cam,title):
 i=int(np.argmin(np.abs(ts-t)));data.qpos[:]=qs[i];data.qvel[:]=0;data.act[:]=0;mujoco.mj_forward(model,data);renderer.update_scene(data,camera=cam)
 im=Image.fromarray(renderer.render()).convert('RGB');d=ImageDraw.Draw(im,'RGBA')
 arm=sum(float(data.qpos[int(model.jnt_qposadr[mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,f'{k}_telescopic_arm_1_{a}_slide')])]) for k in ('fr','fl','rr','rl') for a in (0,1))/8
 car=sum(float(data.qpos[int(model.jnt_qposadr[mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,f'{k}_carriage_retract_y')])]) for k in ('fr','fl','rr','rl'))/4
 d.rounded_rectangle((20,18,900,100),radius=12,fill=(10,24,38,225))
 d.text((40,28),'INSPECTION MÉCANIQUE  |  PLAN 16',font=font(23,True),fill=(246,249,252,255))
 d.text((40,64),title,font=font(18,True),fill=(223,235,244,255))
 d.rounded_rectangle((20,H-90,W-20,H-18),radius=12,fill=(10,24,38,225))
 d.text((40,H-80),f"Course moyenne des bras : {arm*1000:.1f} mm / 368 mm   |   Chariots : {car*1000:.1f} mm / 400 mm",font=font(18,True),fill=(246,249,252,255))
 d.text((40,H-48),'Bleu : bras principal   |   Orange : tube télescopique   |   Jaune : bande de guidage   |   Cyan : clevis terminale',font=font(16),fill=(185,218,232,255))
 return im

views=[
 ('AVANT — ESSIEU AVANT',render(.2,cam_front,'ESSIEU AVANT — POSITION DÉPLOYÉE')),
 ('APRÈS — ESSIEU AVANT',render(5.4,cam_front,'ESSIEU AVANT — POSITION RÉTRACTÉE')),
 ('AVANT — ESSIEU ARRIÈRE',render(.2,cam_rear,'ESSIEU ARRIÈRE — POSITION DÉPLOYÉE')),
 ('APRÈS — ESSIEU ARRIÈRE',render(5.4,cam_rear,'ESSIEU ARRIÈRE — POSITION RÉTRACTÉE')),
]
for n,im in views:im.save(REND/f'arm_detail_{n.lower().replace(" ","_").replace("—","-")}_plan16_v1.png')
board=Image.new('RGB',(1840,1120),(237,242,246));d=ImageDraw.Draw(board)
d.text((40,24),'PLAN 16 — GROS PLANS DES BRAS TÉLESCOPIQUES',font=font(30,True),fill=(25,43,58))
d.text((42,70),'Couleurs accentuées uniquement pour distinguer les pièces dans cette vue d’inspection.',font=font(18),fill=(71,88,103))
positions=[(35,115),(935,115),(35,600),(935,600)]
for (label,im),(x,y) in zip(views,positions):
 thumb=im.copy();thumb.thumbnail((870,455),Image.Resampling.LANCZOS)
 d.rounded_rectangle((x,y,x+870,y+460),radius=12,fill=(255,255,255),outline=(187,201,213),width=2);board.paste(thumb,(x,y+30));d.text((x+12,y+7),label,font=font(17,True),fill=(34,58,78))
board.save(REND/'arm_retraction_details_plan16_board_v1.png');renderer.close()
print(json.dumps({'board':'assets/renders/arm_retraction_details_plan16_board_v1.png','arm_retraction_m':summary['results']['telescopic_arm_retraction_m'],'geometry_restored':summary['restored_arm_geometry']},indent=2))
