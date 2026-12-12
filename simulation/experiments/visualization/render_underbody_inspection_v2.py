#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Visual-only cutaway inspection render for storyboard plans 9–11."""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import cv2, mujoco
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'simulation/models'))
import simulate_underbody_insertion_v1 as src
R=ROOT/'assets/renders'; A=ROOT/'assets/animations'
R.mkdir(parents=True,exist_ok=True); A.mkdir(parents=True,exist_ok=True)
FPS=30; DURATION=12.0; SIZE=(1920,1080)
BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
REG='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def F(path,size):
    try: return ImageFont.truetype(path,size)
    except: return ImageFont.load_default()
def rgba(m,i,c): m.geom_rgba[i]=c
def under_colour(n):
    if 'steering_rack' in n: return (.10,.40,.95,1)
    if 'subframe' in n or 'torsion_beam' in n: return (.48,.20,.16,1)
    if 'lower_arm' in n or 'stabilizer' in n: return (.98,.38,.06,1)
    if 'exhaust_pipe' in n: return (.68,.76,.82,.95)
    if 'muffler' in n or 'catalytic_converter' in n: return (.76,.52,.20,.55)
    if 'heat_shield' in n or 'under_cover' in n: return (.78,.72,.38,.12)
    return (.70,.72,.76,.9)
def overview_style(sim):
    m=sim.model
    for i in range(m.ngeom):
        n=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,i) or ''
        if n=='floor': rgba(m,i,(.1,.13,.17,0))
        elif n.startswith('underbody_'): rgba(m,i,under_colour(n))
        elif n.startswith('main_vehicle_'):
            if '_tire_' in n: rgba(m,i,(.055,.065,.08,.22))
            elif '_rim_' in n: rgba(m,i,(.6,.68,.75,.08))
            elif '_hub_' in n: rgba(m,i,(.8,.84,.88,.12))
            elif 'lower_shell' in n: rgba(m,i,(.15,.43,.78,.025))
            else: rgba(m,i,(.15,.43,.78,0))
        elif n.startswith(('robot_F01','robot_R01')):
            if '_cad_visual' in n or '_chassis_collision' in n: rgba(m,i,(.15,.25,.36,0))
            elif n.endswith('_main'): rgba(m,i,(1,.29,.035,1))
            elif n.endswith('_tel'): rgba(m,i,(.72,.82,.90,1))
            elif '_roller_' in n: rgba(m,i,(0,.83,.95,1))
            elif 'carriage_tie' in n: rgba(m,i,(1,.74,.06,1))
            elif 'frame_rail' in n or 'end_tie' in n: rgba(m,i,(.15,.29,.42,1))
            elif 'power_module' in n or 'motor_' in n: rgba(m,i,(.055,.075,.11,1))
        else: rgba(m,i,(.1,.1,.1,0))
def axle_style(sim,axle):
    m,d=sim.model,sim.data
    wx=src.CAR_X+(src.FRONT_AXLE if axle=='front' else src.REAR_AXLE)
    wy=src.CAR_Y-(src.FRONT_TRACK if axle=='front' else src.REAR_TRACK)/2
    robot='robot_F01' if axle=='front' else 'robot_R01'
    tire_suffix='1.36' if axle=='front' else '-1.36'
    for i in range(m.ngeom):
        n=mujoco.mj_id2name(m,mujoco.mjtObj.mjOBJ_GEOM,i) or ''
        if n=='floor': rgba(m,i,(.1,.13,.17,0))
        elif n.startswith('underbody_'):
            # Separate close-up: omit the surrounding suspension/exhaust proxies
            # so the selected wheel and its two robot arms are not occluded.
            rgba(m,i,(.4,.4,.4,0))
        elif n.startswith('main_vehicle_'):
            if '_tire_' in n:
                target=(n.startswith('main_vehicle_elantra_se_2025_tire_-1_') and
                        ((axle=='front' and n.endswith('_1.36')) or
                         (axle=='rear' and n.endswith('_-1.36'))))
                rgba(m,i,(.05,.07,.09,.055 if target else 0))
            elif '_rim_' in n or '_hub_' in n: rgba(m,i,(.7,.75,.8,.04))
            else: rgba(m,i,(.15,.43,.78,0))
        elif n.startswith(('robot_F01','robot_R01')):
            if not n.startswith(robot+'_'): rgba(m,i,(.1,.1,.1,0))
            elif '_cad_visual' in n or '_chassis_collision' in n: rgba(m,i,(.15,.25,.36,0))
            elif '_arm_' in n:
                near=(('_-1_1' in n or '_1_1' in n) if axle=='front' else ('_-1_-1' in n or '_1_-1' in n))
                if not near: rgba(m,i,(.1,.1,.1,0))
                elif n.endswith('_main'): rgba(m,i,(1,.25,.02,1))
                elif n.endswith('_tel'): rgba(m,i,(.66,.78,.90,1))
                elif '_roller_0' in n: rgba(m,i,(.08,.62,1,1))
                elif '_roller_1' in n: rgba(m,i,(0,.90,1,1))
                elif '_roller_2' in n: rgba(m,i,(.04,.76,.82,1))
                elif 'carriage_tie' in n: rgba(m,i,(1,.75,.02,1))
                else: rgba(m,i,(.32,.42,.52,1))
            elif 'frame_rail' in n or 'end_tie' in n: rgba(m,i,(.12,.27,.42,1))
            elif 'power_module' in n or 'motor_' in n: rgba(m,i,(.05,.08,.13,1))
            elif '_drive_wheel_' in n: rgba(m,i,(.05,.06,.08,1))
            else: rgba(m,i,(.1,.1,.1,0))
        else: rgba(m,i,(.1,.1,.1,0))
def cam(look,dist,az=90,el=-90):
    c=mujoco.MjvCamera(); mujoco.mjv_defaultCamera(c)
    c.lookat[:]=look; c.distance=dist; c.azimuth=az; c.elevation=el; c.orthographic=1
    return c
def shot(renderer,sim,c):
    renderer.update_scene(sim.data,camera=c)
    return Image.fromarray(renderer.render()).convert('RGB')
def caption(im,title,sub):
    d=ImageDraw.Draw(im,'RGBA'); d.rectangle((0,0,im.width,68),fill=(7,19,29,225))
    d.text((20,8),title,font=F(BOLD,23),fill=(250,252,253,255))
    d.text((20,39),sub,font=F(REG,15),fill=(187,213,226,255))
    return im
def main():
    sim=src.Sim()
    try:
        times=np.arange(0,DURATION+.5/FPS,1/FPS)
        rows=[sim.state(float(t)) for t in times]
        ov=mujoco.Renderer(sim.model,height=800,width=1120)
        fr=mujoco.Renderer(sim.model,height=400,width=760)
        rr=mujoco.Renderer(sim.model,height=400,width=760)
        video=A/'robot_underbody_insertion_cutaway_v2.mp4'
        writer=cv2.VideoWriter(str(video),cv2.VideoWriter_fourcc(*'mp4v'),FPS,SIZE)
        if not writer.isOpened(): raise RuntimeError('MP4 writer failed')
        keys={}
        for idx,row in enumerate(rows):
            sim.apply(row); contacts=sim.contacts()
            overview_style(sim)
            im0=caption(shot(ov,sim,cam([src.CAR_X,src.CAR_Y,.19],4.45)),'VUE COMPLÈTE DU DESSOUS','Coque translucide • sous-châssis • direction • échappement • deux plateformes')
            axle_style(sim,'front')
            im1=caption(shot(fr,sim,cam([src.CAR_X+src.FRONT_AXLE,src.CAR_Y-src.FRONT_TRACK/2,.17],1.25,90,-82)),'ZOOM ESSIEU AVANT DROIT','Pneu fantôme • bras du côté correspondant au robot avant')
            axle_style(sim,'rear')
            im2=caption(shot(rr,sim,cam([src.CAR_X+src.REAR_AXLE,src.CAR_Y-src.REAR_TRACK/2,.17],1.25,90,-82)),'ZOOM ESSIEU ARRIÈRE DROIT','Pneu fantôme • bras du côté correspondant au robot arrière')
            frame=Image.new('RGB',SIZE,(237,242,246))
            frame.paste(im0.resize((1120,880),Image.Resampling.LANCZOS),(0,0))
            frame.paste(im1.resize((760,440),Image.Resampling.LANCZOS),(1160,0))
            frame.paste(im2.resize((760,440),Image.Resampling.LANCZOS),(1160,460))
            d=ImageDraw.Draw(frame,'RGBA')
            d.rectangle((0,880,1920,1080),fill=(7,18,29,246))
            d.text((30,896),row['stage'],font=F(BOLD,27),fill=(248,250,252,255))
            d.text((30,949),f"AVANT G {len(contacts['front_left'])}/6   AVANT D {len(contacts['front_right'])}/6   ARRIÈRE G {len(contacts['rear_left'])}/6   ARRIÈRE D {len(contacts['rear_right'])}/6",font=F(BOLD,24),fill=(89,226,215,255))
            d.text((30,1003),'Mode inspection : la carrosserie et les pneus sont translucides uniquement pour mieux voir les mécanismes. Collision inchangée.',font=F(REG,18),fill=(194,211,223,255))
            d.rounded_rectangle((1490,930,1885,992),radius=12,fill=(39,113,91,255))
            d.text((1530,948),'VÉHICULE AU SOL',font=F(BOLD,22),fill=(255,255,255,255))
            writer.write(cv2.cvtColor(np.asarray(frame),cv2.COLOR_RGB2BGR))
            if idx==int(11.95*FPS):
                keys['overview']=im0.copy(); keys['front']=im1.copy(); keys['rear']=im2.copy()
        writer.release()

        # A side section complements the two top-down close-ups.
        sim.apply(rows[-1]); axle_style(sim,'front')
        side_renderer=mujoco.Renderer(sim.model,height=850,width=1200)
        side=caption(shot(side_renderer,sim,cam([src.CAR_X+src.FRONT_AXLE,src.CAR_Y-src.FRONT_TRACK/2,.17],1.30,90,-5)),
                     'COUPE LATÉRALE — PNEU AVANT','Vue d’inspection, pneu semi-transparent et rouleaux en cyan')
        side_renderer.close()
        keys['side']=side

        keys['overview'].save(R/'robot_underbody_cutaway_overview_v2.png')
        keys['front'].save(R/'robot_front_axle_mechanism_detail_v2.png')
        keys['rear'].save(R/'robot_rear_axle_mechanism_detail_v2.png')
        keys['side'].save(R/'robot_front_wheel_side_section_v2.png')

        board=Image.new('RGB',(1920,1450),(239,244,247)); d=ImageDraw.Draw(board)
        d.text((35,20),'INSPECTION TECHNIQUE — DESSOUS DU VÉHICULE',font=F(BOLD,36),fill=(24,42,56))
        d.text((38,72),'Coupe visuelle dédiée aux plans 9–11 • géométrie et contacts issus de la scène MuJoCo',font=F(REG,22),fill=(60,79,94))
        board.paste(keys['overview'].resize((1080,772),Image.Resampling.LANCZOS),(30,125))
        d.text((1160,130),'CODE COULEUR',font=F(BOLD,25),fill=(30,48,63))
        legend=[((.15,.29,.42),'Châssis robot / cadre'),((1,.29,.035),'Bras de support'),((.66,.78,.90),'Bras télescopique'),((0,.83,.95),'Rouleaux de prise'),((.48,.20,.16),'Sous-châssis véhicule'),((.10,.40,.95),'Direction'),((.68,.76,.82),'Échappement')]
        for j,(co,label) in enumerate(legend):
            y=178+j*34; d.rounded_rectangle((1162,y,1190,y+20),radius=4,fill=tuple(int(255*v) for v in co))
            d.text((1205,y-2),label,font=F(REG,19),fill=(37,54,68))
        board.paste(keys['front'].resize((850,448),Image.Resampling.LANCZOS),(30,920))
        board.paste(keys['rear'].resize((850,448),Image.Resampling.LANCZOS),(910,920))
        d.text((34,1380),'Les gros plans isolent chaque essieu : deux bras par roue et six rouleaux par pneu. Les éléments éloignés sont masqués visuellement pour ne pas cacher les contacts.',font=F(REG,18),fill=(46,66,81))
        board_path=R/'robot_underbody_inspection_board_v2.png'; board.save(board_path)

        counts=sim.contacts()
        results={
          'purpose':'visual_inspection_render_only',
          'source':'simulation/experiments/mission-scenarios/simulate_underbody_insertion_v1.py',
          'physics_geometry_changed':False,'render_fps':FPS,'duration_s':DURATION,
          'video':str(video.relative_to(ROOT)),'review_board':str(board_path.relative_to(ROOT)),
          'final_wheel_contacts':{k:len(v) for k,v in counts.items()},
          'outputs':['assets/renders/robot_underbody_cutaway_overview_v2.png','assets/renders/robot_front_axle_mechanism_detail_v2.png','assets/renders/robot_rear_axle_mechanism_detail_v2.png','assets/renders/robot_front_wheel_side_section_v2.png','assets/renders/robot_underbody_inspection_board_v2.png'],
          'validation':{
            'six_contacts_per_each_of_four_tires':all(len(v)>=6 for v in counts.values()),
            'overview_exported':(R/'robot_underbody_cutaway_overview_v2.png').exists(),
            'front_and_rear_closeups_exported':(R/'robot_front_axle_mechanism_detail_v2.png').exists() and (R/'robot_rear_axle_mechanism_detail_v2.png').exists(),
            'side_section_exported':(R/'robot_front_wheel_side_section_v2.png').exists(),
            'video_exported':video.exists() and video.stat().st_size>300000,
            'board_exported':board_path.exists()
          },
          'limitations':['Cutaway transparency is a rendering device, not a physical sensor view.','Underbody geometry is still the provisional model in the existing component report.','This is the same kinematic insertion/contact sequence; no lift or dynamic actuation is added.']
        }
        results['all_checks_passed']=all(results['validation'].values())
        summary=ROOT/'simulation/results/robot_underbody_inspection_v2.json'
        summary.write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
        with (ROOT/'logs/engineering-log.md').open('a') as f:
            f.write('\n\n## 2026-12-10 — Underbody inspection cutaway V2 (visual-only)\n\n')
            f.write('- Improved the plan 9–11 visuals: the earlier low-angle camera was too close and the opaque body/tyres hid the mechanisms.\n')
            f.write('- Added translucent vehicle shell/tyres, colour-coded underbody, orange support arms, silver telescopes and cyan rollers.\n')
            f.write('- Added a full underside overview, separate front/rear near-wheel close-ups, a side section and a new 30-fps multi-camera video.\n')
            f.write('- Only display alpha/colour and camera configuration are changed; collision geometry and all 24 roller/tire contact pairs remain unchanged.\n')
            f.write('- Outputs: simulation/experiments/visualization/render_underbody_inspection_v2.py, simulation/results/robot_underbody_inspection_v2.json, assets/animations/robot_underbody_insertion_cutaway_v2.mp4 and the five V2 renders.\n')
            f.write('- Validation: '+('PASS' if results['all_checks_passed'] else 'FAIL')+'; wheel contacts '+str({k:len(v) for k,v in counts.items()})+'.\n')
        print('CONTACTS',json.dumps({k:len(v) for k,v in counts.items()}))
        print('VIDEO',video,'BYTES',video.stat().st_size)
        print('BOARD',board_path)
        print('VALIDATION',results['validation'],'ALL',results['all_checks_passed'])
        if not results['all_checks_passed']: raise SystemExit('INSPECTION_V2_VALIDATION_FAILED')
        ov.close(); fr.close(); rr.close()
    finally:
        sim.close()
if __name__=='__main__': main()
