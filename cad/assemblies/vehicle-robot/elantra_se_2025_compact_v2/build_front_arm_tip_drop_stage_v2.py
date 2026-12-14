import bpy, json, math
from pathlib import Path
from mathutils import Vector, Matrix

ROOT=Path('/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
DIR=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
SOURCE=DIR/'elantra_se_2025_robot_compact_v2_contact_shoes_prototype_v6.blend'
OUT=DIR/'elantra_se_2025_robot_compact_v2_front_arm_tip_drop_stage_v2.blend'
REPORT=ROOT/'cad/reports/robot/front_arm_tip_drop_stage_v2.json'
DOC=ROOT/'docs/mechanical/front-arm-tip-drop-stage-v2.md'
RENDER=ROOT/'assets/renders/elantra_se_2025_compact_v2_tip_drop_v2'
DROP=0.032

bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene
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

# Determine the true distal telescope face from the mesh, then raise the arm/telescope by 32 mm.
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
STEEL=material('Tip Drop V2 | structural steel',(.18,.28,.37),.78)
GUIDE=material('Tip Drop V2 | hardened guides',(.68,.73,.77),.84)
ACCENT=material('Tip Drop V2 | safety orange',(.96,.39,.07),.48)
DARK=material('Tip Drop V2 | carriage alloy',(.12,.17,.21),.45)

col=bpy.data.collections.new('Front_Left_Tip_Vertical_Drop_Stage_V2')
scene.collection.children.link(col)
root=bpy.data.objects.new('Tip_Drop_V2_Fixed_Root',None); col.objects.link(root)
root.location=root_world; root.empty_display_type='CIRCLE'; root.empty_display_size=.016
root['mount_reference']='distal face of Front_Compact_v2_deployed_37 at fully extended front-left position'
root['stroke_mm']=32.0
car=bpy.data.objects.new('Tip_Drop_V2_Moving_Carriage',None); col.objects.link(car)
car.parent=root; car.location=(0,0,0); car.empty_display_type='CUBE'; car.empty_display_size=.012
car['stroke_mm']=32.0; car['axis']='world/local Z'; car['moves']=', '.join(MOVING_NAMES)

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

# Fixed frame: open perimeter yokes avoid solid-plate interference with the guides and M5 screw.
for side,x in [('L',-27),('R',27)]:
 add_box('DropV2_Fixed_Top_SideRail_'+side,(x,0,18),(6,42,6),root,STEEL)
 add_box('DropV2_Fixed_Base_SideRail_'+side,(x,0,-18),(6,42,6),root,STEEL)
for side,y in [('Front',-18),('Rear',18)]:
 add_box('DropV2_Fixed_Top_Crossbar_'+side,(0,y,18),(60,6,6),root,STEEL)
 add_box('DropV2_Fixed_Base_Crossbar_'+side,(0,y,-18),(60,6,6),root,STEEL)
for label,x in [('A',-14),('B',14)]:
 add_cylinder('DropV2_Guide_Rod_'+label+'_D6',(x,0,-10),3,64,root,GUIDE)
 add_cylinder('DropV2_Rod_Top_Clamp_'+label,(x,0,16),5.5,6,root,STEEL,inner=3.1)
 add_cylinder('DropV2_Rod_Lower_Stop_'+label,(x,0,-39),5.5,4,root,ACCENT,inner=3.1)
add_cylinder('DropV2_Lead_Screw_M5',(0,0,-10),2.5,64,root,GUIDE)
add_cylinder('DropV2_Lead_Screw_Upper_Bearing',(0,0,17),7.0,8,root,STEEL,inner=2.7)

# Moving open carriage frame with annular guide bushings and nut; it drops with the existing V6 link/shoe.
for side,x in [('L',-27),('R',27)]:
 add_box('DropV2_Carriage_SideRail_'+side,(x,0,0),(6,42,6),car,DARK)
for side,y in [('Front',-18),('Rear',18)]:
 add_box('DropV2_Carriage_Crossbar_'+side,(0,y,0),(60,6,6),car,DARK)
for label,x in [('A',-14),('B',14)]:
 add_cylinder('DropV2_Linear_Bushing_'+label,(x,0,0),5.2,14,car,ACCENT,inner=3.15)
add_cylinder('DropV2_M5_Nut_Block',(0,0,0),6.2,10,car,ACCENT,inner=2.7)
# Transition bracket: 30 mm radial bridge from the telescope tip to the proximal end of the V6 108 mm offset link.
add_box('DropV2_Distal_Transition_Bridge',(0,-15,-8),(12,30,12),car,STEEL)
add_box('DropV2_Offset_Link_End_Clamp',(0,-30,-8),(20,12,12),car,ACCENT)

# Move the existing V6 front-left shoe assembly up by 32 mm and make it the moving carriage payload.
for obj in MOVING:
 # V6 mixes world-baked meshes and transformed primitive objects. Bake every vertex
 # into the moving carriage's local frame before parenting, so it is translated once.
 mesh=obj.data.copy()
 for v in mesh.vertices:
  world_p=obj.matrix_world @ v.co
  v.co=world_p+Vector((0,0,DROP))-root_world
 mesh.update(); obj.data=mesh
 obj.parent=car
 obj.matrix_parent_inverse=Matrix.Identity(4)
 obj.location=(0,0,0); obj.rotation_euler=(0,0,0); obj.scale=(1,1,1)
 obj['tip_drop_v2_payload']=True
bpy.context.view_layer.update()

# Animate only the end-effector payload; the extended arm and telescope remain at the raised height.
for f,z in [(34,0.0),(40,-DROP)]:
 car.location=(0,0,z); car.keyframe_insert(data_path='location',frame=f)
scene.frame_start=34; scene.frame_end=40; scene.render.fps=24

# Close-up render of the complete arm tip, offset link and real V6 shoe.
target=Vector((-1.215,-.680,.110))
cam_data=bpy.data.cameras.new('Tip_Drop_V2_Camera_Data'); cam=bpy.data.objects.new('Tip_Drop_V2_Camera',cam_data); col.objects.link(cam)
cam.location=target+Vector((-.24,-.32,.20)); cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler(); cam_data.type='ORTHO'; cam_data.ortho_scale=.42
scene.camera=cam
scene.render.engine='BLENDER_WORKBENCH'; scene.display.shading.light='STUDIO'; scene.display.shading.studio_light='paint.sl'; scene.display.shading.color_type='MATERIAL'; scene.display.shading.show_shadows=True; scene.display.shading.show_cavity=True; scene.display.shading.cavity_type='BOTH'
scene.render.resolution_x=1400; scene.render.resolution_y=1000; scene.render.resolution_percentage=100
RENDER.mkdir(parents=True,exist_ok=True); renders=[]
for frame,label in [(34,'tip_drop_v2_lifted_retracted'),(40,'tip_drop_v2_deployed_contact')]:
 scene.frame_set(frame); bpy.context.view_layer.update(); p=RENDER/(label+'.png'); scene.render.filepath=str(p); bpy.ops.render.render(write_still=True); renders.append(str(p))
scene.frame_set(34); bpy.ops.wm.save_as_mainfile(filepath=str(OUT))

# Confirm the key world-space payload locations at both end states.
locations={}
for frame in (34,40):
 scene.frame_set(frame); bpy.context.view_layer.update(); locations[str(frame)]={}
 for obj in MOVING:
  world_verts=[obj.matrix_world@v.co for v in obj.data.vertices]; centroid=sum(world_verts,Vector())/len(world_verts); locations[str(frame)][obj.name]=[round(v*1000,3) for v in centroid]
arm_bb=[ARM.matrix_world@v.co for v in ARM.data.vertices]
tel_bb=[TEL.matrix_world@v.co for v in TEL.data.vertices]
report={
 'schema_version':'1.0','status':'tip_drop_stage_v2_integrated_with_deployed_v6_arm_and_shoe',
 'source_scene':str(SOURCE),'output_scene':str(OUT),
 'arm_reference':{'outer_arm_object':ARM.name,'telescope_object':TEL.name,'outer_arm_length_mm':563.92,'telescope_length_mm':503.92,'telescope_distal_face_world_mm':[round(v*1000,3) for v in tip]},
 'stage':{'stroke_mm':32,'axis':'world/local Z','guide_rods':2,'guide_rod_diameter_mm':6,'guide_spacing_mm':28,'guide_length_mm':64,'lead_screw':'M5 concept','moving_frame':'open perimeter carriage with annular bushings','transverse_offset_link_existing_v6_mm':108},
 'payload_objects':MOVING_NAMES,
 'sequence':[{'frame':34,'state':'arm_extended_and_raised_32mm_yaw90_drop_retracted','drop_mm':0},{'frame':40,'state':'same_arm_pose_contact_shoe_lowered_to_v6_contact_pose','drop_mm':32}],
 'payload_world_locations_mm':locations,
 'v6_contact_reference':{'pad':'Front_Left_sx+1','contact_patch_mm':[70,50],'tyre_surface_gap_mm':{'min':2.0,'p95':5.74,'max':6.0},'outer_arm_length_mm':563.92,'telescope_length_mm':503.92,'offset_link_length_mm':108.0},
 'validation_scope':'The deployed V6 front-left arm, telescope, offset link and conformal shoe are assembled with a 32 mm vertical end-effector drop. Frame 40 returns the shoe/link/stem/seat to their prior V6 world positions while the arm and telescope remain 32 mm raised. No new collision sweep, structural, load, screw torque, guide tolerance, lock strength, actuator or vehicle-lifting safety validation is included in this builder.',
 'renders':renders
}
REPORT.parent.mkdir(parents=True,exist_ok=True); REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
DOC.parent.mkdir(parents=True,exist_ok=True); DOC.write_text('''# Front-left tip vertical drop stage — integrated concept V2\n\n## What changed from V1\nV1 was placed at the end of the folded/retracted 112 mm telescope proxy and was hundreds of millimetres short of the tyre. V2 instead starts from the deployed V6 scene, where the front-left arm is already extended to the tyre and the real conformal V6 shoe is present.\n\n## Integrated reference geometry\n- Outer arm: approximately 563.92 mm.\n- Telescope: approximately 503.92 mm, ending at the front-left tyre.\n- Existing transverse offset link: 108 mm.\n- The stage is mounted at the measured distal face of `Front_Compact_v2_deployed_37`, after shifting the selected arm/telescope upward by 32 mm.\n- The actual V6 offset link, lift stem, spherical seat, rubber and backing are the moving payload.\n\n## Drop-stage concept\n- 32 mm local vertical drop.\n- Two Ø6 mm guide rods, 28 mm spacing and 64 mm span.\n- M5 lead-screw concept.\n- Open perimeter carriage frame with annular guide bushings and nut representation.\n- A short transition bridge connects the carriage to the existing 108 mm offset link.\n\n## Sequence shown\nFrame 34: arm extended, raised 32 mm, already at 90° deployment; shoe payload is raised with the arm.\nFrame 40: only the offset link, stem, spherical seat and V6 shoe payload move down 32 mm. The arm and telescope remain raised. The payload returns to its original V6 contact-pose coordinates.\n\n## What is and is not validated\nThe V6 contact shoe was previously reported with a 2.0 mm minimum and 5.74 mm P95 geometric gap to the tyre mesh. This builder preserves those V6 shoe world coordinates at frame 40. This does not constitute a new collision sweep of the added stage hardware or the 32 mm motion. This V2 is an integrated packaging/kinematic concept for one front-left end-effector only. The full arm lift/yaw/extension path, new-stage collision margins, fasteners, guide-bore tolerances, actuator torque, locking, load, strength, fatigue, tyre deformation, vehicle support and lifting safety remain unvalidated.\n\n## Files\n- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_tip_drop_stage_v2.blend`\n- Builder: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_front_arm_tip_drop_stage_v2.py`\n- Report: `cad/reports/robot/front_arm_tip_drop_stage_v2.json`\n- Renders: `assets/renders/elantra_se_2025_compact_v2_tip_drop_v2/`\n''',encoding='utf-8')
print(json.dumps(report,indent=2,ensure_ascii=False))
