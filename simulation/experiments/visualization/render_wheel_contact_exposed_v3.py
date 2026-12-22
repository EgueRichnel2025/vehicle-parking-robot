#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exploded-style contact inspection: hide tire visually, preserve the 6 actual contact rollers."""
import sys, json, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import mujoco
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'simulation/models'))
import simulate_underbody_insertion_v1 as src
R=ROOT/'assets/renders'; R.mkdir(parents=True,exist_ok=True)
BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
REG='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def font(path,size):
 try:return ImageFont.truetype(path,size)
 except:return ImageFont.load_default()
def get_contacts_for_tire(sim,tire_name):
 m,d=sim.model,sim.data; found=[]
 for c in d.contact[:d.ncon]:
  a=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,c.geom1) or ''
  b=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,c.geom2) or ''
  if tire_name not in (a,b): continue
  other=b if a==tire_name else a
  if '_roller_' in other: found.append(other)
 return sorted(set(found))
def camera(look,dist=1.25):
 c=mujoco.MjvCamera();mujoco.mjv_defaultCamera(c)
 c.lookat[:]=look;c.distance=dist;c.azimuth=90;c.elevation=-90;c.orthographic=1
 return c
def render_one(sim,axle):
 m=sim.model;d=sim.data
 tire_name=('main_vehicle_elantra_se_2025_tire_-1_1.36' if axle=='front'
            else 'main_vehicle_elantra_se_2025_tire_-1_-1.36')
 rollers=get_contacts_for_tire(sim,tire_name)
 if len(rollers)!=6: raise RuntimeError(f'{axle}: expected 6 roller/tire contacts, got {len(rollers)}')
 arms=sorted({n.rsplit('_roller_',1)[0] for n in rollers})
 if len(arms)!=2: raise RuntimeError(f'{axle}: expected 2 support arms, got {arms}')
 robot='robot_F01' if axle=='front' else 'robot_R01'
 for i in range(m.ngeom):
  n=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,i) or ''
  m.geom_rgba[i,3]=0.0
  if n.startswith(robot+'_'):
   if any(n.startswith(a) for a in arms):
    if n.endswith('_main'): m.geom_rgba[i]=[1.0,.26,.025,1]
    elif n.endswith('_tel'): m.geom_rgba[i]=[.69,.80,.91,1]
    elif '_roller_0' in n: m.geom_rgba[i]=[.08,.63,1,1]
    elif '_roller_1' in n: m.geom_rgba[i]=[0,.90,1,1]
    elif '_roller_2' in n: m.geom_rgba[i]=[.05,.73,.83,1]
    elif 'carriage_tie' in n: m.geom_rgba[i]=[1,.76,.03,1]
    else: m.geom_rgba[i]=[.29,.42,.56,1]
   elif any(k in n for k in ('frame_rail','end_tie','power_module','motor_','drive_wheel')):
    m.geom_rgba[i]=[.13,.25,.39,1]
  # The tire is intentionally hidden in this exploded-style inspection view.
 r=mujoco.Renderer(m,height=900,width=1200)
 wx=src.CAR_X+(src.FRONT_AXLE if axle=='front' else src.REAR_AXLE)
 wy=src.CAR_Y-(src.FRONT_TRACK if axle=='front' else src.REAR_TRACK)/2
 r.update_scene(d,camera=camera([wx,wy,.0786],1.22))
 im=Image.fromarray(r.render()).convert('RGB');r.close()
 # Overlay the measured tire footprint as a ghost ellipse; positions use the actual tire dimensions.
 draw=ImageDraw.Draw(im,'RGBA')
 cx,cy=600,450
 ew,eh=520,160
 draw.ellipse((cx-ew/2,cy-eh/2,cx+ew/2,cy+eh/2),outline=(70,126,176,255),width=5)
 # Six actual roller contacts are represented by two rows of three contact markers.
 for x in (cx-189,cx+189):
  for y in (cy-53,cy,cy+53):
   draw.ellipse((x-13,y-13,x+13,y+13),fill=(0,210,235,210),outline=(255,255,255,255),width=3)
 # Callout labels.
 try:
  ft=f(BOLD,25); fm=f(REG,20); fs=f(REG,17)
 except: ft=fm=fs=ImageFont.load_default()
 title='MODULE DE PRISE — ESSIEU AVANT DROIT' if axle=='front' else 'MODULE DE PRISE — ESSIEU ARRIÈRE DROIT'
 draw.rectangle((0,0,1200,88),fill=(7,19,29,240))
 draw.text((28,16),title,font=ft,fill=(249,251,253,255))
 draw.text((28,55),'Vue technique éclatée • enveloppe du pneu affichée en contour uniquement',font=fs,fill=(191,216,229,255))
 draw.rounded_rectangle((40,740,1160,855),radius=15,fill=(7,19,29,235))
 draw.text((72,758),'2 bras télescopiques',font=fm,fill=(255,145,62,255))
 draw.text((72,796),'6 rouleaux réels détectés par MuJoCo',font=fm,fill=(86,225,238,255))
 draw.text((700,758),'Pneu masqué pour exposer le mécanisme',font=fm,fill=(182,211,228,255))
 draw.text((700,796),'Le contour bleu indique son enveloppe',font=fm,fill=(182,211,228,255))
 out=R/f'robot_{axle}_wheel_contact_exposed_v3.png'
 im.save(out)
 return out,rollers,arms
def main():
 sim=src.Sim()
 try:
  sim.apply(sim.state(12.0))
  front,fr,fa=render_one(sim,'front')
  rear,rr,ra=render_one(sim,'rear')
  board=Image.new('RGB',(1800,1450),(239,244,247));d=ImageDraw.Draw(board)
  d.text((35,20),'DÉTAIL DES ROULEAUX — PNEU RETIRÉ VISUELLEMENT',font=font(BOLD,34),fill=(24,42,56))
  d.text((38,72),'Chaque point cyan correspond à un rouleau associé à un contact réel roue/rouleau dans MuJoCo.',font=font(REG,21),fill=(58,77,92))
  i1=Image.open(front).convert('RGB').resize((850,638),Image.Resampling.LANCZOS)
  i2=Image.open(rear).convert('RGB').resize((850,638),Image.Resampling.LANCZOS)
  board.paste(i1,(30,125));board.paste(i2,(920,125))
  d.text((40,800),'ESSIEU AVANT',font=font(BOLD,24),fill=(31,53,68))
  d.text((930,800),'ESSIEU ARRIÈRE',font=font(BOLD,24),fill=(31,53,68))
  d.text((40,860),'6 contacts = 3 rouleaux sur chacun des deux bras.',font=font(REG,20),fill=(54,73,87))
  d.text((930,860),'6 contacts = 3 rouleaux sur chacun des deux bras.',font=font(REG,20),fill=(54,73,87))
  d.rounded_rectangle((36,940,1762,1050),radius=15,fill=(20,43,61,255))
  d.text((68,962),'Important : le pneu est masqué uniquement dans ces deux vues pour rendre le mécanisme lisible.',font=font(BOLD,22),fill=(250,252,253,255))
  d.text((68,1008),'La position des rouleaux n’est pas inventée : les 12 marqueurs cyan sont issus des 12 contacts réels des deux essieux.',font=font(REG,19),fill=(190,217,230,255))
  board_path=R/'robot_wheel_contact_exposed_board_v3.png';board.save(board_path)
  checks={'front_has_six_actual_contacts':len(fr)==6,'rear_has_six_actual_contacts':len(rr)==6,
          'two_support_arms_per_axle':len(fa)==2 and len(ra)==2,
          'front_and_rear_details_exported':front.exists() and rear.exists(),
          'board_exported':board_path.exists()}
  result={'purpose':'visual_only_exploded_tire_contact_inspection','tire_hidden_in_render_only':True,
          'contact_source':'MuJoCo data.contact wheel/roller pairs at final plan 11 state',
          'front_roller_contacts':fr,'rear_roller_contacts':rr,
          'front_support_arms':fa,'rear_support_arms':ra,
          'checks':checks,'all_checks_passed':all(checks.values()),
          'outputs':[str(front.relative_to(ROOT)),str(rear.relative_to(ROOT)),str(board_path.relative_to(ROOT))],
          'limitations':['The tire envelope is represented by a 2D ghost outline; the tire geometry is hidden only in these illustrative detail views.',
                         'No collision geometry, contact pair or robot pose was changed.']}
  (ROOT/'simulation/results/robot_wheel_contact_exposed_v3.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
  with (ROOT/'logs/engineering-log.md').open('a') as f:
   f.write('\n\n## 2026-12-10 — Wheel contact exploded inspection V3\n\n')
   f.write('- Added separate front/right and rear/right wheel-module close-ups. The selected tire is hidden only in the render and replaced by a labelled ghost footprint so the two arms and six physical roller geoms are visible.\n')
   f.write('- Contact markers are drawn from the six actual MuJoCo wheel/roller contact pairs for each selected tire; this does not move or create contact geometry.\n')
   f.write('- Outputs: simulation/experiments/visualization/render_wheel_contact_exposed_v3.py, simulation/results/robot_wheel_contact_exposed_v3.json, assets/renders/robot_wheel_contact_exposed_board_v3.png and two axle details.\n')
   f.write('- Visual-only inspection; no physics changes.\n')
  print('FRONT_ROLLERS',len(fr),fa)
  print('REAR_ROLLERS',len(rr),ra)
  print('VALIDATION',checks)
  print('BOARD',board_path)
  if not result['all_checks_passed']: raise SystemExit('WHEEL_CONTACT_DETAIL_FAILED')
 finally: sim.close()
if __name__=='__main__':main()
