import bpy, math, json
from pathlib import Path
from mathutils import Vector
ROOT=Path('/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
SOURCE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_vertical_lift_stage_v1.blend'
OUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_tip_drop_stage_v1.blend'
REPORT=ROOT/'cad/reports/robot/front_arm_tip_drop_stage_v1.json'
DOC=ROOT/'docs/mechanical/front-arm-tip-drop-stage-v1.md'
RENDER=ROOT/'assets/renders/elantra_se_2025_compact_v2_tip_drop_v1'
MM=0.001; DROP=32.0
bpy.ops.wm.open_mainfile(filepath=str(SOURCE)); scene=bpy.context.scene
rotor=bpy.data.objects.get('Arm_Yaw_Pivot_Control_90deg')
if rotor is None: raise RuntimeError('Yaw rotor control missing from vertical lift V1 scene')
scene.frame_set(34); bpy.context.view_layer.update()
tel=bpy.data.objects.get('YawMoving_Front_Compact_v2_retracted_36')
if tel is None: raise RuntimeError('Moving telescope clone not found')
# Determine the distal telescope face from its evaluated mesh, along the radial direction away from the pivot.
pivot=rotor.matrix_world.translation.copy()  # derive the yaw pivot from the evaluated scene, not a hard-coded datum
ev=tel.evaluated_get(bpy.context.evaluated_depsgraph_get()); me=ev.to_mesh()
verts=[ev.matrix_world @ v.co for v in me.vertices]; ev.to_mesh_clear()
cent= sum(verts,Vector())/len(verts); radial_world=Vector((cent.x-pivot.x,cent.y-pivot.y,0)).normalized()
projs=[(v.x-pivot.x)*radial_world.x+(v.y-pivot.y)*radial_world.y for v in verts]
maxproj=max(projs); face=[v for v,p in zip(verts,projs) if maxproj-p<0.0015]
face_center=sum(face,Vector())/len(face)
local_center=rotor.matrix_world.inverted() @ face_center
radial=Vector((local_center.x,local_center.y,0)).normalized(); tangent=Vector((-radial.y,radial.x,0)); up=Vector((0,0,1))
# Materials
def mat(name,color,metal=.65):
 m=bpy.data.materials.get(name) or bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF')
 if bs: bs.inputs['Base Color'].default_value=(*color,1); bs.inputs['Metallic'].default_value=metal; bs.inputs['Roughness'].default_value=.34
 return m
STEEL=mat('Tip Drop Stage | anodized steel',(0.19,.29,.38),.78)
GUIDE=mat('Tip Drop Stage | guide shafts',(.66,.72,.76),.82)
ACCENT=mat('Tip Drop Stage | actuator orange',(.96,.39,.07),.45)
PAD=mat('Tip Drop Stage | pad interface',(.12,.16,.19),.35)
col=bpy.data.collections.new('Front_Left_Tip_Vertical_Drop_Stage_V1'); scene.collection.children.link(col)
root=bpy.data.objects.new('Tip_Drop_Stage_Root',None); col.objects.link(root); root.parent=rotor; root.location=local_center; root.empty_display_type='SPHERE'; root.empty_display_size=.012
root['function']='Local Z drop at the telescope end; arm and yaw carriage remain elevated'
car=bpy.data.objects.new('Tip_Drop_Carriage_Control_32mm',None); col.objects.link(car); car.parent=root; car.location=(0,0,0); car.empty_display_type='CUBE'; car.empty_display_size=.010; car['stroke_mm']=DROP; car['axis']='local Z'; car['sequence']='drop only after 32 mm arm lift and 90 degree yaw'
# Geometry helpers: all dimensions and centres are expressed in mm in the stage's radial/tangent/Z frame.
def box(name,center,size,parent,material,orient=True):
 c=Vector(center); c=radial*c.x+tangent*c.y+up*c.z  # map radial/tangent/Z centre into the yaw-rotor local frame
 sx,sy,sz=[v/2 for v in size]; verts=[]
 for a,b,d in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]:
  q=c+(radial*a*sx+tangent*b*sy+up*d*sz if orient else Vector((a*sx,b*sy,d*sz))); verts.append(tuple(q*MM))
 faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 mesh=bpy.data.meshes.new(name+'_Mesh'); mesh.from_pydata(verts,[],faces); mesh.materials.append(material); mesh.update()
 ob=bpy.data.objects.new(name,mesh); col.objects.link(ob); ob.parent=parent; ob.location=(0,0,0); return ob
def cyl(name,center,radius,length,parent,material,axis='z',n=48):
 c=Vector(center); c=radial*c.x+tangent*c.y+up*c.z  # map radial/tangent/Z centre into the yaw-rotor local frame
 verts=[]
 for sign in (-1,1):
  for i in range(n):
   t=2*math.pi*i/n
   if axis=='z': q=c+radial*(radius*math.cos(t))+tangent*(radius*math.sin(t))+up*(sign*length/2)
   else: q=c+radial*(sign*length/2)+tangent*(radius*math.cos(t))+up*(radius*math.sin(t))
   verts.append(tuple(q*MM))
 faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
 for i in range(n): j=(i+1)%n; faces.append((i,j,n+j,n+i))
 mesh=bpy.data.meshes.new(name+'_Mesh'); mesh.from_pydata(verts,[],faces); mesh.materials.append(material); mesh.update()
 ob=bpy.data.objects.new(name,mesh); col.objects.link(ob); ob.parent=parent; ob.location=(0,0,0); return ob
# Fixed yoke and guide set. Two Ø6 guides plus an M5 lead-screw concept, 56 mm usable guide length.
box('DropStage_Fixed_Top_Yoke_58x42x6',(-10,0,18),(34,48,6),root,STEEL)
for label,t in [('A',-14),('B',14)]:
 cyl('DropStage_Guide_Rod_'+label+'_D6',(-10,t,-10),3,56,root,GUIDE,'z')
 box('DropStage_Rod_Top_Clamp_'+label,(-10,t,16),(12,12,6),root,STEEL)
cyl('DropStage_Lead_Screw_M5',(-10,0,-10),2.5,56,root,GUIDE,'z')
box('DropStage_LeadScrew_Top_Bearing',(-10,0,17),(12,12,8),root,STEEL)
# Moving carriage: two guide bush blocks, nut block and a cantilever to the vertical tyre-side pad interface.
box('DropStage_Carriage_Plate_60x42x6',(-10,0,0),(36,42,6),car,STEEL)
for label,t in [('A',-14),('B',14)]:
 cyl('DropStage_Linear_Bushing_'+label,(-10,t,0),5.2,14,car,ACCENT,'z')
box('DropStage_LeadScrew_Nut_Block_M5',(-10,0,0),(12,12,10),car,ACCENT)
box('DropStage_Radial_Cantilever_Link_30x12x10',(7,0,0),(34,12,10),car,STEEL)
# Vertical interface plane (70 x 50 mm envelope) oriented normal to the radial approach direction.
box('DropStage_Vertical_Pad_Interface_70x50', (27,0,0),(6,70,50),car,PAD)
# Simple lower end-stop/retention feature; final lock-pin engineering remains open.
box('DropStage_Lower_Stop_Tab',(-10,0,-33),(28,36,4),root,ACCENT)
# Motion: no whole-arm descent. Only this carriage translates down 32 mm after the 90-degree yaw.
for f,z in [(1,0),(16,0),(34,0),(40,-DROP*MM)]:
 car.location=(0,0,z); car.keyframe_insert(data_path='location',frame=f)
# Blender 5.2 uses layered Actions; keep its default keyframe interpolation.
scene.frame_start=1; scene.frame_end=40
# Close-up camera aimed at the measured distal telescope end.
scene.frame_set(34); bpy.context.view_layer.update(); target=root.matrix_world.translation.copy()
cam_data=bpy.data.cameras.new('Tip_Drop_Stage_Camera_Data'); cam=bpy.data.objects.new('Tip_Drop_Stage_Camera',cam_data); col.objects.link(cam)
radial_world_dir=rotor.matrix_world.to_3x3() @ radial; tangent_world_dir=rotor.matrix_world.to_3x3() @ tangent; cam.location=target+radial_world_dir*.22+tangent_world_dir*.12+up*.11; cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler(); cam_data.type='ORTHO'; cam_data.ortho_scale=.20; scene.camera=cam
scene.render.engine='BLENDER_WORKBENCH'; scene.display.shading.light='STUDIO'; scene.display.shading.studio_light='paint.sl'; scene.display.shading.color_type='MATERIAL'; scene.display.shading.show_shadows=True; scene.display.shading.show_cavity=True; scene.display.shading.cavity_type='BOTH'
RENDER.mkdir(parents=True,exist_ok=True); scene.render.resolution_x=1200; scene.render.resolution_y=900; scene.render.resolution_percentage=100
renders=[]
for frame,label in [(34,'tip_drop_stage_retracted'),(40,'tip_drop_stage_lowered_32mm')]:
 scene.frame_set(frame); bpy.context.view_layer.update(); path=RENDER/(label+'.png'); scene.render.filepath=str(path); bpy.ops.render.render(write_still=True); renders.append(str(path))
scene.frame_set(34); bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
report={'status':'tip_drop_stage_v1_created','source_scene':str(SOURCE),'output_scene':str(OUT),'distal_reference_object':tel.name,'distal_face_vertex_count':len(face),'distal_face_center_world_mm':[round(v*1000,3) for v in face_center],'stage_center_local_to_yaw_rotor_mm':[round(v*1000,3) for v in local_center],'approach_radial_local':[round(v,6) for v in radial],'drop_stage':{'stroke_mm':DROP,'axis':'local Z','guide_rods':2,'guide_rod_diameter_mm':6,'guide_rod_spacing_mm':28,'lead_screw_diameter_mm':5,'guide_length_mm':56,'carriage_plate_mm':[60,42,6],'pad_interface_envelope_mm':[70,50],'pad_interface_orientation':'vertical plane normal to radial telescope approach'},'motion':[{'frame':1,'state':'stowed','drop_mm':0},{'frame':16,'state':'arm_lifted_32mm','drop_mm':0},{'frame':34,'state':'yaw_90deg_drop_retracted','drop_mm':0},{'frame':40,'state':'yaw_90deg_pad_dropped','drop_mm':32}],'validation_scope':'Concept geometry and keyframed local-Z carriage created at the measured distal face of the moving telescope. No collision, load, bearing-fit, actuator-torque, tire-contact or structural validation performed in this build. The 70x50 mm pad interface is an envelope, not the final conformal tyre shoe.','renders':renders}
REPORT.parent.mkdir(parents=True,exist_ok=True); REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
DOC.parent.mkdir(parents=True,exist_ok=True); DOC.write_text('''# Front-arm tip vertical drop stage — concept V1\n\n## Purpose\nThe full first arm remains at the 32 mm raised level during its 90-degree yaw motion. Only the end-effector carrier translates downward by 32 mm after the pivot is complete. This avoids the previously detected collisions caused by lowering the entire arm.\n\n## Datum and layout\nThe stage is located from the distal face of the moving telescope mesh (`YawMoving_Front_Compact_v2_retracted_36`) in the V1 lifted-and-pivoted pose. The distal face is estimated from the outermost mesh vertices along the radial telescope direction. The interface plane is vertical and its normal follows the radial telescope approach.\n\n## Concept dimensions\n- Local vertical drop: 32 mm.\n- Two Ø6 mm vertical guide rods, 28 mm centre spacing, 56 mm span.\n- M5 lead-screw/nut concept.\n- Moving carriage plate: 60 × 42 × 6 mm.\n- Vertical pad interface envelope: 70 × 50 mm.\n- Separate stage root, fixed guides and moving carriage control.\n\n## Motion sequence\nFrames 1 and 16: drop stage retracted. Frame 34: arm has completed 32 mm lift and 90° yaw; drop stage remains retracted. Frame 40: only the end-effector carriage has moved down 32 mm.\n\n## Important limits\nThis is a packaging/kinematic concept only. The interface envelope is not the final conformal V6 tyre shoe. No collision test against the tyre, chassis or underbody, no continuous collision detection, no guide-bushing tolerance, screw torque, lock design, stress, fatigue, vehicle-support or lifting-safety validation has been performed. The measured telescope end-face datum is a geometric placement reference, not proof of correct tyre contact.\n\n## Files\n- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_tip_drop_stage_v1.blend`\n- Builder: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_front_arm_tip_drop_stage_v1.py`\n- Report: `cad/reports/robot/front_arm_tip_drop_stage_v1.json`\n''',encoding='utf-8')
print(json.dumps(report,indent=2,ensure_ascii=False))
