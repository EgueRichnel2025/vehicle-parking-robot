#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a geometry-only face-retainer envelope for the paired SKF 62/22 layout.

The source 62/22 housing scene is never overwritten. The 1.2 mm annular plates
are clearance envelopes only: no fastener, thread, material, retention capacity,
or manufacturing process is selected by this study.
"""
from __future__ import annotations
import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any
import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
BASE_DIR = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
INPUT_SCENE = BASE_DIR / "compact_v2_mecanum_output_shaft_62_22_bearing_housing_candidate_v1.blend"
OUTPUT_SCENE = BASE_DIR / "compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_candidate_v1.blend"
INPUT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1.json"
SWEEP_REPORT = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_62_22_retainer_thickness_sweep_v1.json"
OUT_JSON = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_v1.json"
OUT_CSV = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_v1.csv"

CAP_PREFIX = "OUTPUT_62_22_OUTER_RACE_RETAINER_ENVELOPE_V1 |"
SHAFT_PREFIX = "CONTINUOUS_OUTPUT_SHAFT |"
STRICT_EPS_MM3 = 1e-4
RESIDUAL_CEILING_MM3 = 0.05
AABB_POSITIVE_OVERLAP_EPS_MM = 0.001  # sub-micron CAD coincidence is not a volumetric collision
CAP_OD_MM = 64.0
CAP_ID_MM = 44.0
CAP_THICKNESS_MM = 1.2
CLEARANCE_HOLE_D_MM = 3.4
HOLE_PCD_MM = 58.0
HOLE_COUNT = 4
SEGMENTS = 128


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def world_bbox_mm(obj: bpy.types.Object) -> dict[str, list[float]]:
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    lo = [min(p[i] for p in pts) * 1000.0 for i in range(3)]
    hi = [max(p[i] for p in pts) * 1000.0 for i in range(3)]
    return {"min": lo, "max": hi, "dimensions": [hi[i] - lo[i] for i in range(3)]}


def topology(obj: bpy.types.Object) -> dict[str, Any]:
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    unseen = set(bm.verts); components = 0
    while unseen:
        components += 1; stack = [unseen.pop()]
        while stack:
            v = stack.pop()
            for e in v.link_edges:
                other = e.other_vert(v)
                if other in unseen: unseen.remove(other); stack.append(other)
    nonmanifold = sum(not e.is_manifold for e in bm.edges)
    boundary = sum(e.is_boundary for e in bm.edges)
    volume = (bm.calc_volume(signed=True) if bm.faces else 0.0) * obj.matrix_world.to_3x3().determinant() * 1e9
    out = {"vertices": len(bm.verts), "edges": len(bm.edges), "faces": len(bm.faces),
           "connected_components": components, "nonmanifold_edges": nonmanifold,
           "boundary_edges": boundary, "signed_world_volume_mm3": volume,
           "closed_manifold": bool(bm.faces) and nonmanifold == 0 and boundary == 0}
    bm.free(); return out


def create_y_cylinder(name: str, radius_mm: float, depth_mm: float,
                      center_mm: tuple[float, float, float]) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(vertices=SEGMENTS, radius=radius_mm * 0.001,
        depth=depth_mm * 0.001, location=tuple(x * 0.001 for x in center_mm),
        rotation=(math.pi / 2.0, 0.0, 0.0))
    obj = bpy.context.object; obj.name = name; return obj


def apply_difference(target: bpy.types.Object, cutter: bpy.types.Object) -> None:
    mod = target.modifiers.new(name="OUTER_RACE_RETAINER_CUT", type="BOOLEAN")
    mod.operation = "DIFFERENCE"; mod.solver = "MANIFOLD"; mod.object = cutter
    bpy.ops.object.select_all(action="DESELECT"); target.select_set(True); bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True); bpy.context.view_layer.update()


def aabb_overlap(a: dict[str, list[float]], b: dict[str, list[float]],
                 eps: float = AABB_POSITIVE_OVERLAP_EPS_MM) -> bool:
    """Return true only for a positive 3-D overlap beyond CAD coincidence noise.

    Exact Boolean INTERSECT can return the entire operand when two solids are
    separated/tangent by only a few 1e-5 mm. Require >1 micron overlap on all
    axes before invoking it; near-coplanar cases remain explicit in the report.
    """
    return all(min(a["max"][i], b["max"][i]) - max(a["min"][i], b["min"][i]) > eps
               for i in range(3))


def exact_intersection(a: bpy.types.Object, b: bpy.types.Object) -> dict[str, Any]:
    probe = a.copy(); probe.data = a.data.copy(); bpy.context.scene.collection.objects.link(probe)
    mod = probe.modifiers.new(name="OUTER_RACE_RETAINER_EXACT_INTERSECTION", type="BOOLEAN")
    mod.operation = "INTERSECT"; mod.solver = "EXACT"; mod.object = b
    bpy.ops.object.select_all(action="DESELECT"); probe.select_set(True); bpy.context.view_layer.objects.active = probe
    try:
        bpy.ops.object.modifier_apply(modifier=mod.name)
        stats = topology(probe); volume = abs(float(stats["signed_world_volume_mm3"]))
        if volume <= STRICT_EPS_MM3: state = "NO_POSITIVE_VOLUME_INTERSECTION"
        elif volume <= RESIDUAL_CEILING_MM3: state = "NUMERICALLY_SMALL_CONTACT_RESIDUAL"
        else: state = "POSITIVE_VOLUME_INTERSECTION"
        return {"classification": state, "volume_mm3": volume,
                "strict_threshold_mm3": STRICT_EPS_MM3,
                "residual_ceiling_mm3": RESIDUAL_CEILING_MM3,
                "intersection_closed_manifold": stats["closed_manifold"],
                "intersection_faces": stats["faces"]}
    except Exception as exc:
        return {"classification": "EXACT_BOOLEAN_ERROR", "volume_mm3": None,
                "error": f"{type(exc).__name__}: {exc}"}
    finally:
        bpy.data.objects.remove(probe, do_unlink=True); bpy.context.view_layer.update()


def build_cap(bearing: dict[str, Any], sign: int) -> tuple[bpy.types.Object, dict[str, Any]]:
    side = bearing["side"]; outward = -sign if side == "INBOARD" else sign
    cx, bearing_y, cz = [float(x) for x in bearing["center_mm"]]
    face_y = bearing_y + outward * 7.0
    center_y = face_y + outward * CAP_THICKNESS_MM / 2.0
    name = f"{CAP_PREFIX} {bearing['platform']} | {bearing['shaft_code']} | {side}"
    cap = create_y_cylinder(name, CAP_OD_MM / 2, CAP_THICKNESS_MM, (cx, center_y, cz))
    apply_difference(cap, create_y_cylinder("TEMP_RETAINER_CENTRAL_OPENING", CAP_ID_MM / 2,
        CAP_THICKNESS_MM + 0.4, (cx, center_y, cz)))
    hole_r = HOLE_PCD_MM / 2.0
    for i in range(HOLE_COUNT):
        angle = math.pi * 2 * i / HOLE_COUNT
        hx = cx + hole_r * math.cos(angle); hz = cz + hole_r * math.sin(angle)
        apply_difference(cap, create_y_cylinder(f"TEMP_RETAINER_M3_CLEARANCE_{i+1}",
            CLEARANCE_HOLE_D_MM / 2, CAP_THICKNESS_MM + 0.4, (hx, center_y, hz)))
    cap["study"] = "62/22 outer-race face-retainer envelope only"
    cap["nominal_od_mm"] = CAP_OD_MM; cap["nominal_id_mm"] = CAP_ID_MM
    cap["nominal_thickness_mm"] = CAP_THICKNESS_MM
    cap["clearance_hole_count"] = HOLE_COUNT; cap["clearance_hole_diameter_mm"] = CLEARANCE_HOLE_D_MM
    cap["clearance_hole_pcd_mm"] = HOLE_PCD_MM; cap["fastener_selected"] = False
    cap["retention_capacity_validated"] = False
    return cap, {"outward_direction_y": outward, "bearing_outer_face_y_mm": face_y,
                 "cap_outer_face_y_mm": face_y + outward * CAP_THICKNESS_MM}


def main() -> None:
    input_hash = sha256(INPUT_SCENE); parent = json.loads(INPUT_REPORT.read_text(encoding="utf-8"))
    if parent["candidate_scene"]["sha256"] != input_hash: raise RuntimeError("Input housing scene hash mismatch")
    sweep = json.loads(SWEEP_REPORT.read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(INPUT_SCENE))
    caps=[]; geometry=[]; all_checks=[]; site_rows=[]
    for bearing in parent["bearing_envelopes"]:
        platform, code, side = bearing["platform"], bearing["shaft_code"], bearing["side"]
        shaft = bpy.data.objects.get(f"{SHAFT_PREFIX} {platform} | {code}")
        if shaft is None: raise RuntimeError(f"Missing output shaft: {platform}/{code}")
        sign = 1 if shaft.matrix_world.translation.y > 0 else -1
        cap, placement = build_cap(bearing, sign)
        stats = topology(cap)
        if not stats["closed_manifold"] or stats["connected_components"] != 1 or stats["signed_world_volume_mm3"] <= 0:
            raise RuntimeError(f"Retainer envelope is not one closed solid: {cap.name}: {stats}")
        suffix = "00" if code in ("8", "18") else "03"
        rail_rec = next(x for x in parent["rail_geometry"] if x["platform"] == platform and x["rail_suffix"] == suffix)
        rail = bpy.data.objects[rail_rec["candidate_rail"]]
        sleeve_rec = next(x for x in parent["adjacent_mesh_clearance"]["sleeve_probes"]
                          if x["platform"] == platform and x["shaft_code"] == code)
        neighbors = [rail, shaft, bpy.data.objects[bearing["bearing_envelope"]]]
        neighbors.extend(bpy.data.objects[n] for n in sleeve_rec["adjacent_mesh_checks"])
        cap_bb = world_bbox_mm(cap); checks=[]
        for neighbor in neighbors:
            neighbor_bb = world_bbox_mm(neighbor)
            if not aabb_overlap(cap_bb, neighbor_bb):
                overlaps = [min(cap_bb["max"][i], neighbor_bb["max"][i]) -
                            max(cap_bb["min"][i], neighbor_bb["min"][i]) for i in range(3)]
                near_contact = all(value >= -AABB_POSITIVE_OVERLAP_EPS_MM for value in overlaps) and any(
                    value <= AABB_POSITIVE_OVERLAP_EPS_MM for value in overlaps)
                result = {"classification":"AABB_SUBTOLERANCE_CONTACT" if near_contact else "AABB_DISJOINT",
                          "aabb_overlap_dimensions_mm":overlaps,
                          "aabb_positive_overlap_epsilon_mm":AABB_POSITIVE_OVERLAP_EPS_MM,
                          "volume_mm3":0.0,"exact_boolean_run":False}
            else:
                result = exact_intersection(cap, neighbor); result["exact_boolean_run"] = True
            row={"cap":cap.name,"neighbor":neighbor.name,**result}; checks.append(row); all_checks.append(row)
        bad=[x for x in checks if x["classification"] in {"POSITIVE_VOLUME_INTERSECTION","EXACT_BOOLEAN_ERROR"}]
        if bad: raise RuntimeError(f"Retainer envelope collision/error: {bad}")
        # Axial free gap from the cap outer face to the nearest adjacent envelope.
        outward = placement["outward_direction_y"]; cap_end = placement["cap_outer_face_y_mm"]
        gaps=[]
        for neighbor in neighbors[3:]:
            bb=world_bbox_mm(neighbor)
            g=(bb["min"][1]-cap_end) if outward>0 else (cap_end-bb["max"][1])
            if g >= -1e-6: gaps.append({"neighbor":neighbor.name,"gap_mm":g})
        minimum_gap=min((x["gap_mm"] for x in gaps),default=None)
        record={"platform":platform,"shaft_code":code,"side":side,"retainer_object":cap.name,
                "center_mm":list(cap.location*1000),"dimensions_mm":{"od":CAP_OD_MM,"id":CAP_ID_MM,"thickness":CAP_THICKNESS_MM},
                "placement":placement,"topology":stats,"world_bbox_mm":cap_bb,
                "clearance_checks":checks,"nearest_adjacent_axial_gaps":gaps,
                "minimum_adjacent_axial_gap_after_cap_mm":minimum_gap}
        geometry.append(record); caps.append(cap)
        site_rows.append({"platform":platform,"shaft_code":code,"side":side,"retainer_object":cap.name,
                          "od_mm":CAP_OD_MM,"id_mm":CAP_ID_MM,"thickness_mm":CAP_THICKNESS_MM,
                          "clearance_holes":HOLE_COUNT,"hole_diameter_mm":CLEARANCE_HOLE_D_MM,
                          "hole_pcd_mm":HOLE_PCD_MM,"minimum_adjacent_axial_gap_after_cap_mm":minimum_gap,
                          "closed_manifold":stats["closed_manifold"]})
    bpy.context.scene["outer_race_retainer_study"] = "GEOMETRY_ONLY_NOT_A_RETENTION_OR_FASTENER_SELECTION"
    bpy.context.scene["source_housing_scene_sha256"] = input_hash
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))
    output_hash=sha256(OUTPUT_SCENE)
    sweep_results=sweep.get("results",[])
    all_volumes=[x.get("volume_mm3",0.0) or 0.0 for x in all_checks if x.get("exact_boolean_run")]
    housing=parent["housing_architecture"]
    din472={"standard":"DIN 472 internal retaining ring, nominal bore 50 mm","nominal_bore_mm":50.0,
            "groove_diameter_mm":53.0,"groove_width_mm":2.15,"ring_thickness_mm":2.0,
            "groove_depth_mm":1.5,"minimum_edge_distance_rule":"3 x groove depth",
            "minimum_edge_distance_mm":4.5,"source":"CNC71 retaining-ring groove table; verify with the ring manufacturer before machining"}
    per_side_stack=din472["minimum_edge_distance_mm"]+din472["groove_width_mm"]+14.0
    report={
      "audit":"compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_v1",
      "date":"2026-12-31",
      "status":"OUTER_RACE_FACE_RETAINER_ENVELOPE_GEOMETRICALLY_SCREENED_FASTENER_AND_RETENTION_NOT_VALIDATED",
      "source_files":{"input_scene":str(INPUT_SCENE.relative_to(ROOT)),"input_scene_sha256":input_hash,
                      "input_scene_unchanged":sha256(INPUT_SCENE)==input_hash,
                      "upstream_housing_scene_sha256":parent["candidate_scene"]["sha256"]},
      "inventory":{"shaft_sites":8,"bearing_faces":16,"retainer_envelopes":len(caps),
                    "clearance_holes":len(caps)*HOLE_COUNT,"closed_single_component_envelopes":sum(x["topology"]["closed_manifold"] and x["topology"]["connected_components"]==1 for x in geometry)},
      "face_plate_geometry":{"outer_diameter_mm":CAP_OD_MM,"inner_opening_diameter_mm":CAP_ID_MM,
        "thickness_mm":CAP_THICKNESS_MM,"nominal_bearing_face_radial_overlap_mm":(50.0-CAP_ID_MM)/2,
        "clearance_hole_count":HOLE_COUNT,"clearance_hole_diameter_mm":CLEARANCE_HOLE_D_MM,
        "clearance_hole_pitch_circle_diameter_mm":HOLE_PCD_MM,
        "hole_center_radius_mm":HOLE_PCD_MM/2,
        "radial_ligament_to_land_outer_diameter_mm":CAP_OD_MM/2-HOLE_PCD_MM/2-CLEARANCE_HOLE_D_MM/2,
        "radial_gap_from_hole_to_nominal_seat_od_mm":HOLE_PCD_MM/2-CLEARANCE_HOLE_D_MM/2-50.1/2,
        "fastener_standard_or_head_envelope_selected":False,"housing_threads_created":False},
      "thickness_sweep":sweep,
      "din472_internal_ring_reference":{"dimensions":din472,
        "two_bearing_axial_stack_per_side_mm":per_side_stack,
        "two_sided_required_axial_stack_mm":2*per_side_stack,
        "available_rail_thickness_mm":40.0,
        "shortfall_vs_40mm_rail_mm":2*per_side_stack-40.0,
        "nominal_central_web_after_stack_mm":40.0-2*per_side_stack,
        "standard_groove_not_packaged":True},
      "housing_context":{"bearing_seat_depth_per_side_mm":housing["bearing_seat_depth_per_side_mm"],
        "bearing_centerline_span_mm":housing["bearing_centerline_span_mm"],
        "outboard_face_to_carrier_gap_before_retainer_min_mm":min(x["minimum_adjacent_axial_gap_after_cap_mm"]+CAP_THICKNESS_MM for x in geometry if x["side"]=="OUTBOARD" and x["minimum_adjacent_axial_gap_after_cap_mm"] is not None),
        "outboard_face_to_carrier_gap_after_retainer_min_mm":min(x["minimum_adjacent_axial_gap_after_cap_mm"] for x in geometry if x["side"]=="OUTBOARD" and x["minimum_adjacent_axial_gap_after_cap_mm"] is not None),
        "inboard_face_to_adjacent_envelope_gap_after_retainer_min_mm":min(x["minimum_adjacent_axial_gap_after_cap_mm"] for x in geometry if x["side"]=="INBOARD" and x["minimum_adjacent_axial_gap_after_cap_mm"] is not None)},
      "geometry":geometry,
      "clearance_summary":{"exact_boolean_checks":sum(x.get("exact_boolean_run",False) for x in all_checks),
        "aabb_disjoint_checks":sum(x["classification"]=="AABB_DISJOINT" for x in all_checks),
        "aabb_subtolerance_contact_checks":sum(x["classification"]=="AABB_SUBTOLERANCE_CONTACT" for x in all_checks),
        "aabb_positive_overlap_epsilon_mm":AABB_POSITIVE_OVERLAP_EPS_MM,
        "maximum_exact_intersection_residual_mm3":max(all_volumes,default=0.0),
        "all_exact_results_within_residual_ceiling":all((x.get("volume_mm3",0.0) or 0.0)<=RESIDUAL_CEILING_MM3 for x in all_checks if x.get("exact_boolean_run") and x["classification"]!="EXACT_BOOLEAN_ERROR"),
        "positive_intersections_over_residual_ceiling":sum(x["classification"]=="POSITIVE_VOLUME_INTERSECTION" for x in all_checks),
        "boolean_errors":sum(x["classification"]=="EXACT_BOOLEAN_ERROR" for x in all_checks)},
      "decision":{"outer_race_axial_retention_defined":False,"inner_race_axial_retention_defined":False,
        "fastener_selected":False,"housing_threads_or_pilots_created":False,"screw_head_and_tool_access_verified":False,
        "bearing_fit_selected":False,"bearing_selected":False,"material_or_process_selected":False,
        "retention_capacity_verified":False,"structural_fea_ready":False,"structural_release":False,
        "manufacturing_release":False,"loaded_operation":False,
        "conclusion":"A 1.2 mm OD64/ID44 face-ring envelope with four Ø3.4 clearance holes on PCD58 can be packaged around the 62/22 outer envelope in the nominal scene, but the remaining outboard axial gap is small and no screw head, tool access, thread, material or retention capacity is validated. The DIN472-50 internal-ring groove stack with the published 3x-depth edge-distance rule requires 41.3 mm for two 14 mm bearings, exceeding the 40 mm rail by 1.3 mm. No retention architecture is selected or released."},
      "limitations":["The SKF outer-ring face geometry is not available in the envelope model; the 3.0 mm radial overlap is envelope-only, not a verified contact band.",
        "The 1.2 mm face plates have clearance holes only. No screw, head, countersink, thread, pilot hole, tightening method or tool access is designed.",
        "The minimum outboard clearance after the plate is less than 0.5 mm; this is not an acceptable tolerance or assembly allowance.",
        "The internal DIN472 stack is a dimensional screen only; ring capacity, groove strength, housing material, installation access and manufacturer tolerances are not validated.",
        "The rail remains a simplified proxy. No load, speed, environment, bearing fit, life, FEA, physical test or manufacturing release is established."],
      "candidate_scene":{"path":str(OUTPUT_SCENE.relative_to(ROOT)),"sha256":output_hash,"input_scene_modified":False},
      "csv_path":str(OUT_CSV.relative_to(ROOT))}
    OUT_JSON.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    fields=list(site_rows[0])
    with OUT_CSV.open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(site_rows)
    print(json.dumps({"status":report["status"],"inventory":report["inventory"],
      "clearance_summary":report["clearance_summary"],"housing_context":report["housing_context"],
      "din472":report["din472_internal_ring_reference"],"scene_sha256":output_hash},indent=2))

if __name__ == "__main__": main()
