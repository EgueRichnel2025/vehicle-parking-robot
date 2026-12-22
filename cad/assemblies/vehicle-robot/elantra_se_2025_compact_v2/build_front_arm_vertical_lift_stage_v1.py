#!/usr/bin/env python3
"""Build an animated 32 mm vertical-lift + 90-degree arm-pivot concept.

The original V2.4 source scene remains untouched. Moving parts are copied into
world-space meshes and driven by separate lift and pivot controls so the lift
carriage does not rotate with the arm.
"""
import bpy, json, math
from pathlib import Path
from mathutils import Vector
ROOT=Path('/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
DIR=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
SOURCE=DIR/'elantra_se_2025_robot_compact_v2_first_arm_module_integration_v2_4.blend'
OUTPUT=DIR/'elantra_se_2025_robot_compact_v2_front_arm_vertical_lift_stage_v1.blend'
REPORT=ROOT/'cad/reports/robot/front_arm_vertical_lift_stage_v1.json'
DOC=ROOT/'docs/mechanical/front-arm-vertical-lift-stage-v1.md'
RENDER_DIR=ROOT/'assets/renders/elantra_se_2025_compact_v2_vertical_lift_v1'
RENDER_DIR.mkdir(parents=True,exist_ok=True)
MM=0.001
PIVOT_MM=(-1152.0,-120.0,62.0)
PIVOT=Vector(PIVOT_MM)*MM
LIFT_MM=32.0
FRAME_STOW=1; FRAME_LIFT=16; FRAME_ROTATE=34; FRAME_END=40
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene
scene.frame_set(1)
arm=bpy.data.objects.get('Front_Compact_v2_retracted_35')
telescope=bpy.data.objects.get('Front_Compact_v2_retracted_36')
module_root=bpy.data.objects.get('First_Arm_Module_Mount_Reference')
if not all((arm,telescope,module_root)): raise RuntimeError('Required source parts are missing')
def descendant(o,root):
 p=o.parent
 while p:
  if p==root:return True
  p=p.parent
 return False
moving={arm,telescope}
for o in scene.objects:
 if o.type=='MESH' and descendant(o,module_root): moving.add(o)
for cn in ('Arm_to_End_Effector_Mount_V2_2','Arm_to_End_Effector_Mount_V2_4'):
 c=bpy.data.collections.get(cn)
 if c: moving.update(o for o in c.objects if o.type=='MESH')
for n in ('Slide_Lock_Pin_6mm','Slide_Lock_Stop_Tab','Front_Compact_v2_retracted_34'):
 o=bpy.data.objects.get(n)
 if o and o.type=='MESH':moving.add(o)
# Fixed hinge mount plate 33 belongs to the translating carriage, not the rotor.
carriage_mount=bpy.data.objects.get('Front_Compact_v2_retracted_33')
# Build two distinct motion controls: Z elevator, then yaw rotor.
col=bpy.data.collections.new('Front_Left_Vertical_Lift_Stage_V1')
scene.collection.children.link(col)
lift=bpy.data.objects.new('Vertical_Lift_Carriage_Control_32mm',None); col.objects.link(lift)
lift.location=PIVOT; lift.empty_display_type='CUBE'; lift.empty_display_size=0.018
lift['stroke_mm']=LIFT_MM; lift['axis']='World Z'; lift['function']='Raise arm pivot above drive-wheel envelope before yaw deployment'
rotor=bpy.data.objects.new('Arm_Yaw_Pivot_Control_90deg',None); col.objects.link(rotor)
rotor.parent=lift; rotor.location=(0,0,0); rotor.empty_display_type='CIRCLE'; rotor.empty_display_size=0.025
rotor['rotation_deg']=90.0; rotor['axis']='World Z'; rotor['function']='Swing arm outward after vertical lift'
# World-space evaluated mesh snapshots copied into local coordinates about PIVOT.
def duplicate_as_child(src,parent,prefix):
 ev=src.evaluated_get(bpy.context.evaluated_depsgraph_get())
 me=ev.to_mesh()
 verts=[tuple((ev.matrix_world @ v.co)-PIVOT) for v in me.vertices]
 faces=[tuple(poly.vertices) for poly in me.polygons]
 nm=bpy.data.meshes.new(prefix+src.name+'_Mesh'); nm.from_pydata(verts,[],faces); nm.validate(); nm.update()
 for mat in src.data.materials:
  if mat:nm.materials.append(mat)
 for i,p in enumerate(src.data.polygons):
  if i<len(nm.polygons):
   nm.polygons[i].material_index=p.material_index; nm.polygons[i].use_smooth=p.use_smooth
 ev.to_mesh_clear()
 ob=bpy.data.objects.new(prefix+src.name,nm); col.objects.link(ob)
 ob.parent=parent; ob.matrix_parent_inverse.identity(); ob.location=(0,0,0); ob.rotation_euler=(0,0,0); ob.scale=(1,1,1)
 src.hide_render=True; src.hide_set(True)
 return ob
# Copy the pivot mount base plate to the translating carriage without yaw rotation.
if carriage_mount:
 duplicate_as_child(carriage_mount,lift,'LiftCarriage_')
# All other moving parts rotate together about the elevated pivot.
clones=[]
for o in sorted(moving,key=lambda x:x.name):
 clones.append(duplicate_as_child(o,rotor,'YawMoving_'))
# Utility: construct a box mesh in coordinates local to the lift pivot.
def box_obj(name,center_mm,size_mm,parent,material):
 c=Vector(center_mm); s=Vector(size_mm)/2
 corners=[(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
 verts=[tuple((c+Vector(k)*s-PIVOT)*MM) for k in corners]
 faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 me=bpy.data.meshes.new(name+'_Mesh'); me.from_pydata(verts,[],faces); me.validate(); me.update()
 if material:me.materials.append(material)
 ob=bpy.data.objects.new(name,me); col.objects.link(ob); ob.parent=parent; ob.matrix_parent_inverse.identity(); ob.location=(0,0,0)
 return ob
def cyl_obj(name,center_mm,radius_mm,length_mm,axis,parent,material,n=40):
 c=Vector(center_mm); d=Vector(axis).normalized(); ref=Vector((1,0,0)) if abs(d.x)<0.9 else Vector((0,1,0)); u=d.cross(ref).normalized(); v=d.cross(u).normalized()
 verts=[]
 for sign in (-1,1):
  for i in range(n):
   t=2*math.pi*i/n; p=c+d*(sign*length_mm/2)+radius_mm*(u*math.cos(t)+v*math.sin(t)); verts.append(tuple((p-PIVOT)*MM))
 faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
 for i in range(n):j=(i+1)%n;faces.append((i,j,n+j,n+i))
 me=bpy.data.meshes.new(name+'_Mesh');me.from_pydata(verts,[],faces);me.validate();me.update()
 if material:me.materials.append(material)
 ob=bpy.data.objects.new(name,me);col.objects.link(ob);ob.parent=parent;ob.matrix_parent_inverse.identity();ob.location=(0,0,0)
 return ob
# Materials are deliberately plain for clear engineering inspection.
def make_mat(name,color,metal=0.55):
 m=bpy.data.materials.get(name) or bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF')
 if bs:bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=0.34
 return m
STEEL=make_mat('Lift Stage | steel',(0.18,0.26,0.34),0.78)
GUIDE=make_mat('Lift Stage | hardened guide steel',(0.62,0.68,0.73),0.82)
ACCENT=make_mat('Lift Stage | actuator detail',(0.92,0.42,0.08),0.45)
# Static anchor plate and two vertical Ø8 guide rods, fixed to the chassis side rail.
box_obj('LiftStage_Base_Saddle_122x42x6',(-1131,-128,49),(122,42,6),None,STEEL)
# Fixed frame supports the rods from z54 to z110.
for name,x in [('A',-1110),('B',-1088)]:
 cyl_obj('LiftStage_Vertical_Guide_Rod_'+name,(x,-128,81),4.0,58.0,(0,0,1),None,GUIDE)
 box_obj('LiftStage_Guide_Rod_Lower_Support_'+name,(x,-128,55),(14,18,6),None,STEEL)
 box_obj('LiftStage_Guide_Rod_Upper_Support_'+name,(x,-128,108),(14,18,4),None,STEEL)
# Moving cantilever carriage and two sliding bearing blocks; they rise but do not yaw.
box_obj('LiftStage_Cantilever_Carriage_Plate',(-1131,-128,49),(122,42,6),lift,STEEL)
for name,x in [('A',-1110),('B',-1088)]:
 box_obj('LiftStage_Sliding_Bearing_Block_'+name,(x,-128,60),(18,18,16),lift,STEEL)
# Central M6 lead screw and moving nut block drive the 32 mm lift.
cyl_obj('LiftStage_Lead_Screw_M6',(-1099,-128,81),3.0,58.0,(0,0,1),None,GUIDE)
box_obj('LiftStage_Lead_Screw_Nut_Block',(-1099,-128,60),(12,12,8),lift,ACCENT)
# Add simple captive end nuts to guide rods as visible retention details.
for name,x in [('A',-1110),('B',-1088)]:
 cyl_obj('LiftStage_Guide_Rod_Lower_Retainer_'+name,(x,-128,54),5.5,2.0,(0,0,1),None,ACCENT)
 cyl_obj('LiftStage_Guide_Rod_Upper_Retainer_'+name,(x,-128,110),5.5,2.0,(0,0,1),None,ACCENT)
# Animate lift first, then yaw. Linear interpolation makes the intended order explicit.
for f,z in [(FRAME_STOW,PIVOT.z),(FRAME_LIFT,PIVOT.z+LIFT_MM*MM),(FRAME_ROTATE,PIVOT.z+LIFT_MM*MM),(FRAME_END,PIVOT.z+LIFT_MM*MM)]:
 lift.location=(PIVOT.x,PIVOT.y,z);lift.keyframe_insert(data_path='location',frame=f)
for f,ang in [(FRAME_STOW,0.0),(FRAME_LIFT,0.0),(FRAME_ROTATE,math.pi/2),(FRAME_END,math.pi/2)]:
 rotor.rotation_euler=(0,0,ang);rotor.keyframe_insert(data_path='rotation_euler',frame=f)
for ob in (lift,rotor):
 if ob.animation_data and ob.animation_data.action:
  try:
   for fc in ob.animation_data.action.fcurves:
    for kp in fc.keyframe_points:kp.interpolation='LINEAR'
  except Exception:pass
scene.frame_start=1;scene.frame_end=FRAME_END;scene.render.fps=24
# A clean close-up inspection camera for the pivot/elevator module.
cam_data=bpy.data.cameras.new('Vertical_Lift_Stage_Closeup_Camera_Data');cam=bpy.data.objects.new('Vertical_Lift_Stage_Closeup_Camera',cam_data);col.objects.link(cam)
cam.location=(-0.88,-0.43,0.31);target=Vector((-1.17,-0.16,0.105));cam.rotation_euler=(target-Vector(cam.location)).to_track_quat('-Z','Y').to_euler();cam_data.type='ORTHO';cam_data.ortho_scale=0.48;scene.camera=cam
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.studio_light='paint.sl';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.display.shading.cavity_type='BOTH';scene.display.shading.curvature_ridge_factor=1.2;scene.display.shading.curvature_valley_factor=1.0
scene.render.resolution_x=1400;scene.render.resolution_y=1000;scene.render.resolution_percentage=75;scene.render.image_settings.file_format='PNG'
# Save before rendering so the animated geometry remains available if a render fails.
scene.frame_set(FRAME_STOW);bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
renders=[]
for f,label in [(FRAME_STOW,'stowed'),(FRAME_LIFT,'lifted_32mm'),(FRAME_ROTATE,'lifted_and_pivoted_90deg')]:
 scene.frame_set(f);path=RENDER_DIR/f'vertical_lift_stage_{label}.png';scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);renders.append(str(path))
report={
 'schema_version':'1.0','status':'vertical_lift_stage_v1_created',
 'source_scene':str(SOURCE),'output_scene':str(OUTPUT),
 'trajectory':[
  {'frame':FRAME_STOW,'state':'stowed','lift_mm':0,'yaw_deg':0},
  {'frame':FRAME_LIFT,'state':'lifted','lift_mm':32,'yaw_deg':0},
  {'frame':FRAME_ROTATE,'state':'lifted_and_pivoted','lift_mm':32,'yaw_deg':90}
 ],
 'lift_stage':{'stroke_mm':32,'axis':'Z','guide_rods':2,'guide_rod_diameter_mm':8,'guide_rod_spacing_mm':22,'lead_screw_diameter_mm':6,'carriage_plate_mm':[122,42,6],'fixed_guide_rod_span_z_mm':[52,110]},
 'pivot':{'axis':'Z','rotation_deg':90,'origin_mm':list(PIVOT_MM)},
 'collision_screen_reference':str(ROOT/'simulation/results/first_arm_vertical_clearance_sweep_v1.json'),
 'sweep_result':{'moving_meshes_tested':49,'robot_obstacle_meshes':177,'underbody_proxy_components':25,'tested_lifts_mm':[30,32,34,36,38,40,42,44],'first_collision_free_lift_mm':32,'collision_free_yaw_samples_deg':list(range(0,91,5)),'top_of_moving_assembly_at_32mm_mm':122,'global_min_clearance_reference_mm':139.7,'nominal_global_margin_mm':17.7},
 'validation_scope':'The 32 mm lift-then-pivot path passed the sampled BVH screen against the V2.4 scene meshes and 25 provisional underbody proxies. The added elevator hardware is a concept layout; detailed local fit, bore tolerances, fastener design, load rating and actuator torque are not validated.',
 'not_yet_validated':['telescope extension to the tire','32 mm compensating pad drop at the arm tip','contact-pad rotation and final sidewall contact in the elevated-arm architecture','continuous collision between samples','strength, fatigue, vehicle support and lifting safety'],
 'renders':renders
}
REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
DOC.write_text('''# Front-left vertical lift and yaw stage — concept V1\n\n## Design decision\nThe initial horizontal pivot sweep intersected the front drive wheel. A lift-then-pivot path was tested against 177 scene meshes and 25 provisional underbody component proxies. The first tested vertical lift with zero sampled intersections was 32 mm. The next lower tested value, 30 mm, still collided with the drive-wheel envelope.\n\n## Kinematic sequence\n| Frame | State | Pivot lift | Arm yaw |\n|---:|---|---:|---:|\n| 1 | Stowed | 0 mm | 0° |\n| 16 | Raised | 32 mm | 0° |\n| 34 | Raised and deployed | 32 mm | 90° |\n\nThe arm pivot is elevated before rotation. The yaw rotor is a separate control from the vertical carriage so the carriage and its linear guides do not rotate with the arm.\n\n## Prototype hardware represented\n- Two vertical Ø8 mm guide rods, 22 mm centre spacing.\n- A cantilever carriage plate, 122 × 42 × 6 mm.\n- Two sliding bearing blocks and an M6 lead-screw/nut concept.\n- A 32 mm Z-axis carriage stroke and a separate 90° vertical-axis yaw pivot.\n\n## Clearance screen\nAt a 32 mm lift, all 19 yaw samples from 0° to 90° in 5° increments passed the triangle-BVH screen. The moving assembly reaches 122 mm at its highest point. Against the published global 139.7 mm minimum ground-clearance reference, the nominal arithmetic margin is 17.7 mm. The underbody proxy model includes 25 components, but their local positions and sections are partly assumed; this is not a measured vehicle clearance.\n\n## Important remaining motion\nThe arm must remain elevated while it passes over the drive wheel. After the telescope reaches the tire, the contact shoe needs a compensating vertical drop of approximately 32 mm to return to the intended sidewall-contact height. That drop stage and the telescope extension are not yet modelled or validated in this V1.\n\n## Limitations\nThis is a kinematic and packaging concept, not a load-rated mechanism. Guide-bore tolerances, bearing lengths, M6 screw lead/torque, anti-backdrive locking, fastener sizing, structural stress, fatigue, vehicle support and lifting safety remain open. The 32 mm result is based on sampled collision geometry and provisional underbody proxies.\n\n## Files\n- Scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_vertical_lift_stage_v1.blend\n- Builder: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_front_arm_vertical_lift_stage_v1.py\n- Report: cad/reports/robot/front_arm_vertical_lift_stage_v1.json\n- Sweep: simulation/results/first_arm_vertical_clearance_sweep_v1.json\n- Renders: assets/renders/elantra_se_2025_compact_v2_vertical_lift_v1/\n''',encoding='utf-8')
print(json.dumps({'scene':str(OUTPUT),'report':str(REPORT),'documentation':str(DOC),'renders':renders,'trajectory':report['trajectory'],'sweep_first_free_lift_mm':32},indent=2,ensure_ascii=False))
