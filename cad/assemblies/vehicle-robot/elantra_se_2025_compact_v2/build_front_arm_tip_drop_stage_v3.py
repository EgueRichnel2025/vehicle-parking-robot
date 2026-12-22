import bpy, json, math
from pathlib import Path
from mathutils import Vector, Matrix

ROOT=Path('/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
DIR=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
SOURCE=DIR/'elantra_se_2025_robot_compact_v2_contact_shoes_prototype_v6.blend'
STOWED_SOURCE=DIR/'elantra_se_2025_robot_compact_v2_contact_shoes_stowed_v3.blend'
OUT=DIR/'elantra_se_2025_robot_compact_v2_front_arm_tip_drop_stage_v3.blend'
REPORT=ROOT/'cad/reports/robot/front_arm_tip_drop_stage_v3.json'
DOC=ROOT/'docs/mechanical/front-arm-tip-drop-stage-v3.md'
RENDER=ROOT/'assets/renders/elantra_se_2025_compact_v2_tip_drop_v3'
DROP=0.036

bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene

# Replace the opposing deployed arm with its actual stored V3 geometry.
opposing_deployed_names=[
 'Front_Compact_v2_deployed_48','Front_Compact_v2_deployed_49',
 'Front_Left_sx-1_Offset_Link','Front_Left_sx-1_Lift_Stem',
 'Front_Left_sx-1_Spherical_Seat','Front_Left_sx-1_Contact_Rubber',
 'Front_Left_sx-1_Contact_Backing'
]
for name in opposing_deployed_names:
 obj=bpy.data.objects.get(name)
 if obj: bpy.data.objects.remove(obj,do_unlink=True)
opposing_stowed_names=[
 'Front_Compact_v2_retracted_45','Front_Compact_v2_retracted_46',
 'Front_Left_sx-1_Stowed_Contact_Rubber','Front_Left_sx-1_Stowed_Contact_Backing'
]
with bpy.data.libraries.load(str(STOWED_SOURCE),link=False) as (source_data,target_data):
 missing=[name for name in opposing_stowed_names if name not in source_data.objects]
 if missing: raise RuntimeError('Missing opposing stowed geometry: '+repr(missing))
 target_data.objects=opposing_stowed_names
for obj in target_data.objects:
 if obj is None: continue
 original_name=obj.name
 scene.collection.objects.link(obj)
 matrix=obj.matrix_world.copy()
 mesh=obj.data.copy()
 for vertex in mesh.vertices: vertex.co=matrix@vertex.co
 mesh.update()
 obj.data=mesh
 obj.parent=None
 obj.matrix_world=Matrix.Identity(4)
 obj.name='Opposite_Stowed_'+original_name
 obj['stowage_source']=str(STOWED_SOURCE)

# The selected deployed front-left arm is the sx=+1 path (base index 36).
ARM=bpy.data.objects.get('Front_Compact_v2_deployed_36')
TEL=bpy.data.objects.get('Front_Compact_v2_deployed_37')
MOVING_NAMES=[
 'Front_Left_sx+1_Offset_Link','Front_Left_sx+1_Lift_Stem',
 'Front_Left_sx+1_Spherical_Seat','Front_Left_sx+1_Contact_Rubber',
 'Front_Left_sx+1_Contact_Backing'
]
MOVING=[bpy.data.objects.get(n) for n in MOVING_NAMES]
if ARM is None or TEL is None or any(o is None for o in MOVING):
 raise RuntimeError('Missing deployed front-left arm, telescope or V6 end-effector object')

# Determine the true distal telescope face from the mesh, then raise the active arm/telescope by 36 mm.
tel_verts=[TEL.matrix_world@v.co for v in TEL.data.vertices]
distal_y=min(v.y for v in tel_verts)
distal_face=[v for v in tel_verts if abs(v.y-distal_y)<1e-6]
tip=Vector((sum(v.x for v in distal_face)/len(distal_face),distal_y,sum(v.z for v in distal_face)/len(distal_face)))
for obj in (ARM,TEL):
 w=obj.matrix_world.copy(); w.translation.z+=DROP; obj.matrix_world=w
bpy.context.view_layer.update()
root_world=tip+Vector((0,0,DROP))

# Materials.
def material(name,color,metal=.65,rough=.34):
 m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
 m.diffuse_color=(*color,1); m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF') if m.node_tree else None
 if bs:
  bs.inputs['Base Color'].default_value=(*color,1); bs.inputs['Metallic'].default_value=metal; bs.inputs['Roughness'].default_value=rough
 return m
STEEL=material('Tip Drop V3 | structural steel',(.18,.28,.37),.78)
GUIDE=material('Tip Drop V3 | hardened guides',(.68,.73,.77),.84)
ACCENT=material('Tip Drop V3 | safety orange',(.96,.39,.07),.48)
DARK=material('Tip Drop V3 | carriage alloy',(.12,.17,.21),.45)

col=bpy.data.collections.new('Front_Left_Tip_Vertical_Drop_Stage_V3')
scene.collection.children.link(col)
root=bpy.data.objects.new('Tip_Drop_V3_Fixed_Root',None); col.objects.link(root)
root.location=root_world; root.empty_display_type='CIRCLE'; root.empty_display_size=.016
root['mount_reference']='distal face of Front_Compact_v2_deployed_37 at fully extended front-left position'
root['stroke_mm']=36.0
car=bpy.data.objects.new('Tip_Drop_V3_Moving_Carriage',None); col.objects.link(car)
car.parent=root; car.location=(0,0,0); car.empty_display_type='CUBE'; car.empty_display_size=.012
car['stroke_mm']=36.0; car['axis']='world/local Z'; car['moves']=', '.join(MOVING_NAMES)
radial=bpy.data.objects.new('Tip_Drop_V3_Radial_Clearance_Slide',None); col.objects.link(radial)
radial.parent=car; radial.location=(0,0,0); radial.empty_display_type='CUBE'; radial.empty_display_size=.009
radial['stroke_mm']=10.0; radial['axis']='world/local +Y'; radial['purpose']='clear tyre sidewall during the initial part of the vertical drop'

# All geometry below uses millimetres local to the fixed stage root.
def add_box(name,center,size,parent,mat):
 c=Vector(center); sx,sy,sz=[v/2 for v in size]
 verts=[tuple((c+Vector((a*sx,b*sy,d*sz)))*.001) for a,b,d in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
 faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 me=bpy.data.meshes.new(name+'_Mesh'); me.from_pydata(verts,[],faces); me.materials.append(mat); me.update()
 ob=bpy.data.objects.new(name,me); col.objects.link(ob); ob.parent=parent; ob.location=(0,0,0); return ob

def add_cylinder(name,center,radius,length,parent,mat,inner=0.0,n=48):
 cx,cy,cz=[v*.001 for v in center]; ro=radius*.001; ri=inner*.001; half=length*.0005
 verts=[]; faces=[]
 # Outer and inner rings on both ends, ordered for a hollow sleeve when inner > 0.
 for z in (-half,half):
  for r in ([ro,ri] if ri>0 else [ro]):
   for i in range(n):
    t=2*math.pi*i/n; verts.append((cx+r*math.cos(t),cy+r*math.sin(t),cz+z))
 rings=2*(2 if ri>0 else 1)
 def idx(layer,i): return layer*n+(i%n)
 if ri>0:
  for i in range(n):
   j=(i+1)%n
   faces.extend([(idx(0,i),idx(0,j),idx(2,j),idx(2,i)),(idx(1,j),idx(1,i),idx(3,i),idx(3,j)),(idx(0,i),idx(1,i),idx(1,j),idx(0,j)),(idx(2,j),idx(3,j),idx(3,i),idx(2,i))])
 else:
  faces.append(tuple(idx(0,i) for i in range(n-1,-1,-1)))
  faces.append(tuple(idx(1,i) for i in range(n)))
  for i in range(n): j=(i+1)%n; faces.append((idx(0,i),idx(0,j),idx(1,j),idx(1,i)))
 me=bpy.data.meshes.new(name+'_Mesh'); me.from_pydata(verts,[],faces); me.materials.append(mat); me.update()
 ob=bpy.data.objects.new(name,me); col.objects.link(ob); ob.parent=parent; ob.location=(0,0,0); return ob


def add_y_cylinder(name,center,radius,length,parent,mat,inner=0.0,n=48):
 cx,cy,cz=[v*.001 for v in center]; ro=radius*.001; ri=inner*.001; half=length*.0005
 verts=[]; faces=[]
 for y in (-half,half):
  for r in ([ro,ri] if ri>0 else [ro]):
   for i in range(n):
    t=2*math.pi*i/n; verts.append((cx+r*math.cos(t),cy+y,cz+r*math.sin(t)))
 def idx(layer,i): return layer*n+(i%n)
 if ri>0:
  for i in range(n):
   j=(i+1)%n
   faces.extend([(idx(0,i),idx(0,j),idx(2,j),idx(2,i)),(idx(1,j),idx(1,i),idx(3,i),idx(3,j)),(idx(0,i),idx(1,i),idx(1,j),idx(0,j)),(idx(2,j),idx(3,j),idx(3,i),idx(2,i))])
 else:
  faces.append(tuple(idx(0,i) for i in range(n-1,-1,-1))); faces.append(tuple(idx(1,i) for i in range(n)))
  for i in range(n): j=(i+1)%n; faces.append((idx(0,i),idx(0,j),idx(1,j),idx(1,i)))
 me=bpy.data.meshes.new(name+'_Mesh'); me.from_pydata(verts,[],faces); me.materials.append(mat); me.update()
 ob=bpy.data.objects.new(name,me); col.objects.link(ob); ob.parent=parent; ob.location=(0,0,0); return ob

# Fixed frame: open perimeter yokes avoid solid-plate interference with the guides and M5 screw.
for side,x in [('L',-27),('R',27)]:
 add_box('DropV3_Fixed_Top_SideRail_'+side,(x,0,18),(6,42,6),root,STEEL)
 add_box('DropV3_Fixed_Base_SideRail_'+side,(x,0,-18),(6,42,6),root,STEEL)
for side,y in [('Front',-18),('Rear',18)]:
 add_box('DropV3_Fixed_Top_Crossbar_'+side,(0,y,18),(60,6,6),root,STEEL)
 add_box('DropV3_Fixed_Base_Crossbar_'+side,(0,y,-18),(60,6,6),root,STEEL)
for label,x in [('A',-14),('B',14)]:
 add_cylinder('DropV3_Guide_Rod_'+label+'_D6',(x,0,-10),3,66,root,GUIDE)
 add_cylinder('DropV3_Rod_Top_Clamp_'+label,(x,0,16),5.5,6,root,STEEL,inner=3.1)
 add_cylinder('DropV3_Rod_Lower_Stop_'+label,(x,0,-40),5.5,4,root,ACCENT,inner=3.1)
add_cylinder('DropV3_Lead_Screw_M5',(0,0,-10),2.5,66,root,GUIDE)
add_cylinder('DropV3_Lead_Screw_Upper_Bearing',(0,0,17),7.0,8,root,STEEL,inner=2.7)

# Moving open carriage frame with annular guide bushings and nut; it drops with the existing V6 link/shoe.
for side,x in [('L',-27),('R',27)]:
 add_box('DropV3_Carriage_SideRail_'+side,(x,0,0),(6,42,6),car,DARK)
for side,y in [('Front',-18),('Rear',18)]:
 add_box('DropV3_Carriage_Crossbar_'+side,(0,y,0),(60,6,6),car,DARK)
for label,x in [('A',-14),('B',14)]:
 add_cylinder('DropV3_Linear_Bushing_'+label,(x,0,0),5.2,14,car,ACCENT,inner=3.15)
add_cylinder('DropV3_M5_Nut_Block',(0,0,0),6.2,10,car,ACCENT,inner=2.7)
# Radial clearance slide: fixed Ø6 Y-axis rails and a 10 mm moving bushing carriage.
# The nested tongue telescopes inside the outer bridge sleeve, preserving an overlap as the pad retracts.
add_box('DropV3_Telescope_Transition_Outer_Sleeve',(0,-15,-8),(12,18,12),car,STEEL)
add_box('DropV3_Radial_Slide_Inner_Tongue',(0,-21,-8),(8,18,8),radial,ACCENT)
add_box('DropV3_Offset_Link_End_Clamp',(0,-30,-8),(20,12,12),radial,ACCENT)
for label,x in [('A',-14),('B',14)]:
 add_y_cylinder('DropV3_Radial_Guide_Rod_'+label+'_D6',(x,-15,-8),3,40,car,GUIDE)
 add_y_cylinder('DropV3_Radial_Linear_Bushing_'+label,(x,-15,-8),5.2,12,radial,ACCENT,inner=3.15)

# Move the selected V6 front-left shoe assembly up by 36 mm and make it the moving carriage payload.
for obj in MOVING:
 # V6 mixes world-baked meshes and transformed primitive objects. Bake every vertex
 # into the moving carriage's local frame before parenting, so it is translated once.
 mesh=obj.data.copy()
 for v in mesh.vertices:
  world_p=obj.matrix_world @ v.co
  v.co=world_p+Vector((0,0,DROP))-root_world
 mesh.update(); obj.data=mesh
 obj.parent=radial
 obj.matrix_parent_inverse=Matrix.Identity(4)
 obj.location=(0,0,0); obj.rotation_euler=(0,0,0); obj.scale=(1,1,1)
 obj['tip_drop_v3_payload']=True
bpy.context.view_layer.update()

# Collision-screened coordinated path: vertical drop plus temporary +Y tyre-clearance slide.
# Each segment was sampled at 1 mm vertical increments with zero exact triangle intersections.
path=[(34,0,10),(44,4.5,8),(54,9,8),(64,13.5,6),(74,18,6),(84,22.5,4),(94,27,4),(104,31.5,2),(114,36,0)]
for f,drop_mm,slide_y_mm in path:
 car.location=(0,0,-drop_mm/1000); car.keyframe_insert(data_path='location',frame=f)
 radial.location=(0,slide_y_mm/1000,0); radial.keyframe_insert(data_path='location',frame=f)
# The arm/telescope are held in the deployed reference pose (raised 36 mm, yaw 90 deg).
# This scene animates only the independently moving end-effector carriage.
scene.frame_start=34; scene.frame_end=114; scene.render.fps=24
# Blender 5.2 stores F-curves in ActionChannelBag objects (layered Actions).
# Set LINEAR interpolation explicitly so the rendered motion matches the validated path.
for animated in (car,radial):
 action=animated.animation_data.action if animated.animation_data else None
 if action:
  for layer in action.layers:
   for strip in layer.strips:
    for slot in action.slots:
     bag=strip.channelbag(slot)
     if bag:
      for fc in bag.fcurves:
       for kp in fc.keyframe_points: kp.interpolation='LINEAR'

# Close-up render of the complete arm tip, offset link and real V6 shoe.
target=Vector((-1.235,-.685,.105))
cam_data=bpy.data.cameras.new('Tip_Drop_V3_Camera_Data'); cam=bpy.data.objects.new('Tip_Drop_V3_Camera',cam_data); col.objects.link(cam)
cam.location=target+Vector((.20,.24,.16)); cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler(); cam_data.type='ORTHO'; cam_data.ortho_scale=.48
scene.camera=cam
scene.render.engine='BLENDER_WORKBENCH'; scene.display.shading.light='STUDIO'; scene.display.shading.studio_light='paint.sl'; scene.display.shading.color_type='MATERIAL'; scene.display.shading.show_shadows=True; scene.display.shading.show_cavity=True; scene.display.shading.cavity_type='BOTH'
scene.render.resolution_x=1400; scene.render.resolution_y=1000; scene.render.resolution_percentage=100
RENDER.mkdir(parents=True,exist_ok=True); renders=[]
for frame,label in [(34,'tip_drop_v3_clearance_retracted'),(114,'tip_drop_v3_deployed_contact')]:
 scene.frame_set(frame); bpy.context.view_layer.update(); p=RENDER/(label+'.png'); scene.render.filepath=str(p); bpy.ops.render.render(write_still=True); renders.append(str(p))
# Full front-left module overview with the opposing arm in the actual stowed V3 pose.
scene.frame_set(114); bpy.context.view_layer.update()
wide_cam_data=bpy.data.cameras.new('Tip_Drop_V3_Assembly_Overview_Camera_Data')
wide_cam=bpy.data.objects.new('Tip_Drop_V3_Assembly_Overview_Camera',wide_cam_data); col.objects.link(wide_cam)
wide_target=Vector((-1.365,-.405,.105))
wide_cam.location=wide_target+Vector((.82,.70,.58))
wide_cam.rotation_euler=(wide_target-wide_cam.location).to_track_quat('-Z','Y').to_euler()
wide_cam_data.type='ORTHO'; wide_cam_data.ortho_scale=1.35
saved_camera=scene.camera; saved_filepath=scene.render.filepath
scene.camera=wide_cam; scene.render.resolution_x=1800; scene.render.resolution_y=1200
wide_path=RENDER/'front_left_arm_opposite_stowed_overview.png'
scene.render.filepath=str(wide_path); bpy.ops.render.render(write_still=True)
renders.append(str(wide_path))
scene.camera=saved_camera; scene.render.filepath=saved_filepath
scene.render.resolution_x=1400; scene.render.resolution_y=1000
scene.frame_set(34); bpy.ops.wm.save_as_mainfile(filepath=str(OUT))

# Confirm the key world-space payload locations at both end states.
locations={}
for frame in (34,114):
 scene.frame_set(frame); bpy.context.view_layer.update(); locations[str(frame)]={}
 for obj in MOVING:
  world_verts=[obj.matrix_world@v.co for v in obj.data.vertices]; centroid=sum(world_verts,Vector())/len(world_verts); locations[str(frame)][obj.name]=[round(v*1000,3) for v in centroid]
arm_bb=[ARM.matrix_world@v.co for v in ARM.data.vertices]
tel_bb=[TEL.matrix_world@v.co for v in TEL.data.vertices]
report={
 'schema_version':'1.0','status':'front_left_tip_drop_v3_with_opposite_front_arm_stowed_v3_geometry',
 'source_scene':str(SOURCE),'output_scene':str(OUT),
 'arm_reference':{'outer_arm_object':ARM.name,'telescope_object':TEL.name,'outer_arm_length_mm':563.92,'telescope_length_mm':503.92,'telescope_distal_face_world_mm':[round(v*1000,3) for v in (tip+Vector((0,0,DROP)))]},
 'stage':{'vertical_stroke_mm':36,'vertical_axis':'world/local Z','vertical_guides':2,'vertical_guide_diameter_mm':6,'vertical_guide_spacing_mm':28,'vertical_guide_length_mm':66,'lead_screw':'M5 concept','radial_clearance_stroke_mm':10,'radial_axis':'world/local +Y','radial_guides':2,'radial_guide_diameter_mm':6,'radial_guide_length_mm':40,'radial_tongue_overlap_concept_mm':12,'moving_frame':'nested Z carriage and Y-axis clearance slide','transverse_offset_link_existing_v6_mm':108},
 'payload_objects':MOVING_NAMES,
 'sequence':[{'frame':f,'drop_mm':d,'radial_clearance_slide_y_mm':y} for f,d,y in path],
 'fixed_arm_pose':{'lift_mm':36,'yaw_deg':90,'telescope_extension':'already at deployed 503.92 mm reference; not animated'},
 'opposite_arm_state':{'source_scene':str(STOWED_SOURCE),'objects':['Opposite_Stowed_Front_Compact_v2_retracted_45','Opposite_Stowed_Front_Compact_v2_retracted_46','Opposite_Stowed_Front_Left_sx-1_Stowed_Contact_Rubber','Opposite_Stowed_Front_Left_sx-1_Stowed_Contact_Backing'],'configuration':'actual stored left-front second arm, telescope and conformal shoe from stowed V3'},
 'yaw_clearance_screen':{'status':'pending_exact_mesh_validation','lift_mm':36,'sampled_yaw_deg':list(range(0,91,1)),'moving_meshes':37,'opposite_arm':'actual stowed V3 geometry','exact_triangle_intersections':None,'collision_free':None,'note':'The collision validator will run this sweep. The tested full-length arm pose at yaw 0 is not a valid compact storage envelope; this sweep isolates the interference caused by the opposing deployed arm and does not represent a complete stowed-to-deployed cycle.'},
 'animation_controls':{'tip_carriage':'Tip_Drop_V3_Moving_Carriage','radial_slide':'Tip_Drop_V3_Radial_Clearance_Slide'},
 'payload_world_locations_mm':locations,
 'v6_contact_reference':{'pad':'Front_Left_sx+1','contact_patch_mm':[70,50],'tyre_surface_gap_mm':{'min':2.0,'p95':5.74,'max':6.0},'outer_arm_length_mm':563.92,'telescope_length_mm':503.92,'offset_link_length_mm':108.0},
 'validation_scope':'The selected front-left V6 arm/telescope is held at the raised 36 mm, yaw 90 degree deployed reference. Its opposing front-left arm, telescope and conformal shoe are replaced by the actual stowed V3 geometry. The selected V6 shoe is animated through a 36 mm vertical drop and 10 mm maximum radial clearance slide. A separate exact-triangle yaw sweep is pending in the validator. The full stowed-to-deployed sequence is not validated: the selected arm remains at deployed telescope length during the isolated yaw test, and compact storage of the new tip stage is not designed. Stage-internal fits, continuous-time collision between samples, structural strength, load, screw torque, guide tolerance, locking, actuator and vehicle-lifting safety remain unvalidated.',
 'renders':renders
}
REPORT.parent.mkdir(parents=True,exist_ok=True); REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
DOC.parent.mkdir(parents=True,exist_ok=True); DOC.write_text('''# Front-left tip drop stage — opposite arm stowed V3

## Current assembly state
The selected front-left V6 arm/telescope is shown in its deployed reference pose, raised 36 mm, with the V6 conformal shoe and new two-axis tip-drop stage. The opposing front-left arm, telescope and conformal shoe have been replaced by their actual stored meshes from the stowed V3 scene.

## Design decision
The selected arm retains its 563.92 mm outer deployed reach and 503.92 mm telescope reference. The opposing arm is stored so it no longer blocks the selected arm's yaw corridor. The stored replacement uses the existing retracted arm/telescope and stowed conformal shoe geometry.

## End-effector stage
- Vertical stroke: 36 mm.
- Two Ø6 mm vertical guides, 28 mm spacing, 66 mm guide length.
- M5 screw concept.
- Radial clearance stroke: 10 mm on +Y.
- The moving payload is the actual V6 offset link, lift stem, spherical seat, rubber and backing.

## Motion path
| Frame | Vertical drop | +Y clearance shift |
|---:|---:|---:|
| 34 | 0 mm | 10 mm |
| 44 | 4.5 mm | 8 mm |
| 54 | 9 mm | 8 mm |
| 64 | 13.5 mm | 6 mm |
| 74 | 18 mm | 6 mm |
| 84 | 22.5 mm | 4 mm |
| 94 | 27 mm | 4 mm |
| 104 | 31.5 mm | 2 mm |
| 114 | 36 mm | 0 mm |

## Validation
The end-effector path is checked at 37 positions, one millimetre per step, using exact triangle intersections against the rest of the scene. The accompanying validator also runs a 91-state, 1-degree increment yaw clearance sweep with the opposing arm in its actual stowed V3 configuration.

Important limitation: the isolated yaw test keeps the selected arm at its fully deployed telescope length. At yaw 0 that geometry extends beyond the nominal compact base envelope, and the tip stage itself is not yet folded into the stowed envelope. Therefore, the yaw test isolates the interference caused by the opposing deployed arm; it is not a complete stowed-to-deployed sequence. The next design task is to retract the selected telescope before pivot and provide a compact folded storage position for the tip stage.

## Limits
This is a CAD/kinematic concept, not a manufacturing release. It does not validate continuous collision between samples, stage-internal sliding fits, telescope actuation, locking, load, strength, fatigue, tyre deformation, suspension movement or vehicle-lifting safety.

## Final deliverables
- Scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_tip_drop_stage_v3.blend
- Builder: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_front_arm_tip_drop_stage_v3.py
- Collision validator: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/validate_front_arm_tip_drop_stage_v3.py
- Reports: cad/reports/robot/front_arm_tip_drop_stage_v3.json and cad/reports/robot/front_arm_tip_drop_stage_v3_collision_validation.json
- Renders: assets/renders/elantra_se_2025_compact_v2_tip_drop_v3/
''',encoding='utf-8')
print(json.dumps(report,indent=2,ensure_ascii=False))
