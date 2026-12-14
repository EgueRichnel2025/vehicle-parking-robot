#!/usr/bin/env python3
"""Build an isolated rigid-cap / cheeks / floating-end service study. Units: mm."""
import bpy, math, json
from pathlib import Path
from mathutils import Vector

ROOT = Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
CAD = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
OUT = CAD / 'elantra_se_2025_robot_compact_v2_front_arm_rigid_cap_floating_end_study_v1.blend'
RENDER = ROOT / 'assets/renders/elantra_se_2025_compact_v2_front_arm_rigid_cap_floating_end_study_v1'
REPORT = ROOT / 'cad/reports/robot/front_arm_rigid_cap_floating_end_study_v1.json'
RENDER.mkdir(parents=True, exist_ok=True)
REPORT.parent.mkdir(parents=True, exist_ok=True)

# Frozen reference dimensions copied from the V4 I1 interface; this file is independent.
L = 264.0
HOST = {'name': 'Base', 'w': 76.0, 'h': 88.0, 't': 4.5}
CHILD = {'name': 'Stage_1', 'w': 60.0, 'h': 72.0, 't': 4.0}
PAD_X = -131.3161666667
PAD_LENGTH = 50.0
PAD_WIDTH = 56.0
PAD_T = 2.0
BACKER_T = 1.0
BACKER_NEG_EXTENSION = 6.0
FLOAT_GAP = 0.25
CHEEK_T = 4.0
SCREW_D = 3.0
SCREW_COUNT = 2
TRACK_Y = (-31.5, 31.5)
CHILD_DEPLOYED = -91.6323333333
CHILD_WITHDRAWN = 320.0

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'RigidCap_FloatingEnd_Study_V1'
scene.unit_settings.system = 'METRIC'
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1800
scene.render.resolution_y = 1100
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'AgX'
scene.view_settings.exposure = -0.45
scene.world = bpy.data.worlds.new('RigidCap_Study_World')
scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.025, 0.035, 0.05, 1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.25

COL = {}
for key, name in {
    'datum': '00_DATUMS_AND_CONTROLS',
    'host': '01_HOST_RHS_REFERENCE',
    'child': '02_MOVING_CHILD_RHS',
    'cassette': '03_GUIDE_CASSETTE',
    'keeper': '04_RIGID_CAP_AND_4MM_CHEEKS',
    'fastener': '05_M3_FASTENERS',
    'service': '06_SERVICE_ACCESS_ENVELOPES',
    'presentation': '90_PRESENTATION',
}.items():
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    COL[key] = c


def mat(name, color, metallic=0.4, rough=0.35):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get('Principled BSDF')
    if bs:
        bs.inputs['Base Color'].default_value = (*color, 1)
        bs.inputs['Metallic'].default_value = metallic
        bs.inputs['Roughness'].default_value = rough
    return m

M = {
    'host': mat('Host RHS | steel concept', (0.12, 0.19, 0.27), 0.65),
    'child': mat('Moving stage | steel concept', (0.30, 0.40, 0.50), 0.65),
    'backer': mat('Cassette backing | 1 mm sheet concept', (0.48, 0.55, 0.62), 0.7),
    'pad': mat('I1 wear insert | iglide G candidate, NOT APPROVED', (0.08, 0.32, 0.22), 0.05),
    'lip': mat('Recessed guide rails | stainless concept', (0.66, 0.70, 0.74), 0.75),
    'cap': mat('Rigid removable cap | steel concept', (0.82, 0.32, 0.10), 0.65),
    'cheek': mat('Host-side cheek | 4 mm concept', (0.88, 0.56, 0.12), 0.6),
    'bolt': mat('M3 keeper screws | grade/detail TBD', (0.72, 0.75, 0.80), 0.8),
    'tool': mat('Service hex-key envelope', (0.95, 0.72, 0.12), 0.25),
    'ground': mat('Ground', (0.035, 0.045, 0.06), 0.0, 0.85),
}


def mm(v):
    return v / 1000.0


def box_mesh(name, center, size, collection, material, parent=None, props=None):
    c = [mm(v) for v in center]
    s = [mm(v) / 2 for v in size]
    signs = [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
    verts = [(c[0]+a*s[0], c[1]+b*s[1], c[2]+d*s[2]) for a,b,d in signs]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh = bpy.data.meshes.new(name + '_Mesh')
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if parent:
        obj.parent = parent
        obj.location = (0,0,0)
    if props:
        for k,v in props.items(): obj[k] = v
    return obj


def rhs_mesh(name, section, length, collection, material, parent=None):
    w,h,t = section['w'], section['h'], section['t']
    outer = [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]
    inner = [(-w/2+t,-h/2+t),(w/2-t,-h/2+t),(w/2-t,h/2-t),(-w/2+t,h/2-t)]
    verts=[]
    for x,ring in [(-length,outer),(0,outer),(-length,inner),(0,inner)]:
        for y,z in ring: verts.append((mm(x),mm(y),mm(z)))
    faces=[]
    for i in range(4):
        j=(i+1)%4
        faces.extend([(i,j,4+j,4+i),(8+i,12+i,12+j,8+j),(i,8+i,8+j,j),(4+j,12+j,12+i,4+i)])
    mesh=bpy.data.meshes.new(name+'_Mesh'); mesh.from_pydata(verts,[],faces); mesh.materials.append(material); mesh.update()
    obj=bpy.data.objects.new(name,mesh); collection.objects.link(obj)
    if parent: obj.parent=parent; obj.location=(0,0,0)
    obj['section_type']='closed_RHS_reference'; obj['width_Y_mm']=w; obj['height_Z_mm']=h; obj['wall_mm']=t; obj['length_X_mm']=length
    return obj


def cylinder_x(name, center, radius, length, collection, material, props=None, vertices=32):
    cx,cy,cz=[mm(v) for v in center]; r=mm(radius); half=mm(length)/2
    verts=[]
    for x in (cx-half,cx+half):
        for i in range(vertices):
            a=2*math.pi*i/vertices
            verts.append((x,cy+r*math.cos(a),cz+r*math.sin(a)))
    faces=[]
    faces.append(tuple(range(vertices-1,-1,-1)))
    faces.append(tuple(range(vertices,2*vertices)))
    for i in range(vertices):
        j=(i+1)%vertices
        faces.append((i,j,vertices+j,vertices+i))
    mesh=bpy.data.meshes.new(name+'_Mesh'); mesh.from_pydata(verts,[],faces); mesh.materials.append(material); mesh.update()
    obj=bpy.data.objects.new(name,mesh); collection.objects.link(obj)
    if props:
        for k,v in props.items(): obj[k]=v
    return obj


def aim(obj, point):
    obj.rotation_euler=(Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()

# Host and telescoping child reference bodies.
host = rhs_mesh('Host_Base_RHS_76x88x4p5', HOST, L, COL['host'], M['host'])
host['role']='fixed host section; one rail only for isolated service study'
child_ctrl=bpy.data.objects.new('Moving_Stage1_Control',None); COL['datum'].objects.link(child_ctrl)
child_ctrl.empty_display_type='ARROWS'; child_ctrl.empty_display_size=0.025
child = rhs_mesh('Moving_Stage1_RHS_60x72x4', CHILD, L, COL['child'], M['child'], child_ctrl)
child['role']='moving child stage; motion copied from V4 interface I1'
child_ctrl.location.x=mm(0); child_ctrl.keyframe_insert(data_path='location',frame=1)
child_ctrl.location.x=mm(CHILD_DEPLOYED); child_ctrl.keyframe_insert(data_path='location',frame=70)
child_ctrl.location.x=mm(CHILD_WITHDRAWN); child_ctrl.keyframe_insert(data_path='location',frame=101)
# Blender 5.2 action channels use layered action storage; keyframe endpoints are validated directly.

# I1 upper cassette at the V4 second guide station.
inner_w=HOST['w']-2*HOST['t']
inner_h=HOST['h']-2*HOST['t']
clearance=(inner_h-CHILD['h'])/2-BACKER_T-PAD_T
assert abs(clearance-0.5)<1e-9
pad_z=inner_h/2-BACKER_T-PAD_T/2
pad_start=PAD_X-PAD_LENGTH/2
pad_end=PAD_X+PAD_LENGTH/2
cap_face=pad_end+FLOAT_GAP
backer_end=cap_face
backer_start=pad_start-BACKER_NEG_EXTENSION
backer_len=backer_end-backer_start
backer_x=(backer_start+backer_end)/2
box_mesh('I1_S2_Backup_Sheet_1mm',(backer_x,0,inner_h/2-BACKER_T/2),(backer_len,PAD_WIDTH,BACKER_T),COL['cassette'],M['backer'],props={
    'component':'backing_sheet','thickness_mm':BACKER_T,'joint':'weld concept; weld not sized','end_float_clearance_mm':FLOAT_GAP})
box_mesh('I1_S2_Replaceable_Liner_50x56x2',(PAD_X,0,pad_z),(PAD_LENGTH,PAD_WIDTH,PAD_T),COL['cassette'],M['pad'],props={
    'component':'replaceable_wear_insert','interface':'I1','station':'S2','nominal_running_clearance_mm':clearance,
    'material_candidate':'igus iglide G','material_status':'not_approved','axial_datum':'fixed stop at negative X end',
    'floating_end':'positive X; differential thermal growth allowance represented by 0.25 mm gap'})
# Recessed side capture lips, intentionally below the bearing face.
lip_depth=PAD_T-0.15
for label,sign in [('Left',-1),('Right',1)]:
    box_mesh('I1_S2_Recessed_SideRail_'+label,(PAD_X,sign*(PAD_WIDTH/2+0.15),pad_z+0.075),(PAD_LENGTH,0.30,lip_depth),COL['cassette'],M['lip'],props={
        'component':'recessed_insert_edge_rail','recess_below_contact_face_mm':0.15})
# Fixed datum stop at one end; no spring clip is used in this V1 rigid-cap concept.
box_mesh('I1_S2_Fixed_Axial_Datum_Stop',(pad_start-0.15,0,pad_z+0.075),(0.30,PAD_WIDTH,lip_depth),COL['cassette'],M['lip'],props={
    'component':'fixed_axial_datum','role':'one-end axial reference'})

# Removable rigid stop cap: the inner face is separated from the liner by 0.25 mm.
box_mesh('I1_S2_Rigid_End_Cap',(cap_face+2.0,0,38.0),(4.0,66.0,3.0),COL['keeper'],M['cap'],props={
    'component':'rigid_removable_end_cap','stop_face_X_mm':cap_face,'axial_float_gap_mm':FLOAT_GAP,
    'role':'positive axial keeper concept; no spring clip credited'})
# Two host-side cheeks are 4 mm thick; they are attached to the inner side-wall region.
cheek_x=cap_face+6.0
for label,y in [('Left',-31.5),('Right',31.5)]:
    box_mesh('I1_S2_HostSide_Cheek_'+label,(cheek_x,y,38.0),(4.0,4.0,3.0),COL['keeper'],M['cheek'],props={
        'component':'host_side_cheek','thickness_mm':CHEEK_T,'attachment':'conceptual weld to host RHS side wall',
        'role':'cap support / shoulder bearing; positive-X stop load concept','structural_status':'not_checked'})
# Two M3 socket-screw shanks along X: they pass through the cheek and thread into the cap.
# The cap-to-cheek faces are the intended positive-X stop-load bearing path; reverse load is open.
# This is NOT the V2 single-shear bolt arrangement.
for i,y in enumerate(TRACK_Y,1):
    cylinder_x('I1_S2_M3_Keeper_Screw_'+str(i),(cap_face+4.0, y, 38.0),SCREW_D/2,8.0,COL['fastener'],M['bolt'],{
        'component':'M3_keeper_screw','quantity':2,'grade':'to be specified; 8.8 not assumed',
        'axis':'X','nominal_thread_engagement_mm':4.0,'thread_receiver':'cap plate concept','socket':'1.5 mm hex; recess not modelled','role':'clamp/retainer; +X load intended to bear cap shoulder into cheeks'})

# Service access envelopes: axial approach through the open end after the child stage is withdrawn.
# The corridor follows each screw axis. Cheek/cap bores and the socket are intentional coaxial interfaces.
service_tools=[]
for i,y in enumerate(TRACK_Y,1):
    target_x=cap_face+8.0
    shaft_len=max(1.0, -target_x)
    shaft_center=target_x+shaft_len/2
    tool=cylinder_x('Service_HexKey_Approach_'+str(i),(shaft_center,y,38.0),1.15,shaft_len,COL['service'],M['tool'],{
        'component':'service_tool_access_envelope','tool_across_flats_mm':1.5,
        'access_state':'child_stage_withdrawn_frame_101','check_scope':'free corridor; coaxial screw/bore intentionally excluded'})
    tool.hide_render=True
    service_tools.append(tool)

# Metadata on the scene deliberately records design assumptions and unresolved interfaces.
scene['study']='Independent I1 rigid end-cap, twin host-side cheek and floating-end service study'
scene['study_version']='V1'
scene['source_reference']='V4 I1 geometry + V2 joint/tolerance screening; source scene not modified'
scene['interface']='I1 / Base 76x88x4.5 / Stage 1 60x72x4.0'
scene['nominal_liner_axial_float_mm']=FLOAT_GAP
scene['nominal_radial_running_clearance_mm']=clearance
scene['keeper']='rigid removable cap + two M3 screws + two 4 mm host-side cheeks'
scene['fastener_load_path']='axial screw axis; V2 single-shear utilisation is not transferable to this CAD orientation'
scene['qualification']='concept geometry only; no structural or fabrication release'
scene['maintenance_method']='withdraw child stage through open end; reach two 1.5 mm hex sockets axially; remove cap; slide liner out'

# Camera and lighting.
cam_data=bpy.data.cameras.new('RigidCapStudyCamera'); cam=bpy.data.objects.new('RigidCapStudyCamera',cam_data); COL['presentation'].objects.link(cam)
cam.location=(-0.45,-0.34,0.29); aim(cam,(-0.16,0,0)); cam_data.type='ORTHO'; cam_data.ortho_scale=0.47; scene.camera=cam
for name,loc,power,size in [
    ('Key',(-0.32,-0.30,0.48),85,0.50),('Fill',(0.12,0.32,0.22),40,0.42),('Rim',(-0.66,0.12,0.22),28,0.38)]:
    ld=bpy.data.lights.new(name,'AREA'); lo=bpy.data.objects.new(name,ld); COL['presentation'].objects.link(lo)
    lo.location=loc; ld.energy=power; ld.shape='DISK'; ld.size=size; aim(lo,(-0.16,0,0))

# A second service-camera angle makes the two cap fastener positions visible.
svc_data=bpy.data.cameras.new('MaintenanceAccessCamera'); svc=bpy.data.objects.new('MaintenanceAccessCamera',svc_data); COL['presentation'].objects.link(svc)
svc.location=(0.36,0.00,0.095); aim(svc,(-0.12,0,0.038)); svc_data.type='ORTHO'; svc_data.ortho_scale=0.24

# Render the installed/deployed condition first.
scene.frame_set(70); bpy.context.view_layer.update()
scene.camera=cam; scene.render.filepath=str(RENDER/'installed_deployed.png'); bpy.ops.render.render(write_still=True)
# Render maintenance condition after full withdrawal; show axial hex-key corridors.
scene.frame_set(101); bpy.context.view_layer.update()
for obj in service_tools: obj.hide_render=False
scene.camera=svc; scene.render.filepath=str(RENDER/'maintenance_access.png'); bpy.ops.render.render(write_still=True)
for obj in service_tools: obj.hide_render=True
scene.camera=cam
scene.frame_set(70); bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT))

build_report={
    'schema_version':'1.0','study':'front_arm_rigid_cap_floating_end_study_v1',
    'scene':str(OUT),'status':'built_preliminary_geometry_pending_validation',
    'source_v4_scene_modified':False,
    'reference_geometry':{'host_RHS_mm':[76.0,88.0,4.5],'child_RHS_mm':[60.0,72.0,4.0],
        'station_X_mm':PAD_X,'pad_mm':[PAD_LENGTH,PAD_WIDTH,PAD_T],
        'backer_thickness_mm':BACKER_T,'nominal_running_clearance_mm':clearance},
    'rigid_cap':{'count':1,'stop_face_X_mm':cap_face,'thickness_X_mm':4.0,
        'cheek_count':2,'cheek_thickness_mm':CHEEK_T,'M3_screws':SCREW_COUNT,
        'screw_axis':'X','screw_nominal_diameter_mm':SCREW_D,'thread_engagement_target_mm':4.0,'thread_receiver':'cap plate concept',
        'screw_load_path':'axial clamp/retention; +X operating stop load intended to pass by cap-to-cheek shoulder bearing; reverse load not checked'},
    'floating_end':{'fixed_datum':'negative X','floating_end':'positive X',
        'cold_nominal_gap_mm':FLOAT_GAP,'thermal_growth_reference_I1_at_plus_40C_mm':0.156,
        'thermal_float_reference_mm':[0.20,0.25]},
    'service':{'required_state':'child stage withdrawn','withdrawn_control_X_mm':CHILD_WITHDRAWN,
        'access_direction':'axial from open host end','tool':'1.5 mm hex key',
        'corridor_center_Y_mm':list(TRACK_Y),'corridor_center_Z_mm':38.0},
    'renders':[str(RENDER/'installed_deployed.png'),str(RENDER/'maintenance_access.png')],
    'unresolved':['M3 screw class, proof load and thread form not specified.',
        'V2 M3 single-shear utilisation is not transferable because these screws are modelled on the X axis.',
        'Cap/cheek shoulder load transfer, prying, thread stripping, edge tear-out and fatigue are not checked.',
        'Cheek-to-RHS attachment and weld distortion are not designed or qualified.',
        'Backer-to-RHS weld, liner material approval, flat-pad wear/pressure/PV and full tolerance stack remain open.',
        'Only one upper cassette on one rail is represented; twin-rail symmetry and other interfaces are not modelled.',
        'Service corridor is a geometric access envelope; no physical hex-key insertion test or tool clearance measurement has been performed.',
        'No vehicle-level collision sweep, FEA, physical prototype or load test.'],
}
REPORT.write_text(json.dumps(build_report,indent=2),encoding='utf-8')
print('SCENE',OUT)
print('BUILD_REPORT',REPORT)
print('PAD_END_X_MM',round(pad_end,4),'CAP_STOP_FACE_X_MM',round(cap_face,4),'FLOAT_GAP_MM',round(cap_face-pad_end,4))
print('BACKER_LENGTH_MM',round(backer_len,4),'RADIAL_CLEARANCE_MM',round(clearance,4))
print('CHEEKS',2,'CHEEK_THICKNESS_MM',CHEEK_T,'M3_SET_SCREWS',SCREW_COUNT)
print('RENDER_DIR',RENDER)
