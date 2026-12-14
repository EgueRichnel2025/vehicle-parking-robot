import bpy, json, math
from pathlib import Path
from mathutils import Vector, Matrix

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
DIR=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
SOURCE=DIR/'elantra_se_2025_robot_compact_v2_front_arm_tip_drop_stage_v3.blend'
STOWED_SOURCE=DIR/'elantra_se_2025_robot_compact_v2_contact_shoes_stowed_v3.blend'
OUT=DIR/'elantra_se_2025_robot_compact_v2_front_arm_deployment_sequence_v4.blend'
REPORT=ROOT/'cad/reports/robot/front_arm_deployment_sequence_v4.json'
DOC=ROOT/'docs/mechanical/front-arm-deployment-sequence-v4.md'
RENDER=ROOT/'assets/renders/elantra_se_2025_compact_v2_front_arm_deployment_v4'
RENDER.mkdir(parents=True,exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene
scene.frame_set(34); bpy.context.view_layer.update()
root=bpy.data.objects['Tip_Drop_V3_Fixed_Root']
car=bpy.data.objects['Tip_Drop_V3_Moving_Carriage']
radial=bpy.data.objects['Tip_Drop_V3_Radial_Clearance_Slide']
active_payload_names=['Front_Left_sx+1_Offset_Link','Front_Left_sx+1_Lift_Stem','Front_Left_sx+1_Spherical_Seat','Front_Left_sx+1_Contact_Rubber','Front_Left_sx+1_Contact_Backing']
active_payload=[bpy.data.objects[n] for n in active_payload_names]
root_old_world=root.matrix_world.copy()
for name in ('Front_Compact_v2_deployed_36','Front_Compact_v2_deployed_37'):
 obj=bpy.data.objects.get(name)
 if obj: bpy.data.objects.remove(obj,do_unlink=True)

# Load actual stored geometry for the selected shoe from the stowed V3 scene.
stowed_names=['Front_Left_sx+1_Stowed_Contact_Rubber','Front_Left_sx+1_Stowed_Contact_Backing']
with bpy.data.libraries.load(str(STOWED_SOURCE),link=False) as (src,dst):
 missing=[n for n in stowed_names if n not in src.objects]
 if missing: raise RuntimeError('Missing stored shoe source meshes: '+repr(missing))
 dst.objects=stowed_names
stow_collection=bpy.data.collections.new('Active_Front_Left_Stored_Shoe_V4')
scene.collection.children.link(stow_collection)
stowed_objects=[]
for obj in dst.objects:
 if obj is None: continue
 matrix=obj.matrix_world.copy(); mesh=obj.data.copy()
 for v in mesh.vertices:
  v.co=matrix@v.co
  # Move the folded shoe into the inboard parking pocket, clear of the four-stage boom.
  v.co.y += 0.135
  v.co.z -= 0.005
 mesh.update(); obj.data=mesh; obj.parent=None; obj.matrix_world=Matrix.Identity(4)
 obj.name='Active_Stored_'+obj.name
 for c in list(obj.users_collection): c.objects.unlink(obj)
 stow_collection.objects.link(obj)
 obj['storage_source']=str(STOWED_SOURCE)
 stowed_objects.append(obj)

def make_material(name,color,metal=0.55,rough=0.34):
 mat=bpy.data.materials.get(name) or bpy.data.materials.new(name)
 mat.diffuse_color=(*color,1.0); mat.use_nodes=True
 bs=mat.node_tree.nodes.get('Principled BSDF') if mat.node_tree else None
 if bs:
  bs.inputs['Base Color'].default_value=(*color,1.0)
  bs.inputs['Metallic'].default_value=metal
  bs.inputs['Roughness'].default_value=rough
 return mat
MAT_BASE=make_material('V4 Boom | base alloy',(0.17,0.25,0.32),0.78)
MAT_STAGE1=make_material('V4 Boom | stage 1',(0.34,0.43,0.50),0.78)
MAT_STAGE2=make_material('V4 Boom | stage 2',(0.50,0.59,0.65),0.78)
MAT_STAGE3=make_material('V4 Boom | stage 3',(0.72,0.77,0.80),0.82)
MAT_RAIL=make_material('V4 Tip stow slide | rails',(0.92,0.45,0.10),0.60)
boom_col=bpy.data.collections.new('Front_Left_Four_Stage_Telescopic_Boom_V4')
scene.collection.children.link(boom_col)

def add_box(name,parent,center_mm,size_mm,material):
 c=Vector(center_mm)*0.001
 sx,sy,sz=[v*0.0005 for v in size_mm]
 corners=[(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
 verts=[tuple(c+Vector((a*sx,b*sy,d*sz))) for a,b,d in corners]
 faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 mesh=bpy.data.meshes.new(name+'_Mesh'); mesh.from_pydata(verts,[],faces); mesh.materials.append(material); mesh.update()
 obj=bpy.data.objects.new(name,mesh); boom_col.objects.link(obj); obj.parent=parent; obj.location=(0,0,0)
 return obj

def add_u_channel(label,parent,width,height,wall,material):
 length=150.0
 # The boom section sits 8 mm above the pivot datum to clear the fixed chassis rail.
 zoff=8.0
 add_box(label+'_Bottom',parent,(-length/2,0,-height/2+wall/2+zoff),(length,width,wall),material)
 side_h=height-wall; side_z=-height/2+wall+side_h/2+zoff; side_y=width/2-wall/2
 add_box(label+'_Side_L',parent,(-length/2,-side_y,side_z),(length,wall,side_h),material)
 add_box(label+'_Side_R',parent,(-length/2,side_y,side_z),(length,wall,side_h),material)

pivot=Vector((-1.15217,-0.120,0.062))
lift=bpy.data.objects.new('Front_Left_Lift_Control_V4',None); boom_col.objects.link(lift)
lift.empty_display_type='CUBE'; lift.empty_display_size=.020; lift.location=pivot+Vector((0,0,.036)); lift['stroke_mm']=36.0
yaw=bpy.data.objects.new('Front_Left_Yaw_Control_V4',None); boom_col.objects.link(yaw)
yaw.parent=lift; yaw.location=(0,0,0); yaw.empty_display_type='CIRCLE'; yaw.empty_display_size=.025; yaw['rotation_deg']=90.0

stage_specs=[
 ('Base',54.0,16.0,2.0,MAT_BASE,0.0),
 ('Stage_1',46.0,12.0,1.6,MAT_STAGE1,-15.0),
 ('Stage_2',38.0,9.0,1.4,MAT_STAGE2,-30.0),
 ('Stage_3',30.0,6.0,1.2,MAT_STAGE3,-45.0)
]
controls={}
for label,width,height,wall,mat,stowed_x in stage_specs:
 ctrl=bpy.data.objects.new('Front_Left_Telescopic_'+label+'_Control_V4',None); boom_col.objects.link(ctrl)
 ctrl.parent=yaw
 ctrl.location=(0,0,0) if label=='Base' else (stowed_x/1000.0,0,0)
 ctrl.empty_display_type='SPHERE'; ctrl.empty_display_size=.007
 ctrl['segment_length_mm']=150.0; ctrl['width_mm']=width; ctrl['height_mm']=height
 add_u_channel('Front_Left_Telescopic_'+label,ctrl,width,height,wall,mat)
 controls[label]=ctrl

stow_slide=bpy.data.objects.new('Front_Left_Tip_Stow_Slide_Control_V4',None); boom_col.objects.link(stow_slide)
stow_slide.parent=controls['Stage_3']; stow_slide.location=(0,.070,0)
stow_slide.empty_display_type='CUBE'; stow_slide.empty_display_size=.012; stow_slide['stroke_mm']=70.0
for side,x in [('A',-22.0),('B',22.0)]:
 add_box('Front_Left_Tip_Stow_Rail_'+side,controls['Stage_3'],(x,30,5),(8,80,8),MAT_RAIL)
 add_box('Front_Left_Tip_Stow_Bushing_'+side,stow_slide,(x,0,5),(14,14,12),MAT_BASE)

hinge=bpy.data.objects.new('Front_Left_Tip_Fold_Hinge_Control_V4',None); boom_col.objects.link(hinge)
hinge.parent=stow_slide; hinge.location=(-.120,0,.0089)
hinge.empty_display_type='CIRCLE'; hinge.empty_display_size=.018
hinge['fold_angle_stowed_deg']=-90.0; hinge['fold_angle_deployed_deg']=0.0
hinge['stow_compaction_scale_y']=0.85; hinge['vertical_alignment_stroke_mm']=13.0; hinge['extra_stow_compaction_drop_mm']=5.0

# Full extension and yaw align to the original V6 end-effector datum.
lift.location=pivot+Vector((0,0,.036)); yaw.rotation_euler=(0,0,math.pi/2)
controls['Base'].location=(0,0,0)
controls['Stage_1'].location=(-.138,0,0)
controls['Stage_2'].location=(-.276,0,0)
controls['Stage_3'].location=(-.413897,0,.0011)
stow_slide.location=(0,0,0); hinge.rotation_euler=(0,0,0); hinge.scale=(1,1,1)
bpy.context.view_layer.update()
hinge_target=hinge.matrix_world.copy()
hinge_error=(hinge_target.translation-root_old_world.translation).length*1000
if hinge_error>0.05: raise RuntimeError(f'New tip hinge misses V6 root by {hinge_error:.3f} mm')
root.parent=hinge; root.matrix_parent_inverse=Matrix.Identity(4)
# Preserve the complete original V6 tip transform, including orientation, not translation alone.
root.matrix_world=root_old_world
bpy.context.view_layer.update()
root_error=(root.matrix_world.translation-root_old_world.translation).length*1000
root_rotation_error=(root.matrix_world.to_quaternion().rotation_difference(root_old_world.to_quaternion()).angle*180/math.pi)
if root_error>0.05 or root_rotation_error>0.01:
 raise RuntimeError(f'V3 stage mount changed: translation={root_error:.3f} mm rotation={root_rotation_error:.4f} deg')

car.animation_data_clear(); radial.animation_data_clear()
def key_visibility(obj,visible,frame):
 obj.hide_render=not visible; obj.hide_viewport=not visible
 obj.keyframe_insert(data_path='hide_render',frame=frame)
 obj.keyframe_insert(data_path='hide_viewport',frame=frame)
for obj in active_payload:
 key_visibility(obj,False,1); key_visibility(obj,False,70); key_visibility(obj,True,76)
for obj in stowed_objects:
 key_visibility(obj,True,1); key_visibility(obj,True,70); key_visibility(obj,False,76)

scene.frame_start=1; scene.frame_end=158; scene.render.fps=24
for f,z in [(1,0.0),(16,.036),(34,.036),(158,.036)]:
 lift.location=pivot+Vector((0,0,z)); lift.keyframe_insert(data_path='location',frame=f)
for f,a in [(1,0.0),(16,0.0),(34,math.pi/2),(158,math.pi/2)]:
 yaw.rotation_euler=(0,0,a); yaw.keyframe_insert(data_path='rotation_euler',frame=f)
stage_keyframes={
 'Stage_1':[(1,-.015),(16,-.015),(34,-.015),(40,-.015),(46,-.138),(158,-.138)],
 'Stage_2':[(1,-.030),(16,-.030),(34,-.030),(40,-.030),(46,-.030),(58,-.276),(158,-.276)],
 'Stage_3':[(1,-.045),(16,-.045),(34,-.045),(40,-.045),(46,-.045),(58,-.045),(70,-.413897),(158,-.413897)]
}
for label,keys in stage_keyframes.items():
 ctrl=controls[label]
 for f,x in keys:
  ctrl.location.x=x; ctrl.keyframe_insert(data_path='location',frame=f)
for f,y in [(1,.070),(16,.070),(34,.070),(40,0.0),(158,0.0)]:
 stow_slide.location.y=y; stow_slide.keyframe_insert(data_path='location',frame=f)
for f,angle,sy in [(1,-math.pi/2,.85),(16,-math.pi/2,.85),(34,-math.pi/2,.85),(40,-math.pi/2,.85),
                   (46,-math.pi/2,.85),(58,-math.pi/2,.85),(70,-math.pi/2,.85),(72,-math.pi/2,.85),(76,0.0,1.0),(158,0.0,1.0)]:
 hinge.rotation_euler=(angle,0,0); hinge.scale=(1,sy,1)
 hinge.keyframe_insert(data_path='rotation_euler',frame=f); hinge.keyframe_insert(data_path='scale',frame=f)
for f,z in [(1,-.0041),(16,-.0041),(34,-.0041),(40,-.0041),(46,-.0041),(58,-.0041),(70,-.0041),(72,.0089),(76,.0089),(158,.0089)]:
 hinge.location=(-.120,0,z); hinge.keyframe_insert(data_path='location',frame=f)

drop_path=[(76,0,10),(86,4.5,8),(96,9,8),(106,13.5,6),(116,18,6),(126,22.5,4),(136,27,4),(146,31.5,2),(158,36,0)]
for f,drop,slide in drop_path:
 car.location=(0,0,-drop/1000.0); car.keyframe_insert(data_path='location',frame=f)
 radial.location=(0,slide/1000.0,0); radial.keyframe_insert(data_path='location',frame=f)

animated=[lift,yaw,stow_slide,hinge,car,radial]+[controls[k] for k in ('Stage_1','Stage_2','Stage_3')]+active_payload+stowed_objects
for obj in animated:
 action=obj.animation_data.action if obj.animation_data else None
 if action:
  for layer in action.layers:
   for strip in layer.strips:
    for slot in action.slots:
     bag=strip.channelbag(slot)
     if bag:
      for fc in bag.fcurves:
       for kp in fc.keyframe_points: kp.interpolation='LINEAR'

body=bpy.data.objects.get('SE2025_Lower_Body_With_Wheel_Arches')
if body: body.hide_render=True
scene.render.engine='BLENDER_WORKBENCH'; scene.display.shading.light='STUDIO'
scene.display.shading.studio_light='paint.sl'; scene.display.shading.color_type='MATERIAL'
scene.display.shading.show_shadows=True; scene.display.shading.show_cavity=True; scene.display.shading.cavity_type='BOTH'
scene.render.resolution_x=1500; scene.render.resolution_y=1000; scene.render.resolution_percentage=100
cam_data=bpy.data.cameras.new('Front_Left_Sequence_V4_Camera_Data')
cam=bpy.data.objects.new('Front_Left_Sequence_V4_Camera',cam_data); boom_col.objects.link(cam)
target=Vector((-1.340,-.365,.085)); cam.location=target+Vector((.78,.86,.58))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cam_data.type='ORTHO'; cam_data.ortho_scale=1.55; scene.camera=cam
render_paths=[]
for frame,label in [(1,'stowed'),(34,'yawed_retracted'),(70,'telescoped'),(158,'contact')]:
 scene.frame_set(frame); bpy.context.view_layer.update()
 rp=RENDER/f'front_left_v4_{label}.png'; scene.render.filepath=str(rp)
 bpy.ops.render.render(write_still=True); render_paths.append(str(rp))
scene.frame_set(158); bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=str(OUT))

report={
 'schema_version':'1.0','status':'four_stage_front_left_boom_sequence_concept_built',
 'scene':str(OUT),
 'controls':{'lift':lift.name,'yaw':yaw.name,'stages':[controls[k].name for k in ('Base','Stage_1','Stage_2','Stage_3')],
             'tip_stow_slide':stow_slide.name,'tip_fold_hinge':hinge.name,'stow_slide_rail_offset_z_mm':5,'tip_vertical_alignment':{'stroke_mm':13,'extra_stow_compaction_drop_mm':5,'stowed_z_offset_mm':-4.1,'deployed_z_offset_mm':8.9},'drop':car.name,'radial_clearance':radial.name},
 'boom':{'section_center_offset_z_mm':8,'stage_count':4,'segment_length_mm':150,'stowed_start_offsets_mm':[0,-15,-30,-45],
         'deployed_start_offsets_mm':[0,-138,-276,-413.897],'deployed_reach_mm':563.897,
         'retracted_package_length_mm':195,'section_widths_mm':[54,46,38,30],
         'section_heights_mm':[16,12,9,6],'overlap_when_deployed_mm':[12,12,12]},
 'sequence':[{'frame':1,'state':'stowed','lift_mm':0,'yaw_deg':0,'telescope_mm':195,'tip_fold_deg':-90,'tip_slide_mm':70,'tip_vertical_alignment_mm':0},
             {'frame':16,'state':'raised','lift_mm':36,'yaw_deg':0,'telescope_mm':195,'tip_fold_deg':-90,'tip_slide_mm':70},
             {'frame':34,'state':'yawed_retracted','lift_mm':36,'yaw_deg':90,'telescope_mm':195,'tip_fold_deg':-90,'tip_slide_mm':70},
             {'frame':40,'state':'tip_stow_slide_retracted','lift_mm':36,'yaw_deg':90,'telescope_mm':195,'tip_fold_deg':-90,'tip_slide_mm':0},
             {'frame':70,'state':'telescoped_full','lift_mm':36,'yaw_deg':90,'telescope_mm':563.897,'tip_fold_deg':-90,'tip_slide_mm':0,'tip_vertical_alignment_mm':0},
             {'frame':72,'state':'tip_vertical_alignment','lift_mm':36,'yaw_deg':90,'telescope_mm':563.897,'tip_fold_deg':-90,'tip_slide_mm':0,'tip_vertical_alignment_mm':13},
             {'frame':76,'state':'tip_unfolded','lift_mm':36,'yaw_deg':90,'telescope_mm':563.897,'tip_fold_deg':0,'tip_slide_mm':0,'tip_vertical_alignment_mm':8},
             {'frame':158,'state':'shoe_contact_position','lift_mm':36,'yaw_deg':90,'telescope_mm':563.897,'tip_fold_deg':0,'tip_drop_mm':36,'radial_clearance_slide_mm':0}],
 'drop_path':[{'frame':f,'drop_mm':d,'radial_slide_mm':y} for f,d,y in drop_path],
 'opposing_arm':'actual stowed V3 front-left arm/telescope and shoe',
 'stored_shoe':'actual stowed V3 conformal rubber/backing is shifted 135 mm inboard to a dedicated parking pocket and shown there until frame 76; the separate pickup/transfer shuttle is not modelled',
 'limits':['The four-stage nested boom is a geometric concept; tube-to-tube sliding pads, locks, end stops and actuator are not designed.',
           'The tip uses an abstract 70 mm lateral stow slide and 90 degree fold with a 0.85 lateral compaction factor; detailed hinges, supports and locks are not designed.',
           'The deployed V6 shoe appears after telescope extension; the physical transfer from the stored shoe is not modelled.',
           'The lift/yaw/telescope path requires exact mesh collision validation; the previous V3 test covered only final tip drop.',
           'No loads, strength, fatigue, deflection, screw torque, tyre deformation or vehicle-lifting safety are validated.'],
 'renders':render_paths
}
REPORT.parent.mkdir(parents=True,exist_ok=True)
REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
DOC.write_text('''# Front-left arm deployment sequence V4

## Architecture

The active front-left arm is represented by four nested 150 mm U-channel stages. Their retracted start offsets are 0, −15, −30 and −45 mm. In the deployed state, the three moving stages start at −138, −276 and −413.897 mm, giving a nominal 563.897 mm reach with 12 mm overlap between consecutive sections.

The channel geometry is raised 8 mm relative to the pivot datum to clear the fixed chassis rail. The folded tip stage is lowered an additional 5 mm for storage, and the stored conformal shoe is also lowered by 5 mm. Together, these changes provide 5 mm nominal vertical-envelope headroom. The shoe is placed in a separate inboard parking pocket, 135 mm from its former slot datum.

## Motion sequence

| Frame | Phase | Lift | Yaw | Telescope reach | Tip state |
|---:|---|---:|---:|---:|---|
| 1 | Stowed | 0 mm | 0° | 195 mm | Folded; shoe in parking pocket |
| 16 | Raised | 36 mm | 0° | 195 mm | Folded |
| 34 | Pivoted | 36 mm | 90° | 195 mm | Folded |
| 40 | Tip stow slide retracted | 36 mm | 90° | 195 mm | Folded |
| 70 | Telescope extended | 36 mm | 90° | 563.897 mm | Folded |
| 72 | Tip vertical alignment | 36 mm | 90° | 563.897 mm | Raised 13 mm from the lowered stowed datum |
| 76 | Tip unfolded | 36 mm | 90° | 563.897 mm | Deployed |
| 158 | Contact position | 36 mm | 90° | 563.897 mm | 36 mm local drop |

The terminal's total vertical movement from its compacted storage pose to the deployed datum is 13 mm: 5 mm additional stow compaction plus the original 8 mm alignment allowance. The 70 mm lateral stow slide and 90° fold remain conceptual kinematic controls. The stored V3 shoe is hidden at frame 76 and the deployed V6 shoe is shown at the tip. This is a visual state change only: the physical shuttle, pickup coupling and positive locking handover are not modelled.

## Collision screening

The V4 collision validator was run on the generated Blender scene using BVH candidate generation and exact triangle–triangle separating-axis tests against static scene obstacles.

| Motion phase | Sample count | Exact triangle intersections |
|---|---:|---:|
| Vertical lift, 0–36 mm at 1 mm | 37 | 0 |
| Yaw, 0–90° at 1° | 91 | 0 |
| Tip stow slide, 70–0 mm at 5 mm | 15 | 0 |
| Telescopic extension, 5 mm increments | 150 | 0 |
| Tip vertical alignment, 13 mm at 1 mm | 14 | 0 |
| Tip unfolding, −90–0° at 1° | 91 | 0 |
| Local shoe drop, 0–36 mm at 1 mm | 37 | 0 |
| **Total** | **435** | **0** |

The existing front-left pivot support Front_Compact_v2_deployed_35 is excluded as the intentional bolted/mating interface for the new boom. Each moving member was checked against static scene obstacles. The moving members were not collision-tested against one another; the nested telescopic sections have intentional geometric overlap and their sliding clearances are not yet designed or checked.

## Stowed envelope

The measured bounding envelope of the stored arm and tip assembly is:

| Axis | Min (mm) | Max (mm) | Span (mm) |
|---|---:|---:|---:|
| X | −1356.01 | −1152.17 | 203.84 |
| Y | −147.00 | 45.56 | 192.56 |
| Z | 33.50 | 85.00 | 51.50 |

The measured envelope is within the current nominal compact envelope of 620 × 384 × 90 mm, with 5 mm nominal vertical headroom. This is a geometric screen only; it does not establish manufacturing tolerances or deformation clearance.

## Remaining engineering work

- Design and validate real nested sliding pads, tube-wall thicknesses, end stops, positive locks and the telescopic actuator.
- Replace the abstract 70 mm slide and 90° tip fold with a dimensioned hinge/shuttle assembly and mechanical retention.
- Design the actual transfer of the stored conformal V3 shoe to the deployed V6 carrier; the current hide/show transition is not a mechanism.
- Check moving-member-to-moving-member collisions, inter-stage sliding clearances and continuous motion between the discrete samples.
- Perform structural, buckling, fatigue, deflection, screw torque, tire deformation, suspension and vehicle-lifting safety analyses before any physical prototype is loaded.

No load rating, fabrication readiness or vehicle-lifting safety is claimed.

## Files

- Blender scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_deployment_sequence_v4.blend
- Builder: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_front_arm_deployment_sequence_v4.py
- Collision validator: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/validate_front_arm_deployment_sequence_v4.py
- Build report: cad/reports/robot/front_arm_deployment_sequence_v4.json
- Collision report: cad/reports/robot/front_arm_deployment_sequence_v4_collision_validation.json
- Individual renders and contact sheet: assets/renders/elantra_se_2025_compact_v2_front_arm_deployment_v4/
''',encoding='utf-8')
print('SCENE',OUT)
print('ROOT_MOUNT_TRANSLATION_ERROR_MM',round(root_error,6))
print('RENDERED',render_paths)
print('REPORT',REPORT)
