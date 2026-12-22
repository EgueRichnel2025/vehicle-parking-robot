#!/usr/bin/env python3
"""Independent sampled collision and service-access checks for the V5 keeper detail."""
import bpy, json, math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path("/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
SCENE_FILE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v5_rigid_keeper_service_detail.blend"
SOURCE_REPORT = ROOT / "cad/reports/robot/front_arm_v5_rigid_keeper_service_detail.json"
OUT = ROOT / "cad/reports/robot/front_arm_v5_rigid_keeper_service_detail_validation.json"
bpy.ops.wm.open_mainfile(filepath=str(SCENE_FILE))
scene = bpy.context.scene

MM = 0.001
CHILD_H = 72.0
FRAMES = [1,2,3]
CHILD_NAME = "Stage_1_RHS_60x72x4_CutawayDetail"
child = bpy.data.objects[CHILD_NAME]
CAP_NAMES = [
    "RigidKeeper_Transverse_EndStopBar",
    "RigidKeeper_ConnectorArm_Left","RigidKeeper_ConnectorArm_Right",
    "RigidKeeper_SlottedSideStrap_Left","RigidKeeper_SlottedSideStrap_Right",
]
OBSTACLE_NAMES = [
    "Host_Left_SideWall_Cutaway","Host_Right_SideWall_Cutaway","Host_BottomWall_Cutaway",
    "I1_Cassette_1mm_BackingSheet","I1_Replaceable_Liner_Insert_50x56x2",
    "I1_Recessed_EdgeRail_A","I1_Recessed_EdgeRail_B","I1_Fixed_Axial_Datum_Stop",
    "HostSideCheek_4mm_Left","HostSideCheek_4mm_Right",
    "M3x7_Shank_Left","M3x7_Shank_Right","M3_SocketHead_Left","M3_SocketHead_Right",
]
TOOL_NAMES = ["M3_HexKey_AccessEnvelope_Left","M3_HexKey_AccessEnvelope_Right"]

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
cap_root = bpy.data.objects["RigidKeeper_FloatingCap_Root"]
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

# 3) Axial float and thermal allowance; values are checked independently of the render.
v2=json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
float_outward=float(v2["keeper"]["geometric_outward_float_mm"])
thermal=float(v2["thermal"]["differential_growth_over_50mm_mm"])
slot_len=float(v2["keeper"]["slot_overall_length_mm"])
slot_width=float(v2["keeper"]["slot_width_mm"])
bolt_d=3.0
slot_capacity_each=(slot_len-bolt_d)/2
thermal_margin=float_outward-thermal
float_checks={
    "slot_length_mm":slot_len,
    "slot_width_mm":slot_width,
    "M3_shank_diameter_mm":bolt_d,
    "geometric_slot_travel_outward_mm":slot_capacity_each,
    "declared_cap_outward_travel_mm":float_outward,
    "inward_travel_mm":0.0,
    "inward_motion_blocked_by":"fixed datum-end / insert contact at opposite end",
    "thermal_growth_plus40C_mm":thermal,
    "thermal_margin_mm":thermal_margin,
    "thermal_growth_fits_geometric_float":thermal <= slot_capacity_each + 1e-9,
    "warning":"One-way outward float only. Geometric float is not functional until bolt clamp friction is controlled by a designed shoulder/spacer or equivalent retainer."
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
    "preconditions":["Stage 1 fully withdrawn","two M3 fasteners removed","rigid cap removed"],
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
cap_bar_bottom=37.4-1.8/2
backer_bottom=39.5-1.0
geometry={
    "child_top_Z_mm":child_top,
    "liner_running_face_bottom_Z_mm":pad_bottom,
    "child_to_liner_minimum_vertical_clearance_mm":pad_bottom-child_top,
    "cap_bar_bottom_Z_mm":cap_bar_bottom,
    "child_to_cap_bar_minimum_vertical_clearance_mm":cap_bar_bottom-child_top,
    "cap_bar_to_backer_minimum_vertical_clearance_mm":backer_bottom-(37.4+1.8/2),
    "host_inner_half_width_mm":host_inner_half_width,
    "child_half_width_mm":60.0/2,
    "child_to_host_sidewall_clearance_each_side_mm":host_inner_half_width-60.0/2,
    "cheek_thickness_mm":4.0,
    "cheek_count":2,
    "bolt_count":2
}

# Final status requires zero sampled penetrations, clear tool access, adequate float, and a valid corridor.
status = "validated_sampled_geometry_and_service_envelopes"
if total_hits or cap_hits or tool_hits or not float_checks["thermal_growth_fits_geometric_float"] or not extraction["geometric_path_clear"]:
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
    "maintenance_extraction":extraction,
    "geometry":geometry,
    "excluded_or_unqualified":[
        "Collision checks are limited to this representative I1 cutaway detail and three keyed cap states, not a continuous physical motion test.",
        "The host roof is intentionally omitted in the display section; no production cutout or roof penetration is proposed or checked.",
        "Cheek-to-host welds, local RHS wall strength, bolt thread engagement, bolt proof, prying, edge tear-out, fatigue and locking are not checked.",
        "Ordinary M3 torque can clamp the cap and eliminate the nominal float; shoulder screw/spacer detail remains unresolved.",
        "Slot-end bearing and wear are not checked; the slot is a geometric concept.",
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
print("LINER_CLEARANCE_MM",geometry["child_to_liner_minimum_vertical_clearance_mm"])
print("CAP_TO_CHILD_CLEARANCE_MM",geometry["child_to_cap_bar_minimum_vertical_clearance_mm"])
print("CAP_TO_BACKER_MM",geometry["cap_bar_to_backer_minimum_vertical_clearance_mm"])
print("FLOAT_OUTWARD_MM",slot_capacity_each,"THERMAL_MM",thermal,"MARGIN_MM",thermal_margin)
print("EXTRACTION_REQUIRED_MM",required_withdrawal,"CORRIDOR_MM",corridor_length,
      "LATERAL_CLEARANCE_MM",lateral_clearance)
print("REPORT",OUT)
