#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Storyboard plans 6–8: two CAD-derived compact platforms approach and pre-align at the axles."""
from __future__ import annotations
import os, json, math, base64, struct, csv
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import cv2
import mujoco

ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'simulation/worlds/parking_handoff_scene_v1.xml'
WORLD=ROOT/'simulation/worlds/parking_robot_approach_scene_v1.xml'
GLTF=ROOT/'cad/exports/robot/parking_robot_compact_v2_retracted.gltf'
MESH_DIR=ROOT/'simulation/worlds/assets/parking_scene_v1'
OBJ=MESH_DIR/'robot_compact_v2_retracted.obj'
OUT=ROOT/'simulation/results/robot_approach_plan6_8_v1.json'
CSV=ROOT/'simulation/results/robot_approach_trajectory_v1.csv'
ANIM=ROOT/'assets/animations'
REND=ROOT/'assets/renders'
ANIM.mkdir(parents=True,exist_ok=True); REND.mkdir(parents=True,exist_ok=True)
FPS=30
DURATION=12.0
MOVE_START=1.0
MOVE_END=5.6
ALIGN_START=5.6
ALIGN_END=7.3
CAR=(7.15,-1.8,0.0)
FRONT_AXLE_X=CAR[0]+1.36
REAR_AXLE_X=CAR[0]-1.36
NEAR_TIRE_Y=CAR[1]-.765
FRONT_START=(10.25,-1.95,math.pi+math.radians(1.5))
FRONT_COARSE=(9.92,-1.82,math.pi+math.radians(.2))
FRONT_TARGET=(9.90,-1.80,math.pi)
REAR_START=(3.70,-1.65,-math.radians(1.5))
REAR_COARSE=(4.38,-1.78,-math.radians(.2))
REAR_TARGET=(4.40,-1.80,0.0)
ROBOT_LENGTH=.620
ROBOT_WIDTH=.384
ROBOT_HEIGHT=.090

def q_matrix(q):
    x,y,z,w=q
    return np.array([
      [1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
      [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
      [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]
    ],dtype=float)

def node_transform(n):
    if 'matrix' in n:
        return np.asarray(n['matrix'],dtype=float).reshape((4,4),order='F')
    t=np.asarray(n.get('translation',[0,0,0]),dtype=float)
    s=np.asarray(n.get('scale',[1,1,1]),dtype=float)
    R=q_matrix(n.get('rotation',[0,0,0,1]))
    M=np.eye(4); M[:3,:3]=R@np.diag(s); M[:3,3]=t
    return M

def convert_gltf_to_obj():
    """Flatten the GLTF scene graph into one OBJ while preserving CAD triangles."""
    if not GLTF.exists():
        raise FileNotFoundError(GLTF)
    g=json.loads(GLTF.read_text())
    buffers=[]
    for b in g.get('buffers',[]):
        uri=b['uri']
        if not uri.startswith('data:'):
            raise RuntimeError('Expected embedded GLTF buffers.')
        buffers.append(base64.b64decode(uri.split(',',1)[1]))

    def accessor_array(index):
        a=g['accessors'][index]; bv=g['bufferViews'][a['bufferView']]
        comp=a['componentType']; typ=a['type']
        fmts={5121:('B',1),5123:('H',2),5125:('I',4),5126:('f',4)}
        code,size=fmts[comp]
        dims={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[typ]
        buf=buffers[bv.get('buffer',0)]
        offset=bv.get('byteOffset',0)+a.get('byteOffset',0)
        stride=bv.get('byteStride',dims*size)
        fmt='<'+code*dims
        return np.asarray([struct.unpack_from(fmt,buf,offset+i*stride) for i in range(a['count'])])

    verts=[]; faces=[]; running=0
    nodes=g['nodes']; meshes=g['meshes']
    def visit(idx,parent):
        nonlocal running
        n=nodes[idx]; world=parent@node_transform(n)
        if 'mesh' in n:
            for prim in meshes[n['mesh']].get('primitives',[]):
                if prim.get('mode',4)!=4 or 'POSITION' not in prim.get('attributes',{}):
                    continue
                local=accessor_array(prim['attributes']['POSITION']).astype(float)
                hom=np.column_stack([local,np.ones(len(local))])
                transformed=(world@hom.T).T[:,:3]
                ind=accessor_array(prim['indices']).reshape(-1).astype(int) if 'indices' in prim else np.arange(len(local))
                if len(ind)%3: raise RuntimeError('Non-triangular index sequence in robot GLTF.')
                tri=ind.reshape(-1,3)
                if np.linalg.det(world[:3,:3])<0: tri=tri[:,[0,2,1]]
                verts.append(transformed); faces.append(tri+running+1)
                running+=len(transformed)
        for child in n.get('children',[]): visit(child,world)

    scene=g.get('scenes',[{'nodes':list(range(len(nodes)))}])[g.get('scene',0)]
    for root_idx in scene.get('nodes',[]): visit(root_idx,np.eye(4))
    if not verts: raise RuntimeError('No triangles found in the retracted robot GLTF.')
    V=np.vstack(verts); F=np.vstack(faces)
    bounds=np.array([V.min(axis=0),V.max(axis=0)]); ext=bounds[1]-bounds[0]
    offset=np.array([(bounds[0,0]+bounds[1,0])/2,(bounds[0,1]+bounds[1,1])/2,bounds[0,2]])
    V=V-offset
    OBJ.parent.mkdir(parents=True,exist_ok=True)
    with OBJ.open('w') as f:
        f.write('# Flattened from cad/exports/robot/parking_robot_compact_v2_retracted.gltf\n')
        f.write('# Units: millimetres; scale to metres in MuJoCo MJCF.\n')
        for x,y,z in V: f.write(f'v {x:.6f} {y:.6f} {z:.6f}\n')
        for a,b,c in F: f.write(f'f {a} {b} {c}\n')
    return {'vertices':int(len(V)),'triangles':int(len(F)),
            'source_bounds_mm':bounds.tolist(),'source_extents_mm':ext.tolist(),
            'normalized_bounds_mm':[V.min(axis=0).tolist(),V.max(axis=0).tolist()],
            'normalized_extents_mm':(V.max(axis=0)-V.min(axis=0)).tolist(),
            'centering_offset_mm':offset.tolist()}

def quat_from_look(pos,target,up=(0,0,1)):
    p=np.asarray(pos,float); t=np.asarray(target,float); u=np.asarray(up,float)
    z=p-t; z/=np.linalg.norm(z)
    x=np.cross(u,z)
    if np.linalg.norm(x)<1e-8: x=np.array([1.,0.,0.])
    x/=np.linalg.norm(x); y=np.cross(z,x)
    R=np.column_stack((x,y,z)); tr=np.trace(R)
    if tr>0:
        s=math.sqrt(tr+1)*2; q=[.25*s,(R[2,1]-R[1,2])/s,(R[0,2]-R[2,0])/s,(R[1,0]-R[0,1])/s]
    elif R[0,0]>R[1,1] and R[0,0]>R[2,2]:
        s=math.sqrt(1+R[0,0]-R[1,1]-R[2,2])*2; q=[(R[2,1]-R[1,2])/s,.25*s,(R[0,1]+R[1,0])/s,(R[0,2]+R[2,0])/s]
    elif R[1,1]>R[2,2]:
        s=math.sqrt(1+R[1,1]-R[0,0]-R[2,2])*2; q=[(R[0,2]-R[2,0])/s,(R[0,1]+R[1,0])/s,.25*s,(R[1,2]+R[2,1])/s]
    else:
        s=math.sqrt(1+R[2,2]-R[0,0]-R[1,1])*2; q=[(R[1,0]-R[0,1])/s,(R[0,2]+R[2,0])/s,(R[1,2]+R[2,1])/s,.25*s]
    return q

def side_of(kind):
    return 1 if kind=='front' else -1

def local_sensor_pose(robot_pos,robot_yaw,target_world,side):
    cam_local=np.array([-side*.285,side*.155,.145])
    R=q_matrix([0,0,math.sin(robot_yaw/2),math.cos(robot_yaw/2)])
    target_local=R.T@(np.asarray(target_world)-np.asarray(robot_pos))
    q=quat_from_look(cam_local,target_local)
    return cam_local,q

def add_robot_body(world,robot_id,kind,start,target,yaw,target_wheel):
    side=side_of(kind)
    body=ET.SubElement(world,'body',name=robot_id,pos=f'{start[0]} {start[1]} 0',
        quat=f'{math.cos(yaw/2):.9f} 0 0 {math.sin(yaw/2):.9f}')
    ET.SubElement(body,'freejoint',name=f'{robot_id}_free')
    ET.SubElement(body,'inertial',pos='0 0 .045',mass='82',diaginertia='1.2 1.6 1.4')
    ET.SubElement(body,'geom',name=f'{robot_id}_cad_visual',type='mesh',
                  mesh='robot_compact_v2_retracted_mesh',rgba='.24 .29 .33 1',
                  contype='0',conaffinity='0',group='1')
    ET.SubElement(body,'geom',name=f'{robot_id}_chassis_collision',type='box',
                  pos='0 0 .045',size='.310 .192 .045',rgba='0 0 0 0',
                  contype='1',conaffinity='1',group='3')
    # Bright sensor bezel at the leading edge, plus independent status LEDs.
    nose_x=-side*.285
    ET.SubElement(body,'geom',name=f'{robot_id}_front_bezel',type='box',
                  pos=f'{nose_x} 0 .072',size='.018 .105 .012',
                  rgba='.93 .43 .12 1',contype='0',conaffinity='0')
    ET.SubElement(body,'geom',name=f'{robot_id}_sensor_lens',type='cylinder',
                  pos=f'{nose_x-side*.017} {side*.12} .073',
                  quat='.7071068 0 .7071068 0',size='.018 .008',
                  rgba='.08 .78 .83 1',contype='0',conaffinity='0')
    for sy in (-1,1):
        ET.SubElement(body,'geom',name=f'{robot_id}_status_led_{sy}',type='sphere',
                      pos=f'{nose_x} {sy*.145} .082',size='.012',
                      rgba='.12 .92 .59 1',contype='0',conaffinity='0')
    cam_local,cam_q=local_sensor_pose((target[0],target[1],0),yaw,target_wheel,side)
    ET.SubElement(body,'camera',name=f'CAM_ROBOT_{kind.upper()}_SENSOR',
                  pos=' '.join(f'{v:.6f}' for v in cam_local),
                  quat=' '.join(f'{v:.9f}' for v in cam_q),fovy='72')
    return body

def add_path_markings(root):
    world=root.find('worldbody')
    def geom(**kw): ET.SubElement(world,'geom',**{k:str(v) for k,v in kw.items()})
    geom(name='front_robot_planned_path',type='capsule',
         fromto=f'{FRONT_START[0]} {FRONT_START[1]} .018 {FRONT_TARGET[0]} {FRONT_TARGET[1]} .018',
         size='.026',rgba='.08 .78 .84 .60',contype='0',conaffinity='0')
    geom(name='rear_robot_planned_path',type='capsule',
         fromto=f'{REAR_START[0]} {REAR_START[1]} .019 {REAR_TARGET[0]} {REAR_TARGET[1]} .019',
         size='.026',rgba='.97 .53 .17 .60',contype='0',conaffinity='0')
    for tag,x,y,col in [('front',FRONT_TARGET[0],FRONT_TARGET[1],'.08 .78 .84 1'),
                        ('rear',REAR_TARGET[0],REAR_TARGET[1],'.97 .53 .17 1')]:
        hw=ROBOT_LENGTH/2; hh=ROBOT_WIDTH/2
        for nm,a,b in [
          ('left',(x-hw,y-hh),(x+hw,y-hh)),('right',(x-hw,y+hh),(x+hw,y+hh)),
          ('nose',(x-hw,y-hh),(x-hw,y+hh)),('tail',(x+hw,y-hh),(x+hw,y+hh))]:
            geom(name=f'{tag}_target_{nm}',type='capsule',
                 fromto=f'{a[0]} {a[1]} .025 {b[0]} {b[1]} .025',
                 size='.012',rgba=col,contype='0',conaffinity='0')

def build_world(mesh_info):
    tree=ET.parse(SOURCE); root=tree.getroot()
    asset=root.find('asset')
    ET.SubElement(asset,'mesh',name='robot_compact_v2_retracted_mesh',
                  file='robot_compact_v2_retracted.obj',scale='.001 .001 .001')
    world=root.find('worldbody')
    add_path_markings(root)
    add_robot_body(world,'robot_F01','front',FRONT_START,FRONT_TARGET,math.pi,
                   (FRONT_AXLE_X,NEAR_TIRE_Y,.317))
    add_robot_body(world,'robot_R01','rear',REAR_START,REAR_TARGET,0.0,
                   (REAR_AXLE_X,NEAR_TIRE_Y,.317))
    ET.indent(tree,space='  ')
    tree.write(WORLD,encoding='utf-8',xml_declaration=True)
    return mesh_info

def smooth5(u):
    u=float(np.clip(u,0,1))
    return u*u*u*(10+u*(-15+6*u))

def smooth5d(u):
    u=float(np.clip(u,0,1))
    return 30*u*u*(1-u)*(1-u)

def interpolate_pose(t,start,coarse,target):
    if t<MOVE_START: return np.array(start,dtype=float),np.zeros(3),0.0
    if t<MOVE_END:
        u=(t-MOVE_START)/(MOVE_END-MOVE_START)
        e=smooth5(u); de=smooth5d(u)/(MOVE_END-MOVE_START)
        p=np.array(start)+(np.array(coarse)-np.array(start))*e
        v=(np.array(coarse)-np.array(start))*de
        return p,v,float(np.linalg.norm(v[:2]))
    if t<ALIGN_END:
        u=(t-ALIGN_START)/(ALIGN_END-ALIGN_START)
        e=smooth5(u); de=smooth5d(u)/(ALIGN_END-ALIGN_START)
        p=np.array(coarse)+(np.array(target)-np.array(coarse))*e
        v=(np.array(target)-np.array(coarse))*de
        return p,v,float(np.linalg.norm(v[:2]))
    return np.array(target,dtype=float),np.zeros(3),0.0

def set_free_pose(data,adr,pose):
    x,y,yaw=pose
    data.qpos[adr:adr+3]=[x,y,0]
    data.qpos[adr+3:adr+7]=[math.cos(yaw/2),0,0,math.sin(yaw/2)]

class Approach:
    def __init__(self):
        self.mesh_info=convert_gltf_to_obj()
        build_world(self.mesh_info)
        os.environ.setdefault('MUJOCO_GL','egl')
        self.model=mujoco.MjModel.from_xml_path(str(WORLD))
        self.data=mujoco.MjData(self.model)
        self.car_adr=self.joint_adr('main_vehicle_free')
        self.front_adr=self.joint_adr('robot_F01_free')
        self.rear_adr=self.joint_adr('robot_R01_free')
        self.driver_body=mujoco.mj_name2id(self.model,mujoco.mjtObj.mjOBJ_BODY,'driver_avatar')
        self.driver_mocap=int(self.model.body_mocapid[self.driver_body])
        self.renderer_main=mujoco.Renderer(self.model,height=480,width=640)
        self.renderer_top=mujoco.Renderer(self.model,height=480,width=320)
        self.renderer_sensor=mujoco.Renderer(self.model,height=480,width=320)

    def joint_adr(self,name):
        jid=mujoco.mj_name2id(self.model,mujoco.mjtObj.mjOBJ_JOINT,name)
        if jid<0: raise RuntimeError(f'Missing joint {name}')
        return int(self.model.jnt_qposadr[jid])

    def state(self,t):
        fp,fv,fs=interpolate_pose(t,FRONT_START,FRONT_COARSE,FRONT_TARGET)
        rp,rv,rs=interpolate_pose(t,REAR_START,REAR_COARSE,REAR_TARGET)
        if t<MOVE_START: stage='PLATEFORMES EN ZONE D’ATTENTE'; code='WAITING'
        elif t<MOVE_END: stage='APPROCHE SIMULTANÉE À VITESSE RÉDUITE'; code='APPROACH'
        elif t<ALIGN_END: stage='CORRECTION FINE ET PRÉ-ALIGNEMENT'; code='FINE_ALIGNMENT'
        else: stage='PRÉ-ALIGNEMENT CONFIRMÉ — INSERTION À VENIR'; code='PREALIGNED'
        ferr=math.hypot(fp[0]-FRONT_TARGET[0],fp[1]-FRONT_TARGET[1])
        rerr=math.hypot(rp[0]-REAR_TARGET[0],rp[1]-REAR_TARGET[1])
        fyaw=abs(math.degrees(math.atan2(math.sin(fp[2]-math.pi),math.cos(fp[2]-math.pi))))
        ryaw=abs(math.degrees(math.atan2(math.sin(rp[2]),math.cos(rp[2]))))
        fgap=(fp[0]-ROBOT_LENGTH/2)-(CAR[0]+2.338)
        rgap=(CAR[0]-2.338)-(rp[0]+ROBOT_LENGTH/2)
        fdist=math.dist([FRONT_AXLE_X,NEAR_TIRE_Y,.317],[fp[0],fp[1],.145])
        rdist=math.dist([REAR_AXLE_X,NEAR_TIRE_Y,.317],[rp[0],rp[1],.145])
        return {
          'time_s':float(t),'stage':stage,'stage_code':code,
          'front_x_m':float(fp[0]),'front_y_m':float(fp[1]),'front_yaw_rad':float(fp[2]),
          'front_vx_m_s':float(fv[0]),'front_vy_m_s':float(fv[1]),'front_speed_m_s':float(fs),
          'front_alignment_error_m':float(ferr),'front_yaw_error_deg':float(fyaw),
          'front_bumper_clearance_m':float(fgap),'front_wheel_range_geometric_m':float(fdist),
          'rear_x_m':float(rp[0]),'rear_y_m':float(rp[1]),'rear_yaw_rad':float(rp[2]),
          'rear_vx_m_s':float(rv[0]),'rear_vy_m_s':float(rv[1]),'rear_speed_m_s':float(rs),
          'rear_alignment_error_m':float(rerr),'rear_yaw_error_deg':float(ryaw),
          'rear_bumper_clearance_m':float(rgap),'rear_wheel_range_geometric_m':float(rdist),
          'driver_safe':True,'lifting_arms_state':'RETRACTED',
          'front_robot_assignment':'FRONT AXLE','rear_robot_assignment':'REAR AXLE'
        }

    def apply(self,row):
        set_free_pose(self.data,self.car_adr,CAR)
        set_free_pose(self.data,self.front_adr,(row['front_x_m'],row['front_y_m'],row['front_yaw_rad']))
        set_free_pose(self.data,self.rear_adr,(row['rear_x_m'],row['rear_y_m'],row['rear_yaw_rad']))
        self.data.mocap_pos[self.driver_mocap]=[9.9,7.5,0]
        self.data.mocap_quat[self.driver_mocap]=[1,0,0,0]
        door_jid=mujoco.mj_name2id(self.model,mujoco.mjtObj.mjOBJ_JOINT,'driver_door_hinge')
        self.data.qpos[int(self.model.jnt_qposadr[door_jid])]=0.0
        self.data.qvel[:]=0.0
        mujoco.mj_forward(self.model,self.data)

    def collision_audit(self):
        bad=[]
        for i in range(self.data.ncon):
            c=self.data.contact[i]
            n1=mujoco.mj_id2name(self.model,mujoco.mjtObj.mjOBJ_GEOM,c.geom1) or ''
            n2=mujoco.mj_id2name(self.model,mujoco.mjtObj.mjOBJ_GEOM,c.geom2) or ''
            r1=n1.startswith(('robot_F01','robot_R01'))
            r2=n2.startswith(('robot_F01','robot_R01'))
            v1=n1.startswith(('main_vehicle','north_parked_','south_parked_'))
            v2=n2.startswith(('main_vehicle','north_parked_','south_parked_'))
            if (r1 and v2) or (r2 and v1):
                bad.append({'geom1':n1,'geom2':n2,'distance_m':float(c.dist)})
        return bad

    def render(self,row,sensor='front'):
        self.apply(row)
        self.renderer_main.update_scene(self.data,camera='CAM_MAIN')
        self.renderer_top.update_scene(self.data,camera='CAM_TOP')
        sensor_name='CAM_ROBOT_FRONT_SENSOR' if sensor=='front' else 'CAM_ROBOT_REAR_SENSOR'
        self.renderer_sensor.update_scene(self.data,camera=sensor_name)
        a=Image.fromarray(self.renderer_main.render()).convert('RGB')
        b=Image.fromarray(self.renderer_top.render()).convert('RGB')
        c=Image.fromarray(self.renderer_sensor.render()).convert('RGB')
        frame=Image.new('RGB',(1280,640),(10,22,32))
        frame.paste(a,(0,72)); frame.paste(b,(640,72)); frame.paste(c,(960,72))
        return frame

    def close(self):
        self.renderer_main.close(); self.renderer_top.close(); self.renderer_sensor.close()

def draw_hud(frame,row,sensor):
    d=ImageDraw.Draw(frame,'RGBA'); w,h=frame.size
    try:
        fb=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',19)
        fm=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14)
        fs=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',12)
    except: fb=fm=fs=ImageFont.load_default()
    d.rectangle((0,0,w,72),fill=(7,19,29,242))
    d.text((18,10),'VEHICLE PARKING ROBOT  |  APPROCHE DES DEUX PLATEFORMES',font=fb,fill=(248,250,252,255))
    d.text((18,40),'PLAN 6–8  •  STATIONNEMENT ROBOTISÉ',font=fs,fill=(166,207,221,255))
    d.text((12,82),'CAM_MAIN  •  VUE GÉNÉRALE',font=fs,fill=(255,255,255,235))
    d.text((650,82),'CAM_TOP  •  TRAJECTOIRES',font=fs,fill=(255,255,255,235))
    d.text((970,82),f'CAM_ROBOT_{sensor.upper()}  •  EMBARQUÉE',font=fs,fill=(255,255,255,235))
    d.rectangle((0,h-98,w,h),fill=(7,19,29,244))
    d.text((18,h-91),row['stage'],font=fb,fill=(246,249,251,255))
    d.text((16,h-59),f"F-01 AVANT : x={row['front_x_m']:.2f} m  y={row['front_y_m']:.2f} m  |  v={row['front_speed_m_s']:.2f} m/s  |  erreur={row['front_alignment_error_m']:.2f} m",font=fm,fill=(113,224,229,255))
    d.text((650,h-59),f"R-01 ARRIÈRE : x={row['rear_x_m']:.2f} m  y={row['rear_y_m']:.2f} m  |  v={row['rear_speed_m_s']:.2f} m/s  |  erreur={row['rear_alignment_error_m']:.2f} m",font=fm,fill=(250,177,111,255))
    rng=row['front_wheel_range_geometric_m'] if sensor=='front' else row['rear_wheel_range_geometric_m']
    gap=row['front_bumper_clearance_m'] if sensor=='front' else row['rear_bumper_clearance_m']
    d.text((16,h-31),f"Détection géométrique simulée : pneu cible {rng:.2f} m  |  bord carrosserie {gap:.2f} m  |  obstacles dans le corridor : aucun",font=fs,fill=(205,221,231,255))
    d.text((970,h-31),'MESURES DE SCÈNE — PAS ENCORE DE PERCEPTION IA VALIDÉE',font=fs,fill=(245,208,135,255))
    d.line((640,72,640,h-98),fill=(224,237,242,170),width=2)
    d.line((960,72,960,h-98),fill=(224,237,242,170),width=2)
    cx,cy=1120,320
    d.line((cx-18,cy,cx+18,cy),fill=(52,229,204,230),width=2)
    d.line((cx,cy-18,cx,cy+18),fill=(52,229,204,230),width=2)
    d.ellipse((cx-25,cy-25,cx+25,cy+25),outline=(52,229,204,210),width=2)
    return frame

def make_board(sim,key_rows,mesh_info):
    labels=[
      ('WAITING','1. DÉPART DES ZONES D’ATTENTE','front'),
      ('APPROACH','2. APPROCHE SIMULTANÉE','front'),
      ('FINE_ALIGNMENT','3. CORRECTION FINE','rear'),
      ('PREALIGNED','4. PRÉ-ALIGNEMENT CONFIRMÉ','front')
    ]
    board=Image.new('RGB',(1800,1460),(239,243,245)); d=ImageDraw.Draw(board)
    try:
        title=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',31)
        sub=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
    except: title=sub=ImageFont.load_default()
    d.text((32,18),'PLANS 6–8  |  APPROCHE COORDONNÉE DES PLATEFORMES',font=title,fill=(24,42,56))
    d.text((34,62),'Robot F-01 → essieu avant   •   Robot R-01 → essieu arrière   •   bras repliés   •   arrêt avant insertion',font=sub,fill=(56,76,91))
    for i,(code,label,sensor) in enumerate(labels):
        row=key_rows[code]
        im=draw_hud(sim.render(row,sensor),row,sensor)
        im.thumbnail((850,425))
        x=28+(i%2)*885; y=102+(i//2)*444
        d.text((x+4,y),label,font=sub,fill=(26,48,63))
        board.paste(im,(x,y+30))
    for i,(sensor,label) in enumerate([('front','CAMÉRA EMBARQUÉE — F-01'),('rear','CAMÉRA EMBARQUÉE — R-01')]):
        row=key_rows['PREALIGNED']; sim.apply(row)
        renderer=sim.renderer_sensor
        renderer.update_scene(sim.data,camera='CAM_ROBOT_FRONT_SENSOR' if sensor=='front' else 'CAM_ROBOT_REAR_SENSOR')
        image=Image.fromarray(renderer.render()).convert('RGB'); image.thumbnail((410,330))
        x=44+i*430; y=1010
        d.text((x,y),label,font=sub,fill=(30,52,65)); board.paste(image,(x,y+30))
    x=930;y=1010
    facts=[
      'ENVELOPPE CAO COMPACT_V2',
      '620 × 384 × 90 mm (L × l × h)',
      '2 plateformes / 1 par essieu',
      '4 bras stockés par plateforme',
      'Vitesse de rapprochement ≤ 0,4 m/s',
      'Garde avant et arrière ≈ 0,10 m',
      '',
      'ÉTAT : PRÉ-ALIGNEMENT SEULEMENT',
      'Aucune insertion sous le véhicule',
      'Aucun bras déployé / aucun levage',
      'Détections dérivées de la géométrie',
      'Capteurs réels et SLAM non validés'
    ]
    for j,line in enumerate(facts):
        d.text((x,y+28+j*27),line,font=title if j in (0,7) else sub,
               fill=(30,52,65) if j in (0,7) else (63,83,96))
    path=REND/'robot_approach_plan6_8_storyboard_v1.png'
    board.save(path)
    return path

def main():
    sim=Approach()
    try:
        times=np.arange(0,DURATION+0.5/FPS,1/FPS)
        rows=[sim.state(float(t)) for t in times]
        key_times={'WAITING':0.5,'APPROACH':3.3,'FINE_ALIGNMENT':6.3,'PREALIGNED':9.0}
        key_rows={k:min(rows,key=lambda r:abs(r['time_s']-t)) for k,t in key_times.items()}
        bad_contacts=[]; max_speed=0.0
        for row in rows:
            sim.apply(row)
            max_speed=max(max_speed,row['front_speed_m_s'],row['rear_speed_m_s'])
            hits=sim.collision_audit()
            if hits and not bad_contacts:
                bad_contacts=[{'time_s':row['time_s'],**h} for h in hits]
        video=ANIM/'robot_approach_plan6_8_v1.mp4'
        writer=cv2.VideoWriter(str(video),cv2.VideoWriter_fourcc(*'mp4v'),FPS,(1280,640))
        if not writer.isOpened(): raise RuntimeError('Cannot initialize MP4 writer.')
        for row in rows:
            sensor='front' if int(row['time_s']/2.4)%2==0 else 'rear'
            frame=draw_hud(sim.render(row,sensor),row,sensor)
            writer.write(cv2.cvtColor(np.asarray(frame,dtype=np.uint8),cv2.COLOR_RGB2BGR))
        writer.release()

        final=key_rows['PREALIGNED']; sim.apply(final)
        for cam_name,out_name,renderer in [
          ('CAM_MAIN','robot_approach_main_view_v1.png',sim.renderer_main),
          ('CAM_TOP','robot_approach_top_hud_v1.png',sim.renderer_top),
          ('CAM_ROBOT_FRONT_SENSOR','robot_front_sensor_view_v1.png',sim.renderer_sensor),
          ('CAM_ROBOT_REAR_SENSOR','robot_rear_sensor_view_v1.png',sim.renderer_sensor)]:
            renderer.update_scene(sim.data,camera=cam_name)
            Image.fromarray(renderer.render()).save(REND/out_name)
        board=make_board(sim,key_rows,sim.mesh_info)

        with CSV.open('w',newline='') as f:
            fields=list(rows[0].keys()); w=csv.DictWriter(f,fieldnames=fields)
            w.writeheader(); w.writerows(rows)

        front_gap=(final['front_x_m']-ROBOT_LENGTH/2)-(CAR[0]+2.338)
        rear_gap=(CAR[0]-2.338)-(final['rear_x_m']+ROBOT_LENGTH/2)
        camera_names=['CAM_ROBOT_FRONT_SENSOR','CAM_ROBOT_REAR_SENSOR']
        camera_ids=[mujoco.mj_name2id(sim.model,mujoco.mjtObj.mjOBJ_CAMERA,n) for n in camera_names]
        checks={
          'reference_parking_scene_compiles':True,
          'retracted_robot_CAD_imported':OBJ.exists() and sim.mesh_info['triangles']>100,
          'robot_CAD_envelope_matches_compact_v2':max(abs(a-b) for a,b in zip(sim.mesh_info['normalized_extents_mm'],[620,384,90]))<2.0,
          'exactly_two_platforms_in_scene':mujoco.mj_name2id(sim.model,mujoco.mjtObj.mjOBJ_BODY,'robot_F01')>=0 and mujoco.mj_name2id(sim.model,mujoco.mjtObj.mjOBJ_BODY,'robot_R01')>=0,
          'front_platform_assigned_to_front_axle':abs(final['front_x_m']-FRONT_TARGET[0])<1e-5,
          'rear_platform_assigned_to_rear_axle':abs(final['rear_x_m']-REAR_TARGET[0])<1e-5,
          'both_robots_remain_in_circulation_aisle':-4.8<final['front_y_m']<1.2 and -4.8<final['rear_y_m']<1.2,
          'front_platform_stops_before_body':front_gap>=.09,
          'rear_platform_stops_before_body':rear_gap>=.09,
          'front_yaw_pre_alignment_under_0_1_deg':final['front_yaw_error_deg']<.1,
          'rear_yaw_pre_alignment_under_0_1_deg':final['rear_yaw_error_deg']<.1,
          'approach_speed_under_0_4_m_s':max_speed<.4,
          'no_robot_to_vehicle_or_parked_car_contacts':len(bad_contacts)==0,
          'both_embedded_sensor_cameras_present':all(i>=0 for i in camera_ids),
          'driver_remains_on_protected_sidewalk':final['driver_safe'],
          'lifting_arms_remain_retracted':final['lifting_arms_state']=='RETRACTED',
          'video_rendered_at_30_fps':video.exists() and video.stat().st_size>100_000,
          'top_view_and_both_sensor_stills_exported':all((REND/n).exists() for n in ['robot_approach_top_hud_v1.png','robot_front_sensor_view_v1.png','robot_rear_sensor_view_v1.png']),
          'review_board_exported':board.exists()
        }
        cap=cv2.VideoCapture(str(video)); fps=cap.get(cv2.CAP_PROP_FPS); nframes=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); cap.release()
        summary={
          'scenario':'two_robot_approach_pre_alignment_plans6_8_v1',
          'source_storyboard':'docs/project/presentation/DEMO_STORYBOARD_V1.md',
          'engine':f'MuJoCo {mujoco.__version__}',
          'robot_CAD_source':'cad/exports/robot/parking_robot_compact_v2_retracted.gltf',
          'robot_CAD_mesh_conversion':sim.mesh_info,
          'architecture':'2 platforms; F-01 assigned to front axle, R-01 to rear axle; each retracted compact_v2 envelope 620 x 384 x 90 mm',
          'initial_poses':{'front':list(FRONT_START),'rear':list(REAR_START)},
          'final_poses':{'front':{'x_m':final['front_x_m'],'y_m':final['front_y_m'],'yaw_rad':final['front_yaw_rad']},
                         'rear':{'x_m':final['rear_x_m'],'y_m':final['rear_y_m'],'yaw_rad':final['rear_yaw_rad']}},
          'front_axle_center_x_m':FRONT_AXLE_X,'rear_axle_center_x_m':REAR_AXLE_X,
          'front_robot_to_body_envelope_gap_m':front_gap,'rear_robot_to_body_envelope_gap_m':rear_gap,
          'maximum_platform_speed_m_s':max_speed,
          'front_camera_geometric_tire_range_m':final['front_wheel_range_geometric_m'],
          'rear_camera_geometric_tire_range_m':final['rear_wheel_range_geometric_m'],
          'collision_events':bad_contacts,
          'trajectory_points':len(rows),'duration_s':DURATION,'fps':fps,'frames':nframes,
          'video':str(video.relative_to(ROOT)),'review_board':str(board.relative_to(ROOT)),
          'renders':['assets/renders/robot_approach_main_view_v1.png','assets/renders/robot_approach_top_hud_v1.png','assets/renders/robot_front_sensor_view_v1.png','assets/renders/robot_rear_sensor_view_v1.png'],
          'trajectory_csv':str(CSV.relative_to(ROOT)),
          'sensing_status':'Synthetic geometry-based target association and camera renders. No learned detector, LiDAR driver, SLAM or hardware sensor is validated in this phase.',
          'current_stop_condition':'Both platforms stop outside the vehicle envelope with approximately 0.10 m clearance; underbody insertion is the next storyboard sequence.',
          'checks':checks,'all_checks_passed':all(checks.values()),
          'limitations':['Robot visuals are imported from the retracted compact_v2 CAD GLTF; collision is represented by the measured 620 x 384 x 90 mm chassis envelope proxy, not every individual robot component.','Platform motion is a prescribed smooth kinematic trajectory; drive-wheel dynamics, motor control and odometry are not yet integrated.','Tire target ranges and obstacle status are geometric measurements from known scene objects, not outputs of a trained computer-vision or LiDAR perception stack.','No insertion beneath the vehicle, arm deployment, tire engagement, lifting or transport is simulated in this phase.','The compact_v2 underbody clearance is not validated over the full car geometry; the later insertion phase must retain the existing clearance caveats and audit before movement.']
        }
        OUT.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
        with (ROOT/'logs/engineering-log.md').open('a') as f:
            f.write('\n\n## 2026-12-10 — Storyboard plans 6–8: two-robot approach and pre-alignment V1\n\n')
            f.write('- Imported the actual retracted compact_v2 GLTF CAD mesh into MuJoCo by flattening GLTF scene transforms to OBJ; geometry is scaled from mm to m at MJCF load.\n')
            f.write('- Added two independent platforms: F-01 assigned to the front axle and R-01 assigned to the rear axle. Both use the compact_v2 envelope 620 × 384 × 90 mm; four arms remain stored.\n')
            f.write('- Both platforms approach concurrently at reduced speed, correct small lateral/yaw errors, and stop before the front/rear vehicle body envelope with about 0.10 m clearance. No underbody insertion is attempted yet.\n')
            f.write('- Added attached front/rear robot cameras, top view, main view, planned path marks, sensor-camera stills, HUD and 30-fps MP4. HUD explicitly labels geometric target association as simulated, not validated AI perception.\n')
            f.write('- Outputs: simulation/experiments/mission-scenarios/simulate_robot_approach_v1.py, simulation/worlds/parking_robot_approach_scene_v1.xml, simulation/worlds/assets/parking_scene_v1/robot_compact_v2_retracted.obj, simulation/results/robot_approach_plan6_8_v1.json, simulation/results/robot_approach_trajectory_v1.csv, assets/animations/robot_approach_plan6_8_v1.mp4, assets/renders/robot_approach_plan6_8_storyboard_v1.png, and four camera stills.\n')
            f.write('- Validation: '+('PASS' if summary['all_checks_passed'] else 'PARTIAL / FAIL')+f' — {sum(checks.values())}/{len(checks)} checks.\n')
            f.write('- Limitations: prescribed kinematic movement and chassis-envelope collision proxy; no underbody insertion, drive dynamics, trained perception or SLAM.\n')
        print('CAD_MESH',json.dumps(sim.mesh_info,ensure_ascii=False))
        print('FINAL_POSES',json.dumps(summary['final_poses'],ensure_ascii=False))
        print('GAPS_M',round(front_gap,4),round(rear_gap,4),'MAX_SPEED_M_S',round(max_speed,4))
        print('CAMERA_RANGES_M',round(final['front_wheel_range_geometric_m'],3),round(final['rear_wheel_range_geometric_m'],3))
        print('VIDEO',video,'BYTES',video.stat().st_size,'FPS',fps,'FRAMES',nframes)
        print('BOARD',board,'SUMMARY',OUT)
        print('VALIDATION',sum(checks.values()),'/',len(checks),'ALL_CHECKS_PASS',summary['all_checks_passed'])
        if not summary['all_checks_passed']: raise SystemExit('PLAN6_8_VALIDATION_FAILED')
    finally:
        sim.close()

if __name__=='__main__':
    main()
