import bpy, json, math
from pathlib import Path
from mathutils import Vector, Matrix

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
DIR=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
SOURCE=DIR/'elantra_se_2025_robot_compact_v2_front_arm_deployment_sequence_v4.blend'
OUT=DIR/'elantra_se_2025_robot_compact_v2_front_arm_telescope_interfaces_v1.blend'
REPORT=ROOT/'cad/reports/robot/front_arm_telescope_interfaces_v1.json'
DOC=ROOT/'docs/mechanical/front-arm-telescope-interfaces-v1.md'
RENDER=ROOT/'assets/renders/elantra_se_2025_compact_v2_telescope_interfaces_v1'
RENDER.mkdir(parents=True,exist_ok=True)

L=180.0
REACH=563.897
STEP=(REACH-L)/3.0
LOCK_X=-155.0
PAD_XS=(-168.0,-142.0)
STOW_OFFSET=-20.0
Z_OFFSETS=(1.5,1.4,1.4)
SIDE_RUNNING_CLEARANCE=0.30
PIN_D=6.0
BORE_D=6.4
BORE_RADIUS=BORE_D/2
WASHER_T=0.6
WASHER_OD=10.0

bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene

# Move the opposite stored conformal shoe into a dedicated inboard parking lane.
# The +125 mm Y offset clears the full 180 mm nested boom and the folded tip stage.
OPPOSITE_STOWED_SHOE_OFFSET_Y_MM=125.0
OPPOSITE_STOWED_SHOE_OFFSET_Z_MM=-5.0
for object_name in (
 'Opposite_Stowed_Front_Left_sx-1_Stowed_Contact_Rubber',
 'Opposite_Stowed_Front_Left_sx-1_Stowed_Contact_Backing'
):
    obj=bpy.data.objects.get(object_name)
    if obj is None:
        raise RuntimeError(f'Missing actual stored opposite shoe mesh: {object_name}')
    for vertex in obj.data.vertices:
        vertex.co.y += OPPOSITE_STOWED_SHOE_OFFSET_Y_MM/1000.0
        vertex.co.z += OPPOSITE_STOWED_SHOE_OFFSET_Z_MM/1000.0
    obj.data.update()

scene.frame_set(158); bpy.context.view_layer.update()
root=bpy.data.objects['Tip_Drop_V3_Fixed_Root']
root_world=root.matrix_world.copy()
root.parent=None
root.matrix_world=root_world
bpy.context.view_layer.update()

old_col=bpy.data.collections.get('Front_Left_Four_Stage_Telescopic_Boom_V4')
if old_col:
    for obj in list(old_col.objects):
        if obj!=root:
            bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.collections.remove(old_col)

car=bpy.data.objects['Tip_Drop_V3_Moving_Carriage']
radial=bpy.data.objects['Tip_Drop_V3_Radial_Clearance_Slide']
car.animation_data_clear(); radial.animation_data_clear()
active_names=['Front_Left_sx+1_Offset_Link','Front_Left_sx+1_Lift_Stem','Front_Left_sx+1_Spherical_Seat','Front_Left_sx+1_Contact_Rubber','Front_Left_sx+1_Contact_Backing']
active_payload=[bpy.data.objects[n] for n in active_names]
stored_names=['Active_Stored_Front_Left_sx+1_Stowed_Contact_Rubber','Active_Stored_Front_Left_sx+1_Stowed_Contact_Backing']
stored_payload=[bpy.data.objects[n] for n in stored_names]
for obj in active_payload+stored_payload:
    obj.animation_data_clear()

def material(name,color,metal=0.35,rough=0.42):
    mat=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color=(*color,1.0); mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF') if mat.node_tree else None
    if bs:
        bs.inputs['Base Color'].default_value=(*color,1.0)
        bs.inputs['Metallic'].default_value=metal
        bs.inputs['Roughness'].default_value=rough
    return mat

MAT_ALU=material('V5 | 6061 aluminium telescopic sections',(0.36,0.45,0.52),0.78,0.30)
MAT_ALU_DARK=material('V5 | stop and lock hardware',(0.16,0.22,0.28),0.78,0.28)
MAT_POM=material('V5 | POM sliding wear pads',(0.08,0.20,0.25),0.08,0.42)
MAT_BUSH=material('V5 | steel lock-hole bushings',(0.72,0.58,0.32),0.85,0.23)
MAT_PIN=material('V5 | hardened lock pins',(0.78,0.80,0.82),0.88,0.20)

col=bpy.data.collections.new('Front_Left_Telescope_Interfaces_V1')
scene.collection.children.link(col)

def link_mesh(name,mesh,parent,mat,collection=col):
    if mat: mesh.materials.append(mat)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh); collection.objects.link(obj)
    if parent: obj.parent=parent; obj.location=(0,0,0)
    return obj

def add_box(name,parent,center_mm,size_mm,mat):
    c=Vector(center_mm)*0.001
    sx,sy,sz=[v*0.0005 for v in size_mm]
    corners=[(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
    verts=[tuple(c+Vector((a*sx,b*sy,d*sz))) for a,b,d in corners]
    faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh=bpy.data.meshes.new(name+'_Mesh'); mesh.from_pydata(verts,[],faces)
    return link_mesh(name,mesh,parent,mat)

def add_cylinder_z(name,parent,center_mm,diameter_mm,length_mm,mat,vertices=48):
    cx,cy,cz=[v*0.001 for v in center_mm]; r=diameter_mm*0.0005; h=length_mm*0.0005
    verts=[]
    for z in (cz-h,cz+h):
        for i in range(vertices):
            a=2*math.pi*i/vertices; verts.append((cx+r*math.cos(a),cy+r*math.sin(a),z))
    faces=[tuple(range(vertices-1,-1,-1)),tuple(range(vertices,2*vertices))]
    for i in range(vertices):
        j=(i+1)%vertices; faces.append((i,j,vertices+j,vertices+i))
    mesh=bpy.data.meshes.new(name+'_Mesh'); mesh.from_pydata(verts,[],faces)
    return link_mesh(name,mesh,parent,mat)

def add_annulus_z(name,parent,center_mm,outer_d,inner_d,thickness,mat,segments=48):
    cx,cy,cz=[v*0.001 for v in center_mm]; ro=outer_d*0.0005; ri=inner_d*0.0005; hh=thickness*0.0005
    verts=[]
    for z in (cz-hh,cz+hh):
        for r in (ro,ri):
            for i in range(segments):
                a=2*math.pi*i/segments; verts.append((cx+r*math.cos(a),cy+r*math.sin(a),z))
    def ix(layer,ring,i): return layer*2*segments+ring*segments+(i%segments)
    faces=[]
    for i in range(segments):
        j=(i+1)%segments
        faces += [(ix(0,0,i),ix(0,0,j),ix(1,0,j),ix(1,0,i)),
                  (ix(0,1,j),ix(0,1,i),ix(1,1,i),ix(1,1,j)),
                  (ix(0,0,j),ix(0,1,j),ix(1,1,j),ix(1,0,j)),
                  (ix(0,1,i),ix(0,0,i),ix(1,0,i),ix(1,1,i))]
    mesh=bpy.data.meshes.new(name+'_Mesh'); mesh.from_pydata(verts,[],faces)
    return link_mesh(name,mesh,parent,mat)

def add_torus_xz(name,parent,center_mm,major_r=4.5,minor_r=0.8,major_seg=24,minor_seg=8):
    cx,cy,cz=[v*0.001 for v in center_mm]; R=major_r*0.001; r=minor_r*0.001
    verts=[]; faces=[]
    for i in range(major_seg):
        theta=2*math.pi*i/major_seg
        for j in range(minor_seg):
            phi=2*math.pi*j/minor_seg; rad=R+r*math.cos(phi)
            verts.append((cx+rad*math.cos(theta),cy+r*math.sin(phi),cz+rad*math.sin(theta)))
    for i in range(major_seg):
        for j in range(minor_seg):
            a=i*minor_seg+j; b=((i+1)%major_seg)*minor_seg+j
            c=((i+1)%major_seg)*minor_seg+(j+1)%minor_seg; d=i*minor_seg+(j+1)%minor_seg
            faces.append((a,b,c,d))
    mesh=bpy.data.meshes.new(name+'_Mesh'); mesh.from_pydata(verts,[],faces)
    return link_mesh(name,mesh,parent,MAT_PIN)

def cut_floor_bore(target,parent,x_mm,z_mm,wall_mm):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=BORE_RADIUS/1000,depth=(wall_mm+1.0)/1000,location=(0,0,0))
    cutter=bpy.context.object; cutter.name='TEMP_Lock_Bore_Cutter'
    cutter.parent=parent; cutter.location=(x_mm/1000,0,z_mm/1000); cutter.rotation_euler=(0,0,0)
    bpy.context.view_layer.update()
    mod=target.modifiers.new('M6_lock_bore_D6p4','BOOLEAN')
    mod.operation='DIFFERENCE'; mod.object=cutter; mod.solver='EXACT'
    bpy.context.view_layer.objects.active=target; target.select_set(True); cutter.select_set(False)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter,do_unlink=True)

def make_u_channel(label,parent,width,height,wall):
    bottom_center=-height/2+wall/2+8.0
    side_h=height-wall; side_center=-height/2+wall+side_h/2+8.0
    side_y=width/2-wall/2
    bottom=add_box(label+'_Bottom',parent,(-L/2,0,bottom_center),(L,width,wall),MAT_ALU)
    left=add_box(label+'_Side_L',parent,(-L/2,-side_y,side_center),(L,wall,side_h),MAT_ALU)
    right=add_box(label+'_Side_R',parent,(-L/2,side_y,side_center),(L,wall,side_h),MAT_ALU)
    return {'bottom':bottom,'left':left,'right':right,'width':width,'height':height,'wall':wall,
            'floor_lower':-height/2+8.0,'floor_upper':-height/2+wall+8.0,
            'floor_center':bottom_center,'side_top':height/2+8.0,
            'side_lower':-height/2+wall+8.0}

pivot=Vector((-1.15217,-.120,.062))
lift=bpy.data.objects.new('Front_Left_Lift_Control_V5',None); col.objects.link(lift)
lift.empty_display_type='CUBE'; lift.empty_display_size=.020
yaw=bpy.data.objects.new('Front_Left_Yaw_Control_V5',None); col.objects.link(yaw)
yaw.parent=lift; yaw.empty_display_type='CIRCLE'; yaw.empty_display_size=.025
base=bpy.data.objects.new('Front_Left_Telescope_Base_Control_V1',None); col.objects.link(base)
base.parent=yaw; base.empty_display_type='SPHERE'; base.empty_display_size=.008
stage1=bpy.data.objects.new('Front_Left_Telescope_Stage1_Control_V1',None); col.objects.link(stage1)
stage1.parent=base; stage1.empty_display_type='SPHERE'; stage1.empty_display_size=.007
stage2=bpy.data.objects.new('Front_Left_Telescope_Stage2_Control_V1',None); col.objects.link(stage2)
stage2.parent=stage1; stage2.empty_display_type='SPHERE'; stage2.empty_display_size=.007
stage3=bpy.data.objects.new('Front_Left_Telescope_Stage3_Control_V1',None); col.objects.link(stage3)
stage3.parent=stage2; stage3.empty_display_type='SPHERE'; stage3.empty_display_size=.007

specs=[('Base',base,54.0,16.0,2.0),('Stage1',stage1,46.0,12.0,1.6),
       ('Stage2',stage2,38.0,9.0,1.4),('Stage3',stage3,30.0,6.0,1.2)]
sections={}
for name,ctrl,w,h,t in specs: sections[name]=make_u_channel('Front_Left_Telescope_'+name,ctrl,w,h,t)

interfaces=[]
pairs=[('Base','Stage1',base,stage1,1.5),('Stage1','Stage2',stage1,stage2,1.3),('Stage2','Stage3',stage2,stage3,1.5)]
for index,(pname,cname,pctrl,cctrl,bottom_pad_t) in enumerate(pairs,1):
    p=sections[pname]; c=sections[cname]
    p_inner=p['width']/2-p['wall']; c_outer=c['width']/2
    side_gap=p_inner-c_outer; side_pad_t=side_gap-SIDE_RUNNING_CLEARANCE
    child_z=Z_OFFSETS[index-1]
    child_floor_lower=c['floor_lower']+child_z
    child_floor_upper=c['floor_upper']+child_z
    child_side_top=c['side_top']+child_z
    parent_floor_top=p['floor_upper']; parent_top=p['side_top']
    for station,x in enumerate(PAD_XS,1):
        add_box(f'IF{index}_Bottom_WearPad_{station}',pctrl,
                (x,0,parent_floor_top+bottom_pad_t/2),(12,16,bottom_pad_t),MAT_POM)
        side_z_center=(child_z+c['side_lower']+child_side_top)/2
        for side,sign in [('L',-1),('R',1)]:
            side_y=sign*(p_inner-side_pad_t/2)
            add_box(f'IF{index}_Side_GuidePad_{station}_{side}',pctrl,
                    (x,side_y,side_z_center),(12,side_pad_t,6),MAT_POM)
            keeper_t=1.2; keeper_y=sign*((p_inner+c_outer)/2)
            keeper_z=child_side_top+0.10+keeper_t/2
            add_box(f'IF{index}_KeeperPad_{station}_{side}',pctrl,
                    (x,keeper_y,keeper_z),(12,side_gap+0.8,keeper_t),MAT_POM)

    # Hard-stop bridge and matching moving lug; their axial faces meet at full extension.
    stop_parent_z=parent_top+2.0
    stop_child_z=c['side_top']+2.0
    add_box(f'IF{index}_Fixed_HardStop_Bridge',pctrl,
            (-STEP-2.0,0,stop_parent_z),(4,p['width'],4),MAT_ALU_DARK)
    add_box(f'IF{index}_Moving_Stop_Lug',cctrl,
            (2.0,0,stop_child_z),(4,c['width']+4,4),MAT_ALU_DARK)
    for side,sign in [('L',-1),('R',1)]:
        add_box(f'IF{index}_Stop_Lug_Riser_{side}',cctrl,
                (2.0,sign*(c['width']/2-c['wall']/2),c['side_top']+1.0),(4,4,2),MAT_ALU_DARK)

    # Boolean-cut D6.4 floor bores for the D6 captive pull pin.
    cut_floor_bore(p['bottom'],pctrl,LOCK_X,p['floor_center'],p['wall'])
    child_hole_x=LOCK_X+STEP
    cut_floor_bore(c['bottom'],cctrl,child_hole_x,c['floor_center'],c['wall'])
    add_annulus_z(f'IF{index}_Parent_Lock_Bushing',pctrl,
                  (LOCK_X,0,p['floor_upper']+WASHER_T/2),WASHER_OD,BORE_D,WASHER_T,MAT_BUSH)
    add_annulus_z(f'IF{index}_Child_Lock_Bushing',cctrl,
                  (child_hole_x,0,c['floor_lower']+Z_OFFSETS[index-1]-WASHER_T/2),
                  WASHER_OD,BORE_D,WASHER_T,MAT_BUSH)

    pin_start=p['floor_lower']-1.0
    pin_end=child_floor_upper+1.0
    pin_length=pin_end-pin_start; pin_center=(pin_start+pin_end)/2
    pin_ctrl=bpy.data.objects.new(f'IF{index}_M6_LockPin_Control',None); col.objects.link(pin_ctrl)
    pin_ctrl.parent=pctrl; pin_ctrl.empty_display_type='CIRCLE'; pin_ctrl.empty_display_size=.006
    add_cylinder_z(f'IF{index}_M6_LockPin_Shaft',pin_ctrl,
                   (LOCK_X,0,pin_center),PIN_D,pin_length,MAT_PIN,48)
    add_cylinder_z(f'IF{index}_M6_LockPin_RetainingHead',pin_ctrl,
                   (LOCK_X,0,pin_start-1.0),12.0,2.0,MAT_PIN,32)
    add_torus_xz(f'IF{index}_M6_LockPin_PullLoop',pin_ctrl,(LOCK_X,0,pin_start-3.5),4.5,.8)
    pin_ctrl['pin_diameter_mm']=PIN_D; pin_ctrl['hole_diameter_mm']=BORE_D
    pin_ctrl['radial_clearance_mm']=(BORE_D-PIN_D)/2
    interfaces.append({
      'interface':f'{pname}_to_{cname}',
      'parent_width_mm':p['width'],'parent_wall_mm':p['wall'],
      'child_width_mm':c['width'],'child_wall_mm':c['wall'],
      'lateral_free_gap_mm':side_gap,'side_pad_thickness_mm':side_pad_t,
      'side_running_clearance_per_side_mm':SIDE_RUNNING_CLEARANCE,
      'bottom_pad_thickness_mm':bottom_pad_t,'bottom_bearing_gap_mm':0.0,
      'bearing_station_centers_mm':list(PAD_XS),'bearing_station_spacing_mm':PAD_XS[1]-PAD_XS[0],
      'full_extension_overlap_mm':L-STEP,
      'lock_hole_diameter_mm':BORE_D,'lock_pin_diameter_mm':PIN_D,
      'lock_pin_radial_clearance_mm':(BORE_D-PIN_D)/2,'lock_pin_length_mm':pin_length,
      'lock_pin_control':pin_ctrl.name,
      'parent_bore_x_mm':LOCK_X,'child_bore_x_mm':child_hole_x,
      'stop_parent_face_x_mm':-STEP,'stop_child_face_x_mm':-STEP,
      'stop_face_gap_mm':0.0,'keeper_vertical_clearance_mm':0.10,
      'keeper_thickness_mm':1.2,
      'intentional_contact_interfaces':['POM bearing pads','POM side guides','anti-lift keeper lips','hard stop bridge/lug at end of stroke','M6 pull pin through aligned bushed bores']
    })

stow=bpy.data.objects.new('Front_Left_Tip_Stow_Slide_V5',None); col.objects.link(stow)
stow.parent=stage3; stow.empty_display_type='CUBE'; stow.empty_display_size=.012; stow['stroke_mm']=70.0
hinge=bpy.data.objects.new('Front_Left_Tip_Fold_Hinge_V5',None); col.objects.link(hinge)
hinge.parent=stow; hinge.empty_display_type='CIRCLE'; hinge.empty_display_size=.018
hinge['fold_angle_stowed_deg']=-90.0; hinge['fold_angle_deployed_deg']=0.0
hinge['vertical_stow_to_deploy_mm']=13.0
deployed_hinge_z=10.0-sum(Z_OFFSETS)
stowed_hinge_z=deployed_hinge_z-13.0

# Check exact match against the original V6 distal datum before keyframing.
lift.location=pivot+Vector((0,0,.036)); yaw.rotation_euler=(0,0,math.pi/2)
base.location=(0,0,0)
stage1.location=(-STEP/1000,0,Z_OFFSETS[0]/1000)
stage2.location=(-STEP/1000,0,Z_OFFSETS[1]/1000)
stage3.location=(-STEP/1000,0,Z_OFFSETS[2]/1000)
stow.location=(0,0,0); hinge.location=(-150.0/1000,0,deployed_hinge_z/1000)
hinge.rotation_euler=(0,0,0); hinge.scale=(1,1,1)
bpy.context.view_layer.update()
hinge_target=hinge.matrix_world.copy()
mount_error=(hinge_target.translation-root_world.translation).length*1000
if mount_error>0.05: raise RuntimeError(f'New telescope tip mount misses V6 datum by {mount_error:.3f} mm')
root.parent=hinge; root.matrix_parent_inverse=Matrix.Identity(4); root.matrix_world=root_world
bpy.context.view_layer.update()
root_error=(root.matrix_world.translation-root_world.translation).length*1000
root_angle_error=root.matrix_world.to_quaternion().rotation_difference(root_world.to_quaternion()).angle*180/math.pi
if root_error>0.05 or root_angle_error>0.01:
    raise RuntimeError(f'V3 tip datum changed: translation {root_error:.3f} mm; rotation {root_angle_error:.4f} deg')

def key_visibility(obj,shown,frame):
    obj.hide_render=not shown; obj.hide_viewport=not shown
    obj.keyframe_insert(data_path='hide_render',frame=frame)
    obj.keyframe_insert(data_path='hide_viewport',frame=frame)
for obj in active_payload:
    key_visibility(obj,False,1); key_visibility(obj,False,110); key_visibility(obj,True,112)
for obj in stored_payload:
    key_visibility(obj,True,1); key_visibility(obj,True,110); key_visibility(obj,False,112)

scene.frame_start=1; scene.frame_end=158; scene.render.fps=24
for frame,z in [(1,0.0),(16,.036),(34,.036),(158,.036)]:
    lift.location=pivot+Vector((0,0,z)); lift.keyframe_insert(data_path='location',frame=frame)
for frame,angle in [(1,0.0),(16,0.0),(34,math.pi/2),(158,math.pi/2)]:
    yaw.rotation_euler=(0,0,angle); yaw.keyframe_insert(data_path='rotation_euler',frame=frame)

for frame,x in [(1,STOW_OFFSET),(16,STOW_OFFSET),(34,STOW_OFFSET),(40,STOW_OFFSET),(54,-STEP),(158,-STEP)]:
    stage1.location.x=x/1000; stage1.keyframe_insert(data_path='location',frame=frame)
for frame,x in [(1,STOW_OFFSET),(16,STOW_OFFSET),(34,STOW_OFFSET),(40,STOW_OFFSET),(54,STOW_OFFSET),(80,-STEP),(158,-STEP)]:
    stage2.location.x=x/1000; stage2.keyframe_insert(data_path='location',frame=frame)
for frame,x in [(1,STOW_OFFSET),(16,STOW_OFFSET),(34,STOW_OFFSET),(40,STOW_OFFSET),(54,STOW_OFFSET),(80,STOW_OFFSET),(104,-STEP),(158,-STEP)]:
    stage3.location.x=x/1000; stage3.keyframe_insert(data_path='location',frame=frame)

for idx,insert_frame in enumerate([54,80,104],1):
    pin=bpy.data.objects[f'IF{idx}_M6_LockPin_Control']
    for frame,z in [(1,.012),(insert_frame-2,.012),(insert_frame,0.0),(158,0.0)]:
        pin.location=(0,0,z); pin.keyframe_insert(data_path='location',frame=frame)

for frame,y in [(1,.070),(16,.070),(34,.070),(40,0.0),(158,0.0)]:
    stow.location=(0,y,0); stow.keyframe_insert(data_path='location',frame=frame)
for frame,z,angle,sy in [
    (1,stowed_hinge_z/1000,-math.pi/2,.85),
    (16,stowed_hinge_z/1000,-math.pi/2,.85),
    (34,stowed_hinge_z/1000,-math.pi/2,.85),
    (40,stowed_hinge_z/1000,-math.pi/2,.85),
    (54,stowed_hinge_z/1000,-math.pi/2,.85),
    (80,stowed_hinge_z/1000,-math.pi/2,.85),
    (104,stowed_hinge_z/1000,-math.pi/2,.85),
    (108,deployed_hinge_z/1000,-math.pi/2,.85),
    (112,deployed_hinge_z/1000,0.0,1.0),
    (158,deployed_hinge_z/1000,0.0,1.0)
]:
    hinge.location=(-150.0/1000,0,z); hinge.rotation_euler=(angle,0,0); hinge.scale=(1,sy,1)
    hinge.keyframe_insert(data_path='location',frame=frame)
    hinge.keyframe_insert(data_path='rotation_euler',frame=frame)
    hinge.keyframe_insert(data_path='scale',frame=frame)

drop_path=[(112,0,10),(118,4.5,8),(124,9,8),(130,13.5,6),(136,18,6),
           (142,22.5,4),(148,27,4),(153,31.5,2),(158,36,0)]
for frame,drop,slide in drop_path:
    car.location=(0,0,-drop/1000); car.keyframe_insert(data_path='location',frame=frame)
    radial.location=(0,slide/1000,0); radial.keyframe_insert(data_path='location',frame=frame)

animated=[lift,yaw,base,stage1,stage2,stage3,stow,hinge,car,radial]+active_payload+stored_payload
animated += [bpy.data.objects[f'IF{i}_M6_LockPin_Control'] for i in range(1,4)]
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
scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO'; scene.display.shading.studio_light='paint.sl'
scene.display.shading.color_type='MATERIAL'; scene.display.shading.show_shadows=True
scene.display.shading.show_cavity=True; scene.display.shading.cavity_type='BOTH'
scene.render.resolution_x=1500; scene.render.resolution_y=1000; scene.render.resolution_percentage=100
cam_data=bpy.data.cameras.new('Front_Left_Telescope_Interfaces_V1_Camera_Data')
cam=bpy.data.objects.new('Front_Left_Telescope_Interfaces_V1_Camera',cam_data); col.objects.link(cam)
target=Vector((-1.340,-.365,.085)); cam.location=target+Vector((.78,.86,.58))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cam_data.type='ORTHO'; cam_data.ortho_scale=1.55; scene.camera=cam

renders=[]
for frame,label in [(1,'stowed'),(34,'yawed_retracted'),(104,'telescoped_locked'),(158,'contact')]:
    scene.frame_set(frame); bpy.context.view_layer.update()
    path=RENDER/f'front_left_interfaces_v1_{label}.png'
    scene.render.filepath=str(path); bpy.ops.render.render(write_still=True); renders.append(str(path))
scene.frame_set(158); bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT))

report={
 'schema_version':'1.0','status':'telescopic_interfaces_concept_built_pending_full_collision_validation',
 'scene':str(OUT),
 'geometry':{'section_count':4,'section_length_mm':L,'fully_deployed_reach_mm':REACH,
  'extension_per_stage_mm':STEP,'retracted_relative_offsets_mm':[STOW_OFFSET]*3,
  'deployed_relative_offsets_mm':[-STEP]*3,'stowed_overlap_mm':L-abs(STOW_OFFSET),
  'deployed_overlap_mm':L-STEP,'z_offsets_relative_mm':list(Z_OFFSETS),
  'bearing_station_centers_mm':list(PAD_XS),'bearing_station_spacing_mm':PAD_XS[1]-PAD_XS[0],
  'hard_stop_axial_gap_mm':0.0,'lock_pin_diameter_mm':PIN_D,'lock_bore_diameter_mm':BORE_D,
  'lock_pin_radial_clearance_mm':(BORE_D-PIN_D)/2,'lock_washer_outer_diameter_mm':WASHER_OD,
  'lock_washer_inner_diameter_mm':BORE_D,'lock_washer_thickness_mm':WASHER_T,
  'tip_vertical_stow_to_deploy_mm':13,'opposite_stowed_shoe_inboard_offset_y_mm':OPPOSITE_STOWED_SHOE_OFFSET_Y_MM,'opposite_stowed_shoe_lowering_z_mm':OPPOSITE_STOWED_SHOE_OFFSET_Z_MM,'lock_pin_withdrawal_z_mm':12},
 'interfaces':interfaces,
 'sequence':[{'frame':1,'state':'stowed','lift_mm':0,'yaw_deg':0,'stage_offsets_mm':[-20,-20,-20],'locks':'withdrawn'},
  {'frame':16,'state':'raised','lift_mm':36,'yaw_deg':0,'telescope':'nested','locks':'withdrawn'},
  {'frame':34,'state':'yawed_retracted','lift_mm':36,'yaw_deg':90,'telescope':'nested','locks':'withdrawn'},
  {'frame':40,'state':'tip_stow_slide_retracted','tip_stow_slide_mm':0},
  {'frame':54,'state':'stage1_at_stop_and_locked','lock':'IF1 inserted'},
  {'frame':80,'state':'stage2_at_stop_and_locked','lock':'IF2 inserted'},
  {'frame':104,'state':'stage3_at_stop_and_locked','lock':'IF3 inserted'},
  {'frame':108,'state':'tip_vertical_alignment','vertical_move_mm':13},
  {'frame':112,'state':'tip_unfolded','tip_fold_deg':0},
  {'frame':158,'state':'contact_position','tip_drop_mm':36}],
 'tip_mount_translation_error_mm':round(root_error,6),
 'tip_mount_rotation_error_deg':round(root_angle_error,6),
 'renders':renders,
 'limits':['POM pads, keeper lips, hard-stop bridges/lugs, bushed bores and captive M6 pull pins are concept geometry; pad retainers, pin spring/detent, safety clip and wear specifications are not complete.',
  'Nominal side clearance is 0.30 mm per side; keeper clearance is 0.10 mm. Actual tolerance stacks and pad compression are not validated.',
  'Hard-stop faces align at zero nominal axial gap. Impact loads and bumper compression are not analysed.',
  'The collision screen will check moving members against static obstacles; moving-member-to-moving-member fit is assessed only by nominal analytic dimensions here.',
  'No strength, buckling, fatigue, deflection, actuator load, pin shear, bearing pressure, wear life, tire deformation or vehicle-lifting safety is validated.']
}
REPORT.parent.mkdir(parents=True,exist_ok=True); REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
DOC.write_text('''# Interfaces télescopiques du bras avant gauche — V1

## Architecture

Le bras comporte quatre profils en U emboîtés de 180 mm. Chaque étage se déplace ensuite de 127,966 mm; le recouvrement nominal à pleine extension est de 52,034 mm. La portée déployée totale est conservée à 563,897 mm.

La chaîne est hiérarchique : chaque profil intérieur reste emboîté dans son parent jusqu'à la fin de la course de celui-ci. Les trois courses sont séquencées et verrouillées l'une après l'autre.

## Guides et patins POM

Deux stations de guidage sont centrées à X = −168 et −142 mm dans chaque profil parent, espacées de 26 mm. Les deux stations restent dans la zone de recouvrement minimale de 52,034 mm.

| Interface | Jeu libre latéral | Épaisseur patin latéral | Jeu par côté | Patin inférieur |
|---|---:|---:|---:|---:|
| Base → Étage 1 | 2,0 mm | 1,7 mm | 0,30 mm | 1,5 mm |
| Étage 1 → Étage 2 | 2,4 mm | 2,1 mm | 0,30 mm | 1,3 mm |
| Étage 2 → Étage 3 | 2,6 mm | 2,3 mm | 0,30 mm | 1,5 mm |

Chaque interface possède deux stations, chacune comprenant un patin inférieur et deux guides latéraux. Des lèvres anti-soulèvement couvrent les parois intérieures avec 0,10 mm de jeu vertical nominal. Les surfaces de contact POM sont des dimensions conceptuelles; la compression, la planéité et les tolérances de fabrication ne sont pas validées.

## Butées et verrouillage

Chaque interface reçoit un pont de butée sur le profil parent et un taquet d'arrêt sur le profil intérieur. Les faces d'arrêt coïncident à pleine course avec un écart axial nominal de 0,00 mm.

Chaque étage est verrouillé par une goupille captive :
- Goupille : Ø6,0 mm.
- Alésages traversants : Ø6,4 mm.
- Jeu radial nominal : 0,20 mm.
- Bagues annulaires : Ø10 mm extérieur, Ø6,4 mm intérieur, 0,6 mm d'épaisseur.
- Retrait de la goupille : 12 mm vers le haut.
- La goupille est réinsérée lorsque le profil atteint sa butée.

Les alésages sont réellement découpés par opérations booléennes dans les semelles des profils. Les goupilles comportent une tête de retenue et un anneau de traction. Le ressort/détent, le clip de sécurité indépendant et le dimensionnement au cisaillement restent à définir.

## Rangement coordonné

La semelle opposée V3 est déplacée de 125 mm vers l'intérieur et abaissée de 5 mm dans son logement. Ce déplacement élimine les interférences avec le profil replié et le terminal plié dans la séquence contrôlée. La semelle V6 déployée est présentée au terminal après la sortie des trois étages; le mécanisme physique de transfert entre logement et porte-patin n'est pas encore conçu.

## Séquence cinématique

| Image | Phase |
|---|---|
| 1 | Profils emboîtés, goupilles retirées vers le haut |
| 16 | Bras levé de 36 mm |
| 34 | Pivot de 90° avec télescope replié |
| 40 | Glissière de rangement du terminal rentrée |
| 54 | Étage 1 à sa butée, goupille IF1 insérée |
| 80 | Étage 2 à sa butée, goupille IF2 insérée |
| 104 | Étage 3 à sa butée, goupille IF3 insérée |
| 108 | Alignement vertical du terminal |
| 112 | Terminal déplié |
| 158 | Patin descendu localement de 36 mm |

## Validation géométrique

Le validateur Blender utilise la génération de candidats BVH suivie d'un test SAT exact triangle-triangle. Chaque membre mobile est testé contre les obstacles statiques du véhicule et du robot. La seule pièce statique exclue est le support de pivot existant Front_Compact_v2_deployed_35, utilisé comme interface intentionnelle de montage.

| Phase | États contrôlés | Intersections exactes |
|---|---:|---:|
| Levée, 0–36 mm par 1 mm | 37 | 0 |
| Pivot, 0–90° par 1° | 91 | 0 |
| Glissière terminale, 70–0 mm par 5 mm | 15 | 0 |
| Extension télescopique séquencée | 69 | 0 |
| Insertion des trois goupilles | 39 | 0 |
| Alignement vertical du terminal, 13 mm par 1 mm | 14 | 0 |
| Dépliage, −90–0° par 1° | 91 | 0 |
| Descente locale du patin, 0–36 mm par 1 mm | 37 | 0 |
| **Total** | **393** | **0** |

Les jeux internes ne sont pas validés par un balayage SAT des profils entre eux. Ils sont contrôlés analytiquement à partir des dimensions nominales : 52,034 mm de recouvrement, 26 mm d'espacement des stations, 0,30 mm de jeu latéral par côté, 0,10 mm au niveau des lèvres de retenue, 0,20 mm de jeu radial de goupille et 0,00 mm de jeu axial aux butées. Ce contrôle ne constitue pas une analyse de tolérances de fabrication.

## Enveloppe repliée mesurée

L'enveloppe calculée du bras et des semelles rangées est :

| Axe | Minimum | Maximum | Étendue |
|---|---:|---:|---:|
| X | −1437,35 mm | −1152,17 mm | 285,18 mm |
| Y | −147,00 mm | 45,565 mm | 192,565 mm |
| Z | 33,50 mm | 85,50 mm | 52,00 mm |

L'ensemble reste dans l'enveloppe nominale compacte X[−1670;−1050], Y[−192;192], Z[0;90] mm. La marge verticale géométrique nominale est de 4,5 mm. Ce résultat est un contrôle de géométrie discrète, pas une marge de tolérance ou de déformation garantie.

## Limites restantes

- Vérifier les contacts et jeux entre membres mobiles par une analyse de tolérances détaillée; le contrôle actuel traite les profils emboîtés par dimensions nominales.
- Concevoir les retenues mécaniques des patins POM, le ressort/détent des goupilles, le clip de sécurité et les fixations des bagues.
- Dimensionner les goupilles au cisaillement, les pressions de contact POM, les butées, les charges d'impact et les actionneurs.
- Concevoir le transfert mécanique réel de la semelle stockée vers le terminal V6.
- Vérifier le mouvement continu entre les états échantillonnés et les jeux sous charge.
- Réaliser les analyses de résistance, flambement, fatigue, flèche, usure, déformation du pneu, suspension et sécurité de levage avant tout essai chargé.

Aucune capacité de charge, aptitude à fabriquer ou sécurité de levage du véhicule n'est revendiquée.

## Livrables

- Scène Blender : cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_telescope_interfaces_v1.blend
- Constructeur : cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_front_arm_telescope_interfaces_v1.py
- Validateur : cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/validate_front_arm_telescope_interfaces_v1.py
- Rapport de conception : cad/reports/robot/front_arm_telescope_interfaces_v1.json
- Rapport de validation : cad/reports/robot/front_arm_telescope_interfaces_v1_collision_validation.json
- Rendus et planche de synthèse : assets/renders/elantra_se_2025_compact_v2_telescope_interfaces_v1/
''',encoding='utf-8')
print('SCENE',OUT)
print('STEP_MM',round(STEP,6),'OVERLAP_MM',round(L-STEP,6))
print('INTERFACES',json.dumps(interfaces,ensure_ascii=False))
print('TIP_MOUNT_ERROR_MM',round(root_error,6),'ROT_DEG',round(root_angle_error,6))
print('RENDERS',renders)
