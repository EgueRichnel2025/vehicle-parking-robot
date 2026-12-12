#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Plot and render the 0..40 mm static clearance sweep at 5 mm intervals."""
from pathlib import Path
import csv, json, math
import numpy as np
import mujoco
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[3]
XML=ROOT/'simulation/models/tr24x5_wedge_lift_mujoco_v3.xml'
CSV=ROOT/'simulation/results/tr24x5_clearance_sweep_v2.csv'
SUMMARY=ROOT/'simulation/results/tr24x5_clearance_sweep_summary_v2.json'
RENDERS=ROOT/'assets/renders'; ANIM=ROOT/'assets/animations'
FRAMES=ROOT/'simulation/results/tr24x5_clearance_sweep_v2_frames'
for p in (RENDERS,ANIM,FRAMES): p.mkdir(parents=True,exist_ok=True)
rows=list(csv.DictReader(CSV.open(encoding='utf-8')))
summary=json.loads(SUMMARY.read_text(encoding='utf-8'))
if len(rows)!=41: raise RuntimeError(f'Expected 41 sweep rows, got {len(rows)}')

# 1) Clearance/contact-distance plot.
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
lift=[float(r['lift_mm']) for r in rows]
fig,ax=plt.subplots(figsize=(11,6))
ax.plot(lift,[float(r['tyre_roller_distance_min_mm']) for r in rows],label='Pneu–rouleaux (distance minimale)')
ax.plot(lift,[float(r['left_follower_wedge_distance_mm']) for r in rows],label='Galet gauche–cale')
ax.plot(lift,[float(r['right_follower_wedge_distance_mm']) for r in rows],label='Galet droit–cale')
ax.axhline(0,linewidth=1)
ax.axhspan(-0.1,0.1,alpha=0.12,label='Bande fonctionnelle ±0,1 mm')
ax.set(xlabel='Course verticale prescrite (mm)',ylabel='Distance géométrique (mm)',title='Balayage de jeu — interfaces fonctionnelles')
ax.grid(True); ax.legend(loc='best'); fig.tight_layout()
clearance_plot=RENDERS/'tr24x5_clearance_sweep_interfaces_v2.png'
fig.savefig(clearance_plot,dpi=170); plt.close(fig)

# 2) Kinematic travel plot.
fig,ax=plt.subplots(figsize=(11,6))
ax.plot(lift,[float(r['wedge_travel_mm']) for r in rows],label='Course horizontale de la cale')
ax.set(xlabel='Levée verticale (mm)',ylabel='Course horizontale de la cale (mm)',title='Correspondance levée–cale–vis TR24×5')
ax.grid(True)
ax2=ax.twinx()
ax2.plot(lift,[float(r['screw_rotation_deg'])/360 for r in rows],linestyle='--',label='Rotation de vis (tours)')
ax2.set_ylabel('Nombre de tours de vis')
lines,labels=ax.get_legend_handles_labels(); lines2,labels2=ax2.get_legend_handles_labels()
ax.legend(lines+lines2,labels+labels2,loc='upper left')
fig.tight_layout()
travel_plot=RENDERS/'tr24x5_clearance_sweep_kinematics_v2.png'
fig.savefig(travel_plot,dpi=170); plt.close(fig)

# 3) Render 9 states of the actual reduced MuJoCo model.
m=mujoco.MjModel.from_xml_path(str(XML)); d=mujoco.MjData(m)
def qadr(name):
 j=mujoco.mj_name2id(m,mujoco.mjtObj.mjOBJ_JOINT,name); return int(m.jnt_qposadr[j])
Q={n:qadr(n) for n in ('carriage_lift_z','wedge_left_x','wedge_right_x','screw_left_theta','screw_right_theta','vehicle_corner_lift_z')}
renderer=mujoco.Renderer(m,height=720,width=1000)
cam=mujoco.MjvCamera(); mujoco.mjv_defaultCamera(cam)
cam.lookat[:]=np.array([0.0,0.0,0.48]); cam.distance=2.05; cam.azimuth=210; cam.elevation=-14
frame_paths=[]
for idx,lift_mm in enumerate(range(0,41,5)):
 h=lift_mm/1000.0; wedge=h/math.tan(math.radians(8.0))
 mujoco.mj_resetData(m,d)
 for name,value in (('carriage_lift_z',h),('wedge_left_x',wedge),('wedge_right_x',wedge),
                    ('screw_left_theta',wedge/(0.005/(2*math.pi))),
                    ('screw_right_theta',wedge/(0.005/(2*math.pi))),('vehicle_corner_lift_z',h)):
  d.qpos[Q[name]]=value
 mujoco.mj_forward(m,d); renderer.update_scene(d,camera=cam)
 arr=renderer.render()
 im=Image.fromarray(arr).convert('RGB')
 dr=ImageDraw.Draw(im)
 try: f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',24)
 except OSError: f=ImageFont.load_default()
 dr.rounded_rectangle((20,18,500,68),radius=8,fill=(240,245,248))
 dr.text((34,27),f'LEVEE PRESCRITE : {lift_mm:02d} / 40 mm',font=f,fill=(18,35,48))
 path=FRAMES/f'clearance_sweep_{idx:02d}_{lift_mm:02d}mm.png'
 im.save(path); frame_paths.append(path)
renderer.close()
frames=[Image.open(p).convert('P',palette=Image.Palette.ADAPTIVE) for p in frame_paths]
gif=ANIM/'tr24x5_clearance_sweep_v2.gif'
frames[0].save(gif,save_all=True,append_images=frames[1:],duration=550,loop=0,optimize=True)

# 4) One-page technical summary board.
W,H=1800,1260
board=Image.new('RGB',(W,H),(241,245,248)); draw=ImageDraw.Draw(board)
def font(sz,bold=False):
 p='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
 try:return ImageFont.truetype(p,sz)
 except OSError:return ImageFont.load_default()
draw.text((45,28),'CONTRÔLE DE COURSE — MODULE DE LEVAGE TR24×5',font=font(34,True),fill=(24,42,58))
draw.text((47,78),'Balayage géométrique statique MuJoCo | 0 à 40 mm | pas 1 mm | 41 configurations',font=font(20),fill=(75,91,106))
cp=Image.open(clearance_plot).convert('RGB'); cp.thumbnail((835,480),Image.Resampling.LANCZOS)
tp=Image.open(travel_plot).convert('RGB'); tp.thumbnail((835,480),Image.Resampling.LANCZOS)
board.paste(cp,(45,135)); board.paste(tp,(920,135))
draw.rounded_rectangle((45,650,1755,1215),radius=18,fill=(27,44,60))
status='TOUS LES CONTRÔLES PASSENT' if summary['all_checks_passed'] else 'ÉCHEC DES CONTRÔLES'
draw.text((82,685),status,font=font(28,True),fill=(130,226,174) if summary['all_checks_passed'] else (255,150,130))
items=[
 '41 positions vérifiées : 0, 1, 2, …, 40 mm.',
 f"Écart maximal pneu–rouleaux : {summary['results']['worst_tyre_roller_abs_distance_mm']:.4f} mm (tolérance fonctionnelle ±0,1 mm).",
 f"Écart maximal galets–cales : {summary['results']['worst_follower_wedge_abs_distance_mm']:.6f} mm.",
 f"Pénétration imprévue > 0,01 mm : {summary['results']['max_unexpected_geometry_penetrations_per_sample']} paire(s) / échantillon.",
 f"Jeu pneu–sol à 40 mm : {summary['results']['tyre_ground_clearance_at_40mm_lift']:.1f} mm.",
 'Portée : pneu rigide, 6 rouleaux, 2 cales et 2 galets suiveurs. Bras télescopiques, guides, paliers, arbres, carters et verrou réel exclus du maillage de collision.',
 'Contrôle statique par distances géométriques ; pas une simulation dynamique, une validation structurelle ou une preuve continue entre échantillons.'
]
y=748
for line in items:
 draw.text((84,y),'• '+line,font=font(18),fill=(241,246,249)); y+=62
board_path=RENDERS/'tr24x5_clearance_sweep_board_v2.png'
board.save(board_path,optimize=True)

summary['outputs'].update({
 'clearance_plot':str(clearance_plot.relative_to(ROOT)),
 'kinematics_plot':str(travel_plot.relative_to(ROOT)),
 'animation':str(gif.relative_to(ROOT)),
 'animation_frames':[str(p.relative_to(ROOT)) for p in frame_paths],
 'summary_board':str(board_path.relative_to(ROOT))
})
SUMMARY.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print('RENDER_OUTPUTS')
for p in (clearance_plot,travel_plot,gif,board_path): print(p,p.stat().st_size,'bytes')
print('FRAMES',len(frame_paths))
print('SUMMARY_UPDATED',SUMMARY)
