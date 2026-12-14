#!/usr/bin/env python3
"""Validate sampled moving-stage collisions and axial service-tool access for cap study V1."""
import bpy, json, math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_rigid_cap_floating_end_study_v1.blend'
OUT=ROOT/'cad/reports/robot/front_arm_rigid_cap_floating_end_study_v1_validation.json'
V4=ROOT/'cad/reports/robot/front_arm_twin_rail_captured_guide_study_v4.json'
V2=ROOT/'simulation/results/front_arm_v4_cassette_joint_screen_v2.json'
bpy.ops.wm.open_mainfile(filepath=str(SCENE))
scene=bpy.context.scene

FRAMES=(1,10,18,27,35,44,52,61,70)
CHILD=bpy.data.objects['Moving_Stage1_RHS_60x72x4']
HOST=bpy.data.objects['Host_Base_RHS_76x88x4p5']
MOVING_PAIRS=[
    ('host_RHS',HOST),
    ('backing_sheet',bpy.data.objects['I1_S2_Backup_Sheet_1mm']),
    ('liner_insert',bpy.data.objects['I1_S2_Replaceable_Liner_50x56x2']),
    ('side_rail_left',bpy.data.objects['I1_S2_Recessed_SideRail_Left']),
    ('side_rail_right',bpy.data.objects['I1_S2_Recessed_SideRail_Right']),
    ('fixed_datum',bpy.data.objects['I1_S2_Fixed_Axial_Datum_Stop']),
    ('rigid_cap',bpy.data.objects['I1_S2_Rigid_End_Cap']),
    ('cheek_left',bpy.data.objects['I1_S2_HostSide_Cheek_Left']),
    ('cheek_right',bpy.data.objects['I1_S2_HostSide_Cheek_Right']),
    ('M3_screw_left',bpy.data.objects['I1_S2_M3_Keeper_Screw_1']),
    ('M3_screw_right',bpy.data.objects['I1_S2_M3_Keeper_Screw_2']),
]
TOOLS=[bpy.data.objects['Service_HexKey_Approach_1'],bpy.data.objects['Service_HexKey_Approach_2']]
SERVICE_OBSTACLES=[HOST,
    bpy.data.objects['I1_S2_Backup_Sheet_1mm'],
    bpy.data.objects['I1_S2_Replaceable_Liner_50x56x2'],
    bpy.data.objects['I1_S2_Recessed_SideRail_Left'],
    bpy.data.objects['I1_S2_Recessed_SideRail_Right'],
    bpy.data.objects['I1_S2_Fixed_Axial_Datum_Stop']]


def bounds(points):
    return [(min(p[i] for p in points),max(p[i] for p in points)) for i in range(3)]


def tri_data(obj):
    mesh=obj.data
    mesh.calc_loop_triangles()
    points=[obj.matrix_world @ v.co for v in mesh.vertices]
    triangles=[]
    for tri in mesh.loop_triangles:
        ids=tri.vertices
        triangles.append((points[ids[0]],points[ids[1]],points[ids[2]]))
    flat=[p for tri in triangles for p in tri]
    faces=[(3*i,3*i+1,3*i+2) for i in range(len(triangles))]
    tree=BVHTree.FromPolygons(flat,faces,all_triangles=True,epsilon=1e-8)
    return bounds(points),triangles,tree


def tri_intersect(a,b,eps=1e-8):
    ea=[a[1]-a[0],a[2]-a[1],a[0]-a[2]]
    eb=[b[1]-b[0],b[2]-b[1],b[0]-b[2]]
    na=ea[0].cross(ea[1]); nb=eb[0].cross(eb[1])
    axes=[na,nb]+[x.cross(na) for x in ea]+[x.cross(nb) for x in eb]+[x.cross(y) for x in ea for y in eb]
    for axis in axes:
        if axis.length_squared<1e-18: continue
        axis.normalize()
        pa=[p.dot(axis) for p in a]; pb=[p.dot(axis) for p in b]
        if max(pa)<min(pb)-eps or max(pb)<min(pa)-eps: return False
    return True


def pair_check(a,b):
    ba,ta,va=tri_data(a); bb,tb,vb=tri_data(b)
    if not all(ba[i][0]<=bb[i][1]+1e-9 and bb[i][0]<=ba[i][1]+1e-9 for i in range(3)):
        return {'aabb_overlap':False,'bvh_candidates':0,'exact_intersections':0}
    candidates=va.overlap(vb)
    hits=[]
    for i,j in candidates:
        if tri_intersect(ta[i],tb[j]): hits.append((i,j))
    return {'aabb_overlap':True,'bvh_candidates':len(candidates),'exact_intersections':len(hits),'examples':hits[:3]}

rows=[]; pair_count=candidate_count=hit_count=0
for frame in FRAMES:
    scene.frame_set(frame); bpy.context.view_layer.update()
    for label,obstacle in MOVING_PAIRS:
        result=pair_check(CHILD,obstacle)
        rows.append({'frame':frame,'pair':'moving_child_vs_fixed_component','component':label,**result})
        pair_count+=1; candidate_count+=result['bvh_candidates']; hit_count+=result['exact_intersections']

# Maintenance is checked with the child fully withdrawn (frame 101).
scene.frame_set(101); bpy.context.view_layer.update()
tool_rows=[]; tool_hits=tool_candidates=0
for tool in TOOLS:
    for obstacle in SERVICE_OBSTACLES:
        result=pair_check(tool,obstacle)
        tool_rows.append({'frame':101,'pair':'service_tool_vs_obstacle','tool':tool.name,'obstacle':obstacle.name,**result})
        tool_candidates+=result['bvh_candidates']; tool_hits+=result['exact_intersections']

# Verify the tool corridor fits inside the host's local free cross-section and beside the child.
report_v4=json.load(open(V4,encoding='utf-8'))
report_v2=json.load(open(V2,encoding='utf-8'))
child_half_w=report_v4['sections'][1]['width_mm']/2
host_inner_half_w=(76.0-2*4.5)/2
host_inner_roof=88.0/2-4.5
child_top=72.0/2
corridor_radius=1.15
corridor_y=31.5
corridor_z=38.0
side_clearance_to_child=abs(corridor_y)-corridor_radius-child_half_w
side_clearance_to_host=host_inner_half_w-(abs(corridor_y)+corridor_radius)
vertical_clearance_to_child=corridor_z-corridor_radius-child_top
vertical_clearance_to_roof=host_inner_roof-(corridor_z+corridor_radius)

pad_end=-131.3161666667+25.0
cap_face=pad_end+0.25
float_gap=cap_face-pad_end
thermal_growth=0.156
hot_residual=float_gap-thermal_growth

# Confirm the animated child is actually out of the host in the service state.
child_ctrl=bpy.data.objects['Moving_Stage1_Control']
withdrawal_x=child_ctrl.location.x*1000.0
child_bounds,_,_=tri_data(CHILD)
host_bounds,_,_=tri_data(HOST)
withdrawn_aabb_clear=(child_bounds[0][0]>host_bounds[0][1] or child_bounds[0][1]<host_bounds[0][0])

all_hits=hit_count+tool_hits
status='validated_sampled_geometry_and_service_corridor' if all_hits==0 and min(side_clearance_to_child,side_clearance_to_host,vertical_clearance_to_child,vertical_clearance_to_roof)>0 and hot_residual>=0 and withdrawn_aabb_clear else 'issues_detected'
report={
  'schema_version':'1.0','study':'front_arm_rigid_cap_floating_end_study_v1',
  'scene':str(SCENE),'status':status,
  'sampled_motion_frames':list(FRAMES),'moving_stage_vs_fixed_component_pair_checks':pair_count,
  'moving_stage_BVH_candidates':candidate_count,'moving_stage_exact_intersections':hit_count,
  'maintenance_frame':101,'maintenance_tool_obstacle_pair_checks':len(tool_rows),
  'maintenance_tool_BVH_candidates':tool_candidates,'maintenance_tool_exact_intersections':tool_hits,
  'maintenance_child_withdrawal':{'control_X_mm':withdrawal_x,'AABB_clear_of_host':withdrawn_aabb_clear},
  'floating_end':{'liner_end_X_mm':pad_end,'cap_stop_face_X_mm':cap_face,
    'cold_gap_mm':float_gap,'differential_growth_at_plus_40C_mm':thermal_growth,
    'remaining_gap_at_plus_40C_mm':hot_residual,'source':'V2 thermal growth sensitivity; free-expansion estimate only'},
  'service_tool_corridor':{'tool':'1.5 mm hex key concept','radius_mm':corridor_radius,
    'axis':'X from open end','center_Y_mm':corridor_y,'center_Z_mm':corridor_z,
    'clearance_to_child_lateral_envelope_mm':side_clearance_to_child,
    'clearance_to_host_inner_sidewall_mm':side_clearance_to_host,
    'clearance_above_child_top_mm':vertical_clearance_to_child,
    'clearance_below_host_inner_roof_mm':vertical_clearance_to_roof,
    'status':'positive rectangular-envelope clearances; socket/bore contact is intentional'},
  'excluded_intentional_interfaces':['Cap plate to cheek mating faces.','M3 screws through cap/cheek bores.','Cheek attachment to host RHS side-wall weld land.','Backing sheet to host RHS roof weld land.'],
  'rows':rows,'service_tool_rows':tool_rows,
  'limits':['Sampled integer frames only; no continuous collision proof between frames.',
    'One I1 upper cassette on one rail only; I2/I3, opposite rail and other faces are not modelled.',
    'Tool corridors use a circular shaft envelope and the cap/cheek bore is intentionally excluded from obstruction testing.',
    'The 0.25 mm gap is a CAD target, not a tolerance-qualified production clearance.',
    'M3 screws are aligned with X and intended as clamp/retention while +X stop force bears into cheeks; V2 single-shear utilisation values do not apply.',
    'Thread stripping, screw proof/tension, prying, cap bending, cheek bearing/tear-out, weld strength and fatigue are not checked.',
    'The V4 0.5 mm I1 radial clearance and V2 thermal growth estimate are inherited assumptions, not measured hardware data.',
    'No full vehicle/robot collision sweep, FEA or physical maintenance test.']
}
OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(report,indent=2),encoding='utf-8')
# Keep the build summary in sync with the standalone validation report.
BUILD_REPORT=ROOT/'cad/reports/robot/front_arm_rigid_cap_floating_end_study_v1.json'
build=json.load(open(BUILD_REPORT,encoding='utf-8'))
build['status']=status
build['validation_report']=str(OUT)
build['validation_summary']={
    'moving_stage_pair_checks':pair_count,
    'moving_stage_exact_intersections':hit_count,
    'service_tool_pair_checks':len(tool_rows),
    'service_tool_exact_intersections':tool_hits,
    'minimum_tool_clearance_mm':min(side_clearance_to_child,side_clearance_to_host,vertical_clearance_to_child,vertical_clearance_to_roof),
    'floating_gap_cold_mm':float_gap,
    'floating_gap_at_plus_40C_nominal_mm':hot_residual
}
BUILD_REPORT.write_text(json.dumps(build,indent=2),encoding='utf-8')
print('STATUS',status)
print('MOVING_PAIRS',pair_count,'BVH_CANDIDATES',candidate_count,'EXACT_HITS',hit_count)
print('SERVICE_TOOL_PAIRS',len(tool_rows),'BVH_CANDIDATES',tool_candidates,'EXACT_HITS',tool_hits)
print('WITHDRAWAL_X_MM',round(withdrawal_x,3),'AABB_CLEAR',withdrawn_aabb_clear)
print('FLOAT_GAP_COLD_MM',round(float_gap,3),'GROWTH_PLUS40C_MM',round(thermal_growth,3),'RESIDUAL_MM',round(hot_residual,3))
print('TOOL_CLEARANCES_MM',*[round(x,3) for x in [side_clearance_to_child,side_clearance_to_host,vertical_clearance_to_child,vertical_clearance_to_roof]])
if all_hits:
    for row in rows+tool_rows:
        if row.get('exact_intersections',0): print('HIT',row)
