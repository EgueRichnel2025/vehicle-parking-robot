import bpy, os, json, math, re, csv
from pathlib import Path
from mathutils import Vector, Matrix

ROOT=Path('/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
BODY_BLEND=ROOT/'cad/vehicle/blender/elantra_se_2025_body_reference_v1.blend'
ROBOT_GLTF=ROOT/'cad/exports/robot/parking_robot_compact_v2_retracted.gltf'
UNDERBODY_JSON=ROOT/'cad/reports/robot/underbody_component_collision_report_v1_1.json'
RESULTS=ROOT/'simulation/results'
EXPERIMENTS=ROOT/'simulation/experiments/integration'
ASSEMBLY=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
RENDER=ROOT/'assets/renders/elantra_se_2025_compact_v2_arm_sweep_v1'
for p in [RESULTS,EXPERIMENTS,ASSEMBLY,RENDER]: p.mkdir(parents=True,exist_ok=True)
SCRIPT_PATH=EXPERIMENTS/'simulate_compact_v2_arm_deployment_sweep_v1.py'
gif_path=RENDER/'compact_v2_arm_deployment_retraction_preview.gif'
sheet_path=RENDER/'compact_v2_arm_sweep_contact_sheet.png'
if not SCRIPT_PATH.exists():
    # The executed copy is /tmp; this file is saved below from the script text in a separate operation.
    pass

# Vehicle frame: front=-X, lateral=Y, vertical=Z. All dimensions mm in the sweep engine.
AXLES=[('front',-1360.0,1593.0),('rear',1360.0,1603.0)]
PIVOT_X_OFFSETS=(-208.0,208.0)
PIVOT_Y_OFFSETS=(-120.0,120.0)
STOWED_LENGTH=138.0
ARM_WIDTH_STOWED=42.0
ARM_WIDTH_DEPLOYED=54.0
ARM_THICK_STOWED=10.0
ARM_THICK_DEPLOYED=16.0
SLIDE_WIDTH=30.0
SLIDE_THICK=5.0
PAD_WIDTH=90.0
PAD_THICK_STOWED=50.0
PAD_THICK_DEPLOYED=16.0
PAD_HEIGHT_STOWED=14.0
PAD_HEIGHT_DEPLOYED=70.0
PIVOT_Z=62.0
ARM_Z=63.0
PAD_Z=80.0

# -------- Conservative AABB underbody proxy construction --------
under=json.load(open(UNDERBODY_JSON))
components=[]
for c in under['component_models']:
    shape=c.get('shape')
    if shape=='tube':
        pts=c['centerline']; r=float(c['radius_mm'])
        lo=[min(p[i] for p in pts)-r for i in range(3)]
        hi=[max(p[i] for p in pts)+r for i in range(3)]
    elif shape=='ellipsoid':
        ctr=c['center']; rad=c['radii']
        lo=[ctr[i]-rad[i] for i in range(3)]; hi=[ctr[i]+rad[i] for i in range(3)]
    elif shape=='box':
        b=c['bounds']; lo=[b[0],b[2],b[4]]; hi=[b[1],b[3],b[5]]
    else:
        continue
    # Underbody source convention (+X vehicle front, +Y one side, +Z up)
    # mapped into the Elantra Blender scene (front at -X).
    blo=[-hi[0],-hi[1],lo[2]]; bhi=[-lo[0],-lo[1],hi[2]]
    components.append({'id':c['id'],'kind':c['kind'],'status':c.get('status','unspecified'),
                       'fitment':c.get('oem_fitment_status','unresolved'),
                       'lo':blo,'hi':bhi,'source_lo':lo,'source_hi':hi})

def obb_aabb(center,angle,length,width,height):
    ux,uy=math.cos(angle),math.sin(angle)
    vx,vy=-uy,ux
    corners=[]
    for a in (-1,1):
        for b in (-1,1):
            corners.append((center[0]+a*ux*length/2+b*vx*width/2,
                            center[1]+a*uy*length/2+b*vy*width/2))
    return {'lo':[min(p[0] for p in corners),min(p[1] for p in corners),center[2]-height/2],
            'hi':[max(p[0] for p in corners),max(p[1] for p in corners),center[2]+height/2]}

def boxes_xy_overlap(a,b):
    return a['lo'][0] <= b['hi'][0] and b['lo'][0] <= a['hi'][0] and a['lo'][1] <= b['hi'][1] and b['lo'][1] <= a['hi'][1]

def boxes_3d_overlap(a,b):
    return all(a['lo'][i] <= b['hi'][i] and b['lo'][i] <= a['hi'][i] for i in range(3))

def signed_vertical_gap(part,comp):
    if comp['lo'][2] >= part['hi'][2]: return comp['lo'][2]-part['hi'][2]
    if part['lo'][2] >= comp['hi'][2]: return part['lo'][2]-comp['hi'][2]
    return -min(part['hi'][2]-comp['lo'][2],comp['hi'][2]-part['lo'][2])

def arm_pose(axle_name,axle_x,track,sx,sy,theta_deg,total_reach,pad_height,pad_thick):
    px=axle_x-sx*208.0
    py=sy*120.0
    total_reach=min(total_reach, track/2.0-217.5)
    initial_angle=0.0 if sx>0 else math.pi
    delta=sx*sy*math.pi/2.0
    angle=initial_angle+delta*(theta_deg/90.0)
    ux,uy=math.cos(angle),math.sin(angle)
    # Main boom stays 138 mm long; the telescopic section extends from its end.
    main_center=(px+ux*STOWED_LENGTH/2,py+uy*STOWED_LENGTH/2,ARM_Z)
    phase=theta_deg/90.0
    main=obb_aabb(main_center,angle,STOWED_LENGTH,
                  ARM_WIDTH_STOWED+(ARM_WIDTH_DEPLOYED-ARM_WIDTH_STOWED)*phase,
                  ARM_THICK_STOWED+(ARM_THICK_DEPLOYED-ARM_THICK_STOWED)*phase)
    ext=max(0.0,total_reach-STOWED_LENGTH)
    slide=None
    if ext>1.0:
        slide_center=(px+ux*(STOWED_LENGTH+ext/2),py+uy*(STOWED_LENGTH+ext/2),72.0)
        slide=obb_aabb(slide_center,angle,ext,SLIDE_WIDTH,SLIDE_THICK)
    pad_center=(px+ux*(total_reach-pad_thick/2),py+uy*(total_reach-pad_thick/2),PAD_Z)
    pad=obb_aabb(pad_center,angle,pad_thick,PAD_WIDTH,pad_height)
    return {'axle':axle_name,'sx':sx,'sy':sy,'angle_deg':math.degrees(angle),
            'theta_deg':theta_deg,'reach_mm':total_reach,'parts':{'outer_arm':main,'telescopic_slide':slide,'sidewall_pad':pad}}

# Motion samples: rotate, extend, raise, lower, retract, fold. Fine increments are retained in CSV.
states=[]
for i in range(0,91,2): states.append(('swing_out',float(i),STOWED_LENGTH,PAD_HEIGHT_STOWED,PAD_THICK_STOWED))
for reach in range(int(STOWED_LENGTH)+10,585,10): states.append(('telescope_out',90.0,float(reach),PAD_HEIGHT_STOWED,PAD_THICK_DEPLOYED))
for h in range(int(PAD_HEIGHT_STOWED)+4,int(PAD_HEIGHT_DEPLOYED)+1,4): states.append(('pad_raise',90.0,min(584.0,584.0),float(h),PAD_THICK_DEPLOYED))
for h in range(int(PAD_HEIGHT_DEPLOYED)-4,int(PAD_HEIGHT_STOWED)-1,-4): states.append(('pad_lower',90.0,584.0,float(h),PAD_THICK_DEPLOYED))
for reach in range(574,int(STOWED_LENGTH)-1,-10): states.append(('telescope_retract',90.0,float(max(STOWED_LENGTH,reach)),PAD_HEIGHT_STOWED,PAD_THICK_DEPLOYED))
for i in range(88,-1,-2): states.append(('swing_in',float(i),STOWED_LENGTH,PAD_HEIGHT_STOWED,PAD_THICK_STOWED))

# Collision sweep against every reconstructed underbody proxy.
rows=[]; stage_summary={}; pair_min={}; collisions=[]; state_index=0
for stage,theta,reach,padh,padt in states:
    state_index+=1
    stage_rec=stage_summary.setdefault(stage,{'state_count':0,'minimum_vertical_gap_mm':None,'xy_overlap_pairs':0,'aabb_intersections':0,'worst_pair':None})
    stage_rec['state_count']+=1
    for axle_name,axle_x,track in AXLES:
        inner=track/2-195.0/2
        for sx in (-1,1):
            for sy in (-1,1):
                pose=arm_pose(axle_name,axle_x,track,sx,sy,theta,reach,padh,padt)
                for part_name,part_box in pose['parts'].items():
                    if part_box is None: continue
                    for comp in components:
                        if not boxes_xy_overlap(part_box,comp): continue
                        gap=signed_vertical_gap(part_box,comp)
                        inter=boxes_3d_overlap(part_box,comp)
                        stage_rec['xy_overlap_pairs']+=1
                        if stage_rec['minimum_vertical_gap_mm'] is None or gap<stage_rec['minimum_vertical_gap_mm']:
                            stage_rec['minimum_vertical_gap_mm']=round(gap,3)
                            stage_rec['worst_pair']={'axle':axle_name,'arm_sx':sx,'arm_sy':sy,'part':part_name,'component':comp['id'],'gap_mm':round(gap,3),'theta_deg':theta,'reach_mm':reach,'pad_height_mm':padh}
                        key=(axle_name,part_name,comp['id'])
                        old=pair_min.get(key)
                        if old is None or gap<old['gap_mm']:
                            pair_min[key]={'axle':axle_name,'part':part_name,'component':comp['id'],'gap_mm':round(gap,3),'stage':stage,'theta_deg':theta,'reach_mm':reach,'pad_height_mm':padh,'component_status':comp['status'],'fitment':comp['fitment']}
                        if inter:
                            stage_rec['aabb_intersections']+=1
                            collisions.append({'state_index':state_index,'stage':stage,'axle':axle_name,'arm_sx':sx,'arm_sy':sy,'part':part_name,'component':comp['id'],'theta_deg':theta,'reach_mm':reach,'pad_height_mm':padh,'vertical_gap_mm':round(gap,3),'component_status':comp['status'],'fitment':comp['fitment']})

for rec in stage_summary.values():
    rec['minimum_vertical_gap_mm']=None if rec['minimum_vertical_gap_mm'] is None else float(rec['minimum_vertical_gap_mm'])

# Build a single Blender scene with actual retracted robot base CAD and animated arm proxies.
bpy.ops.wm.open_mainfile(filepath=str(BODY_BLEND))
scene=bpy.context.scene
paint=bpy.data.materials.get('Elantra_SE_Deep_Blue_Paint')
if paint:
    paint.diffuse_color=(0.035,0.16,0.34,0.20)
    bs=paint.node_tree.nodes.get('Principled BSDF') if paint.use_nodes else None
    if bs: bs.inputs['Alpha'].default_value=0.20
    try: paint.surface_render_method='DITHERED'
    except Exception: pass
# Keep existing vehicle tyres visible.
# Import the true compact v2 stowed base; replace its 20 static arm meshes with articulated proxy parts.
T=Matrix.Rotation(math.pi,4,'Z') @ Matrix.Rotation(-math.pi/2,4,'X') @ Matrix.Scale(.001,4)
robot_col=bpy.data.collections.new('Compact_v2_Actual_Base_CAD'); scene.collection.children.link(robot_col)
for axle_name,axle_x,track in AXLES:
    before=set(scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(ROBOT_GLTF))
    imported=[o for o in scene.objects if o not in before]
    mesh_objs=[o for o in imported if o.type=='MESH']
    def mesh_index(o):
        m=re.search(r'mesh(\d+)',o.name)
        return int(m.group(1)) if m else 9999
    mesh_objs.sort(key=mesh_index)
    if len(mesh_objs)<48: raise RuntimeError(f'Unexpected compact_v2 mesh count: {len(mesh_objs)}')
    for o in mesh_objs:
        idx=mesh_index(o)
        if idx>=28:
            bpy.data.objects.remove(o,do_unlink=True)
            continue
        old=o.matrix_world.copy()
        o.parent=None
        o.matrix_world=Matrix.Translation(Vector((axle_x/1000.0,0,0))) @ T @ old
        o.name=f'{axle_name.title()}_Compact_v2_Base_{idx:02d}'
        for c in list(o.users_collection): c.objects.unlink(o)
        robot_col.objects.link(o)
    # Empty glTF roots are harmless after all retained mesh objects are unparented.

# Materials for moving arm parts and wireframe keep-out proxies.
def make_mat(name,color,metallic=0.0,rough=0.45,alpha=1.0):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=(*color,alpha); m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    if bs:
        bs.inputs['Base Color'].default_value=(*color,alpha); bs.inputs['Metallic'].default_value=metallic; bs.inputs['Roughness'].default_value=rough; bs.inputs['Alpha'].default_value=alpha
    if alpha<1:
        try:m.surface_render_method='DITHERED'
        except Exception:pass
    return m
MAT_ARM=make_mat('Sweep_Arm_Orange',(0.92,0.28,0.06),.25,.34)
MAT_SLIDE=make_mat('Sweep_Telescopic_Steel',(0.58,0.66,0.72),.78,.25)
MAT_PAD=make_mat('Sweep_Tire_Pad_Yellow',(0.98,0.68,0.08),.22,.38)
MAT_PIVOT=make_mat('Sweep_Pivot_Metal',(0.28,0.36,0.43),.82,.25)
MAT_OBS=make_mat('Underbody_Keepout_Proxy',(0.85,0.12,0.08),.0,.55,.18)
anim_col=bpy.data.collections.new('Compact_v2_Animated_Arm_Proxies'); scene.collection.children.link(anim_col)
obs_col=bpy.data.collections.new('Underbody_AABB_Keepout_Proxies'); scene.collection.children.link(obs_col)

def unit_cube(name,material,collection):
    bpy.ops.mesh.primitive_cube_add(size=2,location=(0,0,0))
    ob=bpy.context.object; ob.name=name; ob.data.materials.append(material)
    for c in list(ob.users_collection): c.objects.unlink(ob)
    collection.objects.link(ob)
    return ob

def pose_arm_objects(objs,axle_x,track,sx,sy,theta_deg,reach,pad_h,pad_t,keyframe=None):
    px=axle_x-sx*208.0; py=sy*120.0
    reach=min(reach,track/2.0-217.5)
    initial_angle=0.0 if sx>0 else math.pi
    delta=sx*sy*math.pi/2.0
    angle=initial_angle+delta*(theta_deg/90.0)
    ux,uy=math.cos(angle),math.sin(angle)
    phase=theta_deg/90.0
    main_len=138.0
    main_w=42.0+(54.0-42.0)*phase
    main_h=10.0+(16.0-10.0)*phase
    main_center=(px+ux*main_len/2,py+uy*main_len/2,63.0)
    ext=max(1.0,reach-main_len)
    slide_center=(px+ux*(main_len+ext/2),py+uy*(main_len+ext/2),72.0)
    pad_center=(px+ux*(reach-pad_t/2),py+uy*(reach-pad_t/2),80.0)
    main_center=(main_center[0]/1000.0,main_center[1]/1000.0,main_center[2]/1000.0)
    slide_center=(slide_center[0]/1000.0,slide_center[1]/1000.0,slide_center[2]/1000.0)
    pad_center=(pad_center[0]/1000.0,pad_center[1]/1000.0,pad_center[2]/1000.0)
    values=[(objs['beam'],main_center,angle,(main_len/2000.0,main_w/2000.0,main_h/2000.0)),
            (objs['slide'],slide_center,angle,(ext/2000.0,SLIDE_WIDTH/2000.0,SLIDE_THICK/2000.0)),
            (objs['pad'],pad_center,angle,(pad_t/2000.0,PAD_WIDTH/2000.0,pad_h/2000.0))]
    for ob,loc,rot,scale in values:
        ob.location=loc; ob.rotation_euler=(0,0,rot); ob.scale=scale
        if keyframe is not None:
            ob.keyframe_insert(data_path='location',frame=keyframe)
            ob.keyframe_insert(data_path='rotation_euler',frame=keyframe)
            ob.keyframe_insert(data_path='scale',frame=keyframe)

arm_objects={}
for axle_name,axle_x,track in AXLES:
    inner=track/2-195.0/2
    for sx in (-1,1):
        for sy in (-1,1):
            key=(axle_name,sx,sy)
            stem=f'{axle_name.title()}_Arm_{sx}_{sy}'
            pivot=bpy.data.objects.new(stem+'_Pivot',None); pivot.empty_display_type='SPHERE'; pivot.empty_display_size=.025; pivot.location=((axle_x-sx*208.0)/1000.0,sy*120.0/1000.0,.062); anim_col.objects.link(pivot)
            objs={'pivot':pivot}
            for name,mat in [('beam',MAT_ARM),('slide',MAT_SLIDE),('pad',MAT_PAD)]:
                objs[name]=unit_cube(stem+'_'+name,mat,anim_col)
            arm_objects[key]=objs

# Draw the most relevant component AABBs as wireframe translucent boxes.
critical_ids={'front_left_lower_arm_outer','front_left_lower_arm_inner','front_right_lower_arm_outer','front_right_lower_arm_inner',
              'front_subframe_rear_crossmember','front_subframe_center_brace','front_engine_sump_guard','front_under_cover_left','front_under_cover_right','exhaust_front_pipe',
              'rear_muffler','rear_torsion_beam','center_exhaust_pipe_rear','rear_cat_to_rear_muffler_pipe_option'}
for comp in components:
    if comp['id'] not in critical_ids: continue
    lo,hi=comp['lo'],comp['hi']
    center=[(lo[i]+hi[i])/2000.0 for i in range(3)]; dims=[(hi[i]-lo[i])/1000.0 for i in range(3)]
    bpy.ops.mesh.primitive_cube_add(size=2,location=center)
    ob=bpy.context.object; ob.name='KEEP_OUT_'+comp['id']; ob.dimensions=dims; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.data.materials.append(MAT_OBS)
    wf=ob.modifiers.new('AABB_Keepout_Wire','WIREFRAME'); wf.thickness=.003; wf.use_replace=True
    for c in list(ob.users_collection):c.objects.unlink(ob)
    obs_col.objects.link(ob)

# Explicit seven key poses covering deployment and return.
keyposes=[
    (1,0.0,138.0,14.0,50.0,'retracted'),
    (31,90.0,138.0,14.0,16.0,'arms_swung'),
    (76,90.0,584.0,14.0,16.0,'telescoped'),
    (91,90.0,584.0,70.0,16.0,'pads_raised'),
    (106,90.0,584.0,14.0,16.0,'pads_lowered'),
    (151,90.0,138.0,14.0,50.0,'telescopes_retracted'),
    (181,0.0,138.0,14.0,50.0,'folded')
]
for frame,theta,reach,padh,padt,label in keyposes:
    scene.frame_set(frame)
    for axle_name,axle_x,track in AXLES:
        for sx in (-1,1):
            for sy in (-1,1):
                pose_arm_objects(arm_objects[(axle_name,sx,sy)],axle_x,track,sx,sy,theta,reach,padh,padt,frame)
# Blender 5.2 stores keyframes in layered actions; keep its default smooth interpolation.

scene['animation_title']='Compact v2 — complete arm deployment and retraction screening'
scene['motion_phases']='folded -> swing 90 deg -> telescope outward -> sidewall pad rise -> pad lower -> telescope retract -> fold'
scene['vehicle_underbody_proxy_source']=str(UNDERBODY_JSON)
scene['sweep_sample_count']=len(states)
scene['sweep_method']='Analytical sampled OBB-to-AABB test for moving arm beams, telescope slides and sidewall pads; sample 2 deg during swing, 10 mm during telescoping, 4 mm during pad rise/lower.'
scene['clearance_status']='Provisional: underbody geometry positions/sections are partly assumed; AABB sweep is conservative and is not a measured vehicle or continuous mesh collision proof.'
scene.frame_start=1; scene.frame_end=181; scene.render.fps=15
cam=bpy.data.objects.get('Fitment_Isometric_Camera')
if cam:
    cam.location=(-5.7,-6.4,3.2); cam.data.type='ORTHO'; cam.data.ortho_scale=6.5
    cam.rotation_euler=(Vector((0,0,.67))-cam.location).to_track_quat('-Z','Y').to_euler(); scene.camera=cam
scene.render.engine='BLENDER_EEVEE'; scene.eevee.taa_render_samples=12
scene.render.resolution_x=960; scene.render.resolution_y=600; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'; scene.view_settings.view_transform='AgX'; scene.view_settings.look='AgX - Medium High Contrast'; scene.view_settings.exposure=-.35
blend_path=ASSEMBLY/'elantra_se_2025_compact_v2_arm_deployment_sweep_v1.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

# Render selected key poses to PNG. A system-Python Pillow pass creates the GIF/contact sheet after Blender exits.
for frame,theta,reach,padh,padt,label in keyposes:
    scene.frame_set(frame)
    render_path=RENDER/f'frame_{frame:03d}_{label}.png'
    if not render_path.exists():
        scene.render.filepath=str(render_path)
        bpy.ops.render.render(write_still=True)
    print('KEYPOSE_RENDER',frame,label,render_path)

# Write per-state path CSV and aggregated collision results.
csv_path=RESULTS/'compact_v2_arm_deployment_sweep_v1.csv'
with open(csv_path,'w',newline='') as f:
    w=csv.writer(f); w.writerow(['state_index','stage','theta_deg','reach_mm','pad_height_mm','pad_thickness_mm'])
    for i,s in enumerate(states,1): w.writerow([i,*s])

# Component-pair minima and summary.
pair_rows=sorted(pair_min.values(),key=lambda x:x['gap_mm'])
unique_pairs=[x for x in pair_rows if x['gap_mm']<80]
summary={
 'schema_version':'1.0','date':'2026-12-13','model':'compact_split_frame_v2_arm_deployment_retraction',
 'vehicle':'2025 Hyundai Elantra SE (US specification) — simplified body and assumed underbody proxies',
 'motion_sequence':['swing_out: arm turns 0 to 90 degrees at 138 mm reach','telescope_out: 138 mm to inner tyre sidewall reach','pad_raise: 14 to 70 mm pad height at tyre sidewall','pad_lower','telescope_retract','swing_in'],
 'sampling':{'state_count':len(states),'swing_increment_deg':2,'telescoping_increment_mm':10,'pad_vertical_increment_mm':4,'arm_count':8,'moving_parts_per_arm':['outer_arm','telescopic_slide','sidewall_pad']},
 'vehicle_track_mm':{'front':1593,'rear':1603},
 'robot_parameters_mm':{'stowed_length':138,'pivot_x_offsets':[ -208,208],'pivot_y_offsets':[-120,120],'robot_retracted_envelope':[620,384,90],'max_deployed_height':115,'front_reach':579,'rear_reach':584},
 'method':{'moving_geometry':'oriented rectangular boxes sampled through the full planar arm swing, telescope extension/retraction and pad height change','obstacles':'AABBs derived from existing tube centerlines/radii, ellipsoid centers/radii and box bounds','coordinate_mapping':'underbody source (+X front,+Y lateral,+Z up) -> Blender vehicle frame (-X front,-Y lateral,+Z up)','collision_rule':'3D AABB intersection; XY overlap and signed vertical gap are also retained'},
 'stage_results':stage_summary,
 'collision_counts':{'sampled_3d_aabb_intersections':len(collisions),'unique_arm_component_part_collision_events':len({(c['axle'],c['arm_sx'],c['arm_sy'],c['part'],c['component']) for c in collisions})},
 'first_collision_events':collisions[:60],
 'closest_component_pairs':pair_rows[:30],
 'pairs_with_less_than_80mm_vertical_gap':unique_pairs[:50],
 'keypose_frames':[{'frame':x[0],'theta_deg':x[1],'reach_mm':x[2],'pad_height_mm':x[3],'label':x[5]} for x in keyposes],
 'artifacts':{'blender_scene':str(blend_path.relative_to(ROOT)),'gif':str(gif_path.relative_to(ROOT)),'contact_sheet':str(sheet_path.relative_to(ROOT)),'state_csv':str(csv_path.relative_to(ROOT))},
 'limits':['The moving arms are simplified OBB proxies reconstructed from compact_v2 CAD dimensions; the original static GLTF is not a moving-joint model.','The underbody parts use assumed installed positions and sections; many are topology-supported only, not measured.','AABB intersections are conservative: a reported overlap may be false positive; zero overlap is not proof of physical clearance.','The motion test covers final pad rise but not tire deformation, lifting force, structural deflection, screw backlash or synchronization under load.','No swept collision validation against exact OEM Elantra underbody CAD is available.','This is a sampled geometric screening, not a multibody or physical simulation.']
}
summary_path=RESULTS/'compact_v2_arm_deployment_sweep_v1_summary.json'
with open(summary_path,'w') as f: json.dump(summary,f,indent=2)
# HTML/Markdown report.
md=['# Compact v2 — simulation du déploiement et de la rétraction des bras','',
'**Statut :** dépistage géométrique échantillonné, avec proxies AABB du soubassement ; pas une validation physique.','',
'## Mouvement reproduit','',
'1. Rotation des 8 bras de 0° à 90° autour de leurs pivots.','2. Extension télescopique jusqu’au flanc intérieur des pneus.','3. Montée du pad latéral de 14 à 70 mm à la position de contact.','4. Descente du pad, rétraction télescopique et repli des bras.','',
'Le contrôle échantillonne les bras tous les 2° pendant la rotation, tous les 10 mm pendant l’extension, et tous les 4 mm pendant la montée/descente du pad.','',
'## Résultats par phase','',
'| Phase | Échantillons | Jeu vertical AABB minimal | Recouvrements 3D AABB |','|---|---:|---:|---:|']
for stage,rec in stage_summary.items(): md.append(f"| {stage} | {rec['state_count']} | {rec['minimum_vertical_gap_mm']} mm | {rec['aabb_intersections']} |")
md+=['','## Composants les plus proches','']
for item in pair_rows[:18]: md.append(f"- **{item['axle']} / {item['part']} / {item['component']}** : {item['gap_mm']} mm, phase `{item['stage']}`, statut composant : `{item['fitment']}`.")
md+=['','## Intersections détectées','']
if collisions:
    for item in collisions[:40]: md.append(f"- `{item['stage']}` — {item['axle']} / bras ({item['arm_sx']},{item['arm_sy']}) / {item['part']} avec `{item['component']}` : gap {item['vertical_gap_mm']} mm, fitment `{item['fitment']}`.")
else: md.append('Aucune intersection 3D AABB détectée dans les états échantillonnés.')
md+=['','## Interprétation et limites','',
'Les composants sous caisse sont des volumes simplifiés. Plusieurs positions, sections et hauteurs restent supposées. Les intersections AABB sont volontairement conservatrices et peuvent signaler des faux positifs ; l’absence d’intersection ne prouve pas un dégagement réel. Le mouvement est représenté par des boîtes orientées et non par les surfaces exactes des bras.','',
'Les résultats doivent servir à identifier les zones à mesurer sur une Elantra réelle ou sur une CAO constructeur confirmée. Il ne faut pas figer la conception ni lancer une fabrication sur cette seule simulation.','',
'## Livrables','',
'- Scène Blender animée : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_compact_v2_arm_deployment_sweep_v1.blend`','- Aperçu GIF : `assets/renders/elantra_se_2025_compact_v2_arm_sweep_v1/compact_v2_arm_deployment_retraction_preview.gif`','- Planche de poses : `assets/renders/elantra_se_2025_compact_v2_arm_sweep_v1/compact_v2_arm_sweep_contact_sheet.png`','- CSV : `simulation/results/compact_v2_arm_deployment_sweep_v1.csv`','- JSON : `simulation/results/compact_v2_arm_deployment_sweep_v1_summary.json`','',
'Aucun commit ni push effectué.']
report_md=ROOT/'docs/mechanical/compact-v2-arm-deployment-sweep-v1.md'
report_md.parent.mkdir(parents=True,exist_ok=True); report_md.write_text('\n'.join(md)+'\n')

print('SIMULATION_STATES',len(states))
print('STAGE_RESULTS',json.dumps(stage_summary))
print('COLLISIONS',len(collisions))
print('CLOSEST_PAIRS',json.dumps(pair_rows[:12]))
print('BLEND',blend_path)
print('GIF',gif_path)
print('SHEET',sheet_path)
print('CSV',csv_path)
print('SUMMARY',summary_path)
print('REPORT',report_md)
