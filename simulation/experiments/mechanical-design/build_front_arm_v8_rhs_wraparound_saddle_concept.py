#!/usr/bin/env python3
"""Build an independent V8 RHS wrap-around saddle concept on top of the V7 scene."""
import bpy, json, math
from pathlib import Path
from mathutils import Vector

ROOT = Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
V7_SCENE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v7_structural_keeper_concept.blend'
OUT = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v8_rhs_wraparound_saddle_concept.blend'
REPORT = ROOT / 'cad/reports/robot/front_arm_v8_rhs_wraparound_saddle_concept.json'
RENDER = ROOT / 'assets/renders/front_arm_v8_rhs_wraparound_saddle_concept'
RENDER.mkdir(parents=True, exist_ok=True)
REPORT.parent.mkdir(parents=True, exist_ok=True)

# V8 remains an independent concept; the V7 file is only used as a geometric base.
bpy.ops.wm.open_mainfile(filepath=str(V7_SCENE))
scene = bpy.context.scene
MM = 0.001

def mm(v):
    return v * MM

def remove_object(name):
    obj = bpy.data.objects.get(name)
    if obj:
        bpy.data.objects.remove(obj, do_unlink=True)

def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat('-Z', 'Y').to_euler()

# V7 showed the top roof hidden for inspection. V8 restores a continuous closed
# RHS section before adding a saddle that wraps the upper roof/side-wall corner.
for name in ['Host_Left_SideWall_Cutaway','Host_Right_SideWall_Cutaway','Host_BottomWall_Cutaway',
             'HostSideCheek_12mm_Left','HostSideCheek_12mm_Right']:
    remove_object(name)

host_col = bpy.data.collections['01_HOST_RHS_SECTION_CUTAWAY']
saddle_col = bpy.data.collections['05_HOST_SIDE_CHEEKS_12MM']
mat_host = bpy.data.materials['Host RHS | steel proxy']
mat_saddle = bpy.data.materials['Host-side cheeks | 12 mm external doubler concept']

# Closed rectangular hollow section, extruded along X. The open ends are cut faces.
def create_rhs_shell(name, length, width, height, wall, material, collection):
    outer = [(-width/2,-height/2),(width/2,-height/2),(width/2,height/2),(-width/2,height/2)]
    inner = [(-width/2+wall,-height/2+wall),(width/2-wall,-height/2+wall),
             (width/2-wall,height/2-wall),(-width/2+wall,height/2-wall)]
    verts = []
    for x, ring in [(-length/2,outer),(length/2,outer),(-length/2,inner),(length/2,inner)]:
        for y,z in ring:
            verts.append((mm(x),mm(y),mm(z)))
    faces=[]
    for i in range(4):
        j=(i+1)%4
        faces.extend([(i,j,4+j,4+i),(8+i,12+i,12+j,8+j),
                      (i,8+i,8+j,j),(4+j,12+j,12+i,4+i)])
    mesh=bpy.data.meshes.new(name+'_Mesh')
    mesh.from_pydata(verts,[],faces); mesh.materials.append(material); mesh.update()
    obj=bpy.data.objects.new(name,mesh); collection.objects.link(obj)
    obj['component']='closed_rectangular_hollow_section'
    obj['outer_W_H_wall_mm']=[width,height,wall]
    obj['display_length_X_mm']=length
    obj['material_status']='steel grade and certificate not assigned'
    return obj

host = create_rhs_shell('Host_RHS_76x88x4p5_FullSection_V8',100.0,76.0,88.0,4.5,mat_host,host_col)

# A single U-section saddle profile (not a fabrication drawing):
# 12 mm crown on the roof and 12 mm down-legs on both side walls.
# Cross-section coordinates are (Y,Z), extruded over X=3..25 mm.
X0, X1 = 3.0, 25.0
outer_y, inner_y = 50.0, 38.0
z_leg_bottom, z_roof, z_crown_top = 18.0, 44.0, 56.0
profile_yz = [(-outer_y,z_crown_top),(outer_y,z_crown_top),(outer_y,z_leg_bottom),
              (inner_y,z_leg_bottom),(inner_y,z_roof),(-inner_y,z_roof),
              (-inner_y,z_leg_bottom),(-outer_y,z_leg_bottom)]
n=len(profile_yz)
verts=[]
for x in [X0,X1]:
    verts.extend([(mm(x),mm(y),mm(z)) for y,z in profile_yz])
faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
for i in range(n):
    j=(i+1)%n
    faces.append((i,j,j+n,i+n))
mesh=bpy.data.meshes.new('V8_RHS_Wraparound_Saddle_U_Profile_Mesh')
mesh.from_pydata(verts,[],faces); mesh.materials.append(mat_saddle); mesh.update()
saddle=bpy.data.objects.new('V8_RHS_Wraparound_Saddle_U_Profile_12mm',mesh)
saddle_col.objects.link(saddle)
saddle['component']='single_U_section_load_spreading_saddle_concept'
saddle['manufacture']='one-piece folded/machined/welded route not selected; corner radii and seams unresolved'
saddle['section_profile_YZ_mm']=profile_yz
saddle['X_range_mm']=[X0,X1]
saddle['plate_thickness_mm']=12.0
saddle['side_wall_engagement_height_mm']=z_roof-z_leg_bottom
saddle['top_wall_coverage_Y_mm']=[-inner_y,inner_y]
saddle['top_wall_coverage_width_mm']=2*inner_y
saddle['M5_tap']='2 x blind pilot holes Ø4.2 mm x 9.5 mm depth; M5 thread representation only'
saddle['M5_hole_centres_XZ_mm']=[[18.0,44.5],[18.0,44.5]]
saddle['status']='packaging concept only; weld and local RHS wall not qualified'

# Blind M5 tap-drill pilot bores; leave 2.5 mm of the 12 mm cheek thickness behind
# the nominal 9.5 mm engagement. Thread geometry remains a placeholder.
for sign,label in [(-1,'Left'),(1,'Right')]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=mm(2.1),depth=mm(9.5),
        location=(mm(18.0),mm(sign*(50.0-9.5/2.0)),mm(44.5)),
        rotation=(math.pi/2,0,0))
    cutter=bpy.context.object
    cutter.name='V8_M5_TapDrill_Tool_'+label
    mod=saddle.modifiers.new('Blind_M5_TapDrill_'+label,'BOOLEAN')
    mod.operation='DIFFERENCE'; mod.object=cutter
    bpy.context.view_layer.objects.active=saddle
    saddle.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    saddle.select_set(False)
    bpy.data.objects.remove(cutter,do_unlink=True)

# The original V7 fasteners and moving cap remain geometrically unchanged.
# The thread cylinder intersects the unthreaded tap-drill representation by intent;
# actual thread profile, root clearance, tap runout and preload are not modelled.
scene.frame_set(1)
bpy.context.view_layer.update()
scene['study']='V8 RHS wrap-around saddle concept for the V7 structural keeper load path'
scene['study_version']='V8 independent geometry concept; preliminary only'
scene['V8_change']='Replace two short 22x24x12 side cheeks with one U-section saddle that engages both 4.5 mm RHS side walls and the top roof.'
scene['V8_geometry']='12 mm U-profile; 22 mm X length; 100 mm external width; side legs from Z=18 to56; roof contact at Z=44.'
scene['V8_safety']='Geometry/packaging concept only. Weld design, RHS local shell capacity, FEA, fatigue, proof and prototype tests not performed. No vehicle lifting.'

# Render an isometric showing the full closed host section and the wrap-over crown.
camera=scene.camera
camera.data.type='ORTHO'
camera.data.ortho_scale=0.205
camera.location=(mm(165),mm(-220),mm(170))
aim(camera,(mm(5),0,mm(17)))
scene.render.resolution_x=1600; scene.render.resolution_y=1100; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(RENDER/'isometric_wraparound_saddle.png')
bpy.ops.render.render(write_still=True)

# End-on/side view makes the U-wrap and roof seating explicit.
camera.data.ortho_scale=0.155
camera.location=(mm(12),mm(-245),mm(80))
aim(camera,(mm(14),0,mm(40)))
scene.render.filepath=str(RENDER/'side_section_wraparound_saddle.png')
bpy.ops.render.render(write_still=True)

# Save separate V8 asset; never overwrite V7.
bpy.ops.wm.save_as_mainfile(filepath=str(OUT))

# Analytical geometry summary.
side_overlap_h=z_roof-z_leg_bottom
side_overlap_area=22.0*side_overlap_h
crown_area=22.0*76.0
profile_area=100.0*12.0+2.0*12.0*(z_roof-z_leg_bottom)
volume=profile_area*22.0
steel_density=7850.0 # kg/m3, density assumption only
mass=volume*1e-9*steel_density
report={
 'schema_version':'1.0',
 'study':'front_arm_v8_rhs_wraparound_saddle_concept',
 'status':'generated_concept_pending_independent_validation',
 'source_scene':str(V7_SCENE),
 'scene':str(OUT),
 'geometry':{
  'host_RHS_outer_W_H_wall_mm':[76.0,88.0,4.5],
  'host_RHS_display_length_mm':100.0,
  'saddle_type':'single U-profile wrap-around crown and two side legs',
  'saddle_plate_thickness_mm':12.0,
  'saddle_X_range_mm':[X0,X1],
  'saddle_X_length_mm':X1-X0,
  'saddle_external_width_mm':2*outer_y,
  'saddle_Z_range_mm':[z_leg_bottom,z_crown_top],
  'side_wall_overlap_height_mm':side_overlap_h,
  'side_wall_overlap_area_per_side_mm2':side_overlap_area,
  'side_wall_overlap_height_gain_vs_V7':side_overlap_h/7.0,
  'top_roof_nominal_coverage_mm':[22.0,76.0],
  'top_roof_nominal_coverage_area_mm2':crown_area,
  'two_side_plus_roof_nominal_contact_area_mm2':2*side_overlap_area+crown_area,
  'M5_tap_drill_diameter_mm':4.2,
  'M5_nominal_blind_depth_mm':9.5,
  'material_remaining_behind_tap_mm':2.5,
  'nominal_profile_volume_mm3_before_holes':volume,
  'steel_mass_estimate_kg_at_7850kg_m3':mass,
 },
 'design_intent':[
  'Move the keeper reaction from two short local cheek patches into a U-profile saddle that contacts the two RHS side walls and top roof.',
  'Retain the original V7 fastener axis at X=18 mm, Z=44.5 mm and nominal M5 blind engagement of 9.5 mm in 12 mm material.',
  'Keep V7 moving cap, shoulder screws, service envelopes and liner-removal direction unchanged for this local packaging concept.'
 ],
 'not_resolved':[
  'The U-section manufacturing route is not selected: one-piece forming/machining or a multi-piece welded saddle require different corner, seam and inspection details.',
  'The saddle is not bonded to the host RHS in this scene; all weld sizes, weld locations, access and WPS/PQR remain undefined.',
  'Local RHS wall bending, side-wall shear lag, roof wall local yielding, corner stress, tear-out, fatigue and the closed-section load distribution require a detailed shell analysis/FEA and code design.',
  'Host RHS profile radii, seam location, grade, actual thickness tolerance and corrosion condition are not known.',
  'M5 thread geometry, tap runout, fastener proof, installation torque, locking and fatigue are not validated.',
  'Global vehicle/robot packaging clearances outside this local I1 assembly were not re-run.'
 ],
 'outputs':{
  'builder':'simulation/experiments/mechanical-design/build_front_arm_v8_rhs_wraparound_saddle_concept.py',
  'scene':str(OUT),
  'renders':[str(RENDER/'isometric_wraparound_saddle.png'),str(RENDER/'side_section_wraparound_saddle.png')]
 }
}
REPORT.write_text(json.dumps(report,indent=2),encoding='utf-8')
print('SCENE',OUT)
print('REPORT',REPORT)
print('SIDE_OVERLAP_MM',side_overlap_h,'GAIN_V7',side_overlap_h/7.0)
print('ROOF_COVERAGE_MM2',crown_area,'CONTACT_AREA_TOTAL_MM2',2*side_overlap_area+crown_area)
print('ESTIMATED_MASS_KG',round(mass,4))
print('RENDER_1',RENDER/'isometric_wraparound_saddle.png')
print('RENDER_2',RENDER/'side_section_wraparound_saddle.png')
