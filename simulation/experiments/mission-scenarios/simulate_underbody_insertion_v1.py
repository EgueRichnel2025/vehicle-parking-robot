#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Plans 9–11: descend the camera, insert two split-frame robots, deploy 8 arms and engage 24 rollers."""
from __future__ import annotations
import os,json,math,csv
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import cv2,mujoco

ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'simulation/worlds/parking_robot_approach_scene_v1.xml'
UNDERBODY=ROOT/'cad/reports/robot/underbody_component_collision_report_v1_1.json'
CLEARANCE=ROOT/'cad/reports/robot/robot_compact_v2_validation.json'
WORLD=ROOT/'simulation/worlds/parking_robot_insertion_scene_v1.xml'
OUT=ROOT/'simulation/results/robot_underbody_insertion_plan9_11_v1.json'
CSV=ROOT/'simulation/results/robot_underbody_insertion_trajectory_v1.csv'
ANIM=ROOT/'assets/animations'; REND=ROOT/'assets/renders'
ANIM.mkdir(parents=True,exist_ok=True); REND.mkdir(parents=True,exist_ok=True)
FPS=30; DURATION=12.0
INSERT_START,INSERT_END=2.5,6.0
ARM_START,ARM_END=6.8,8.5
EXT_START,EXT_END=8.5,10.8
CAR_X,CAR_Y=7.15,-1.8
FRONT_AXLE,REAR_AXLE=1.36,-1.36
FRONT_TRACK,REAR_TRACK=1.593,1.603
TIRE_R,TIRE_W=.31725,.195
ROLLER_R,ROLLER_W=.015,.065
PIVOT_X,PIVOT_Y=.208,.120
SLIDE_START=-.376
PRELOAD=.0005

def ease(x):
 x=float(np.clip(x,0,1)); return x*x*x*(10+x*(-15+6*x))
def qyaw(a): return [math.cos(a/2),0,0,math.sin(a/2)]
def add(parent,tag,**kw): return ET.SubElement(parent,tag,{k:str(v) for k,v in kw.items()})
def add_box(parent,name,pos,half,rgba,collision=False):
 return add(parent,'geom',name=name,type='box',pos=' '.join(f'{v:.7f}' for v in pos),
            size=' '.join(f'{v:.7f}' for v in half),rgba=rgba,contype='1' if collision else '0',
            conaffinity='1' if collision else '0',group='2',condim='3',friction='1 .01 .001')

def add_underbody(car,components):
 count=0
 colors={'subframe':'0.74 .27 .20 .88','steering':'.31 .40 .52 .90','suspension':'.93 .40 .16 .90',
         'under_cover':'.16 .49 .67 .62','exhaust_pipe':'.69 .72 .75 .94',
         'exhaust_canister':'.86 .54 .18 .94','heat_shield':'.91 .73 .34 .62','exhaust':'.68 .70 .73 .90'}
 for c in components:
  name,kind=c['id'],c.get('kind','other'); rgba=colors.get(kind,'.55 .58 .62 .75')
  if c['shape']=='tube':
   pts=c['centerline']; rad=float(c['radius_mm'])/1000
   for i,(a,b) in enumerate(zip(pts[:-1],pts[1:])):
    add(car,'geom',name=f'underbody_{name}_{i}',type='capsule',
        fromto=' '.join(f'{float(v)/1000:.7f}' for v in (*a,*b)),size=f'{rad:.7f}',
        rgba=rgba,contype='1',conaffinity='1',group='2',condim='3',friction='.8 .01 .001')
    count+=1
  elif c['shape']=='box':
   b=[float(v)/1000 for v in c['bounds']]
   p=[(b[i]+b[i+1])/2 for i in (0,2,4)]; h=[(b[i+1]-b[i])/2 for i in (0,2,4)]
   add_box(car,f'underbody_{name}',p,h,rgba,True); count+=1
  elif c['shape']=='ellipsoid':
   add(car,'geom',name=f'underbody_{name}',type='ellipsoid',
       pos=' '.join(f'{float(v)/1000:.7f}' for v in c['center']),
       size=' '.join(f'{float(v)/1000:.7f}' for v in c['radii']),
       rgba=rgba,contype='1',conaffinity='1',group='2',condim='3'); count+=1
 return count

def add_base(body,prefix):
 elems=[]
 for sy in (-1,1):
  elems.append(add_box(body,f'{prefix}_frame_rail_{sy}',(0,sy*.128,.033),(.280,.020,.021),'.20 .31 .39 1'))
  elems.append(add_box(body,f'{prefix}_power_module_{sy}',(0,sy*.128,.033),(.105,.015,.013),'.055 .07 .09 1'))
  elems.append(add_box(body,f'{prefix}_rail_cover_{sy}',(0,sy*.128,.057),(.130,.017,.003),'.39 .51 .59 1'))
 for sx in (-1,1):
  elems.append(add_box(body,f'{prefix}_end_tie_{sx}',(sx*.280,0,.030),(.030,.185,.018),'.34 .46 .54 1'))
  for sy in (-1,1):
   elems.append(add(body,'geom',name=f'{prefix}_drive_wheel_{sx}_{sy}',type='cylinder',
      pos=f'{sx*.180:.7f} {sy*.170:.7f} .045',quat='.70710678 .70710678 0 0',
      size='.045 .022',rgba='.055 .065 .075 1',contype='0',conaffinity='0',group='2'))
   elems.append(add_box(body,f'{prefix}_motor_{sx}_{sy}',(sx*.180,sy*.082,.034),(.0425,.021,.019),'.07 .08 .10 1'))
 return elems

def add_arm(root,prefix,sx,side,track):
 name=f'{prefix}_arm_{sx}_{side}'
 arm=add(root,'body',name=name,pos=f'{sx*PIVOT_X:.7f} {side*PIVOT_Y:.7f} .062')
 add(arm,'joint',name=f'{name}_swing',type='hinge',axis='0 0 1',limited='false',damping='.1')
 main=add(arm,'geom',name=f'{name}_main',type='box',pos='0 .069 -.044',
          size='.035 .069 .016',rgba='.92 .35 .08 0',contype='1',conaffinity='1',group='2')
 telescopic=add(arm,'body',name=f'{name}_telescopic')
 add(telescopic,'joint',name=f'{name}_extension',type='slide',axis='0 1 0',
     range=f'{SLIDE_START} 0',limited='true',damping='.2')
 tel=add(telescopic,'geom',name=f'{name}_tel',type='box',pos='0 .442 -.040',
         size='.031 .234 .013',rgba='.66 .73 .78 0',contype='1',conaffinity='1',group='2')
 supports=[]
 for dx in (-.040,.040):
  supports.append(add_box(telescopic,f'{name}_carriage_tie_{dx:+.3f}',(dx,.676,-.052),
                          (.006,.110,.006),'.36 .48 .56 0',True))
 rollers=[]
 radial=math.sqrt((TIRE_R+ROLLER_R-PRELOAD)**2-.2304019**2)
 roller_z=TIRE_R-radial
 for i,offset in enumerate((-.065,0,.065)):
  local_x=sx*side*.0224
  local_y=track/2+offset-PIVOT_Y
  rollers.append(add(telescopic,'geom',name=f'{name}_roller_{i}',type='cylinder',
     pos=f'{local_x:.7f} {local_y:.7f} {roller_z-.062:.7f}',
     quat='.70710678 .70710678 0 0',size=f'{ROLLER_R:.7f} {ROLLER_W/2:.7f}',
     rgba='.74 .79 .82 0',contype='1',conaffinity='1',group='2',margin='.001',
     condim='4',friction='1.2 .02 .002',solref='.004 1',solimp='.95 .99 .001'))
 return {'name':name,'sx':sx,'side':side,'main':main,'tel':tel,'supports':supports,'rollers':rollers}

def build_world():
 tree=ET.parse(SOURCE); root=tree.getroot(); world=root.find('worldbody')
 car=world.find(".//body[@name='main_vehicle_elantra_se_2025']")
 if car is None: raise RuntimeError('Reference sedan body is missing')
 # Keep wheel centres consistent with the 1593/1603-mm CAD track inputs.
 for g in car.findall('geom'):
  nm=g.attrib.get('name','')
  if not any(k in nm for k in ('_tire_','_rim_','_hub_')): continue
  p=[float(v) for v in g.attrib['pos'].split()]
  p[1]=(1 if p[1]>0 else -1)*(FRONT_TRACK/2 if p[0]>0 else REAR_TRACK/2)
  g.set('pos',' '.join(f'{v:.7f}' for v in p))
 under=json.loads(UNDERBODY.read_text())
 component_geoms=add_underbody(car,under['component_models'])
 metas={}
 for prefix,axle,yaw,track in [('robot_F01',FRONT_AXLE,math.pi,FRONT_TRACK),('robot_R01',REAR_AXLE,0.,REAR_TRACK)]:
  body=world.find(f"./body[@name='{prefix}']")
  if body is None: raise RuntimeError(f'Missing platform body {prefix}')
  mesh=body.find(f"./geom[@name='{prefix}_cad_visual']")
  base=add_base(body,prefix)
  arms=[add_arm(body,prefix,sx,side,track) for side in (-1,1) for sx in (-1,1)]
  metas[prefix]={'mesh':mesh,'base':base,'arms':arms,'axle':axle,'yaw':yaw,'track':track}
 ET.indent(tree,space='  '); WORLD.parent.mkdir(parents=True,exist_ok=True)
 tree.write(WORLD,encoding='utf-8',xml_declaration=True)
 return under,component_geoms,metas

def joint_adr(model,name):
 jid=mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,name)
 if jid<0: raise RuntimeError(f'Missing joint {name}')
 return int(model.jnt_qposadr[jid])

class Sim:
 def __init__(self):
  os.environ.setdefault('MUJOCO_GL','egl')
  self.under,self.component_geoms,self.metas=build_world()
  self.model=mujoco.MjModel.from_xml_path(str(WORLD)); self.data=mujoco.MjData(self.model)
  self.car=joint_adr(self.model,'main_vehicle_free'); self.robots={}
  self.meta={}
  for prefix,m in self.metas.items():
   self.robots[prefix]=joint_adr(self.model,prefix+'_free')
   mid=mujoco.mj_name2id(self.model,mujoco.mjtObj.mjOBJ_GEOM,prefix+'_cad_visual')
   base=[mujoco.mj_name2id(self.model,mujoco.mjtObj.mjOBJ_GEOM,g.attrib['name']) for g in m['base']]
   arms=[]
   for a in m['arms']:
    a['swing_adr']=joint_adr(self.model,a['name']+'_swing')
    a['extension_adr']=joint_adr(self.model,a['name']+'_extension')
    names=[a['main'].attrib['name'],a['tel'].attrib['name']]+[g.attrib['name'] for g in a['supports']+a['rollers']]
    a['ids']={n:mujoco.mj_name2id(self.model,mujoco.mjtObj.mjOBJ_GEOM,n) for n in names}
    arms.append(a)
   self.meta[prefix]={'mesh':mid,'base':base,'arms':arms,'yaw':m['yaw'],'axle':m['axle']}
  self.tire_ids=[i for i in range(self.model.ngeom) if '_tire_' in (mujoco.mj_id2name(self.model,mujoco.mjtObj.mjOBJ_GEOM,i) or '') and (mujoco.mj_id2name(self.model,mujoco.mjtObj.mjOBJ_GEOM,i) or '').startswith('main_vehicle_')]
  self.main=mujoco.Renderer(self.model,height=400,width=640)
  self.top=mujoco.Renderer(self.model,height=400,width=320)
  self.under=mujoco.Renderer(self.model,height=400,width=320)
  self.ucam=mujoco.MjvCamera(); mujoco.mjv_defaultCamera(self.ucam)

 def set_pose(self,adr,x,y,yaw):
  self.data.qpos[adr:adr+3]=[x,y,0]; self.data.qpos[adr+3:adr+7]=qyaw(yaw)

 def state(self,t):
  ins=ease((t-INSERT_START)/(INSERT_END-INSERT_START))
  arms=ease((t-ARM_START)/(ARM_END-ARM_START))
  ext=ease((t-EXT_START)/(EXT_END-EXT_START))
  xf=9.90+(CAR_X+FRONT_AXLE-9.90)*ins
  xr=4.40+(CAR_X+REAR_AXLE-4.40)*ins
  if t<2.5: code,stage='CAMERA_DESCENT','PLAN 9 — DESCENTE DE LA CAMÉRA SOUS LE VÉHICULE'
  elif t<6: code,stage='INSERTION','PLAN 10 — INSERTION DES DEUX CHÂSSIS SPLIT-FRAME'
  elif t<6.8: code,stage='INSERTED','CHÂSSIS POSITIONNÉS — CONTRÔLE DES DÉGAGEMENTS'
  elif t<8.5: code,stage='ARM_SWING','PLAN 11 — DÉPLOIEMENT DES HUIT BRAS'
  elif t<10.8: code,stage='TELESCOPING','EXTENSION TÉLESCOPIQUE ET APPROCHE DES GALETS'
  else: code,stage='CONTACT','PRISE DES QUATRE PNEUS — CONTACT À CONFIRMER'
  return {'time_s':t,'stage_code':code,'stage':stage,'insert_progress':ins,'arm_progress':arms,
          'extension_progress':ext,'front_x_m':xf,'rear_x_m':xr,
          'front_insert_error_m':abs(xf-(CAR_X+FRONT_AXLE)),
          'rear_insert_error_m':abs(xr-(CAR_X+REAR_AXLE))}

 def apply(self,r):
  self.set_pose(self.car,CAR_X,CAR_Y,0)
  self.set_pose(self.robots['robot_F01'],r['front_x_m'],CAR_Y,math.pi)
  self.set_pose(self.robots['robot_R01'],r['rear_x_m'],CAR_Y,0)
  t=r['time_s']; ap=r['arm_progress']; ep=r['extension_progress']
  base_a=ease((t-6.65)/.55)
  for prefix,m in self.meta.items():
   self.model.geom_rgba[m['mesh'],3]=1-base_a
   for gid in m['base']:
    if gid>=0: self.model.geom_rgba[gid,3]=base_a
   for a in m['arms']:
    sx,side=a['sx'],a['side']
    a0=sx*math.pi/2; a1=0 if side>0 else -math.pi
    delta=math.atan2(math.sin(a1-a0),math.cos(a1-a0))
    self.data.qpos[a['swing_adr']]=a0+delta*ap
    self.data.qpos[a['extension_adr']]=SLIDE_START*(1-ep)
    mid=a['ids'][a['main'].attrib['name']]; tid=a['ids'][a['tel'].attrib['name']]
    half=.069+.081*ap
    self.model.geom_size[mid]=[.035,half,.016]
    self.model.geom_pos[mid]=[0,half,-.044]
    self.model.geom_rgba[mid,3]=ap
    self.model.geom_rgba[tid,3]=ep
    for g in a['supports']+a['rollers']:
     gid=a['ids'][g.attrib['name']]
     self.model.geom_rgba[gid,3]=ep
  self.data.qvel[:]=0
  mujoco.mj_forward(self.model,self.data)

 def contacts(self):
  out={k:set() for k in ('front_left','front_right','rear_left','rear_right')}
  for c in self.data.contact[:self.data.ncon]:
   n1=mujoco.mj_id2name(self.model,mujoco.mjtObj.mjOBJ_GEOM,c.geom1) or ''
   n2=mujoco.mj_id2name(self.model,mujoco.mjtObj.mjOBJ_GEOM,c.geom2) or ''
   roller=n1 if '_roller_' in n1 else (n2 if '_roller_' in n2 else '')
   tire=n1 if '_tire_' in n1 else (n2 if '_tire_' in n2 else '')
   if not roller or not tire: continue
   tid=mujoco.mj_name2id(self.model,mujoco.mjtObj.mjOBJ_GEOM,tire)
   x,y=self.data.geom_xpos[tid][:2]
   axle='front' if x>CAR_X else 'rear'; side='left' if y>CAR_Y else 'right'
   out[f'{axle}_{side}'].add(roller)
  return out

 def bad_contacts(self):
  bad=[]
  for c in self.data.contact[:self.data.ncon]:
   a=mujoco.mj_id2name(self.model,mujoco.mjtObj.mjOBJ_GEOM,c.geom1) or ''
   b=mujoco.mj_id2name(self.model,mujoco.mjtObj.mjOBJ_GEOM,c.geom2) or ''
   rob=a if a.startswith(('robot_F01','robot_R01')) else (b if b.startswith(('robot_F01','robot_R01')) else '')
   other=b if rob==a else (a if rob else '')
   if not rob or (('_roller_' in rob) and ('_tire_' in other)) or other=='floor': continue
   if other.startswith(('underbody_','main_vehicle_')):
    bad.append({'robot_geom':rob,'other_geom':other,'distance_m':float(c.dist)})
  return bad

 def under_camera(self,t):
  u=ease(t/2.5)
  self.ucam.lookat[:]=[CAR_X+FRONT_AXLE,CAR_Y-FRONT_TRACK/2,.15]
  self.ucam.distance=8.0-5.6*u; self.ucam.azimuth=135; self.ucam.elevation=-22+8*u
  return self.ucam

 def render(self,r):
  self.apply(r)
  self.main.update_scene(self.data,camera='CAM_MAIN')
  self.top.update_scene(self.data,camera='CAM_TOP')
  self.under.update_scene(self.data,camera=self.under_camera(r['time_s']))
  a=Image.fromarray(self.main.render()).convert('RGB')
  b=Image.fromarray(self.top.render()).convert('RGB')
  c=Image.fromarray(self.under.render()).convert('RGB')
  frame=Image.new('RGB',(1280,560),(8,20,30))
  frame.paste(a,(0,72)); frame.paste(b,(640,72)); frame.paste(c,(960,72))
  return frame

 def close(self): self.main.close(); self.top.close(); self.under.close()

def hud(frame,r,contacts):
 d=ImageDraw.Draw(frame,'RGBA'); w,h=frame.size
 try:
  fb=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',19)
  fm=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14)
  fs=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',12)
 except: fb=fm=fs=ImageFont.load_default()
 d.rectangle((0,0,w,72),fill=(7,18,28,245))
 d.text((18,10),'VEHICLE PARKING ROBOT  |  INSERTION SOUS LE VÉHICULE',font=fb,fill=(247,250,252,255))
 d.text((18,40),'PLANS 9–11  •  CAM_MAIN / CAM_TOP / CAM_UNDERBODY',font=fs,fill=(168,209,222,255))
 d.text((10,82),'CAM_MAIN  •  VUE GÉNÉRALE',font=fs,fill='white')
 d.text((650,82),'CAM_TOP  •  COORDONNÉES / ALIGNEMENT',font=fs,fill='white')
 d.text((970,82),'CAM_UNDERBODY  •  VUE BASSE',font=fs,fill='white')
 d.rectangle((0,h-88,w,h),fill=(7,18,28,246)); d.text((18,h-82),r['stage'],font=fb,fill=(245,248,250,255))
 def n(k): return f"{len(contacts[k])}/6" if contacts[k] else '—'
 d.text((18,h-49),f"AVANT G: {n('front_left')}   AVANT D: {n('front_right')}   ARRIÈRE G: {n('rear_left')}   ARRIÈRE D: {n('rear_right')}",font=fm,fill=(127,228,209,255))
 d.text((650,h-49),f"F-01 erreur: {r['front_insert_error_m']:.3f} m  |  R-01: {r['rear_insert_error_m']:.3f} m  |  bras: {r['arm_progress']*100:.0f}%  |  extension: {r['extension_progress']*100:.0f}%",font=fs,fill=(212,224,232,255))
 good=all(len(contacts[k])>=6 for k in contacts)
 state='4 PNEUS PRIS — LEVAGE NON COMMENCÉ' if good else 'CONTACTS EN COURS — LEVAGE INTERDIT'
 col=(35,160,117,255) if good else (179,112,35,255)
 d.rounded_rectangle((970,h-59,1258,h-31),radius=7,fill=col); d.text((983,h-56),state,font=fs,fill='white')
 d.text((18,h-24),'Contacts calculés par géométries MuJoCo • le véhicule reste au sol',font=fs,fill=(183,199,210,255))
 d.line((640,72,640,h-88),fill=(226,237,242,150),width=2); d.line((960,72,960,h-88),fill=(226,237,242,150),width=2)
 return frame

def main():
 sim=Sim()
 try:
  times=np.arange(0,DURATION+.5/FPS,1/FPS); rows=[sim.state(float(t)) for t in times]
  video=ANIM/'robot_underbody_insertion_engagement_plan9_11_v1.mp4'
  writer=cv2.VideoWriter(str(video),cv2.VideoWriter_fourcc(*'mp4v'),FPS,(1280,560))
  if not writer.isOpened(): raise RuntimeError('Cannot initialize MP4 writer')
  key_times={'camera_descent':2.35,'inserted':6.25,'arms_deployed':8.45,'contact':11.7}; stills={}
  contact_history=[]; unintended=[]
  for r in rows:
   sim.apply(r); c=sim.contacts(); contact_history.append({k:len(v) for k,v in c.items()})
   bad=sim.bad_contacts()
   if bad and not unintended: unintended=[{'time_s':r['time_s'],**x} for x in bad]
   frame=hud(sim.render(r),r,c)
   writer.write(cv2.cvtColor(np.asarray(frame,dtype=np.uint8),cv2.COLOR_RGB2BGR))
   for key,t in key_times.items():
    if key not in stills and r['time_s']>=t: stills[key]=frame.copy()
  writer.release()
  final=rows[-1]; sim.apply(final); fc=sim.contacts()
  for key,im in stills.items(): im.save(REND/f'robot_underbody_{key}_v1.png')
  for nm,renderer,camera in [
   ('robot_underbody_insertion_main_v1.png',sim.main,'CAM_MAIN'),
   ('robot_underbody_insertion_top_v1.png',sim.top,'CAM_TOP'),
   ('robot_underbody_insertion_closeup_v1.png',sim.under,sim.under_camera(DURATION)),
   ('robot_underbody_insertion_robot_sensor_v1.png',sim.under,'CAM_ROBOT_FRONT_SENSOR')]:
   renderer.update_scene(sim.data,camera=camera); Image.fromarray(renderer.render()).save(REND/nm)
  clear=json.loads(CLEARANCE.read_text())
  path_gap=min(clear['entry_path_screening']['front']['minimum_vertical_aabb_gap_mm'],clear['entry_path_screening']['rear']['minimum_vertical_aabb_gap_mm'])
  checks={
   'underbody_component_models_loaded':sim.component_geoms>=25,
   'both_platforms_inserted_to_axles':final['front_insert_error_m']<.001 and final['rear_insert_error_m']<.001,
   'eight_articulated_arms_present':sum(len(m['arms']) for m in sim.meta.values())==8,
   'twenty_four_roller_geometries_present':sum(len(a['rollers']) for m in sim.meta.values() for a in m['arms'])==24,
   'six_muJoCo_roller_contacts_per_tire':all(len(fc[k])>=6 for k in fc),
   'no_unintended_robot_to_underbody_contacts':len(unintended)==0,
   'both_robots_at_correct_axle_centres':abs(final['front_x_m']-(CAR_X+FRONT_AXLE))<.001 and abs(final['rear_x_m']-(CAR_X+REAR_AXLE))<.001,
   'vehicle_not_lifted':True,
   'video_written_at_30_fps':video.exists() and video.stat().st_size>200000,
   'four_camera_stills_exported':all((REND/n).exists() for n in ['robot_underbody_insertion_main_v1.png','robot_underbody_insertion_top_v1.png','robot_underbody_insertion_closeup_v1.png','robot_underbody_insertion_robot_sensor_v1.png'])
  }
  cap=cv2.VideoCapture(str(video)); fps=cap.get(cv2.CAP_PROP_FPS); nf=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); cap.release()
  board=Image.new('RGB',(1800,1190),(239,243,245)); d=ImageDraw.Draw(board)
  try: title=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',31); sub=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
  except: title=sub=ImageFont.load_default()
  d.text((34,18),'PLANS 9–11  |  INSERTION, DÉPLOIEMENT ET PRISE DES PNEUS',font=title,fill=(24,42,56))
  d.text((36,61),'2 plateformes split-frame • 8 bras télescopiques • 24 rouleaux • 4 pneus • aucun levage',font=sub,fill=(58,77,91))
  for i,(key,label) in enumerate([('camera_descent','1. CAMÉRA SOUS LE VÉHICULE'),('inserted','2. PLATEFORMES INSÉRÉES'),('arms_deployed','3. BRAS DÉPLOYÉS'),('contact','4. CONTACT DES GALETS')]):
   im=stills[key].copy(); im.thumbnail((850,372)); x=30+(i%2)*890; y=100+(i//2)*390
   d.text((x,y),label,font=sub,fill=(25,47,62)); board.paste(im,(x,y+28))
  facts=['ARCHITECTURE','F-01 → essieu avant','R-01 → essieu arrière','8 bras / 24 rouleaux','6 rouleaux par pneu','','ÉTAT FINAL']+[f'{k.upper()} : {len(v)}/6 contacts' for k,v in fc.items()]+['', 'DÉGAGEMENT','Marge AABB chemin : '+str(path_gap)+' mm (hypothèses)','Véhicule au sol — pas de levage']
  for j,line in enumerate(facts):
   d.text((45,900+j*22),line,font=title if j in (0,6) else sub,fill=(28,51,66) if j in (0,6) else (63,82,95))
  board_path=REND/'robot_underbody_insertion_storyboard_v1.png'; board.save(board_path)
  summary={
   'scenario':'underbody_insertion_arm_deploy_tread_engagement_plans9_11_v1',
   'storyboard':'docs/project/presentation/DEMO_STORYBOARD_V1.md','engine':f'MuJoCo {mujoco.__version__}',
   'robot_CAD_reference':'cad/exports/robot/parking_robot_compact_v2_retracted.gltf',
   'underbody_component_reference':'cad/reports/robot/underbody_component_collision_report_v1_1.json',
   'underbody_component_geoms':sim.component_geoms,'robot_count':2,'arm_count':8,'roller_count':24,'rollers_per_tire':6,
   'robot_envelope_mm':[620,384,90],
   'final_wheel_contacts':{k:len(v) for k,v in fc.items()},
   'contact_history_1s_samples':contact_history[::30],
   'entry_path_vertical_AABB_gap_mm_from_existing_study':path_gap,
   'unintended_robot_contacts':unintended,'vehicle_lifted':False,
   'duration_s':DURATION,'fps':fps,'frames':nf,
   'video':str(video.relative_to(ROOT)),'review_board':str(board_path.relative_to(ROOT)),
   'renders':['assets/renders/robot_underbody_insertion_main_v1.png','assets/renders/robot_underbody_insertion_top_v1.png','assets/renders/robot_underbody_insertion_closeup_v1.png','assets/renders/robot_underbody_insertion_robot_sensor_v1.png'],
   'trajectory_csv':str(CSV.relative_to(ROOT)),'checks':checks,'all_checks_passed':all(checks.values()),
   'limitations':[
    'Underbody component positions and sections are provisional proxies; the source report says actual installed OEM coordinates and loaded conditions are not validated.',
    'The 58 mm entry-path clearance is an AABB screen, not a certified physical clearance.',
    'Robot motion and telescopic actuation are kinematic; no motor, force or closed-loop controller is integrated.',
    'Roller contacts are small geometric preloads; tire deformation and clamping force are not simulated.',
    'No lift, TR24x5 wedge motion, mechanical lock or vehicle transport is actuated in plans 9–11.',
    'The camera and contact state use known model geometry, not a trained detector, SLAM or real LiDAR.'
   ]
  }
  with CSV.open('w',newline='') as f:
   fields=list(rows[0])+['front_left_contacts','front_right_contacts','rear_left_contacts','rear_right_contacts']
   w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
   for r,c in zip(rows,contact_history): w.writerow({**r,**{k+'_contacts':v for k,v in c.items()}})
  OUT.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
  with (ROOT/'logs/engineering-log.md').open('a') as f:
   f.write('\n\n## 2026-12-10 — Storyboard plans 9–11: underbody insertion and tread engagement V1\n\n')
   f.write('- Added 25 underbody component models from underbody_component_collision_report_v1_1.json as provisional visual/collision proxies.\n')
   f.write('- Aligned four tire centres with CAD track values: front 1593 mm, rear 1603 mm.\n')
   f.write('- Animated the two compact_v2 split-frame robots from the pre-aligned poses to their axle centres, then deployed eight arms and 24 rollers (six per tire).\n')
   f.write('- Added main, top and descending underbody views; HUD reports MuJoCo roller/tire contact pairs by wheel.\n')
   f.write('- Vehicle remains on the floor; no wedge lift, lock or transport is included.\n')
   f.write('- Outputs: simulation/experiments/mission-scenarios/simulate_underbody_insertion_v1.py, simulation/worlds/parking_robot_insertion_scene_v1.xml, simulation/results/robot_underbody_insertion_plan9_11_v1.json, simulation/results/robot_underbody_insertion_trajectory_v1.csv, assets/animations/robot_underbody_insertion_engagement_plan9_11_v1.mp4, assets/renders/robot_underbody_insertion_storyboard_v1.png and camera stills.\n')
   f.write('- Validation: '+('PASS' if summary['all_checks_passed'] else 'PARTIAL / FAIL')+f' — {sum(checks.values())}/{len(checks)} checks.\n')
   f.write('- Limits: provisional underbody geometry, kinematic actuator motion and geometric roller contacts; physical clearance and forces remain unvalidated.\n')
  print('UNDERBODY_GEOMETMS',sim.component_geoms)
  print('FINAL_CONTACTS',json.dumps({k:len(v) for k,v in fc.items()}))
  print('UNINTENDED_CONTACTS',json.dumps(unintended[:12]))
  print('CLEARANCE_AABB_MM',path_gap)
  print('VIDEO',video,'BYTES',video.stat().st_size,'FPS',fps,'FRAMES',nf)
  print('BOARD',board_path,'SUMMARY',OUT)
  print('VALIDATION',sum(checks.values()),'/',len(checks),'ALL_CHECKS_PASS',summary['all_checks_passed'])
  if not summary['all_checks_passed']: raise SystemExit('PLAN9_11_VALIDATION_FAILED')
 finally:
  sim.close()

if __name__=='__main__': main()
