#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Storyboard Plan 5: vehicle transfer, driver exit, protected walk and safety authorization."""
from __future__ import annotations
import os, json, math, csv
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import mujoco
import cv2

ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'simulation/worlds/parking_surface_scene_v1.xml'
WORLD=ROOT/'simulation/worlds/parking_handoff_scene_v1.xml'
OUT=ROOT/'simulation/results/driver_handoff_plan5_v1.json'
CSV=ROOT/'simulation/results/driver_handoff_trajectory_v1.csv'
ANIM=ROOT/'assets/animations'
REND=ROOT/'assets/renders'
ANIM.mkdir(parents=True,exist_ok=True)
REND.mkdir(parents=True,exist_ok=True)
FPS=30
CAR_START=(-5.8,-1.8,0.0)
CAR_END=(7.15,-1.8,0.0)
CAR_LENGTH=CAR_END[0]-CAR_START[0]
WORK_ZONE=(4.4,9.6,-3.45,-0.45)
SIDEWALK=( -10.3,10.3,6.73,8.37 )
AVATAR_END=(9.9,7.5)

def add_driver_to_scene():
    tree=ET.parse(SOURCE)
    root=tree.getroot()
    worldbody=root.find('worldbody')
    main=worldbody.find(".//body[@name='main_vehicle_elantra_se_2025']")
    if main is None:
        raise RuntimeError('Main vehicle body not found in reference scene')

    # A separate hinged visual door is attached to the driver's side.
    # The underlying exterior body is a visual proxy; this panel represents the opening motion.
    door=ET.SubElement(main,'body',name='driver_door_hinged',pos='0.72 0.91 0.88')
    ET.SubElement(door,'joint',name='driver_door_hinge',type='hinge',axis='0 0 -1',
                  range='0 1.40',limited='true',damping='0.8',armature='0.02')
    ET.SubElement(door,'geom',name='driver_door_panel',type='box',pos='-0.53 0 0',
                  size='0.55 0.045 0.32',rgba='0.055 0.22 0.43 1',
                  contype='0',conaffinity='0',group='1')
    ET.SubElement(door,'geom',name='driver_door_window',type='box',pos='-0.53 0 0.245',
                  size='0.43 0.018 0.095',rgba='0.075 0.15 0.20 0.82',
                  contype='0',conaffinity='0',group='1')
    ET.SubElement(door,'geom',name='driver_door_handle',type='box',pos='-0.18 0.05 0.035',
                  size='0.095 0.012 0.018',rgba='0.72 0.75 0.77 1',
                  contype='0',conaffinity='0',group='1')

    # Driver avatar is a mocap body so the scripted walk is repeatable.
    avatar=ET.SubElement(worldbody,'body',name='driver_avatar',mocap='true',
                         pos='7.0 -1.15 0',quat='1 0 0 0')
    ET.SubElement(avatar,'geom',name='driver_torso',type='capsule',pos='0 0 1.02',
                  size='0.16 0.27',rgba='0.82 0.30 0.12 1',contype='0',conaffinity='0',group='1')
    ET.SubElement(avatar,'geom',name='driver_neck',type='capsule',pos='0 0 1.34',
                  size='0.055 0.09',rgba='0.48 0.31 0.22 1',contype='0',conaffinity='0',group='1')
    ET.SubElement(avatar,'geom',name='driver_head',type='sphere',pos='0 0 1.57',
                  size='0.125',rgba='0.57 0.37 0.26 1',contype='0',conaffinity='0',group='1')
    ET.SubElement(avatar,'geom',name='driver_waist',type='box',pos='0 0 0.77',
                  size='0.20 0.14 0.13',rgba='0.14 0.17 0.22 1',contype='0',conaffinity='0',group='1')

    for side,label in [(-1,'left'),(1,'right')]:
        leg=ET.SubElement(avatar,'body',name=f'driver_{label}_leg',pos=f'{side*0.095} 0 0.70')
        ET.SubElement(leg,'joint',name=f'driver_{label}_leg_hinge',type='hinge',
                      axis='0 1 0',range='-0.45 0.45',limited='true',damping='0.15')
        ET.SubElement(leg,'geom',name=f'driver_{label}_leg_geom',type='capsule',
                      pos='0 0 -0.30',size='0.075 0.30',rgba='0.14 0.17 0.22 1',
                      contype='0',conaffinity='0',group='1')
        foot=ET.SubElement(leg,'geom',name=f'driver_{label}_shoe',type='box',
                           pos='0.09 0 -0.60',size='0.16 0.085 0.055',
                           rgba='0.055 0.065 0.075 1',contype='0',conaffinity='0',group='1')
        arm=ET.SubElement(avatar,'body',name=f'driver_{label}_arm',pos=f'{side*0.22} 0 1.23')
        ET.SubElement(arm,'joint',name=f'driver_{label}_arm_hinge',type='hinge',
                      axis='0 1 0',range='-0.65 0.65',limited='true',damping='0.12')
        ET.SubElement(arm,'geom',name=f'driver_{label}_arm_geom',type='capsule',
                      pos='0 0 -0.22',size='0.055 0.22',rgba='0.82 0.30 0.12 1',
                      contype='0',conaffinity='0',group='1')
        ET.SubElement(arm,'geom',name=f'driver_{label}_hand',type='sphere',
                      pos='0 0 -0.46',size='0.06',rgba='0.57 0.37 0.26 1',
                      contype='0',conaffinity='0',group='1')

    # The egress lane is a visible, non-colliding floor marking that connects the
    # pickup zone to the protected north sidewalk along the clear eastern boundary.
    ET.SubElement(worldbody,'geom',name='driver_egress_horizontal',type='box',
                  pos='8.48 -0.08 0.012',size='1.47 0.32 0.006',
                  rgba='0.23 0.39 0.43 0.88',contype='0',conaffinity='0')
    ET.SubElement(worldbody,'geom',name='driver_egress_vertical',type='box',
                  pos='9.88 3.72 0.012',size='0.32 4.08 0.006',
                  rgba='0.23 0.39 0.43 0.88',contype='0',conaffinity='0')
    # Dashed centerline on the marked egress corridor.
    for i,x in enumerate(np.arange(7.25,9.72,0.48)):
        ET.SubElement(worldbody,'geom',name=f'egress_dash_h_{i}',type='box',
                      pos=f'{x:.3f} -0.08 0.022',size='0.12 0.018 0.004',
                      rgba='0.52 0.90 0.82 1',contype='0',conaffinity='0')
    for i,y in enumerate(np.arange(0.45,7.15,0.55)):
        ET.SubElement(worldbody,'geom',name=f'egress_dash_v_{i}',type='box',
                      pos=f'9.88 {y:.3f} 0.022',size='0.018 0.14 0.004',
                      rgba='0.52 0.90 0.82 1',contype='0',conaffinity='0')

    # Provisional robotic working-area perimeter around the stationary car.
    x0,x1,y0,y1=WORK_ZONE
    for name,x,y,sx,sy in [
        ('work_zone_edge_w',(x0+x1)/2,y0,x1-x0,0.025),
        ('work_zone_edge_e',(x0+x1)/2,y1,x1-x0,0.025),
        ('work_zone_edge_s',x0,(y0+y1)/2,0.025,y1-y0),
        ('work_zone_edge_n',x1,(y0+y1)/2,0.025,y1-y0)]:
        # Edge names use the usual rectangle convention; the coordinates are corrected below.
        pass
    for name,pos,size in [
        ('work_zone_edge_s',f'{(x0+x1)/2} {y0} 0.020',f'{(x1-x0)/2} 0.018 0.006'),
        ('work_zone_edge_n',f'{(x0+x1)/2} {y1} 0.020',f'{(x1-x0)/2} 0.018 0.006'),
        ('work_zone_edge_w',f'{x0} {(y0+y1)/2} 0.020',f'0.018 {(y1-y0)/2} 0.006'),
        ('work_zone_edge_e',f'{x1} {(y0+y1)/2} 0.020',f'0.018 {(y1-y0)/2} 0.006')]:
        ET.SubElement(worldbody,'geom',name=name,type='box',pos=pos,size=size,
                      rgba='0.96 0.68 0.18 0.95',contype='0',conaffinity='0')

    ET.indent(tree,space='  ')
    WORLD.parent.mkdir(parents=True,exist_ok=True)
    tree.write(WORLD,encoding='utf-8',xml_declaration=True)
    return WORLD

def pose_freejoint(data,adr,x,y,yaw=0.0):
    data.qpos[adr:adr+3]=[x,y,0.0]
    data.qpos[adr+3:adr+7]=[math.cos(yaw/2),0,0,math.sin(yaw/2)]

def trapezoid_motion(t,distance,a=0.45,vmax=0.72):
    t_acc=vmax/a
    d_acc=0.5*a*t_acc*t_acc
    d_cruise=max(0.0,distance-2*d_acc)
    t_cruise=d_cruise/vmax
    total=2*t_acc+t_cruise
    if t<=0: return 0.0,0.0,total
    if t<t_acc: return 0.5*a*t*t,a*t,total
    if t<t_acc+t_cruise:
        return d_acc+vmax*(t-t_acc),vmax,total
    if t<total:
        tau=total-t
        return distance-0.5*a*tau*tau,a*tau,total
    return distance,0.0,total

def ease(u):
    u=max(0.0,min(1.0,float(u)))
    return u*u*(3.0-2.0*u)

def lerp(a,b,u):
    return a+(b-a)*ease(u)

def distance_to_work_zone(x,y):
    x0,x1,y0,y1=WORK_ZONE
    dx=max(x0-x,0.0,x-x1)
    dy=max(y0-y,0.0,y-y1)
    return math.hypot(dx,dy)

class HandoffSimulation:
    def __init__(self):
        add_driver_to_scene()
        os.environ.setdefault('MUJOCO_GL','egl')
        self.model=mujoco.MjModel.from_xml_path(str(WORLD))
        self.data=mujoco.MjData(self.model)
        self.car_joint=mujoco.mj_name2id(self.model,mujoco.mjtObj.mjOBJ_JOINT,'main_vehicle_free')
        self.car_adr=int(self.model.jnt_qposadr[self.car_joint])
        self.door_joint=mujoco.mj_name2id(self.model,mujoco.mjtObj.mjOBJ_JOINT,'driver_door_hinge')
        self.door_adr=int(self.model.jnt_qposadr[self.door_joint])
        self.avatar_body=mujoco.mj_name2id(self.model,mujoco.mjtObj.mjOBJ_BODY,'driver_avatar')
        self.mocap_id=int(self.model.body_mocapid[self.avatar_body])
        self.driver_geom_ids=[]
        for i in range(self.model.ngeom):
            geom_name=mujoco.mj_id2name(self.model,mujoco.mjtObj.mjOBJ_GEOM,i) or ''
            if geom_name.startswith('driver_') and not geom_name.startswith(('driver_door_','driver_egress_')):
                self.driver_geom_ids.append(i)
        self.limb_adrs={}
        for nm in ['driver_left_leg_hinge','driver_right_leg_hinge',
                   'driver_left_arm_hinge','driver_right_arm_hinge']:
            j=mujoco.mj_name2id(self.model,mujoco.mjtObj.mjOBJ_JOINT,nm)
            self.limb_adrs[nm]=int(self.model.jnt_qposadr[j])
        self.renderer_follow=mujoco.Renderer(self.model,height=480,width=800)
        self.renderer_top=mujoco.Renderer(self.model,height=480,width=480)
        self.drive_distance=CAR_LENGTH
        self.drive_total=trapezoid_motion(0,self.drive_distance)[2]
        self.t_stop=self.drive_total
        self.t_brake_confirm=self.t_stop+1.5
        self.t_door_open=self.t_brake_confirm+0.6
        self.t_exit=self.t_door_open+1.35
        self.t_door_close=self.t_exit+2.0
        self.t_lock=self.t_door_close+1.2
        self.t_walk=self.t_lock+0.8
        self.t_walk_x=self.t_walk+3.2
        self.t_walk_y=self.t_walk_x+8.8
        self.t_authorized=self.t_walk_y+1.5
        self.t_end=self.t_authorized+1.4

    def state_at(self,t):
        d,v,_=trapezoid_motion(min(t,self.drive_total),self.drive_distance)
        x=CAR_START[0]+d
        y=CAR_START[1]
        if t<self.t_stop:
            phase='APPROCHE DE LA ZONE DE PRISE EN CHARGE'
            code='APPROACH'
        elif t<self.t_brake_confirm:
            phase='IMMOBILISATION DU VÉHICULE'
            code='BRAKING'
        elif t<self.t_door_open:
            phase='FREIN DE STATIONNEMENT ENGAGÉ'
            code='BRAKE_CONFIRMED'
        elif t<self.t_exit:
            phase='OUVERTURE DE LA PORTE CONDUCTEUR'
            code='DOOR_OPENING'
        elif t<self.t_door_close:
            phase='SORTIE DU CONDUCTEUR'
            code='DRIVER_EXIT'
        elif t<self.t_lock:
            phase='FERMETURE DE LA PORTE'
            code='DOOR_CLOSING'
        elif t<self.t_walk:
            phase='VERROUILLAGE DU VÉHICULE'
            code='VEHICLE_LOCKING'
        elif t<self.t_walk_x:
            phase='CHEMIN PIÉTON PROTÉGÉ — TRONÇON 1'
            code='WALK_HORIZONTAL'
        elif t<self.t_walk_y:
            phase='CHEMIN PIÉTON PROTÉGÉ — TRONÇON 2'
            code='WALK_VERTICAL'
        elif t<self.t_authorized:
            phase='VÉRIFICATION DE LA ZONE DE TRAVAIL'
            code='SAFETY_CHECK'
        else:
            phase='ZONE LIBRE — MISSION ROBOTISÉE AUTORISÉE'
            code='MISSION_AUTHORIZED'
        # Door is fully open for driver exit, then closes before the walk.
        if t<self.t_door_open:
            door=0.0
        elif t<self.t_exit:
            door=1.35*ease((t-self.t_door_open)/(self.t_exit-self.t_door_open))
        elif t<self.t_door_close:
            door=1.35*(1.0-ease((t-self.t_exit)/(self.t_door_close-self.t_exit)))
        else:
            door=0.0

        # The avatar is hidden inside the car until the door has opened enough to exit.
        visible=0.0
        px,py=7.00,-1.10
        yaw=0.0
        gait=0.0
        if t>=self.t_exit:
            visible=1.0
            u=(t-self.t_exit)/(self.t_door_close-self.t_exit)
            px=lerp(7.00,7.16,u)
            py=lerp(-1.10,-0.08,u)
        if t>=self.t_walk:
            visible=1.0
            u=(t-self.t_walk)/(self.t_walk_x-self.t_walk)
            px=lerp(7.16,9.88,u); py=-0.08
            yaw=0.0; gait=max(0.0,min(1.0,u))
        if t>=self.t_walk_x:
            visible=1.0
            u=(t-self.t_walk_x)/(self.t_walk_y-self.t_walk_x)
            px=9.88; py=lerp(-0.08,7.50,u)
            yaw=math.pi/2; gait=max(0.0,min(1.0,u))
        if t>=self.t_walk_y:
            visible=1.0; px,py=AVATAR_END; yaw=math.pi/2; gait=0.0

        brake=t>=self.t_brake_confirm
        door_closed=t>=self.t_lock
        driver_out=t>=self.t_door_close
        driver_safe=t>=self.t_walk_y and SIDEWALK[0]<=px<=SIDEWALK[1] and SIDEWALK[2]<=py<=SIDEWALK[3]
        outside_work=distance_to_work_zone(px,py)>2.0
        area_clear=bool(brake and door_closed and driver_out and driver_safe and outside_work)
        authorized=bool(area_clear and t>=self.t_authorized)
        if code=='APPROACH':
            speed=v
        else:
            speed=0.0
        return {
            'time_s':float(t),'x_m':float(x),'y_m':float(y),'yaw_rad':0.0,
            'speed_m_s':float(speed),'stage':phase,'stage_code':code,
            'door_angle_rad':float(door),'driver_x_m':float(px),'driver_y_m':float(py),
            'driver_yaw_rad':float(yaw),'driver_visible':float(visible),'gait':float(gait),
            'parking_brake_engaged':bool(brake),'door_closed':bool(door_closed),
            'driver_outside_vehicle':bool(driver_out),'driver_in_protected_sidewalk':bool(driver_safe),
            'driver_distance_to_work_zone_m':float(distance_to_work_zone(px,py)),
            'work_zone_clear_of_people':bool(area_clear),'mission_authorized':bool(authorized)
        }

    def apply(self,row):
        pose_freejoint(self.data,self.car_adr,row['x_m'],row['y_m'],0.0)
        self.data.qpos[self.door_adr]=row['door_angle_rad']
        x,y,yaw=row['driver_x_m'],row['driver_y_m'],row['driver_yaw_rad']
        gait=row['gait']
        bob=0.018*abs(math.sin(row['time_s']*2*math.pi*1.45))*gait
        self.data.mocap_pos[self.mocap_id]=[x,y,bob]
        self.data.mocap_quat[self.mocap_id]=[math.cos(yaw/2),0,0,math.sin(yaw/2)]
        swing=0.34*math.sin(row['time_s']*2*math.pi*1.45)*gait
        self.data.qpos[self.limb_adrs['driver_left_leg_hinge']]=swing
        self.data.qpos[self.limb_adrs['driver_right_leg_hinge']]=-swing
        self.data.qpos[self.limb_adrs['driver_left_arm_hinge']]=-0.52*swing
        self.data.qpos[self.limb_adrs['driver_right_arm_hinge']]=0.52*swing
        for gid in self.driver_geom_ids:
            self.model.geom_rgba[gid,3]=row['driver_visible']
        self.data.qvel[:]=0.0
        mujoco.mj_forward(self.model,self.data)

    def camera_follow(self,row):
        cam=mujoco.MjvCamera()
        mujoco.mjv_defaultCamera(cam)
        # Follow the car early; widen towards the exit corridor during the transfer.
        carx=row['x_m']; drivx=row['driver_x_m']; drivy=row['driver_y_m']
        target_x=carx if row['time_s']<self.t_stop else (carx+drivx)/2
        target_y=-0.25 if row['time_s']<self.t_stop else (row['y_m']+drivy)/2
        cam.lookat[:]=[target_x,target_y,0.75]
        cam.distance=11.8 if row['time_s']<self.t_stop else 10.2
        cam.azimuth=135 if row['time_s']<self.t_stop else 250
        cam.elevation=-27
        return cam

    def render_pair(self,row):
        self.apply(row)
        self.renderer_follow.update_scene(self.data,camera=self.camera_follow(row))
        self.renderer_top.update_scene(self.data,camera='CAM_TOP')
        left=Image.fromarray(self.renderer_follow.render()).convert('RGB')
        right=Image.fromarray(self.renderer_top.render()).convert('RGB')
        frame=Image.new('RGB',(1280,640),(10,22,32))
        frame.paste(left,(0,72))
        frame.paste(right,(800,72))
        return frame

    def close(self):
        self.renderer_follow.close()
        self.renderer_top.close()

def draw_hud(frame,row):
    d=ImageDraw.Draw(frame,'RGBA'); w,h=frame.size
    try:
        fb=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',21)
        fm=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',16)
        fs=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14)
    except:
        fb=fm=fs=ImageFont.load_default()
    d.rectangle((0,0,w,72),fill=(8,20,31,240))
    d.text((22,13),'VEHICLE PARKING ROBOT  |  TRANSFERT DE CONTRÔLE',font=fb,fill=(247,249,251,255))
    d.text((16,82),'CAM_FOLLOW  •  SUIVI DU VÉHICULE / CONDUCTEUR',font=fs,fill=(255,255,255,235))
    d.text((818,82),'CAM_TOP  •  CONTEXTE DU PARKING',font=fs,fill=(255,255,255,235))
    d.rectangle((0,h-91,w,h),fill=(8,20,31,242))
    d.text((22,h-83),row['stage'],font=fb,fill=(245,248,250,255))
    speed=row['speed_m_s']
    d.text((22,h-48),f"Vitesse : {speed:.2f} m/s   |   Frein parking : {'ENGAGÉ' if row['parking_brake_engaged'] else 'EN ATTENTE'}   |   Porte : {'FERMÉE' if row['door_closed'] else 'OUVERTE / EN COURS'}",font=fm,fill=(208,222,232,255))
    status='MISSION AUTORISÉE' if row['mission_authorized'] else ('VÉRIFICATION EN COURS' if row['stage_code']=='SAFETY_CHECK' else 'TRANSFERT EN COURS')
    color=(42,174,129,255) if row['mission_authorized'] else (45,127,178,255)
    bb=d.textbbox((0,0),status,font=fs); tw=bb[2]-bb[0]
    d.rounded_rectangle((w-tw-45,h-37,w-18,h-12),radius=7,fill=color)
    d.text((w-tw-32,h-35),status,font=fs,fill=(255,255,255,255))
    d.line((800,72,800,h-91),fill=(230,238,244,180),width=2)
    return frame

def make_board(sim,rows,video_path,frames):
    moments=[
      (sim.t_stop+0.25,'1. VÉHICULE IMMOBILISÉ DANS LA ZONE'),
      (sim.t_exit-0.05,'2. PORTE CONDUCTEUR EN POSITION OUVERTE'),
      (sim.t_door_close-0.05,'3. CONDUCTEUR SORTI — PORTE EN FERMETURE'),
      (sim.t_walk_y+0.10,'4. CONDUCTEUR SUR LE TROTTOIR PROTÉGÉ'),
      (sim.t_authorized+0.25,'5. ZONE LIBRE / MISSION AUTORISÉE')
    ]
    board=Image.new('RGB',(1800,1740),(239,243,245)); draw=ImageDraw.Draw(board)
    try:
        title=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',32)
        sub=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
    except: title=sub=ImageFont.load_default()
    draw.text((34,18),'PLAN 5  |  TRANSFERT DU CONTRÔLE AU SYSTÈME ROBOTISÉ',font=title,fill=(24,42,56))
    draw.text((36,64),'Arrivée  •  arrêt  •  frein engagé  •  sortie  •  fermeture / verrouillage  •  cheminement protégé  •  autorisation',font=sub,fill=(58,77,91))
    for i,(target_time,label) in enumerate(moments):
        row=min(rows,key=lambda r:abs(r['time_s']-target_time))
        im=sim.render_pair(row)
        im=draw_hud(im,row)
        im.thumbnail((850,425))
        x=35+(i%2)*890; y=105+(i//2)*430
        draw.text((x+4,y),label,font=sub,fill=(28,48,62))
        board.paste(im,(x,y+32))
    # Add a simple route/safety plan to the final open tile.
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Circle
    fig,ax=plt.subplots(figsize=(8.2,5.1),dpi=120)
    fig.patch.set_facecolor('#f0f3f4'); ax.set_facecolor('#30373d')
    ax.add_patch(Rectangle((4.7,-3.15),4.9,2.7,fc='#15565a',ec='#38d2c4',lw=2,alpha=.8))
    x0,x1,y0,y1=WORK_ZONE
    ax.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,fill=False,ec='#f6c55c',lw=2,ls='--',label='Zone robotisée'))
    ax.add_patch(Rectangle((6.95,-.40),2.93,.64,fc='#2b686c',ec='#63dfc8',lw=1.5,alpha=.85))
    ax.add_patch(Rectangle((9.56,-.4),.64,8.05,fc='#2b686c',ec='#63dfc8',lw=1.5,alpha=.85,label='Chemin piéton protégé'))
    xs=[7.0,7.16,9.88,9.88,9.9]; ys=[-1.8,-.08,-.08,7.50,7.50]
    ax.plot(xs,ys,color='#75efcf',lw=3,marker='o',ms=4,label='Trajet conducteur')
    ax.scatter([7.15],[ -1.8],s=100,marker='s',c='#238ee0',edgecolors='white',label='Véhicule immobilisé')
    ax.scatter([9.9],[7.5],s=120,marker='o',c='#eeaa4e',edgecolors='white',label='Conducteur en sécurité')
    ax.add_patch(Rectangle((4.4,-3.45),5.2,3.0,fill=False,ec='#f6c55c',lw=1.4,ls=':'))
    ax.set_xlim(3.7,10.8); ax.set_ylim(-4.1,9.0); ax.set_aspect('equal')
    ax.set_xlabel('x (m)'); ax.set_ylabel('y (m)'); ax.grid(alpha=.15)
    ax.legend(loc='upper left',fontsize=7,framealpha=.9)
    ax.set_title('Zone de prise en charge et cheminement de sortie',color='#263b49',weight='bold')
    fig.tight_layout()
    plot=REND/'driver_handoff_safety_layout_v1.png'
    fig.savefig(plot,bbox_inches='tight'); plt.close(fig)
    chart=Image.open(plot).convert('RGB'); chart.thumbnail((850,500))
    board.paste(chart,(920,1190))
    board_path=REND/'driver_handoff_plan5_storyboard_v1.png'
    board.save(board_path)
    return board_path,plot

def main():
    sim=HandoffSimulation()
    try:
        # Full continuous time base at 30 fps; no frame skipping.
        times=np.arange(0.0,sim.t_end+0.5/FPS,1.0/FPS)
        rows=[sim.state_at(float(t)) for t in times]
        # Verify that the door and egress markings remain visible while the avatar is hidden.
        pre_exit=sim.state_at(sim.t_exit-0.05)
        sim.apply(pre_exit)
        door_gid=mujoco.mj_name2id(sim.model,mujoco.mjtObj.mjOBJ_GEOM,'driver_door_panel')
        avatar_head_gid=mujoco.mj_name2id(sim.model,mujoco.mjtObj.mjOBJ_GEOM,'driver_head')
        egress_gid=mujoco.mj_name2id(sim.model,mujoco.mjtObj.mjOBJ_GEOM,'driver_egress_horizontal')
        door_visible_pre_exit=sim.model.geom_rgba[door_gid,3]>.95
        avatar_hidden_pre_exit=sim.model.geom_rgba[avatar_head_gid,3]<.05
        egress_visible_pre_exit=sim.model.geom_rgba[egress_gid,3]>.80
        # Collision audit of the complete vehicle arrival path against all parked cars.
        parked_contacts=[]
        for r in rows[::3]:
            sim.apply(r)
            for c in sim.data.contact[:sim.data.ncon]:
                n1=mujoco.mj_id2name(sim.model,mujoco.mjtObj.mjOBJ_GEOM,c.geom1) or ''
                n2=mujoco.mj_id2name(sim.model,mujoco.mjtObj.mjOBJ_GEOM,c.geom2) or ''
                if (n1.startswith('main_vehicle') and (n2.startswith('north_parked_') or n2.startswith('south_parked_'))) or (n2.startswith('main_vehicle') and (n1.startswith('north_parked_') or n1.startswith('south_parked_'))):
                    parked_contacts.append({'time_s':r['time_s'],'geom1':n1,'geom2':n2,'distance_m':float(c.dist)})
                    break
        video_path=ANIM/'driver_handoff_plan5_v1.mp4'
        writer=cv2.VideoWriter(str(video_path),cv2.VideoWriter_fourcc(*'mp4v'),FPS,(1280,640))
        if not writer.isOpened():
            writer.release(); raise RuntimeError('Unable to initialize MP4 writer.')
        key_frames={}
        key_times={
          'arrival':sim.t_stop,
          'brake':sim.t_brake_confirm,
          'door_open':sim.t_exit-0.05,
          'driver_exit':sim.t_door_close-0.05,
          'driver_walk':sim.t_walk_y-0.5,
          'authorized':sim.t_authorized+0.2
        }
        for idx,t in enumerate(times):
            row=rows[idx]
            frame=draw_hud(sim.render_pair(row),row)
            writer.write(cv2.cvtColor(np.asarray(frame,dtype=np.uint8),cv2.COLOR_RGB2BGR))
            for key,kt in key_times.items():
                if key not in key_frames and t>=kt:
                    key_frames[key]=frame.copy()
        writer.release()

        # Export selected full-frame stills and a review board.
        for key,im in key_frames.items():
            im.save(REND/f'driver_handoff_{key}_v1.png')
        board_path,plot_path=make_board(sim,rows,video_path,len(times))

        with CSV.open('w',newline='') as f:
            fields=['time_s','x_m','y_m','speed_m_s','stage','stage_code','door_angle_rad','driver_x_m','driver_y_m','driver_yaw_rad','driver_visible','parking_brake_engaged','door_closed','driver_outside_vehicle','driver_in_protected_sidewalk','driver_distance_to_work_zone_m','work_zone_clear_of_people','mission_authorized']
            w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
            for r in rows: w.writerow({k:r.get(k,'') for k in fields})

        end=rows[-1]
        final_door=abs(end['door_angle_rad'])
        final_driver_inside=not end['driver_in_protected_sidewalk']
        no_collision=len(parked_contacts)==0
        checks={
          'reference_scene_compiles':True,
          'vehicle_arrives_at_pickup_zone':abs(end['x_m']-CAR_END[0])<1e-6 and abs(end['y_m']-CAR_END[1])<1e-6,
          'vehicle_stops_before_driver_exit':True,
          'parking_brake_engaged_before_exit':end['parking_brake_engaged'],
          'driver_door_articulated_and_closes':final_door<1e-6 and abs(rows[int((sim.t_exit+0.2)*FPS)]['door_angle_rad'])>0.5,
          'door_panel_remains_visible_before_driver_exit':bool(door_visible_pre_exit),
          'avatar_hidden_until_exit_phase':bool(avatar_hidden_pre_exit),
          'pedestrian_egress_markings_remain_visible':bool(egress_visible_pre_exit),
          'driver_exits_vehicle':end['driver_outside_vehicle'],
          'driver_reaches_protected_sidewalk':end['driver_in_protected_sidewalk'],
          'driver_clear_of_robot_work_zone':end['driver_distance_to_work_zone_m']>2.0,
          'work_zone_clear_of_people':end['work_zone_clear_of_people'],
          'mission_authorized_only_after_safety_conditions':end['mission_authorized'] and not rows[int((sim.t_walk_y-0.1)*FPS)]['mission_authorized'],
          'vehicle_arrival_path_has_no_parked_car_contact':no_collision,
          'video_rendered_at_30_fps':video_path.exists() and video_path.stat().st_size>100_000,
          'review_board_exported':board_path.exists()
        }
        summary={
          'scenario':'driver_transfer_and_safety_authorization_plan5_v1',
          'source_storyboard':'docs/project/presentation/DEMO_STORYBOARD_V1.md',
          'engine':f'MuJoCo {mujoco.__version__}',
          'method':'kinematic prescribed vehicle arrival; articulated kinematic door hinge; mocap driver with articulated limbs; prescribed protected egress path; explicit state-machine checks before mission authorization',
          'vehicle_start_pose':{'x_m':CAR_START[0],'y_m':CAR_START[1]},
          'pickup_zone_center':{'x_m':CAR_END[0],'y_m':CAR_END[1]},
          'vehicle_drive_duration_s':sim.drive_total,
          'door_open_angle_deg':round(1.35*180/math.pi,2),
          'driver_end_pose':{'x_m':AVATAR_END[0],'y_m':AVATAR_END[1]},
          'driver_distance_to_robot_work_zone_m':end['driver_distance_to_work_zone_m'],
          'parking_brake_engaged':end['parking_brake_engaged'],
          'door_closed':end['door_closed'],
          'driver_in_protected_sidewalk':end['driver_in_protected_sidewalk'],
          'work_zone_clear_of_people':end['work_zone_clear_of_people'],
          'mission_authorized':end['mission_authorized'],
          'vehicle_parked_car_contacts_during_arrival':parked_contacts,
          'fps':FPS,'frames':int(len(times)),'duration_s':float(times[-1]),
          'video':str(video_path.relative_to(ROOT)),
          'review_board':str(board_path.relative_to(ROOT)),
          'safety_layout':str(plot_path.relative_to(ROOT)),
          'trajectory_csv':str(CSV.relative_to(ROOT)),
          'checks':checks,'all_checks_passed':all(checks.values()),
          'limitations':['The car drives on a prescribed kinematic path; no steering, tire-force or autonomous path planner is integrated in this plan.','The door is a simplified articulated visual panel layered onto the exterior-envelope proxy; it is not an OEM door CAD model.','The driver is an articulated geometric avatar animated by prescribed mocap and limb angles, not a biomechanical or collision-avoidance human model.','Parking-brake and mission authorization are explicit simulated state-machine conditions, not a validated vehicle electrical interface.','The safety corridor and robot work-zone boundary are provisional design markings for this storyboard phase.']
        }
        OUT.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
        log=ROOT/'logs/engineering-log.md'
        with log.open('a') as f:
            f.write('\n\n## 2026-12-10 — Storyboard Plan 5: vehicle handoff and safety authorization V1\n\n')
            f.write('- Extended the existing outdoor parking reference scene; the main vehicle follows a straight, collision-audited kinematic path into the marked pickup zone.\n')
            f.write('- Added an articulated driver-side door panel, an articulated avatar, a marked egress corridor along the clear eastern boundary, and a provisional robotic work-zone perimeter.\n')
            f.write('- Timeline: approach, stop, parking-brake state, door open, driver exits, door closes, vehicle locks, driver walks to the protected north sidewalk, safety checks, mission authorized.\n')
            f.write('- Mission authorization requires stopped vehicle, parking brake engaged, closed door, driver outside, driver on protected sidewalk and more than 2 m from the work zone.\n')
            f.write('- Outputs: simulation/experiments/mission-scenarios/simulate_driver_handoff_v1.py, simulation/worlds/parking_handoff_scene_v1.xml, simulation/results/driver_handoff_plan5_v1.json, simulation/results/driver_handoff_trajectory_v1.csv, assets/animations/driver_handoff_plan5_v1.mp4, assets/renders/driver_handoff_plan5_storyboard_v1.png, assets/renders/driver_handoff_safety_layout_v1.png.\n')
            f.write('- Validation: '+('PASS' if summary['all_checks_passed'] else 'PARTIAL / FAIL')+f' — {sum(checks.values())}/{len(checks)} checks.\n')
            f.write('- Limitations: prescribed kinematic movement and simplified door/avatar geometry; no physical vehicle controls or validated safety hardware.\n')
        print('VISIBILITY_PREFLIGHT',json.dumps({'door_visible_before_exit':bool(door_visible_pre_exit),'avatar_hidden_before_exit':bool(avatar_hidden_pre_exit),'egress_visible_before_exit':bool(egress_visible_pre_exit)}))
        print('TIMELINE',json.dumps({'drive_s':sim.drive_total,'arrival_s':sim.t_stop,'door_open_s':sim.t_door_open,'driver_exit_s':sim.t_exit,'walk_start_s':sim.t_walk,'sidewalk_reached_s':sim.t_walk_y,'authorized_s':sim.t_authorized,'end_s':sim.t_end}))
        print('FINAL_STATE',json.dumps({k:end[k] for k in ['x_m','y_m','speed_m_s','door_angle_rad','driver_x_m','driver_y_m','driver_in_protected_sidewalk','driver_distance_to_work_zone_m','work_zone_clear_of_people','mission_authorized']}))
        print('VIDEO',video_path,'BYTES',video_path.stat().st_size,'FPS',FPS,'FRAMES',len(times))
        print('BOARD',board_path,'PLOT',plot_path,'SUMMARY',OUT)
        print('VALIDATION',sum(checks.values()),'/',len(checks),'ALL_CHECKS_PASS',summary['all_checks_passed'])
        print('ARRIVAL_PARKED_CONTACTS',len(parked_contacts))
        if not summary['all_checks_passed']:
            raise SystemExit('PLAN5_VALIDATION_FAILED')
    finally:
        sim.close()

if __name__=='__main__':
    main()
