import bpy, json, math
from pathlib import Path
from mathutils import Vector, Matrix

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
DIR=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
SOURCE=DIR/'elantra_se_2025_robot_compact_v2_front_arm_tip_drop_stage_v3.blend'
STOWED_SOURCE=DIR/'elantra_se_2025_robot_compact_v2_contact_shoes_stowed_v3.blend'
OUT=DIR/'elantra_se_2025_robot_compact_v2_front_arm_deployment_sequence_v5.blend'
REPORT=ROOT/'cad/reports/robot/front_arm_deployment_sequence_v5.json'
DOC=ROOT/'docs/mechanical/front-arm-deployment-sequence-v5.md'
RENDER=ROOT/'assets/renders/elantra_se_2025_compact_v2_front_arm_deployment_v5'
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
stow_collection=bpy.data.collections.new('Active_Front_Left_Stored_Shoe_V5')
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
MAT_BASE=make_material('V5 Boom | base alloy',(0.17,0.25,0.32),0.78)
MAT_STAGE1=make_material('V5 Boom | stage 1',(0.34,0.43,0.50),0.78)
MAT_STAGE2=make_material('V5 Boom | stage 2',(0.50,0.59,0.65),0.78)
MAT_STAGE3=make_material('V5 Boom | stage 3',(0.72,0.77,0.80),0.82)
MAT_RAIL=make_material('V5 Tip stow slide | rails',(0.92,0.45,0.10),0.60)
boom_col=bpy.data.collections.new('Front_Left_Four_Stage_Telescopic_Boom_V5')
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
 length=186.0
 # The boom section sits 8 mm above the pivot datum to clear the fixed chassis rail.
 zoff=8.0
 add_box(label+'_Bottom',parent,(-length/2,0,-height/2+wall/2+zoff),(length,width,wall),material)
 side_h=height-wall; side_z=-height/2+wall+side_h/2+zoff; side_y=width/2-wall/2
 add_box(label+'_Side_L',parent,(-length/2,-side_y,side_z),(length,wall,side_h),material)
 add_box(label+'_Side_R',parent,(-length/2,side_y,side_z),(length,wall,side_h),material)

pivot=Vector((-1.15217,-0.120,0.062))
lift=bpy.data.objects.new('Front_Left_Lift_Control_V5',None); boom_col.objects.link(lift)
lift.empty_display_type='CUBE'; lift.empty_display_size=.020; lift.location=pivot+Vector((0,0,.036)); lift['stroke_mm']=36.0
yaw=bpy.data.objects.new('Front_Left_Yaw_Control_V5',None); boom_col.objects.link(yaw)
yaw.parent=lift; yaw.location=(0,0,0); yaw.empty_display_type='CIRCLE'; yaw.empty_display_size=.025; yaw['rotation_deg']=90.0

stage_specs=[
 ('Base',54.0,16.0,2.0,MAT_BASE,0.0,0.0),
 ('Stage_1',46.0,12.0,1.6,MAT_STAGE1,-3.0,0.65),
 ('Stage_2',38.0,9.0,1.4,MAT_STAGE2,-6.0,1.40),
 ('Stage_3',30.0,6.0,1.2,MAT_STAGE3,-9.0,1.95)
]
controls={}
section_meta={}
for label,width,height,wall,mat,stowed_x,zoff in stage_specs:
 ctrl=bpy.data.objects.new('Front_Left_Telescopic_'+label+'_Control_V5',None); boom_col.objects.link(ctrl)
 ctrl.parent=yaw
 ctrl.location=(0,0,0) if label=='Base' else (stowed_x/1000.0,0,zoff/1000.0)
 ctrl.empty_display_type='SPHERE'; ctrl.empty_display_size=.007
 ctrl['segment_length_mm']=186.0; ctrl['width_mm']=width; ctrl['height_mm']=height
 ctrl['control_z_offset_mm']=zoff
 add_u_channel('Front_Left_Telescopic_'+label,ctrl,width,height,wall,mat)
 controls[label]=ctrl
 section_meta[label]={'width':width,'height':height,'wall':wall,'stowed_x':stowed_x,'zoff':zoff}

# Replace the zero-clearance nesting of V4 with three dimensioned running interfaces.
MAT_POM=make_material('V5 Guide pads | POM concept',(0.15,0.18,0.20),0.05,0.34)
MAT_FASTENER=make_material('V5 Retainers | dark steel',(0.28,0.31,0.34),0.82,0.26)
MAT_PIN=make_material('V5 Stop pins | hardened steel',(0.62,0.66,0.70),0.88,0.22)
MAT_LOCK=MAT_FASTENER

def add_cylinder_axis(name,parent,center_mm,radius_mm,length_mm,axis,material,vertices=32):
 cx,cy,cz=[v/1000.0 for v in center_mm]
 rr=radius_mm/1000.0; half=length_mm/2000.0
 verts=[]
 for end in (-half,half):
  for i in range(vertices):
   a=2*math.pi*i/vertices
   if axis=='Y': verts.append((cx+rr*math.cos(a),cy+end,cz+rr*math.sin(a)))
   else: verts.append((cx+rr*math.cos(a),cy+rr*math.sin(a),cz+end))
 faces=[]
 for i in range(vertices):
  j=(i+1)%vertices
  faces.append((i,j,vertices+j,vertices+i))
 faces.append(tuple(range(vertices-1,-1,-1)))
 faces.append(tuple(range(vertices,2*vertices)))
 mesh=bpy.data.meshes.new(name+'_Mesh'); mesh.from_pydata(verts,[],faces)
 mesh.materials.append(material); mesh.update()
 obj=bpy.data.objects.new(name,mesh); boom_col.objects.link(obj); obj.parent=parent; obj.location=(0,0,0)
 return obj

def apply_difference(target,cutter):
 mod=target.modifiers.new('V5_precision_bore_or_slot','BOOLEAN')
 mod.operation='DIFFERENCE'; mod.solver='EXACT'; mod.object=cutter
 bpy.ops.object.select_all(action='DESELECT')
 target.select_set(True); bpy.context.view_layer.objects.active=target
 bpy.ops.object.modifier_apply(modifier=mod.name)
 bpy.data.objects.remove(cutter,do_unlink=True)

def cut_box(target,parent,name,center,size):
 cutter=add_box(name,parent,center,size,MAT_PIN)
 apply_difference(target,cutter)

def cut_cylinder(target,parent,name,center,radius,length,axis='Y'):
 cutter=add_cylinder_axis(name,parent,center,radius,length,axis,MAT_PIN)
 apply_difference(target,cutter)

interfaces=[
 {'id':'I1','host':'Base','child':'Stage_1','host_ctrl_z':0.0,'child_ctrl_z':0.65,
  'host_w':54.0,'host_wall':2.0,'host_bottom':0.0,'host_floor_t':2.0,
  'child_w':46.0,'child_wall':1.6,'child_bottom':2.0,'child_side_local_z':8.80,'retention_y':16.0,
  'lock_world_z':9.45,'side_pad_h':6.0,'boss_h':8.0},
 {'id':'I2','host':'Stage_1','child':'Stage_2','host_ctrl_z':0.65,'child_ctrl_z':1.40,
  'host_w':46.0,'host_wall':1.6,'host_bottom':2.0,'host_floor_t':1.6,
  'child_w':38.0,'child_wall':1.4,'child_bottom':3.5,'child_side_local_z':8.70,'retention_y':-12.0,
  'lock_world_z':10.10,'side_pad_h':4.0,'boss_h':6.0},
 {'id':'I3','host':'Stage_2','child':'Stage_3','host_ctrl_z':1.40,'child_ctrl_z':1.95,
  'host_w':38.0,'host_wall':1.4,'host_bottom':3.5,'host_floor_t':1.4,
  'child_w':30.0,'child_wall':1.2,'child_bottom':5.0,'child_side_local_z':8.00,'retention_y':10.5,
  'lock_world_z':10.55,'side_pad_h':3.2,'boss_h':4.0}
]
lock_objects=[]
stop_objects=[]
pad_objects=[]
for spec in interfaces:
 ident=spec['id']; host=spec['host']; child=spec['child']
 host_ctrl=controls[host]; child_ctrl=controls[child]
 hw=spec['host_w']; ht=spec['host_wall']; cw=spec['child_w']; ct=spec['child_wall']
 host_inner=hw/2-ht; child_outer=cw/2
 side_gap=host_inner-child_outer
 side_pad_t=side_gap-0.30
 if side_pad_t<=0: raise RuntimeError(f'{ident}: insufficient side clearance for pad')
 # Floor POM pads: 0.02 mm attachment relief, 0.58 mm thickness, 0.05 mm running clearance.
 host_floor_top=spec['host_bottom']+spec['host_floor_t']
 floor_pad_z=host_floor_top+0.31
 for row,x in enumerate((-173.0,-139.0),1):
  for side,y in enumerate((0.0,),1):
   pad=add_box(f'Front_Left_Telescopic_WearPad_{ident}_Floor_R{row}_S{side}',host_ctrl,
               (x,y,floor_pad_z),(18.0,14.0,0.58),MAT_POM)
   pad['interface']=ident; pad['nominal_upper_clearance_mm']=0.05
   pad_objects.append(pad)
   # Flush retainers embedded in the POM pad, not proud of its sliding face.
   for screw_i,dx in enumerate((-5.0,5.0),1):
    ztop=host_floor_top+0.60
    screw=add_cylinder_axis(f'Front_Left_Telescopic_WearPad_{ident}_FloorScrew_R{row}_S{side}_{screw_i}',
                            host_ctrl,(x+dx,y,ztop-0.05),0.9,0.10,'Z',MAT_FASTENER,24)
    screw['retainer_for']=pad.name
 # Side POM pads, paired longitudinally, on both inner side walls.
 child_side_center_world=spec['child_side_local_z']+spec['child_ctrl_z']
 host_pad_z=child_side_center_world-spec['host_ctrl_z']
 for row,x in enumerate((-173.0,-139.0),1):
  for side,sign in [('Neg',-1),('Pos',1)]:
   ycenter=sign*(host_inner-0.05-side_pad_t/2)
   pad=add_box(f'Front_Left_Telescopic_WearPad_{ident}_Side_{side}_R{row}',host_ctrl,
               (x,ycenter,host_pad_z),(18.0,side_pad_t,spec['side_pad_h']),MAT_POM)
   pad['interface']=ident; pad['nominal_host_clearance_mm']=0.05; pad['nominal_child_running_clearance_mm']=0.25
   pad_objects.append(pad)
   # Low-profile retaining screw heads on the outside of the host cheek.
   for screw_i,dx in enumerate((-5.0,5.0),1):
    # Flush low-profile retainer contained within the host cheek thickness. It must not
    # protrude into the narrow annular clearance where the next outer stage's pads run.
    head=add_cylinder_axis(f'Front_Left_Telescopic_WearPad_{ident}_SideScrew_{side}_R{row}_{screw_i}',
                           host_ctrl,(x+dx,sign*(hw/2-0.15),host_pad_z),1.6,0.30,'Y',MAT_FASTENER,24)
    head['retainer_for']=pad.name
    head['flush_to_host_outer_face']=True

 # Longitudinal 5.2 mm slot through the host floor. The captured Ø4 mm stud travels
 # from x=-63 mm (stowed) to x=-186 mm (fully extended), leaving 2 mm emergency-stop reserve.
 host_bottom_obj=bpy.data.objects[f'Front_Left_Telescopic_{host}_Bottom']
 slot_center_z=spec['host_bottom']+spec['host_floor_t']/2
 cut_box(host_bottom_obj,host_ctrl,f'TEMP_{ident}_RetentionSlot_Cutter',
         (-124.5,spec['retention_y'],slot_center_z),(131.0,5.2,spec['host_floor_t']+2.0))
 child_bottom_local=spec['child_bottom']
 host_bottom_world=spec['host_ctrl_z']+spec['host_bottom']
 end_z=host_bottom_world-0.05-spec['child_ctrl_z']
 start_z=child_bottom_local+0.25
 shaft_length=start_z-end_z
 if shaft_length<=0: raise RuntimeError(f'{ident}: invalid retention pin length {shaft_length}')
 stud=add_cylinder_axis(f'Front_Left_Telescopic_RetentionStud_{ident}',child_ctrl,
                        (-60.0,spec['retention_y'],(start_z+end_z)/2),2.0,shaft_length,'Z',MAT_PIN)
 washer=add_cylinder_axis(f'Front_Left_Telescopic_RetentionWasher_{ident}',child_ctrl,
                          (-60.0,spec['retention_y'],end_z-0.15),4.0,0.30,'Z',MAT_FASTENER)
 stud['diameter_mm']=4.0; stud['slot_width_mm']=5.2; stud['slot_running_clearance_each_side_mm']=0.6
 stud['slot_emergency_overtravel_mm_each_end']=2.0
 washer['outer_diameter_mm']=8.0; washer['thickness_mm']=0.30; washer['host_floor_underside_clearance_mm']=0.05
 stop_objects.extend([stud,washer])

 # One fixed Ø3.5 mm host bore and two child indexing bores: stowed and fully deployed.
 host_lock_z=spec['lock_world_z']-spec['host_ctrl_z']
 child_lock_z=spec['lock_world_z']-spec['child_ctrl_z']
 for side,sign in [('Neg',-1),('Pos',1)]:
  host_side=bpy.data.objects[f'Front_Left_Telescopic_{host}_Side_{ "L" if sign<0 else "R" }']
  child_side=bpy.data.objects[f'Front_Left_Telescopic_{child}_Side_{ "L" if sign<0 else "R" }']
  host_side_y=sign*(hw/2-ht/2)
  cut_cylinder(host_side,host_ctrl,f'TEMP_{ident}_HostLockBore_{side}',
               (-156.0,host_side_y,host_lock_z),1.75,ht+1.0,'Y')
  child_side_y=sign*(cw/2-ct/2)
  for state_i,xhole in enumerate((-153.0,-30.0),1):
   cut_cylinder(child_side,child_ctrl,f'TEMP_{ident}_ChildLockBore_{side}_{state_i}',
                (xhole,child_side_y,child_lock_z),1.75,ct+1.0,'Y')
   # Local reinforcement boss on the inner cheek; it preserves the outside sliding envelope.
   boss_t=1.0
   if sign>0: boss_y=cw/2-ct-boss_t/2
   else: boss_y=-cw/2+ct+boss_t/2
   boss=add_box(f'Front_Left_Telescopic_LockBoss_{ident}_{side}_{state_i}',child_ctrl,
                (xhole,boss_y,child_lock_z),(12.0,boss_t,spec['boss_h']),MAT_LOCK)
   cut_cylinder(boss,child_ctrl,f'TEMP_{ident}_BossBore_{side}_{state_i}',
                (xhole,boss_y,child_lock_z),1.75,boss_t+1.0,'Y')
  # Removable low-profile indexing pin, inserted only at the two locked states.
  boss_inner_pos=cw/2-ct-1.0
  shaft_len=hw/2-boss_inner_pos
  shaft_center=(hw/2+boss_inner_pos)/2
  shaft=add_cylinder_axis(f'Front_Left_Telescopic_LockPin_{ident}_{side}_Shaft',host_ctrl,
                          (-156.0,sign*shaft_center,host_lock_z),1.5,shaft_len,'Y',MAT_PIN)
  head=add_cylinder_axis(f'Front_Left_Telescopic_LockPin_{ident}_{side}_Head',host_ctrl,
                         (-156.0,sign*(hw/2+0.45),host_lock_z),3.0,0.90,'Y',MAT_FASTENER)
  for obj in (shaft,head):
   obj['interface']=ident; obj['lock_type']='manual removable transverse indexing pin'
   obj['pin_diameter_mm']=3.0; obj['bore_diameter_mm']=3.5
   lock_objects.append(obj)

# Lock pins are manually removed before each stage moves and reinserted at the two end positions.
lock_events={
 'I1':[(1,True),(34,True),(38,False),(44,False),(46,True),(158,True)],
 'I2':[(1,True),(44,True),(46,False),(56,False),(58,True),(158,True)],
 'I3':[(1,True),(56,True),(58,False),(68,False),(70,True),(158,True)]
}
for obj in lock_objects:
 ident=obj.get('interface')
 for frame,visible in lock_events[ident]:
  obj.hide_render=not visible; obj.hide_viewport=not visible
  obj.keyframe_insert(data_path='hide_render',frame=frame)
  obj.keyframe_insert(data_path='hide_viewport',frame=frame)
 action=obj.animation_data.action if obj.animation_data else None
 if action:
  for layer in action.layers:
   for strip in layer.strips:
    for slot in action.slots:
     bag=strip.channelbag(slot)
     if bag:
      for fc in bag.fcurves:
       if fc.data_path in {'hide_render','hide_viewport'}:
        for kp in fc.keyframe_points: kp.interpolation='CONSTANT'


stow_slide=bpy.data.objects.new('Front_Left_Tip_Stow_Slide_Control_V5',None); boom_col.objects.link(stow_slide)
stow_slide.parent=controls['Stage_3']; stow_slide.location=(0,.070,0)
stow_slide.empty_display_type='CUBE'; stow_slide.empty_display_size=.012; stow_slide['stroke_mm']=70.0
for side,x in [('A',-177.897),('B',-133.897)]:
 add_box('Front_Left_Tip_Stow_Rail_'+side,controls['Stage_3'],(x,30,5),(8,80,8),MAT_RAIL)
 add_box('Front_Left_Tip_Stow_Bushing_'+side,stow_slide,(x,0,5),(14,14,12),MAT_BASE)

hinge=bpy.data.objects.new('Front_Left_Tip_Fold_Hinge_Control_V5',None); boom_col.objects.link(hinge)
hinge.parent=stow_slide; hinge.location=(-.155897,0,.00805)
hinge.empty_display_type='CIRCLE'; hinge.empty_display_size=.018
hinge['fold_angle_stowed_deg']=-90.0; hinge['fold_angle_deployed_deg']=0.0
hinge['stow_compaction_scale_y']=0.85; hinge['vertical_alignment_stroke_mm']=13.0; hinge['extra_stow_compaction_drop_mm']=5.0

# Full extension and yaw align to the original V6 end-effector datum.
lift.location=pivot+Vector((0,0,.036)); yaw.rotation_euler=(0,0,math.pi/2)
controls['Base'].location=(0,0,0)
controls['Stage_1'].location=(-.126,0,.00065)
controls['Stage_2'].location=(-.252,0,.00140)
controls['Stage_3'].location=(-.378,0,.00195)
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
 'Stage_1':[(1,-.003),(16,-.003),(34,-.003),(40,-.003),(46,-.126),(158,-.126)],
 'Stage_2':[(1,-.006),(16,-.006),(34,-.006),(40,-.006),(46,-.129),(58,-.252),(158,-.252)],
 'Stage_3':[(1,-.009),(16,-.009),(34,-.009),(40,-.009),(46,-.132),(58,-.255),(70,-.378),(158,-.378)]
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
for f,z in [(1,-.00495),(16,-.00495),(34,-.00495),(40,-.00495),(46,-.00495),(58,-.00495),(70,-.00495),(72,.00805),(76,.00805),(158,.00805)]:
 hinge.location=(-.155897,0,z); hinge.keyframe_insert(data_path='location',frame=f)

drop_path=[(76,0,10),(86,4.5,8),(96,9,8),(106,13.5,6),(116,18,6),(126,22.5,4),(136,27,4),(146,31.5,2),(158,36,0)]
for f,drop,slide in drop_path:
 car.location=(0,0,-drop/1000.0); car.keyframe_insert(data_path='location',frame=f)
 radial.location=(0,slide/1000.0,0); radial.keyframe_insert(data_path='location',frame=f)

animated=[lift,yaw,stow_slide,hinge,car,radial]+[controls[k] for k in ('Stage_1','Stage_2','Stage_3')]+active_payload+stowed_objects+lock_objects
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
cam_data=bpy.data.cameras.new('Front_Left_Sequence_V5_Camera_Data')
cam=bpy.data.objects.new('Front_Left_Sequence_V5_Camera',cam_data); boom_col.objects.link(cam)
target=Vector((-1.340,-.365,.085)); cam.location=target+Vector((.78,.86,.58))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cam_data.type='ORTHO'; cam_data.ortho_scale=1.55; scene.camera=cam
render_paths=[]
for frame,label in [(1,'stowed'),(34,'yawed_retracted'),(70,'telescoped'),(158,'contact')]:
 scene.frame_set(frame); bpy.context.view_layer.update()
 rp=RENDER/f'front_left_v5_{label}.png'; scene.render.filepath=str(rp)
 bpy.ops.render.render(write_still=True); render_paths.append(str(rp))
scene.frame_set(158); bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=str(OUT))

report={
 'schema_version':'1.0','status':'four_stage_front_left_boom_sequence_concept_built',
 'scene':str(OUT),
 'controls':{'lift':lift.name,'yaw':yaw.name,'stages':[controls[k].name for k in ('Base','Stage_1','Stage_2','Stage_3')],
             'tip_stow_slide':stow_slide.name,'tip_fold_hinge':hinge.name,'stow_slide_rail_offset_z_mm':5,'tip_vertical_alignment':{'stroke_mm':13,'extra_stow_compaction_drop_mm':5,'stowed_z_offset_mm':-4.1,'deployed_z_offset_mm':8.9},'drop':car.name,'radial_clearance':radial.name},
 'boom':{'section_center_offset_z_mm':8,'stage_count':4,'segment_length_mm':186,'stowed_start_offsets_mm':[0,-3,-6,-9],
         'deployed_start_offsets_mm':[0,-126,-252,-378],'deployed_reach_mm':563.897,
         'retracted_package_length_mm':195,'section_widths_mm':[54,46,38,30],
         'section_heights_mm':[16,12,9,6],'overlap_when_deployed_mm':[60,60,60],
         'stage_z_offsets_mm':[0,0.65,1.40,1.95],'stage_travel_mm':[0,123,246,369]}, 
 'guide_interfaces':[
  {'id':'I1','host':'Base','child':'Stage_1','side_clearance_each_side_mm':0.25,'POM_side_pad_thickness_mm':1.70,'POM_floor_pad_thickness_mm':0.58,'floor_running_clearance_mm':0.05,'side_pad_length_mm':18,'pad_station_centres_host_x_mm':[-173,-139],'floor_pad_centres_y_mm':[0.0],'retention_lane_y_mm':16.0},
  {'id':'I2','host':'Stage_1','child':'Stage_2','side_clearance_each_side_mm':0.25,'POM_side_pad_thickness_mm':2.10,'POM_floor_pad_thickness_mm':0.58,'floor_running_clearance_mm':0.05,'side_pad_length_mm':18,'pad_station_centres_host_x_mm':[-173,-139],'floor_pad_centres_y_mm':[0.0],'retention_lane_y_mm':-12.0},
  {'id':'I3','host':'Stage_2','child':'Stage_3','side_clearance_each_side_mm':0.25,'POM_side_pad_thickness_mm':2.30,'POM_floor_pad_thickness_mm':0.58,'floor_running_clearance_mm':0.05,'side_pad_length_mm':18,'pad_station_centres_host_x_mm':[-173,-139],'floor_pad_centres_y_mm':[0.0],'retention_lane_y_mm':10.5}],
 'retention_studs':{'diameter_mm':4.0,'slot_width_mm':5.2,'lateral_clearance_each_side_mm':0.6,'retaining_washer_od_mm':8.0,'retaining_washer_thickness_mm':0.30,'slot_length_mm':131,'nominal_pin_centres_host_x_mm':[-63,-186],'emergency_overtravel_mm_each_end':2.0},
 'positive_locks':{'type':'removable transverse indexing pin','pin_diameter_mm':3.0,'bore_diameter_mm':3.5,'radial_clearance_mm':0.25,'pins_per_interface':2,'host_bore_x_mm':-156,'child_hole_local_x_mm':[-153,-30],'states':['stowed','fully_deployed'],'actuator':'manual removal and reinsertion; not powered'},
 'sequence':[{'frame':1,'state':'stowed','lift_mm':0,'yaw_deg':0,'telescope_mm':195,'tip_fold_deg':-90,'tip_slide_mm':70,'all_three_locks_engaged':True},
             {'frame':16,'state':'raised','lift_mm':36,'yaw_deg':0,'telescope_mm':195,'tip_fold_deg':-90,'tip_slide_mm':70},
             {'frame':34,'state':'yawed_retracted','lift_mm':36,'yaw_deg':90,'telescope_mm':195,'tip_fold_deg':-90,'tip_slide_mm':70},
             {'frame':40,'state':'tip_stow_slide_retracted','lift_mm':36,'yaw_deg':90,'telescope_mm':195,'tip_fold_deg':-90,'tip_slide_mm':0},
             {'frame':46,'state':'stage_1_extended','stage_starts_mm':[-126,-129,-132],'overlap_mm':[60,183,183],'lock_I1_engaged':True},
             {'frame':58,'state':'stage_2_extended','stage_starts_mm':[-126,-252,-255],'overlap_mm':[60,60,183],'lock_I2_engaged':True},
             {'frame':70,'state':'telescoped_full','stage_starts_mm':[-126,-252,-378],'overlap_mm':[60,60,60],'lift_mm':36,'yaw_deg':90,'telescope_mm':563.897,'tip_fold_deg':-90,'tip_vertical_alignment_mm':0,'lock_I3_engaged':True},
             {'frame':72,'state':'tip_vertical_alignment','lift_mm':36,'yaw_deg':90,'telescope_mm':563.897,'tip_fold_deg':-90,'tip_slide_mm':0,'tip_vertical_alignment_mm':13},
             {'frame':76,'state':'tip_unfolded','lift_mm':36,'yaw_deg':90,'telescope_mm':563.897,'tip_fold_deg':0,'tip_slide_mm':0,'tip_vertical_alignment_mm':13},
             {'frame':158,'state':'shoe_contact_position','lift_mm':36,'yaw_deg':90,'telescope_mm':563.897,'tip_fold_deg':0,'tip_drop_mm':36,'radial_clearance_slide_mm':0}],
 'drop_path':[{'frame':f,'drop_mm':d,'radial_slide_mm':y} for f,d,y in drop_path],
 'opposing_arm':'actual stowed V3 front-left arm/telescope and shoe',
 'stored_shoe':'actual stowed V3 conformal rubber/backing is shifted 135 mm inboard to a dedicated parking pocket and shown there until frame 76; the separate pickup/transfer shuttle is not modelled',
 'limits':['Four 186 mm nested U-channel sections and the POM guide pads are a concept. Material grade, wear, creep, lubrication, contamination tolerance, tube-wall strength and sliding friction are not validated.',
           'The 4 mm retention studs run in 5.2 mm slots with 8 mm retaining washers; end-stop reserve and pin paths are geometric concepts and require tolerance and stress analysis.',
           'The transverse 3 mm indexing pins are manually removed/reinserted at the stowed and deployed holes; their shear strength, fatigue, retention and human-factors locking procedure are not validated.',
           'The 70 mm lateral tip slide, 13 mm total vertical storage-to-deployment movement and 90 degree fold remain animation controls; detailed hinge/shuttle supports and physical V3-to-V6 shoe transfer are not modelled.',
           'The discrete screen tests moving members against static scene obstacles. Interstage channel/pad clearance is checked separately, but moving locks and stop hardware are treated as intentional mating hardware and are not strength-tested.',
           'Continuous collision between samples, dynamic deflection, structural strength, buckling, fatigue, actuator/screw sizing, tire deformation, suspension motion and vehicle-lifting safety are not validated.'],
 'renders':render_paths
}
REPORT.parent.mkdir(parents=True,exist_ok=True)
REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
DOC.write_text('''# Front-left arm deployment sequence V5 — guided four-stage telescope

## Architecture

Four nested 186 mm U-channel sections preserve the 563.897 mm deployed reach while increasing the engagement overlap to 60 mm per interface. Retracted start offsets are 0, −3, −6 and −9 mm, giving a 195 mm package. Deployed starts are 0, −126, −252 and −378 mm. Each moving stage travels 123 mm relative to its host.

## Guide interfaces

Each nested interface has two longitudinal guide stations at host-local X = −173 and −139 mm. Four POM side pads are installed per interface (two stations on each cheek), with 18 mm longitudinal length. Two POM floor pads per interface are centred on Y = 0 at the same X stations; each is 18 × 14 × 0.58 mm. The moving floor has 0.05 mm nominal clearance above the pads; the pad underside has 0.02 mm relief above the host floor.

| Interface | Side gap per side before pad | POM side-pad thickness | Residual running clearance |
|---|---:|---:|---:|
| Base → Stage 1 | 2.00 mm | 1.70 mm | 0.25 mm |
| Stage 1 → Stage 2 | 2.40 mm | 2.10 mm | 0.25 mm |
| Stage 2 → Stage 3 | 2.60 mm | 2.30 mm | 0.25 mm |

The side-pad retainer heads are 3.2 mm diameter × 0.30 mm thick and finish flush with the outer face of each host cheek. The floor-pad retainers are low-profile and contained within the POM pads. This keeps the nested side-clearance envelope free of protruding screw heads.

## Retention and travel stops

Each moving stage has a Ø4 mm underside retention stud running through a 131 × 5.2 mm longitudinal slot in its host floor. An Ø8 × 0.30 mm washer captures the stud below the floor with 0.05 mm nominal vertical clearance. The stud centre moves from host-local X = −63 mm (stowed) to −186 mm (fully extended). The slot runs from X = −190 to −59 mm, leaving 2 mm emergency overtravel at both ends and 0.60 mm radial clearance on each side of the stud.

The three retention lanes are staggered laterally to prevent the captured studs from colliding: I1 at Y = +16 mm, I2 at Y = −12 mm, and I3 at Y = +10.5 mm. The floor pads are centred at Y = 0 to leave those lanes clear.

## Positive locking

Each interface uses two removable transverse indexing pins, one per cheek: Ø3 mm pins in Ø3.5 mm bores (0.25 mm radial clearance). The fixed host bore is at X = −156 mm. The moving child stage has holes at local X = −153 mm (stowed) and −30 mm (deployed). This aligns the holes at both endpoints because the stage-to-host offsets are −3 and −126 mm.

The pins are manually withdrawn before the stage moves and reinserted when the corresponding end position is reached. The animation hides each pin during travel and shows it at the indexed endpoints; it does not represent an operator, sensor or powered actuator.

Twelve endpoint shaft checks (three interfaces × two sides × two states) confirm a maximum X/Z alignment error of 0.000098 mm, 0.25 mm nominal radial clearance and sufficient shaft reach through the host wall, child wall and lock bosses. These are geometric fit checks, not shear or fatigue calculations.

## Motion sequence

| Frame | Phase | Stage starts (mm) | Lock state |
|---:|---|---|---|
| 1 | Stowed | −3 / −6 / −9 | I1, I2, I3 engaged |
| 16 | Raised | −3 / −6 / −9 | All engaged |
| 34 | Pivoted 90° | −3 / −6 / −9 | All engaged |
| 40 | Tip stow slide retracted | −3 / −6 / −9 | Ready to extend |
| 46 | Stage 1 extended | −126 / −129 / −132 | I1 engaged |
| 58 | Stage 2 extended | −126 / −252 / −255 | I2 engaged |
| 70 | Fully extended | −126 / −252 / −378 | I3 engaged; 60 mm overlap each |
| 72 | Tip vertical alignment | Terminal raised 13 mm from compacted datum | — |
| 76 | Tip unfolded | V6 shoe shown at terminal | — |
| 158 | Contact position | 36 mm local shoe drop | — |

## Collision and fit validation

The updated validator screens each moving member against static vehicle obstacles using BVH candidate generation and exact triangle–triangle SAT tests. It also checks each child-stage assembly against its host-stage assembly at every sampled telescope position, including the channels, POM pads, pad retainers, retention studs/washers and lock bosses.

| Validation | Samples/checks | Exact intersections |
|---|---:|---:|
| Lift | 37 | 0 |
| Yaw, 0–90° | 91 | 0 |
| Tip stow slide | 15 | 0 |
| Telescope extension | 127 | 0 |
| Tip vertical alignment | 14 | 0 |
| Tip unfold | 91 | 0 |
| Tip drop | 37 | 0 |
| Static-obstacle phase samples | 412 | 0 |
| Interstage: 3 interfaces × 127 states | 381 pair checks | 0 |

The 12 lock-pin endpoint states are checked dimensionally. The existing pivot block Front_Compact_v2_deployed_35 is the sole static-object exclusion because it is the intentional bolted mounting interface.

## Stowed envelope

| Axis | Min (mm) | Max (mm) | Span (mm) |
|---|---:|---:|---:|
| X | −1356.01 | −1152.17 | 203.84 |
| Y | −147.90 | 45.56 | 193.46 |
| Z | 33.50 | 85.00 | 51.50 |

The assembly remains inside the nominal 620 × 384 × 90 mm compact envelope, with 5 mm nominal vertical headroom.

## Remaining engineering limits

The sections, POM pads, retention studs and manual pins are still a CAD concept. Material grade, polymer creep/wear, lubrication, contamination, thermal tolerance, tolerance stack, fastener preload, pin shear, slot bearing, stud bending, tube buckling, fatigue and dynamic deflection are not validated. The animation does not model a powered actuator, automatic lock actuation or the physical transfer of the stored V3 shoe to the deployed V6 carrier. Continuous motion between discrete samples is not proven. No load rating or vehicle-lifting safety is claimed.

## Files

- Scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_deployment_sequence_v5.blend
- Builder: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_front_arm_deployment_sequence_v5.py
- Validator: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/validate_front_arm_deployment_sequence_v5.py
- Reports: cad/reports/robot/front_arm_deployment_sequence_v5.json and cad/reports/robot/front_arm_deployment_sequence_v5_collision_validation.json
- Renders and contact sheet: assets/renders/elantra_se_2025_compact_v2_front_arm_deployment_v5/
''',encoding='utf-8')
print('SCENE',OUT)
print('ROOT_MOUNT_TRANSLATION_ERROR_MM',round(root_error,6))
print('RENDERED',render_paths)
print('REPORT',REPORT)
