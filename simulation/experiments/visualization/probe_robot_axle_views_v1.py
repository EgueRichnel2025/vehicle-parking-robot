# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import sys, mujoco
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(ROOT/'simulation/models'))
import simulate_underbody_insertion_v1 as src
import render_robot_mechanism_studio_v4 as sty
sim=src.Sim()
sim.apply(sim.state(12.0))
sty.studio_style(sim,12.0)
sty.apply_detail_style(sim,'rear')
# Isolate R01 to establish the camera, hiding all other rendered content.
for i in range(sim.model.ngeom):
 n=mujoco.mj_id2name(sim.model,mujoco.mjtObj.mjOBJ_GEOM,i) or ''
 if not n.startswith('robot_R01_'): sim.model.geom_rgba[i,3]=0
 else:
  sim.model.geom_rgba[i,3]=1
  if '_arm_' in n and ('_main' in n): sim.model.geom_rgba[i,:3]=(1.0,.25,.02)
  elif '_tel' in n: sim.model.geom_rgba[i,:3]=(.8,.9,1.0)
  elif '_roller_' in n: sim.model.geom_rgba[i,:3]=(0,.9,1.0)
  elif 'frame_rail' in n or 'end_tie' in n: sim.model.geom_rgba[i,:3]=(.08,.3,.5)
views=[(0,-25),(90,-25),(180,-25),(270,-25),(0,-65),(90,-65),(180,-65),(270,-65)]
renderer=mujoco.Renderer(sim.model,height=620,width=900)
board=Image.new('RGB',(1800,1240),(225,234,242))
dr=ImageDraw.Draw(board)
try: ft=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22)
except: ft=ImageFont.load_default()
look=[src.CAR_X+src.REAR_AXLE,src.CAR_Y-src.REAR_TRACK/2,.12]
for j,(az,el) in enumerate(views):
 c=sty.make_camera(look,1.2,az,el)
 renderer.update_scene(sim.data,camera=c)
 img=Image.fromarray(renderer.render()).convert('RGB')
 x=(j%2)*900;y=(j//2)*310+30
 board.paste(img.resize((895,275)),(x,y))
 dr.text((x+15,y+5),f'AZIMUTH {az}  /  ELEVATION {el}',font=ft,fill=(255,255,255))
OUTPUT=ROOT/'assets/renders/probe_R01_camera_views_v1.png'
OUTPUT.parent.mkdir(parents=True,exist_ok=True)
board.save(OUTPUT)
print('LOOK',look,'TRACK',src.REAR_TRACK,'OUTPUT',OUTPUT)
renderer.close(); sim.close()
