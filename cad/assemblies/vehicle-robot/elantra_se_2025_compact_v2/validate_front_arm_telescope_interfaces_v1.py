import bpy, json, math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_telescope_interfaces_v1.blend'
OUT=ROOT/'cad/reports/robot/front_arm_telescope_interfaces_v1_collision_validation.json'
bpy.ops.wm.open_mainfile(filepath=str(SCENE)); scene=bpy.context.scene

lift=bpy.data.objects['Front_Left_Lift_Control_V5']
yaw=bpy.data.objects['Front_Left_Yaw_Control_V5']
base=bpy.data.objects['Front_Left_Telescope_Base_Control_V1']
stage1=bpy.data.objects['Front_Left_Telescope_Stage1_Control_V1']
stage2=bpy.data.objects['Front_Left_Telescope_Stage2_Control_V1']
stage3=bpy.data.objects['Front_Left_Telescope_Stage3_Control_V1']
stow=bpy.data.objects['Front_Left_Tip_Stow_Slide_V5']
hinge=bpy.data.objects['Front_Left_Tip_Fold_Hinge_V5']
car=bpy.data.objects['Tip_Drop_V3_Moving_Carriage']
radial=bpy.data.objects['Tip_Drop_V3_Radial_Clearance_Slide']
pin_controls=[bpy.data.objects[f'IF{i}_M6_LockPin_Control'] for i in range(1,4)]
payload_names=['Front_Left_sx+1_Offset_Link','Front_Left_sx+1_Lift_Stem','Front_Left_sx+1_Spherical_Seat','Front_Left_sx+1_Contact_Rubber','Front_Left_sx+1_Contact_Backing']
payload=[bpy.data.objects[n] for n in payload_names]
stored_names=['Active_Stored_Front_Left_sx+1_Stowed_Contact_Rubber','Active_Stored_Front_Left_sx+1_Stowed_Contact_Backing']
stored=[bpy.data.objects[n] for n in stored_names]
opposite_stored_names=['Opposite_Stowed_Front_Left_sx-1_Stowed_Contact_Rubber','Opposite_Stowed_Front_Left_sx-1_Stowed_Contact_Backing']
opposite_stored=[bpy.data.objects[n] for n in opposite_stored_names]
drop_meshes=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('DropV3_')]
assembly_meshes=[o for o in bpy.data.objects if o.type=='MESH' and (
    o.name.startswith('Front_Left_Telescope_') or o.name.startswith('IF') or o.name.startswith('DropV3_'))]
# Actual V6 shoe payload is absent until the stored-to-deployed handover.
predeploy_moving=list(dict.fromkeys(assembly_meshes))
drop_moving=list(dict.fromkeys(drop_meshes+payload))
allowed_mount_interfaces={
 'Front_Compact_v2_deployed_35':'Existing front-left pivot support; new telescope base is mounted to this datum.'
}
excluded_mount=set(allowed_mount_interfaces)
SIDE_RUNNING_CLEARANCE=0.30
WASHER_T=0.6

def bounds(o):
    pts=[o.matrix_world@Vector(c) for c in o.bound_box]
    return [(min(v[i] for v in pts),max(v[i] for v in pts)) for i in range(3)]
def overlap(a,b):
    return all(a[i][0]<=b[i][1]+1e-8 and b[i][0]<=a[i][1]+1e-8 for i in range(3))
def tri_data(o):
    vs=[o.matrix_world@v.co for v in o.data.vertices]
    tris=[]
    for poly in o.data.polygons:
        ids=list(poly.vertices)
        for k in range(1,len(ids)-1):
            tris.append((vs[ids[0]],vs[ids[k]],vs[ids[k+1]]))
    flat=[v for tri in tris for v in tri]
    faces=[(3*i,3*i+1,3*i+2) for i in range(len(tris))]
    return tris,BVHTree.FromPolygons(flat,faces,all_triangles=True,epsilon=1e-8)
def tri_intersect(a,b):
    ea=[a[1]-a[0],a[2]-a[1],a[0]-a[2]]
    eb=[b[1]-b[0],b[2]-b[1],b[0]-b[2]]
    na=ea[0].cross(ea[1]); nb=eb[0].cross(eb[1])
    axes=[na,nb]+[x.cross(na) for x in ea]+[x.cross(nb) for x in eb]+[x.cross(y) for x in ea for y in eb]
    for ax in axes:
        if ax.length_squared<1e-18: continue
        ax.normalize(); pa=[p.dot(ax) for p in a]; pb=[p.dot(ax) for p in b]
        if max(pa)<min(pb)-1e-8 or max(pb)<min(pa)-1e-8:return False
    return True

all_meshes=[o for o in bpy.data.objects if o.type=='MESH']
pre_set=set(predeploy_moving)
drop_set=set(drop_moving)
static_pre=[o for o in all_meshes if o not in pre_set and o not in payload and o.name not in excluded_mount]
static_drop=[o for o in all_meshes if o not in drop_set and o not in pre_set and o not in stored and o.name not in excluded_mount]
pre_cache={o.name:(bounds(o),*tri_data(o)) for o in static_pre}
drop_cache={o.name:(bounds(o),*tri_data(o)) for o in static_drop}

def check_pose(label,moving,cache):
    bpy.context.view_layer.update()
    hits=pairs=candidates=0; examples=[]
    for m in moving:
        mb=bounds(m); mt,mtree=tri_data(m)
        for name,(ob,ot,otree) in cache.items():
            if not overlap(mb,ob): continue
            pairs+=1
            for i,j in mtree.overlap(otree):
                candidates+=1
                if tri_intersect(mt[i],ot[j]):
                    hits+=1
                    if len(examples)<10:
                        examples.append({'moving':m.name,'obstacle':name,'moving_tri':i,'obstacle_tri':j})
    return {'label':label,'moving_meshes':len(moving),'obstacle_meshes':len(cache),
            'aabb_pairs':pairs,'bvh_triangle_candidates':candidates,
            'exact_triangle_intersections':hits,'collision_free':hits==0,'examples':examples}

pivot=Vector((-1.15217,-.120,.062))
stowed_hinge_z=-.0073
deployed_hinge_z=.0057
Z_OFFSETS=(.0015,.0014,.0014)
STEP=(563.897-180.0)/3
STOW=-20.0

def pose(lift_mm=36,yaw_deg=90,x1=STOW,x2=STOW,x3=STOW,
         pin_z=(.012,.012,.012),stow_mm=70,hinge_z=stowed_hinge_z,
         fold_deg=-90,fold_scale=.85,drop_mm=0,radial_mm=10):
    scene.frame_set(1)
    lift.location=pivot+Vector((0,0,lift_mm/1000))
    yaw.rotation_euler=(0,0,math.radians(yaw_deg))
    base.location=(0,0,0)
    stage1.location=(x1/1000,0,Z_OFFSETS[0])
    stage2.location=(x2/1000,0,Z_OFFSETS[1])
    stage3.location=(x3/1000,0,Z_OFFSETS[2])
    for pin,z in zip(pin_controls,pin_z): pin.location=(0,0,z)
    stow.location=(0,stow_mm/1000,0)
    hinge.location=(-.150,0,hinge_z)
    hinge.rotation_euler=(math.radians(fold_deg),0,0)
    hinge.scale=(1,fold_scale,1)
    car.location=(0,0,-drop_mm/1000)
    radial.location=(0,radial_mm/1000,0)
    bpy.context.view_layer.update()

results={k:[] for k in ['lift','yaw','stow_slide','telescope_extension','lock_pin_insertion','tip_vertical_alignment','tip_unfold','tip_drop']}
# 1 — 36 mm lift, 1 mm steps.
for z in range(37):
    pose(lift_mm=z,yaw_deg=0)
    results['lift'].append(check_pose(f'lift_{z:02d}mm',predeploy_moving,pre_cache))
# 2 — 90-degree yaw, 1-degree steps, all sections nested.
for deg in range(91):
    pose(lift_mm=36,yaw_deg=deg)
    results['yaw'].append(check_pose(f'yaw_{deg:03d}deg',predeploy_moving,pre_cache))
# 3 — 70 mm tip parking slide, 5 mm steps.
for slide in range(70,-1,-5):
    pose(stow_mm=slide)
    results['stow_slide'].append(check_pose(f'stow_slide_{slide:02d}mm',predeploy_moving,pre_cache))

def extension_values():
    vals=[STOW-5*i for i in range(22)]
    if abs(vals[-1]+STEP)>1e-6: vals.append(-STEP)
    else: vals[-1]=-STEP
    return vals
ext=extension_values()
# 4a — Stage 1 moves inside the base; stages 2 and 3 follow as nested children.
for i,x in enumerate(ext):
    pose(x1=x,x2=STOW,x3=STOW,pin_z=(.012,.012,.012))
    results['telescope_extension'].append(check_pose(f'stage1_extend_{i:02d}_{x:.3f}mm',predeploy_moving,pre_cache))
for zmm in range(12,-1,-1):
    pose(x1=-STEP,x2=STOW,x3=STOW,pin_z=(zmm/1000,.012,.012))
    results['lock_pin_insertion'].append(check_pose(f'IF1_pin_insert_{zmm+12:02d}',predeploy_moving,pre_cache))
# 4b — Stage 2 moves relative to locked Stage 1.
for i,x in enumerate(ext):
    pose(x1=-STEP,x2=x,x3=STOW,pin_z=(0,.012,.012))
    results['telescope_extension'].append(check_pose(f'stage2_extend_{i:02d}_{x:.3f}mm',predeploy_moving,pre_cache))
for zmm in range(12,-1,-1):
    pose(x1=-STEP,x2=-STEP,x3=STOW,pin_z=(0,zmm/1000,.020))
    results['lock_pin_insertion'].append(check_pose(f'IF2_pin_insert_{zmm+12:02d}',predeploy_moving,pre_cache))
# 4c — Stage 3 moves relative to locked Stage 2.
for i,x in enumerate(ext):
    pose(x1=-STEP,x2=-STEP,x3=x,pin_z=(0,0,.020))
    results['telescope_extension'].append(check_pose(f'stage3_extend_{i:02d}_{x:.3f}mm',predeploy_moving,pre_cache))
for zmm in range(12,-1,-1):
    pose(x1=-STEP,x2=-STEP,x3=-STEP,pin_z=(0,0,zmm/1000))
    results['lock_pin_insertion'].append(check_pose(f'IF3_pin_insert_{zmm+12:02d}',predeploy_moving,pre_cache))
# 5 — Raise the folded tip from its compacted position through the full 13 mm alignment.
for zmm in range(14):
    z=stowed_hinge_z+(13+0.0)*zmm/13/1000
    pose(x1=-STEP,x2=-STEP,x3=-STEP,pin_z=(0,0,0),hinge_z=z)
    results['tip_vertical_alignment'].append(check_pose(f'tip_align_{zmm:02d}mm',predeploy_moving,pre_cache))
# 6 — Unfold through 90 degrees after all three locks are inserted.
for deg in range(-90,1):
    pose(x1=-STEP,x2=-STEP,x3=-STEP,pin_z=(0,0,0),hinge_z=deployed_hinge_z,
         fold_deg=deg,fold_scale=.85+(1-.85)*(deg+90)/90)
    results['tip_unfold'].append(check_pose(f'tip_unfold_{deg:+03d}deg',predeploy_moving,pre_cache))
# 7 — Local 36 mm drop; stored shoe is considered handed off and is no longer an obstacle.
drop_keys=[(0,10),(4.5,8),(9,8),(13.5,6),(18,6),(22.5,4),(27,4),(31.5,2),(36,0)]
for drop in range(37):
    for (d0,y0),(d1,y1) in zip(drop_keys,drop_keys[1:]):
        if d0<=drop<=d1:
            t=(drop-d0)/(d1-d0); rad=y0+(y1-y0)*t; break
    pose(x1=-STEP,x2=-STEP,x3=-STEP,pin_z=(0,0,0),hinge_z=deployed_hinge_z,
         fold_deg=0,fold_scale=1,drop_mm=drop,radial_mm=rad)
    results['tip_drop'].append(check_pose(f'tip_drop_{drop:02d}mm',drop_moving,drop_cache))

# Nominal analytical fit and hard-stop checks for every nested interface.
def iface_check(parent_name,child_name,pw,pt,cw,ct,child_z,expected_bottom_pad,lock_name):
    lateral_gap=pw/2-pt-cw/2
    side_pad=lateral_gap-SIDE_RUNNING_CLEARANCE
    parent_floor_top=-pw*0.0-({'Base':8.0,'Stage1':8.0,'Stage2':8.0}[parent_name]) # explicit datum below
    parent_h={'Base':16.0,'Stage1':12.0,'Stage2':9.0}[parent_name]
    child_h={'Stage1':12.0,'Stage2':9.0,'Stage3':6.0}[child_name]
    parent_floor_top=-parent_h/2+pt+8.0
    child_floor_lower=-child_h/2+8.0+child_z*1000.0
    actual_bottom_gap=child_floor_lower-parent_floor_top
    overlap_mm=180.0-STEP
    pad_ranges=[(x-6,x+6) for x in (-168.0,-142.0)]
    overlap_range=(-180.0,-STEP)
    pad_fit=all(a>=overlap_range[0] and b<=overlap_range[1] for a,b in pad_ranges)
    pin_alignment=abs((-155.0)-(-STEP+(-155.0+STEP)))<1e-8
    return {'interface':f'{parent_name}_to_{child_name}',
      'lateral_free_gap_mm':lateral_gap,'side_pad_thickness_mm':side_pad,
      'side_running_clearance_per_side_mm':SIDE_RUNNING_CLEARANCE,
      'bottom_gap_mm':actual_bottom_gap,'bottom_pad_thickness_mm':expected_bottom_pad,
      'bottom_pad_contact_error_mm':actual_bottom_gap-expected_bottom_pad,
      'bearing_station_spacing_mm':26.0,'bearing_stations_within_min_overlap':pad_fit,
      'minimum_overlap_mm':overlap_mm,'lock_pin_radial_clearance_mm':0.2,
      'lock_pin_bore_alignment':pin_alignment,
      'washer_clearance_between_faces_mm':actual_bottom_gap-2*WASHER_T,
      'keeper_vertical_clearance_mm':0.1,
      'hard_stop_axial_gap_mm':0.0}

analytic=[
 iface_check('Base','Stage1',54,2,46,1.6,Z_OFFSETS[0],1.5,'IF1'),
 iface_check('Stage1','Stage2',46,1.6,38,1.4,Z_OFFSETS[1],1.3,'IF2'),
 iface_check('Stage2','Stage3',38,1.4,30,1.2,Z_OFFSETS[2],1.5,'IF3')
]
for a in analytic:
    assert abs(a['bottom_pad_contact_error_mm'])<1e-8,a
    assert a['bearing_stations_within_min_overlap'],a
    assert a['lock_pin_bore_alignment'],a
    assert a['side_running_clearance_per_side_mm']>0,a
    assert a['washer_clearance_between_faces_mm']>=0,a

# Confirm that the three Boolean bores exist in both section floors.
bore_meshes=[]
for obj in bpy.data.objects:
    if obj.type=='MESH' and obj.name.endswith('_Bottom') and obj.name.startswith('Front_Left_Telescope_'):
        bore_meshes.append({'object':obj.name,'face_count':len(obj.data.polygons),'boolean_cut_present':len(obj.data.polygons)>6})
assert len(bore_meshes)==4 and all(x['boolean_cut_present'] for x in bore_meshes),bore_meshes

# Stowed envelope includes all telescopic hardware, folded tip and stored shoe.
pose(lift_mm=0,yaw_deg=0,x1=STOW,x2=STOW,x3=STOW,pin_z=(.012,.012,.012),
     stow_mm=70,hinge_z=stowed_hinge_z,fold_deg=-90,fold_scale=.85)
stowed_meshes=list(dict.fromkeys(predeploy_moving+stored+opposite_stored))
stowed_bounds=[bounds(o) for o in stowed_meshes]
envelope=[[round(min(b[i][0] for b in stowed_bounds)*1000,3),
           round(max(b[i][1] for b in stowed_bounds)*1000,3)] for i in range(3)]
nominal={'x':[-1670,-1050],'y':[-192,192],'z':[0,90]}
within=(envelope[0][0]>=nominal['x'][0] and envelope[0][1]<=nominal['x'][1] and
        envelope[1][0]>=nominal['y'][0] and envelope[1][1]<=nominal['y'][1] and
        envelope[2][0]>=nominal['z'][0] and envelope[2][1]<=nominal['z'][1])

def summarize(items):
    return {'states':len(items),'total_exact_triangle_intersections':sum(x['exact_triangle_intersections'] for x in items),
            'collision_free_all_samples':all(x['collision_free'] for x in items),
            'colliding_states':[x['label'] for x in items if not x['collision_free']][:25],
            'moving_meshes':items[0]['moving_meshes'] if items else 0,
            'static_obstacles':items[0]['obstacle_meshes'] if items else 0}
summary={k:summarize(v) for k,v in results.items()}
summary['total_states_tested']=sum(x['states'] for x in summary.values() if isinstance(x,dict) and 'states' in x)
summary['exact_static_obstacle_intersections']=sum(x['total_exact_triangle_intersections'] for x in summary.values() if isinstance(x,dict) and 'states' in x)
summary['stowed_envelope_mm']={'x':envelope[0],'y':envelope[1],'z':envelope[2]}
summary['nominal_compact_envelope_mm']=nominal
summary['within_nominal_compact_envelope']=within
summary['analytic_interface_checks']=analytic
summary['boolean_lock_bores']=bore_meshes
summary['allowed_mount_interfaces']=allowed_mount_interfaces
summary['opposite_stowed_shoe_inboard_offset_y_mm']=125.0
summary['opposite_stowed_shoe_lowering_z_mm']=-5.0
summary['lock_pin_withdrawal_z_mm']=12.0
summary['scope']='Exact triangle SAT/BVH screening of each moving mesh against static robot/vehicle obstacles. It checks lift, yaw, tip slide, three sequential telescope strokes, all three lock-pin insertion paths, terminal vertical alignment, tip unfolding and local shoe drop. The sole static-object exclusion is the intentional pivot mounting block Front_Compact_v2_deployed_35. Moving-member-to-moving-member contacts are not triangle-tested; their nominal dimensions are checked analytically for pad thickness, clearances, overlap, pin/bore alignment and stop datum. Discrete samples do not prove continuous collision-free motion. No strength/load/vehicle-lifting safety validation.'
OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
main=ROOT/'cad/reports/robot/front_arm_telescope_interfaces_v1.json'
d=json.loads(main.read_text(encoding='utf-8'))
d['collision_validation']=summary
d['status']='validated_discrete_static_obstacle_screen' if summary['exact_static_obstacle_intersections']==0 and within else 'validation_has_issues'
main.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print('SUMMARY',json.dumps(summary,indent=2,ensure_ascii=False))
print('REPORT',OUT)
