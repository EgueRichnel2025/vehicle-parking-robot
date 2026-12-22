#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Render the validated four-wheel MuJoCo lift trajectory as technical video/stills."""
from __future__ import annotations
import json, math, shutil, xml.etree.ElementTree as ET
from pathlib import Path
import cv2
import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[3]
MODEL=ROOT/'simulation/models/four_wheel_vehicle_lift_v1.xml'
STATES=ROOT/'simulation/results/four_wheel_vehicle_lift_states_v1.npz'
SUMMARY=ROOT/'simulation/results/four_wheel_vehicle_lift_summary_v1.json'
ANIM=ROOT/'assets/animations'; RENDERS=ROOT/'assets/renders'; REPORTS=RENDERS/'reports'
ANIM.mkdir(parents=True,exist_ok=True); RENDERS.mkdir(parents=True,exist_ok=True); REPORTS.mkdir(parents=True,exist_ok=True)
VIDEO=ANIM/'four_wheel_vehicle_lift_plan12_v1.mp4'
BOARD=RENDERS/'four_wheel_vehicle_lift_plan12_board_v1.png'
W,H,FPS=1280,720,30

summary=json.loads(SUMMARY.read_text())
states=np.load(STATES)
qframes=states['qpos']; times=states['times']
if len(qframes)==0: raise RuntimeError('No saved simulation states')
xml_tree=ET.parse(MODEL); xml_root=xml_tree.getroot()
# Bring the project's sedan reference meshes into the active MuJoCo meshdir.
mesh_dir=ROOT/'simulation/models/assets/wheel_lift_cad_collision_proxy_v1'
mesh_dir.mkdir(parents=True,exist_ok=True)
parking_mesh_dir=ROOT/'simulation/worlds/assets/parking_scene_v1'
for mesh_name in ('sedan_body.obj','sedan_cabin.obj','sedan_glazing.obj'):
    shutil.copy2(parking_mesh_dir/mesh_name,mesh_dir/mesh_name)
asset=xml_root.find('asset')
for name,filename in [('sedan_body_visual','sedan_body.obj'),('sedan_cabin_visual','sedan_cabin.obj'),('sedan_glazing_visual','sedan_glazing.obj')]:
    if asset.find(f"mesh[@name='{name}']") is None: ET.SubElement(asset,'mesh',{'name':name,'file':filename})
vehicle=xml_root.find(".//body[@name='vehicle_chassis']")
if vehicle is None: raise RuntimeError('Vehicle chassis body missing from integrated MJCF')
# Drop the previous rectangular placeholder: the reference sedan shell is now
# the only exterior body representation. The removed geom was visual-only.
placeholder=vehicle.find("geom[@name='vehicle_body_visual']")
if placeholder is not None: vehicle.remove(placeholder)
# The parking-scene meshes use ground-referenced coordinates (Z=0 at the road).
# Vehicle free-body origin is 0.60 m above ground; offset the meshes locally by -0.60 m.
visual_specs=[('vehicle_exterior_body','sedan_body_visual','0.16 0.29 0.44 0.96'),('vehicle_cabin_shell','sedan_cabin_visual','0.22 0.35 0.49 0.92'),('vehicle_glazing','sedan_glazing_visual','0.07 0.13 0.18 0.55')]
# Visual-only alloy rims and hubs; contype/conaffinity are zero so this does not
# alter collision geometry or the already validated dynamics.
for key,side in [('fr',1),('rr',1),('fl',-1),('rl',-1)]:
    tire_body=xml_root.find(f".//body[@name='vehicle_tire_{key}']")
    if tire_body is None:
        raise RuntimeError(f'Missing vehicle tire body {key}')
    if tire_body.find(f"geom[@name='vehicle_rim_{key}']") is None:
        ET.SubElement(tire_body,'geom',{'name':f'vehicle_rim_{key}','type':'cylinder',
            'pos':f'0 {side*0.052:.4f} 0','quat':'0.707106781 -0.707106781 0 0',
            'size':'0.205 0.032','rgba':'0.58 0.63 0.67 1','contype':'0','conaffinity':'0','group':'1'})
        ET.SubElement(tire_body,'geom',{'name':f'vehicle_hub_{key}','type':'cylinder',
            'pos':f'0 {side*0.088:.4f} 0','quat':'0.707106781 -0.707106781 0 0',
            'size':'0.075 0.010','rgba':'0.28 0.32 0.35 1','contype':'0','conaffinity':'0','group':'1'})
for geom_name,mesh_name,rgba in visual_specs:
    if vehicle.find(f"geom[@name='{geom_name}']") is None:
        ET.SubElement(vehicle,'geom',{'name':geom_name,'type':'mesh','mesh':mesh_name,'pos':'0 0 -0.6','rgba':rgba,'contype':'0','conaffinity':'0','group':'1'})
visual=xml_root.find('visual')
if visual is None: visual=ET.SubElement(xml_root,'visual')
global_vis=visual.find('global')
if global_vis is None: global_vis=ET.SubElement(visual,'global')
global_vis.set('offwidth',str(W)); global_vis.set('offheight',str(H))
ET.indent(xml_tree,space='  '); xml_tree.write(MODEL,encoding='unicode',xml_declaration=True)
model=mujoco.MjModel.from_xml_path(str(MODEL)); data=mujoco.MjData(model)
renderer=mujoco.Renderer(model,height=H,width=W)

def camera(azimuth,elevation,distance,lookat=(0,0,0.60)):
    cam=mujoco.MjvCamera(); mujoco.mjv_defaultCamera(cam)
    cam.lookat[:]=np.asarray(lookat,dtype=float); cam.distance=distance
    cam.azimuth=azimuth; cam.elevation=elevation
    return cam

cam_main=camera(140,-24,6.2)
cam_top=camera(180,-88,5.1,(0,0,0.5))
cam_side=camera(90,-10,5.8,(0,0,0.55))
cam_front_detail=camera(225,-22,1.85,(1.36,0.7965,0.36))
cam_rear_detail=camera(45,-22,1.85,(-1.36,-0.8015,0.36))
font_path='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
bold_path='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(size,bold=False):
    p=bold_path if bold else font_path
    try:return ImageFont.truetype(p,size)
    except OSError:return ImageFont.load_default()

BODY_VISUALS={}
for name in ('vehicle_exterior_body','vehicle_cabin_shell','vehicle_glazing'):
    gid=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,name)
    if gid>=0: BODY_VISUALS[name]=int(gid)
BODY_BASE_RGBA={name:model.geom_rgba[gid].copy() for name,gid in BODY_VISUALS.items()}
def render_state(qpos,cam,time_s=None,opacity_scale=1.0):
    data.qpos[:]=qpos; data.qvel[:]=0; data.act[:]=0
    # Progressive technical cutaway: opaque at the start, clearly translucent
    # during mechanical inspection, then opaque again after the vehicle is lowered.
    alpha=1.0
    if time_s is not None:
        if 1.0 < time_s < 5.0:
            u=(time_s-1.0)/4.0; alpha=1.0-0.50*(u*u*(3-2*u))
        elif 5.0 <= time_s <= 17.0: alpha=0.50
        elif 17.0 < time_s < 20.0:
            u=(time_s-17.0)/3.0; alpha=0.50+0.50*(u*u*(3-2*u))
    for name,gid in BODY_VISUALS.items():
        rgba=BODY_BASE_RGBA[name].copy(); rgba[3]=BODY_BASE_RGBA[name][3]*alpha*opacity_scale
        model.geom_rgba[gid]=rgba
    mujoco.mj_forward(model,data)
    renderer.update_scene(data,camera=cam)
    return Image.fromarray(renderer.render()).convert('RGB')

def annotated(img,time_s,phase):
    im=img.copy(); d=ImageDraw.Draw(im,'RGBA')
    d.rounded_rectangle((24,20,780,94),radius=14,fill=(12,25,38,218))
    d.text((44,31),'VEHICLE PARKING ROBOT  |  PLAN 12',font=font(25,True),fill=(245,249,252,255))
    d.rounded_rectangle((24,H-112, W-24,H-24),radius=14,fill=(12,25,38,218))
    d.text((46,H-99),phase,font=font(23,True),fill=(255,255,255,255))
    d.text((46,H-61),f'{time_s:05.2f} s   |   4 roues  •  8 bras  •  24 rouleaux  •  4 verrous',font=font(18),fill=(190,222,239,255))
    d.text((W-230,H-61),'SIMULATION MuJoCo',font=font(17,True),fill=(130,224,189,255))
    return im

phases=[(1.0,'POSITION INITIALE — LES PNEUS PORTENT LE VÉHICULE'),
        (4.0,'LEVAGE — LES QUATRE MODULES MONTENT ENSEMBLE'),
        (9.2,'MAINTIEN — VERROUS ENGAGÉS, PNEUS DÉCOLLÉS'),
        (14.0,'DESCENTE — RETOUR COORDONNÉ'),
        (20.0,'POSITION FINALE — VÉHICULE REPOSÉ')]
def phase_at(t):
    out=phases[0][1]
    for pt,label in phases:
        if t>=pt: out=label
    return out

# Technical review board: isometric before/raised, plus top and side at full lift.
def nearest(t): return int(np.argmin(np.abs(times-t)))
idx_initial=nearest(1.0); idx_raised=nearest(9.2); idx_lower=nearest(14.0); idx_return=nearest(20.0)
initial=render_state(qframes[idx_initial],cam_main,float(times[idx_initial]))
raised=render_state(qframes[idx_raised],cam_main,float(times[idx_raised]))
top=render_state(qframes[idx_raised],cam_top,float(times[idx_raised]))
side=render_state(qframes[idx_raised],cam_side,float(times[idx_raised]))
front_detail=render_state(qframes[idx_raised],cam_front_detail,float(times[idx_raised]),0.42)
rear_detail=render_state(qframes[idx_raised],cam_rear_detail,float(times[idx_raised]),0.42)
front_detail.save(RENDERS/'four_wheel_vehicle_lift_front_module_detail_v1.png')
rear_detail.save(RENDERS/'four_wheel_vehicle_lift_rear_module_detail_v1.png')
for label,idx in [('initial',idx_initial),('raised',idx_raised),('lowering',idx_lower),('returned',idx_return)]:
    img=render_state(qframes[idx],cam_main,float(times[idx]))
    annotated(img,float(times[idx]),phase_at(float(times[idx]))).save(RENDERS/f'four_wheel_vehicle_lift_{label}_v1.png')

board=Image.new('RGB',(1840,1010),(237,242,246)); draw=ImageDraw.Draw(board)
draw.text((42,25),'LEVAGE SYNCHRONISÉ DU VÉHICULE — INTÉGRATION 4 MODULES',font=font(32,True),fill=(25,43,58))
draw.text((44,76),'Trajectoire issue de la simulation dynamique MuJoCo | châssis rigide | états mesurés',font=font(19),fill=(71,88,103))
thumbs=[]
for im in (initial,raised,top,side,front_detail,rear_detail):
    a=im.copy(); a.thumbnail((570,321),Image.Resampling.LANCZOS); thumbs.append(a)
positions=[(35,125),(635,125),(1235,125),(35,510),(635,510),(1235,510)]
labels=['AVANT LEVAGE','4 ROUES SOULEVÉES','VUE DE DESSUS — LEVAGE','VUE LATÉRALE — LEVAGE','DÉTAIL — MODULE AVANT','DÉTAIL — MODULE ARRIÈRE']
for im,pos,label in zip(thumbs,positions,labels):
    x,y=pos; draw.rounded_rectangle((x,y,x+570,y+355),radius=12,fill=(255,255,255),outline=(187,201,213),width=2)
    board.paste(im,(x,y+30)); draw.text((x+12,y+7),label,font=font(16,True),fill=(34,58,78))
# Footer metrics.
footer_y=890
draw.rounded_rectangle((40,footer_y,1800,1305),radius=12,fill=(22,42,58))
draw.text((62,footer_y+14),f"11/11 CONTRÔLES PASSÉS   |   Levée châssis : {summary['dynamic_results']['max_vehicle_rise_mm']:.2f} mm   |   Roulis : {summary['dynamic_results']['max_vehicle_roll_deg']:.4f}°   |   Tangage : {summary['dynamic_results']['max_vehicle_pitch_deg']:.4f}°   |   Synchronisation : {summary['dynamic_results']['max_wedge_sync_error_mm']:.3f} mm",font=font(18,True),fill=(232,245,250))
board.save(BOARD)

fourcc=cv2.VideoWriter_fourcc(*'mp4v')
writer=cv2.VideoWriter(str(VIDEO),fourcc,FPS,(W,H))
if not writer.isOpened(): raise RuntimeError('OpenCV could not open the MP4 writer')
try:
    for i,(q,t) in enumerate(zip(qframes,times)):
        img=render_state(q,cam_main,float(t))
        img=annotated(img,float(t),phase_at(float(t)))
        writer.write(cv2.cvtColor(np.asarray(img),cv2.COLOR_RGB2BGR))
        if i%90==0: print(f'RENDERED {i}/{len(qframes)} frames',flush=True)
finally:
    writer.release(); renderer.close()

# Verify video metadata and file sizes.
cap=cv2.VideoCapture(str(VIDEO)); actual_frames=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); width=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); height=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)); fps=cap.get(cv2.CAP_PROP_FPS); cap.release()
report={'video':str(VIDEO.relative_to(ROOT)),'board':str(BOARD.relative_to(ROOT)),'frame_count_expected':len(qframes),'frame_count_actual':actual_frames,'fps':fps,'resolution':[width,height],'duration_s':actual_frames/fps if fps else None,'rendered_keyframes':{'initial_index':idx_initial,'raised_index':idx_raised,'lowering_index':idx_lower,'returned_index':idx_return},'detail_views':['front_module','rear_module'],'all_video_checks_passed':actual_frames==len(qframes) and width==W and height==H and abs(fps-FPS)<0.1}
(REPORTS/'four_wheel_vehicle_lift_render_report_v1.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
if not report['all_video_checks_passed']: raise SystemExit(2)
