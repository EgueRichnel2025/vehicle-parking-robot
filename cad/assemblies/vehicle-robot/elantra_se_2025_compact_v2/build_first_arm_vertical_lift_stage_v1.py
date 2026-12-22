#!/usr/bin/env python3
"""Prototype vertical lift stage V1, 32 mm stroke, for first front-left arm."""
import bpy, json, math
from pathlib import Path
from mathutils import Vector
ROOT=Path('/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
DIR=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
SRC=DIR/'elantra_se_2025_robot_compact_v2_first_arm_module_integration_v2_4.blend'
OUT=DIR/'elantra_se_2025_robot_compact_v2_first_arm_vertical_lift_stage_v1.blend'
REPORT=ROOT/'cad/reports/robot/first_arm_vertical_lift_stage_v1.json'
DOC=ROOT/'docs/mechanical/first-arm-vertical-lift-stage-v1.md'
REND=ROOT/'assets/renders/elantra_se_2025_compact_v2_vertical_lift_v1'
REND.mkdir(parents=True,exist_ok=True)
MM=.001
PIVOT=Vector((-1152,-120,62))*MM
STROKE=32*MM
bpy.ops.wm.open_mainfile(filepath=str(SRC))
scene=bpy.context.scene
scene.frame_start=1; scene.frame_end=30; scene.render.fps=24
# Build a world-baked duplicate of the arm, telescoping member and attached end-effector.
arm=bpy.data.objects.get('Front_Compact_v2_retracted_35')
telescope=bpy.data.objects.get('Front_Compact_v2_retracted_36')
module_root=bpy.data.objects.get('First_Arm_Module_Mount_Reference')
if not all((arm,telescope,module_root)): raise RuntimeError('Missing arm/module reference objects')
def child_of(o,root):
 p=o.parent
 while p:
  if p==root:return True
  p=p.parent
 return False
moving={arm,telescope}
for o in scene.objects:
 if o.type=='MESH' and child_of(o,module_root): moving.add(o)
for cn in ('Arm_to_End_Effector_Mount_V2_2','Arm_to_End_Effector_Mount_V2_4'):
 col=bpy.data.collections.get(cn)
 if col: moving.update(o for o in col.objects if o.type=='MESH')
for n in ('Slide_Lock_Pin_6mm','Slide_Lock_Stop_Tab'):
 o=bpy.data.objects.get(n)
 if o: moving.add(o)
moving=[o for o in moving if o.type=='MESH']
rigcol=bpy.data.collections.new('Vertical_Lift_Rig_Moving_Assembly_V1')
scene.collection.children.link(rigcol)
rig=bpy.data.objects.new('First_Arm_Vertical_Lift_Rotation_Rig',None)
rigcol.objects.link(rig); rig.location=PIVOT; rig.empty_display_type='CIRCLE'; rig.empty_display_size=.05
rig['vertical_stroke_mm']=32.0; rig['pivot_rotation_deg']=90.0
rig['sequence']='raise 32 mm -> rotate 90 deg at raised position'
deps=bpy.context.evaluated_depsgraph_get()
source_names=[]
for src in moving:
 ev=src.evaluated_get(deps); me=ev.to_mesh()
 verts=[tuple((ev.matrix_world @ v.co)-PIVOT) for v in me.vertices]
 faces=[tuple(poly.vertices) for poly in me.polygons]
 mesh=bpy.data.meshes.new(src.name+'_WorldBaked_V1'); mesh.from_pydata(verts,[],faces); mesh.update()
 for m in src.data.materials:
  if m: mesh.materials.append(m)
 for i,poly in enumerate(me.polygons):
  if i<len(mesh.polygons): mesh.polygons[i].material_index=poly.material_index
 ev.to_mesh_clear()
 dup=bpy.data.objects.new('MOVING_'+src.name,mesh); rigcol.objects.link(dup); dup.parent=rig; dup.location=(0,0,0)
 source_names.append(src.name)
 src.hide_render=True; src.hide_set(True)
# Materials and helpers for the lifting stage.
def mat(name,color,metal=.65,rough=.34):
 m=bpy.data.materials.get(name) or bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF')
 if bs: bs.inputs['Base Color'].default_value=(*color,1); bs.inputs['Metallic'].default_value=metal; bs.inputs['Roughness'].default_value=rough
 return m
STEEL=mat('Lift stage | structural steel',(0.18,.25,.32)); ALLOY=mat('Lift stage | sliding alloy',(.48,.58,.66)); DARK=mat('Lift stage | actuator housing',(.08,.11,.14)); ORANGE=mat('Lift stage | lock indicators',(.95,.43,.08))
fixedcol=bpy.data.collections.new('Vertical_Lift_Stage_Fixed_Structure_V1'); scene.collection.children.link(fixedcol)
def cube_mesh(name,center_local,size,material,parent=None,collection=fixedcol):
 x,y,z=[v*MM/2 for v in size]; cx,cy,cz=[v*MM for v in center_local]
 vs=[(cx-x,cy-y,cz-z),(cx+x,cy-y,cz-z),(cx+x,cy+y,cz-z),(cx-x,cy+y,cz-z),(cx-x,cy-y,cz+z),(cx+x,cy-y,cz+z),(cx+x,cy+y,cz+z),(cx-x,cy+y,cz+z)]
 fs=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 me=bpy.data.meshes.new(name+'_Mesh'); me.from_pydata(vs,[],fs); me.update(); ob=bpy.data.objects.new(name,me); collection.objects.link(ob); me.materials.append(material)
 if parent: ob.parent=parent; ob.location=(0,0,0)
 return ob
def cyl_mesh(name,radius_mm,depth_mm,center_local,material,parent=None,collection=fixedcol,segments=48):
 bpy.ops.mesh.primitive_cylinder_add(vertices=segments,radius=radius_mm*MM,depth=depth_mm*MM,location=(0,0,0))
 ob=bpy.context.object; ob.name=name
 for c in list(ob.users_collection):c.objects.unlink(ob)
 collection.objects.link(ob); ob.data.materials.append(material)
 # Rebuild cylinder vertices in pivot-local coordinates.
 cx,cy,cz=[v*MM for v in center_local]
 for v in ob.data.vertices: v.co += Vector((cx,cy,cz))
 if parent: ob.parent=parent; ob.location=(0,0,0)
 return ob
# Fixed lower actuator housing and outer guide sleeve. Top of fixed body stays at 62 mm.
cube_mesh('Lift_Actuator_Base_Flange',(0,0,-36),(44,44,6),STEEL)
cube_mesh('Lift_Actuator_Gearmotor_Housing',(0,0,-47),(28,26,16),DARK)
outer=cube_mesh('Lift_Outer_Guide_Sleeve',(0,0,-18),(24,24,36),STEEL)
# A square 14.6 mm passage is cut through the fixed guide sleeve.
bpy.ops.mesh.primitive_cube_add(size=1,location=(PIVOT.x,PIVOT.y,PIVOT.z-18*MM))
cut=bpy.context.object; cut.name='TEMP_Square_Guide_Bore'; cut.dimensions=(14.6*MM,14.6*MM,38*MM); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
bpy.context.view_layer.objects.active=outer; mod=outer.modifiers.new('14.6mm sliding bore','BOOLEAN'); mod.operation='DIFFERENCE'; mod.solver='EXACT'; mod.object=cut; bpy.ops.object.modifier_apply(modifier=mod.name); bpy.data.objects.remove(cut,do_unlink=True)
# Stationary lead screw; moving hollow square post is represented as a sleeve around it.
cyl_mesh('Lift_Lead_Screw_6mm',3.0,70,(0,0,-22),ALLOY)
# Moving inner post and rotary bearing plate follow the arm rig through the 32 mm stroke.
slider=cube_mesh('MOVING_Lift_Sliding_Post',(0,0,-18),(14,14,36),ALLOY,parent=rig,collection=rigcol)
# Central screw clearance bore in the post.
bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=3.6*MM,depth=38*MM,location=(PIVOT.x,PIVOT.y,PIVOT.z-18*MM))
cut=bpy.context.object; cut.name='TEMP_LeadScrew_Clearance'; bpy.context.view_layer.objects.active=slider; mod=slider.modifiers.new('Lead screw clearance bore','BOOLEAN'); mod.operation='DIFFERENCE'; mod.solver='EXACT'; mod.object=cut; bpy.ops.object.modifier_apply(modifier=mod.name); bpy.data.objects.remove(cut,do_unlink=True)
cyl_mesh('MOVING_Rotary_Thrust_Bearing_Race',22,6,(0,0,0),ALLOY,parent=rig,collection=rigcol)
cyl_mesh('MOVING_Rotary_Bearing_Retainer',15,4,(0,0,5),(ORANGE),parent=rig,collection=rigcol)
# Stroke end stops and lock pin housings on fixed outer sleeve.
cube_mesh('Lift_Lower_End_Stop',(16,0,-20),(6,12,8),STEEL)
cube_mesh('Lift_Upper_End_Stop',(16,0,-4),(6,12,8),STEEL)
cyl_mesh('Lift_Stroke_Lock_Pin_Boss',4,12,(15,0,-18),ORANGE)
# Motion: raise the whole arm/end-effector 32 mm, then pivot through 90 degrees.
for frame,zoff,angle in ((1,0,0),(10,STROKE,0),(30,STROKE,math.pi/2)):
 rig.location=(PIVOT.x,PIVOT.y,PIVOT.z+zoff); rig.rotation_euler=(0,0,angle)
 rig.keyframe_insert(data_path='location',frame=frame); rig.keyframe_insert(data_path='rotation_euler',frame=frame)
if rig.animation_data and rig.animation_data.action:
 for fc in rig.animation_data.action.fcurves:
  for kp in fc.keyframe_points: kp.interpolation='LINEAR'
scene.frame_set(1)
scene.name='First front-left arm | vertical lift + pivot V1'
scene.render.engine='BLENDER_WORKBENCH'; scene.display.shading.light='STUDIO'; scene.display.shading.show_shadows=True; scene.display.shading.show_cavity=True
scene.render.resolution_x=1500; scene.render.resolution_y=1050; scene.render.resolution_percentage=75; scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(REND/'vertical_lift_stowed.png'); bpy.ops.render.render(write_still=True)
scene.frame_set(10); scene.render.filepath=str(REND/'vertical_lift_raised_32mm.png'); bpy.ops.render.render(write_still=True)
scene.frame_set(30); scene.render.filepath=str(REND/'vertical_lift_raised_pivoted_90deg.png'); bpy.ops.render.render(write_still=True)
scene.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
report={
 'schema_version':'1.0','status':'vertical_lift_stage_v1_created',
 'source_scene':str(SRC),'output_scene':str(OUT),
 'representative_arm':'front-left sx+ arm; world-baked duplicate; source objects hidden, not deleted',
 'moving_mesh_count':len(source_names)+3,'source_moving_meshes':sorted(source_names),
 'mechanism':{'architecture':'central telescopic square guide post + motorized lead screw + rotary thrust bearing','stroke_mm':32,'fixed_sleeve_outer_mm':[24,24,36],'slider_post_mm':[14,14,36],'guide_bore_mm':14.6,'nominal_radial_clearance_mm':0.3,'lead_screw_diameter_mm':6,'rotary_bearing_outer_diameter_mm':44,'pivot_rotation_deg':90},
 'sequence':[{'frame':1,'state':'stowed','lift_mm':0,'rotation_deg':0},{'frame':10,'state':'raised','lift_mm':32,'rotation_deg':0},{'frame':30,'state':'raised_and_pivoted','lift_mm':32,'rotation_deg':90}],
 'prior_path_screen':{'candidate_lift_mm':32,'vertical_lift_collisions':0,'pivot_collisions':0,'sample_angles_deg':list(range(0,91,5)),'global_nominal_height_margin_mm':17.7,'source_report':'simulation/results/first_arm_vertical_clearance_sweep_v1.json'},
 'validation':{'scene_saved':True,'renders_saved':True,'animation_created':True,'new_stage_mesh_exact_collision_test':'not performed','post_pivot_lowering':'not validated','telescope_extension_to_tire':'not validated','underbody_geometry':'assumption-based proxy; no physical measurement','loads_strength_fatigue_and_lift_safety':'not validated'},
 'outputs':{'builder':str(DIR/'build_first_arm_vertical_lift_stage_v1.py'),'report':str(REPORT),'documentation':str(DOC),'renders':[str(REND/'vertical_lift_stowed.png'),str(REND/'vertical_lift_raised_32mm.png'),str(REND/'vertical_lift_raised_pivoted_90deg.png')]}}
REPORT.parent.mkdir(parents=True,exist_ok=True); REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
DOC.write_text('''# First-arm vertical lift stage V1\n\n## Purpose\nAdd a 32 mm vertical lift before rotating the front-left arm 90 degrees. Prior swept-mesh screening found the 30 mm candidate still intersects obstacles, while 32 mm cleared the 0–90 degree pivot sweep in 5 degree increments. The nominal global height comparison leaves 17.7 mm against the published 139.7 mm minimum clearance, but the underbody component geometry is still provisional.\n\n## Architecture\n- Fixed 24 x 24 x 36 mm outer guide sleeve mounted above a 44 x 44 x 6 mm base flange.\n- 14 x 14 x 36 mm square sliding post with 14.6 mm guide bore (0.3 mm nominal radial clearance).\n- 6 mm lead screw and compact gearmotor housing.\n- 44 mm rotary thrust-bearing race at the arm pivot, allowing the arm to turn after the vertical stroke.\n- Separate lower/upper travel stops.\n\n## Motion sequence\n1. Frame 1: stowed, 0 mm lift, 0 degrees.\n2. Frame 10: raised 32 mm, 0 degrees.\n3. Frame 30: raised 32 mm, rotated 90 degrees.\n\n## Validation limits\nThe 32 mm lift and pivot trajectory are supported by the previous 49-mesh/177-obstacle/25-underbody-proxy sweep at 2 mm vertical and 5 degree angular increments. This V1 adds a physical mast/slider representation but does not yet run exact collision checks on the new mast components. The 17.7 mm ground-clearance margin is based on the global 139.7 mm specification, not a locally measured passage. Lowering after the pivot, telescope extension to the tyre, contact-patch positioning, continuous collision between samples, manufacturing tolerances, strength, load, fatigue, stability and vehicle-lifting safety remain unvalidated.\n\nThe source V2.4 scene is unchanged. Moving mesh sources are hidden in this derivative scene and replaced by world-baked animated copies. The pivot datum is independent; this is an animation/prototype rig, not a released mechanical assembly.\n\n## Files\n- Scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_first_arm_vertical_lift_stage_v1.blend\n- Builder: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_first_arm_vertical_lift_stage_v1.py\n- Report: cad/reports/robot/first_arm_vertical_lift_stage_v1.json\n- Renders: assets/renders/elantra_se_2025_compact_v2_vertical_lift_v1/\n''',encoding='utf-8')
print(json.dumps({'scene':str(OUT),'report':str(REPORT),'moving_mesh_count':len(source_names)+3,'stroke_mm':32,'rotation_deg':90,'renders':report['outputs']['renders']},indent=2))
