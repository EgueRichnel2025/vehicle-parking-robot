#!/usr/bin/env python3
"""Independent sampled collision, fastener-stack and service-access checks for the V7 structural keeper concept."""
import bpy, json, math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path("/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
SCENE_FILE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v7_structural_keeper_concept.blend"
SOURCE_REPORT = ROOT / "cad/reports/robot/front_arm_v7_structural_keeper_concept.json"
OUT = ROOT / "cad/reports/robot/front_arm_v7_structural_keeper_concept_validation.json"
bpy.ops.wm.open_mainfile(filepath=str(SCENE_FILE))
scene = bpy.context.scene

MM = 0.001
CONTACT_TOE_HEIGHT_Z = 1.8
WEB_HEIGHT_Z = 16.0
WEB_THICKNESS_X = 12.0
CHEEK_T = 12.0
STRAP_THICKNESS = 9.8
CHILD_H = 72.0
FRAMES = [1,2,3]
CHILD_NAME = "Stage_1_RHS_60x72x4_CutawayDetail"
child = bpy.data.objects[CHILD_NAME]
CAP_NAMES = [
    "V7_Liner_Contact_Toe",
    "V7_Deep_Transverse_Stop_Web",
    "V7_Side_Gusset_Left","V7_Side_Gusset_Right",
    "V7_Slotted_SideStrap_Left","V7_Slotted_SideStrap_Right",
]
OBSTACLE_NAMES = [
    "Host_Left_SideWall_Cutaway","Host_Right_SideWall_Cutaway","Host_BottomWall_Cutaway",
    "I1_Cassette_1mm_BackingSheet","I1_Replaceable_Liner_Insert_50x56x2",
    "I1_Recessed_EdgeRail_A","I1_Recessed_EdgeRail_B","I1_Fixed_Axial_Datum_Stop",
    "HostSideCheek_12mm_Left","HostSideCheek_12mm_Right",
    "ISO7379_M5_DS6p5_Shoulder_Left","ISO7379_M5_DS6p5_Shoulder_Right",
    "ISO7379_M5_Thread_Left","ISO7379_M5_Thread_Right",
    "ISO7379_M5_Head_Left","ISO7379_M5_Head_Right",
]
TOOL_NAMES = ["M5_HexKey_AccessEnvelope_Left","M5_HexKey_AccessEnvelope_Right"]

def bounds(points):
    return [(min(p[i] for p in points),max(p[i] for p in points)) for i in range(3)]

def overlaps(a,b,eps=1e-10):
    return all(a[i][0] <= b[i][1]+eps and b[i][0] <= a[i][1]+eps for i in range(3))

def tri_data(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    points = [obj.matrix_world @ v.co for v in mesh.vertices]
    tris = []
    for tri in mesh.loop_triangles:
        ids = tri.vertices
        tris.append((points[ids[0]],points[ids[1]],points[ids[2]]))
    flat = [p for tri in tris for p in tri]
    faces = [(3*i,3*i+1,3*i+2) for i in range(len(tris))]
    tree = BVHTree.FromPolygons(flat,faces,all_triangles=True,epsilon=1e-9)
    return bounds(points),tris,tree

def triangle_penetrates(a,b,eps=1e-8):
    ea=[a[1]-a[0],a[2]-a[1],a[0]-a[2]]
    eb=[b[1]-b[0],b[2]-b[1],b[0]-b[2]]
    na=ea[0].cross(ea[1]); nb=eb[0].cross(eb[1])
    axes=[na,nb]+[x.cross(na) for x in ea]+[x.cross(nb) for x in eb]+[x.cross(y) for x in ea for y in eb]
    for axis in axes:
        if axis.length_squared < 1e-18:
            continue
        axis.normalize()
        pa=[p.dot(axis) for p in a]
        pb=[p.dot(axis) for p in b]
        # Mere face/edge contact is not counted as volumetric penetration.
        if max(pa) <= min(pb)+eps or max(pb) <= min(pa)+eps:
            return False
    return True

def pair_check(a,b):
    ba,ta,va=tri_data(a)
    bb,tb,vb=tri_data(b)
    if not overlaps(ba,bb):
        return {"aabb_overlap":False,"bvh_candidates":0,"penetrating_triangle_pairs":0}
    candidates=va.overlap(vb)
    hits=[]
    for i,j in candidates:
        if triangle_penetrates(ta[i],tb[j]):
            hits.append((i,j))
    return {"aabb_overlap":True,"bvh_candidates":len(candidates),
            "penetrating_triangle_pairs":len(hits),"examples":hits[:3]}

# 1) Moving-stage clearances against the fixed and moving guide/keeper geometry.
collision_rows=[]
total_candidates=0
total_hits=0
for frame in FRAMES:
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    for name in OBSTACLE_NAMES + CAP_NAMES:
        obstacle=bpy.data.objects[name]
        result=pair_check(child,obstacle)
        row={"frame":frame,"pair":"Stage_1_vs_component","component":name,**result}
        collision_rows.append(row)
        total_candidates += result["bvh_candidates"]
        total_hits += result["penetrating_triangle_pairs"]

# 2) Check the rigid cap against cassette faces, cheeks and fixed M3 fasteners
# at neutral, +40 C growth and the full one-way outward limit.
cap_root = bpy.data.objects["V7_StructuralKeeper_Root"]
cap_root.animation_data_clear()
cap_fixed_names = OBSTACLE_NAMES
cap_rows=[]
cap_candidates=0
cap_hits=0
cap_states=[("neutral",0.0),("thermal_growth",0.156),("outward_limit",0.25)]
for state,shift_mm in cap_states:
    cap_root.location.x=shift_mm*MM
    bpy.context.view_layer.update()
    for cap_name in CAP_NAMES:
        cap_part=bpy.data.objects[cap_name]
        for obstacle_name in cap_fixed_names:
            obstacle=bpy.data.objects[obstacle_name]
            result=pair_check(cap_part,obstacle)
            cap_rows.append({"state":state,"cap_shift_mm":shift_mm,
                             "cap_component":cap_name,"fixed_component":obstacle_name,**result})
            cap_candidates += result["bvh_candidates"]
            cap_hits += result["penetrating_triangle_pairs"]

# 3) Straight side access envelopes for the two M3 sockets.
tool_rows=[]
tool_hits=0
physical_meshes=[o for o in bpy.data.objects if o.type=="MESH"
                 and o.name not in TOOL_NAMES
                 and o.name!="Liner_Extraction_Corridor_After_CapAndStageRemoval"]
for tool_name in TOOL_NAMES:
    tool=bpy.data.objects[tool_name]
    local_hits=[]
    for obstacle in physical_meshes:
        result=pair_check(tool,obstacle)
        if result["penetrating_triangle_pairs"]:
            local_hits.append({"obstacle":obstacle.name,**result})
    tool_hits += len(local_hits)
    tool_rows.append({"tool_envelope":tool_name,"diameter_mm":10.0,
                      "approach_axis":"Y","penetrating_obstacles":local_hits})

# 3) Axial float, ISO7379 shoulder fit and thermal allowance.
v7=json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
k=v7["keeper"]
float_outward=float(k["declared_operating_outward_float_mm"])
thermal=float(v7["thermal"]["differential_growth_over_50mm_mm"])
slot_len=float(k["slot_overall_length_mm"])
slot_width=float(k["slot_width_mm"])
shoulder_d=float(k["shoulder_diameter_mm"])
shoulder_length=float(k["shoulder_length_mm"])
thread_d=5.0
thread_length=float(k["M5_thread_length_mm"])
strap_t=float(k["cap_strap_thickness_mm"])
head_d=float(k["head_diameter_mm"])
cheek_t=float(k["cheek_thickness_mm"])
slot_capacity_each=(slot_len-shoulder_d)/2
radial_clearance_each=(slot_width-shoulder_d)/2
axial_clearance=shoulder_length-strap_t
head_overlap_each_side=(head_d-slot_width)/2
head_overlap_at_outward_limit=(head_d-(slot_len+2*float_outward))/2
thread_tip_wall_margin=cheek_t-thread_length
float_checks={
    "slot_overall_length_mm":slot_len,
    "slot_width_mm":slot_width,
    "ISO7379_shoulder_diameter_mm":shoulder_d,
    "ISO7379_M5_thread_diameter_mm":thread_d,
    "ISO7379_shoulder_length_mm":shoulder_length,
    "M5_thread_length_mm":thread_length,
    "cap_strap_thickness_mm":strap_t,
    "shoulder_geometric_travel_each_direction_mm":slot_capacity_each,
    "declared_operating_outward_float_mm":float_outward,
    "slot_shoulder_radial_clearance_each_side_mm":radial_clearance_each,
    "cap_axial_clearance_under_head_mm":axial_clearance,
    "head_diameter_mm":head_d,
    "head_overlap_each_side_of_slot_mm":head_overlap_each_side,
    "head_end_overlap_at_outward_limit_mm":head_overlap_at_outward_limit,
    "host_cheek_thickness_mm":cheek_t,
    "nominal_M5_thread_engagement_mm":thread_length,
    "remaining_cheek_material_behind_thread_tip_mm":thread_tip_wall_margin,
    "thermal_growth_plus40C_mm":thermal,
    "thermal_margin_to_operating_float_mm":float_outward-thermal,
    "thermal_growth_fits_declared_operating_float":thermal <= float_outward + 1e-9,
    "slot_accepts_shoulder":radial_clearance_each > 0 and slot_capacity_each >= float_outward,
    "cap_is_not_axially_clamped":axial_clearance > 0,
    "head_retains_slot_at_outward_limit":head_overlap_each_side > 0 and head_overlap_at_outward_limit > 0,
    "thread_tip_stays_inside_cheek":thread_tip_wall_margin > 0,
    "warning":"Nominal ISO7379 catalogue dimensions and ideal rigid geometry only. The supplier shoulder-length tolerance, material certificate, actual hole/tap depth, head bearing, fastener preload, locking and friction require verification."
}

# Manufacturing target stack. ISO 7379 source catalog gives DS6.5 range 6.451-6.487 mm,
# M5 thread, head diameter 9.78-10.00 mm, head height 4.32-4.50 mm, shoulder length series.
# Slot, strap, coating and flatness values below are proposed targets, not shop capability.
slot_width_min, slot_width_max = slot_width-0.05, slot_width+0.05
slot_length_min, slot_length_max = slot_len-0.05, slot_len+0.05
shoulder_d_min, shoulder_d_max = 6.451, 6.487
shoulder_length_min, shoulder_length_max = 10.0, 10.25
strap_t_min, strap_t_max = strap_t-0.05, strap_t+0.05
head_d_min = 9.78
min_radial_clearance_each=(slot_width_min-shoulder_d_max)/2
min_geometric_travel_each=(slot_length_min-shoulder_d_max)/2
min_axial_clearance=shoulder_length_min-strap_t_max
max_axial_clearance=shoulder_length_max-strap_t_min
min_head_side_overlap=(head_d_min-slot_width_max)/2
min_head_end_overlap=(head_d_min-(slot_length_max+2*float_outward))/2
manufacturing_targets={
    "status":"mixed_standard_dimensions_and_proposed_targets_not_shop_verified",
    "ISO7379_DS6p5_shoulder_diameter_range_mm":[shoulder_d_min,shoulder_d_max],
    "ISO7379_M5_thread_pitch_mm":0.8,
    "ISO7379_head_diameter_min_mm":head_d_min,
    "slot_width_tolerance_mm":[-0.05,0.05],
    "slot_length_tolerance_mm":[-0.05,0.05],
    "strap_thickness_tolerance_mm":[-0.05,0.05],
    "shoulder_length_screen_mm":[shoulder_length_min,shoulder_length_max],
    "minimum_shoulder_to_slot_radial_clearance_each_side_mm":min_radial_clearance_each,
    "minimum_geometric_slot_travel_each_direction_mm":min_geometric_travel_each,
    "margin_over_operating_float_mm":min_geometric_travel_each-float_outward,
    "minimum_axial_cap_clearance_under_head_mm":min_axial_clearance,
    "maximum_axial_cap_clearance_under_head_mm":max_axial_clearance,
    "minimum_head_side_overlap_mm":min_head_side_overlap,
    "minimum_head_end_overlap_at_outward_limit_mm":min_head_end_overlap,
    "all_screened_clearances_positive":min_radial_clearance_each>0 and min_geometric_travel_each>=float_outward and min_axial_clearance>0 and min_head_side_overlap>0 and min_head_end_overlap>0
}

# 4) Maintenance-state extraction path.
# Stage and cap must be removed first. The insert slides under the 6 mm backer overhang.
host_inner_half_width=76.0/2-4.5
pad_half_width=56.0/2
lateral_clearance=host_inner_half_width-pad_half_width
backer_overhang_each=(62.0-50.0)/2
required_withdrawal=50.0+backer_overhang_each
corridor_length=60.0
extraction={
    "state":"maintenance_only",
    "preconditions":["Stage 1 fully withdrawn","two ISO7379 M5 shoulder screws removed","rigid cap removed"],
    "direction":"+X",
    "required_insert_withdrawal_to_clear_backer_mm":required_withdrawal,
    "available_extraction_corridor_mm":corridor_length,
    "corridor_overrun_mm":corridor_length-required_withdrawal,
    "nominal_lateral_clearance_to_host_inner_sidewall_mm":lateral_clearance,
    "backer_overhang_each_end_mm":backer_overhang_each,
    "initial_sliding_contact_under_backer_overhang_mm":backer_overhang_each,
    "interpretation":"The first 6 mm of withdrawal remains under the backing-sheet overhang and is intended sliding contact, not free air. Edge burrs, friction, contamination and pad extraction force are not tested.",
    "geometric_path_clear":corridor_length >= required_withdrawal and lateral_clearance > 0
}

# 5) Key geometric clearances and mounting checks.
child_top=CHILD_H/2
pad_bottom=39.5-1.0-2.0
toe_bottom=37.4-CONTACT_TOE_HEIGHT_Z/2
toe_top=37.4+CONTACT_TOE_HEIGHT_Z/2
web_bottom=36.5
web_top=36.5+16.0
backer_bottom=39.5-1.0
backer_end=62.0/2
web_start_x=31.5
host_outer_half_width=76.0/2
host_outer_face_y=76.0/2
cheek_inner_face_y=44.0-CHEEK_T/2
cheek_outer_face_y=44.0+CHEEK_T/2
strap_inner_face_y=50.0
strap_outer_face_y=50.0+STRAP_THICKNESS
geometry={
    "child_top_Z_mm":child_top,
    "liner_bottom_Z_mm":pad_bottom,
    "toe_bottom_Z_mm":toe_bottom,
    "child_to_contact_toe_clearance_mm":toe_bottom-child_top,
    "liner_end_contact_face_X_mm":25.0,
    "toe_contact_face_X_mm":25.0,
    "toe_top_to_backer_bottom_clearance_mm":backer_bottom-toe_top,
    "deep_web_bottom_to_child_top_clearance_mm":web_bottom-child_top,
    "backer_end_X_mm":backer_end,
    "deep_web_start_X_mm":web_start_x,
    "deep_web_to_backer_end_clearance_mm":web_start_x-backer_end,
    "cheek_thickness_mm":cheek_t,
    "cheek_plate_X_range_mm":[3.0,25.0],
    "M5_hole_right_edge_distance_mm":7.0,
    "cheek_inner_face_Y_mm":cheek_inner_face_y,
    "cheek_outer_face_Y_mm":cheek_outer_face_y,
    "host_RHS_outer_face_Y_mm":38.0,
    "strap_inner_face_Y_mm":strap_inner_face_y,
    "strap_outer_face_Y_mm":strap_outer_face_y,
    "shoulder_seats_at_cheek_outer_face":abs(cheek_outer_face_y-strap_inner_face_y)<1e-9,
    "cheek_count":2,
    "shoulder_screw_count":2,
    "contact_toe_bearing_area_mm2":56.0*CONTACT_TOE_HEIGHT_Z,
    "deep_web_X_by_Z_mm":[12.0,16.0],
    "deep_web_clear_span_screen_mm":68.0,
    "gusset_count":2,
    "side_strap_X_length_mm":40.0,
    "side_strap_Z_height_mm":16.0,
    "slot_width_mm":slot_width,
    "shoulder_diameter_mm":shoulder_d,
    "shoulder_radial_clearance_each_side_mm":radial_clearance_each,
    "shoulder_axial_clearance_under_head_mm":axial_clearance,
    "shoulder_geometric_travel_each_direction_mm":slot_capacity_each,
    "head_overlap_each_side_mm":head_overlap_each_side,
    "head_end_overlap_at_outward_limit_mm":head_overlap_at_outward_limit
}

# Final status requires zero sampled penetrations, clear tool access, adequate float, and a valid corridor.
status = "validated_sampled_geometry_and_service_envelopes"
if (total_hits or cap_hits or tool_hits
    or not float_checks["thermal_growth_fits_declared_operating_float"]
    or not float_checks["slot_accepts_shoulder"]
    or not float_checks["cap_is_not_axially_clamped"]
    or not float_checks["head_retains_slot_at_outward_limit"]
    or not float_checks["thread_tip_stays_inside_cheek"]
    or not manufacturing_targets["all_screened_clearances_positive"]
    or not extraction["geometric_path_clear"]):
    status = "issues_detected"

report={
    "schema_version":"1.0",
    "scene":str(SCENE_FILE),
    "status":status,
    "sampled_frames":FRAMES,
    "stage_collision_checks":len(collision_rows),
    "stage_BVH_candidates":total_candidates,
    "stage_penetrating_triangle_pairs":total_hits,
    "stage_collision_rows":collision_rows,
    "cap_fixed_collision_checks":len(cap_rows),
    "cap_fixed_BVH_candidates":cap_candidates,
    "cap_fixed_penetrating_triangle_pairs":cap_hits,
    "cap_fixed_states":[x[0] for x in cap_states],
    "cap_fixed_collision_rows":cap_rows,
    "tool_access":{
        "envelopes_checked":len(tool_rows),
        "penetrating_tool_obstacle_pairs":tool_hits,
        "rows":tool_rows,
        "status":"clear_in_sampled_geometry" if tool_hits==0 else "obstruction_detected"
    },
    "axial_float":float_checks,
    "manufacturing_target_tolerance_screen":manufacturing_targets,
    "maintenance_extraction":extraction,
    "geometry":geometry,
    "excluded_or_unqualified":[
        "Collision checks are limited to this representative I1 cutaway detail and three keyed cap states, not a continuous physical motion test.",
        "The host roof is intentionally omitted in the display section; no production cutout or roof penetration is proposed or checked.",
        "Cheek-to-host welds, local RHS wall strength, M5 thread engagement, shoulder-bolt proof, prying, edge tear-out, fatigue and locking are not qualified.",
        "ISO7379 shoulder screws are idealized proxies; supplier series, material certificate, preload, locking and corrosion remain to be verified.",
        "M5 tapped-hole depth, tap runout, thread stripping, shoulder bending and fatigue remain unqualified.",
        "Slot-end bearing, impact, wear, head-retention overlap and local strap fatigue are not qualified for service.",
        "The backer overhang creates 6 mm of sliding contact during insert withdrawal; surface finish, edge break, contamination and pull force are untested.",
        "The child stage must be withdrawn before liner extraction; the service path is not available in the operating configuration.",
        "No FEA, physical prototype, proof load, vibration, endurance or maintenance-cycle test is included."
    ]
}
OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_text(json.dumps(report,indent=2),encoding="utf-8")
print("STATUS",status)
print("STAGE_PAIRS",len(collision_rows),"BVH_CANDIDATES",total_candidates,"PENETRATIONS",total_hits)
print("CAP_FIXED_PAIRS",len(cap_rows),"BVH_CANDIDATES",cap_candidates,"PENETRATIONS",cap_hits)
print("TOOL_ENVELOPES",len(tool_rows),"TOOL_OBSTRUCTIONS",tool_hits)
print("TOE_CLEARANCE_MM",geometry["child_to_contact_toe_clearance_mm"])
print("WEB_TO_CHILD_CLEARANCE_MM",geometry["deep_web_bottom_to_child_top_clearance_mm"])
print("TOE_TO_BACKER_CLEARANCE_MM",geometry["toe_top_to_backer_bottom_clearance_mm"])
print("SHOULDER_TRAVEL_EACH_MM",slot_capacity_each,
      "OPERATING_FLOAT_MM",float_outward,"THERMAL_MM",thermal,
      "MARGIN_MM",float_outward-thermal)
print("SHOULDER_RADIAL_CLEARANCE_EACH_MM",radial_clearance_each,
      "AXIAL_CAP_CLEARANCE_MM",axial_clearance,
      "HEAD_END_OVERLAP_MM",head_overlap_at_outward_limit)
print("THREAD_ENGAGEMENT_MM",thread_length,
      "CHEEK_THICKNESS_MM",cheek_t,
      "REMAINING_CHEEK_MM",thread_tip_wall_margin)
print("TOL_MIN_RADIAL_MM",min_radial_clearance_each,
      "TOL_MIN_FLOAT_MM",min_geometric_travel_each,
      "TOL_MIN_AXIAL_MM",min_axial_clearance,
      "TOL_MIN_HEAD_END_OVERLAP_MM",min_head_end_overlap)
print("EXTRACTION_REQUIRED_MM",required_withdrawal,"CORRIDOR_MM",corridor_length,
      "LATERAL_CLEARANCE_MM",lateral_clearance)
print("REPORT",OUT)
