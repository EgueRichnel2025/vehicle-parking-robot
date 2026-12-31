#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen a paired SKF 62/22 bearing-housing concept in the Mecanum output rail.

The PR #53 paired-support scene is preserved. Diagnostic OD32 rings are hidden
in the derived scene and replaced by 16 dimensional bearing envelopes (8 shafts
x 2 rail faces). Each is housed in a 14 mm deep Ø50 pocket, with an integrated
OD64/ID50 housing land. Geometry only: no bearing, fits, material or attachment
are selected by this study.
"""
from __future__ import annotations
import csv
import hashlib
import json
import math
from datetime import date
from pathlib import Path
from typing import Any
import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
BASE_DIR = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
INPUT_SCENE = BASE_DIR / "compact_v2_mecanum_output_shaft_paired_support_envelope_candidate_v1.blend"
OUTPUT_SCENE = BASE_DIR / "compact_v2_mecanum_output_shaft_62_22_bearing_housing_candidate_v1.blend"
INPUT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_paired_support_envelope_v1.json"
OUT_JSON = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1.json"
OUT_CSV = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1.csv"

PLATFORMS = ("Front", "Rear")
RAIL_SUFFIXES = ("00", "03")
SHAFT_CODES = {"00": ("8", "18"), "03": ("13", "23")}
SHAFT_PREFIX = "CONTINUOUS_OUTPUT_SHAFT |"
GEARBOX_PREFIX = "GEARBOX_ENVELOPE |"
HUB_PREFIX = "MECANUM_HOLLOW_HUB_SLEEVE |"
CARRIER_PREFIX = "MECANUM_THROUGH_PIN_CARRIER_SCREEN_V1 |"
RING_PREFIX = "MECANUM_OUTPUT_SHAFT_SUPPORT_RING_ENVELOPE_V1 |"
RELIEF_PREFIX = "MECANUM_OUTPUT_SHAFT_RELIEVED_BASE_CANDIDATE_V1 |"
RAIL_PREFIX = "MECANUM_OUTPUT_SHAFT_62_22_HOUSING_RAIL_CANDIDATE_V1 |"
HOUSING_PREFIX = "MECANUM_OUTPUT_SHAFT_62_22_HOUSING_LAND_V1 |"
BEARING_PREFIX = "SKF_62_22_DIMENSIONAL_ENVELOPE_V1 |"

# SKF catalogue dimensions for 62/22 and 62/22-2RS1.
BEARING_ID_MM = 22.0
BEARING_OD_MM = 50.0
BEARING_WIDTH_MM = 14.0
BEARING_C_MM = 14_000.0
BEARING_C0_MM = 7_650.0
BEARING_REFERENCE_SPEED_RPM = 30_000
BEARING_LIMIT_SPEED_OPEN_RPM = 19_000
BEARING_LIMIT_SPEED_SEALED_RPM = 9_000
BEARING_BORE_TOLERANCE_MM = [-0.010, 0.0]
BEARING_OD_TOLERANCE_MM = [-0.011, 0.0]
BEARING_WIDTH_TOLERANCE_MM = [-0.12, 0.0]

HOUSING_BORE_MM = 50.1
HOUSING_LAND_OD_MM = 64.0
HOUSING_DEPTH_MM = 14.0
SEAT_CUT_DEPTH_MM = 14.2
HOUSING_RADIAL_WALL_MM = (HOUSING_LAND_OD_MM - HOUSING_BORE_MM) / 2.0
SEGMENTS = 128
STRICT_EPS_MM3 = 1e-4
CONTACT_RESIDUAL_CEILING_MM3 = 0.05


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def world_bbox_mm(obj: bpy.types.Object) -> dict[str, list[float]]:
    points = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    lo = [min(p[i] for p in points) * 1000.0 for i in range(3)]
    hi = [max(p[i] for p in points) * 1000.0 for i in range(3)]
    return {"min": lo, "max": hi, "dimensions": [hi[i] - lo[i] for i in range(3)]}


def topology(obj: bpy.types.Object) -> dict[str, Any]:
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    unseen = set(bm.verts); components = 0
    while unseen:
        components += 1; stack = [unseen.pop()]
        while stack:
            vert = stack.pop()
            for edge in vert.link_edges:
                other = edge.other_vert(vert)
                if other in unseen:
                    unseen.remove(other); stack.append(other)
    nonmanifold = sum(not e.is_manifold for e in bm.edges)
    boundary = sum(e.is_boundary for e in bm.edges)
    signed = (bm.calc_volume(signed=True) if bm.faces else 0.0) * obj.matrix_world.to_3x3().determinant() * 1e9
    result = {"vertices": len(bm.verts), "edges": len(bm.edges), "faces": len(bm.faces),
              "connected_components": components, "nonmanifold_edges": nonmanifold,
              "boundary_edges": boundary, "signed_world_volume_mm3": signed,
              "closed_manifold": bool(bm.faces) and nonmanifold == 0 and boundary == 0}
    bm.free(); return result


def create_y_cylinder(name: str, radius_mm: float, depth_mm: float,
                      center_mm: tuple[float, float, float]) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(vertices=SEGMENTS, radius=radius_mm * .001,
        depth=depth_mm * .001, location=tuple(v * .001 for v in center_mm),
        rotation=(math.pi / 2.0, 0.0, 0.0))
    obj = bpy.context.object; obj.name = name; return obj


def apply_boolean(target: bpy.types.Object, operand: bpy.types.Object, operation: str, solver: str = "MANIFOLD") -> None:
    mod = target.modifiers.new(name=f"BEARING_HOUSING_{operation}", type="BOOLEAN")
    mod.operation = operation; mod.solver = solver; mod.object = operand
    bpy.ops.object.select_all(action="DESELECT"); target.select_set(True); bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(operand, do_unlink=True); bpy.context.view_layer.update()


def exact_intersection(a: bpy.types.Object, b: bpy.types.Object) -> dict[str, Any]:
    probe = a.copy(); probe.data = a.data.copy(); bpy.context.scene.collection.objects.link(probe)
    mod = probe.modifiers.new(name="BEARING_HOUSING_EXACT_INTERSECTION", type="BOOLEAN")
    mod.operation = "INTERSECT"; mod.solver = "EXACT"; mod.object = b
    bpy.ops.object.select_all(action="DESELECT"); probe.select_set(True); bpy.context.view_layer.objects.active = probe
    try:
        bpy.ops.object.modifier_apply(modifier=mod.name)
        stats = topology(probe); vol = abs(float(stats["signed_world_volume_mm3"]))
        if vol <= STRICT_EPS_MM3: classification = "NO_POSITIVE_VOLUME_INTERSECTION"
        elif vol <= CONTACT_RESIDUAL_CEILING_MM3: classification = "NUMERICALLY_SMALL_CONTACT_RESIDUAL"
        else: classification = "POSITIVE_VOLUME_INTERSECTION"
        return {"volume_mm3": vol, "classification": classification,
                "strict_threshold_mm3": STRICT_EPS_MM3,
                "contact_residual_ceiling_mm3": CONTACT_RESIDUAL_CEILING_MM3,
                "closed_manifold": stats["closed_manifold"], "faces": stats["faces"]}
    except Exception as exc:
        return {"volume_mm3": None, "classification": "EXACT_BOOLEAN_ERROR", "error": f"{type(exc).__name__}: {exc}"}
    finally:
        bpy.data.objects.remove(probe, do_unlink=True); bpy.context.view_layer.update()


def make_sites() -> list[dict[str, Any]]:
    rows = []
    for platform in PLATFORMS:
        for suffix in RAIL_SUFFIXES:
            base_name = f"{RELIEF_PREFIX} {platform} | {suffix}"
            base = bpy.data.objects.get(base_name)
            if base is None or base.type != "MESH": raise RuntimeError(f"Missing relieved rail {base_name}")
            bb = world_bbox_mm(base); y_min, y_max = bb["min"][1], bb["max"][1]
            for code in SHAFT_CODES[suffix]:
                shaft_name = f"{SHAFT_PREFIX} {platform} | {code}"
                shaft = bpy.data.objects.get(shaft_name)
                if shaft is None or shaft.parent is None: raise RuntimeError(f"Missing shaft {shaft_name}")
                sb = world_bbox_mm(shaft); cx = (sb["min"][0] + sb["max"][0]) / 2
                cz = (sb["min"][2] + sb["max"][2]) / 2
                sign = 1 if (sb["min"][1] + sb["max"][1]) / 2 > 0 else -1
                root = shaft.parent
                gearbox = bpy.data.objects.get(f"{GEARBOX_PREFIX} {platform} | {code}")
                hub = next((o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(HUB_PREFIX) and o.parent == root), None)
                carriers = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(CARRIER_PREFIX) and o.parent == root]
                if gearbox is None or hub is None or len(carriers) != 2: raise RuntimeError(f"Missing adjacent envelopes {shaft_name}")
                inner = y_min if sign > 0 else y_max; outer = y_max if sign > 0 else y_min
                rows.append({"platform": platform, "suffix": suffix, "code": code, "shaft": shaft,
                    "shaft_name": shaft_name, "center_x_mm": cx, "center_z_mm": cz, "sign": sign,
                    "base_source": base, "base_name": base_name, "base_bbox": bb,
                    "inner_face_y_mm": inner, "outer_face_y_mm": outer,
                    "gearbox": gearbox, "hub": hub, "carriers": carriers})
    if len(rows) != 8: raise RuntimeError(f"Expected eight shaft sites, got {len(rows)}")
    return rows


def land_center(site: dict[str, Any], side: str) -> tuple[float, float, float]:
    sign = int(site["sign"])
    face = float(site["inner_face_y_mm"] if side == "INBOARD" else site["outer_face_y_mm"])
    inward = sign if side == "INBOARD" else -sign
    return (float(site["center_x_mm"]), face + inward * HOUSING_DEPTH_MM / 2.0, float(site["center_z_mm"]))


def main() -> None:
    input_hash = sha256(INPUT_SCENE); parent = load_json(INPUT_REPORT)
    if parent.get("candidate_scene", {}).get("sha256") != input_hash: raise RuntimeError("Input scene hash mismatch")
    bpy.ops.wm.open_mainfile(filepath=str(INPUT_SCENE))
    sites = make_sites()
    # Hide old Ø32 thin-ring study markers; they are superseded by the 62/22 envelopes.
    hidden_old_rings = 0
    for obj in bpy.data.objects:
        if obj.name.startswith(RING_PREFIX):
            obj.hide_set(True); obj.hide_render = True; hidden_old_rings += 1
    if hidden_old_rings != 16: raise RuntimeError(f"Expected 16 prior ring markers, found {hidden_old_rings}")

    candidate_rails: dict[str, bpy.types.Object] = {}
    rail_records: list[dict[str, Any]] = []
    housing_records: list[dict[str, Any]] = []
    bearing_records: list[dict[str, Any]] = []
    interface_checks: list[dict[str, Any]] = []
    neighbor_checks: list[dict[str, Any]] = []
    sleeve_clearance_records: list[dict[str, Any]] = []
    shaft_clearance_records: list[dict[str, Any]] = []

    for platform in PLATFORMS:
        for suffix in RAIL_SUFFIXES:
            group = [s for s in sites if s["platform"] == platform and s["suffix"] == suffix]
            if len(group) != 2: raise RuntimeError(f"Expected two shafts on {platform}/{suffix}")
            source_base = group[0]["base_source"]
            candidate = source_base.copy(); candidate.data = source_base.data.copy()
            candidate.name = f"{RAIL_PREFIX} {platform} | {suffix}"
            bpy.context.scene.collection.objects.link(candidate)
            candidate_rails[(platform, suffix)] = candidate
            # First integrate one solid OD64 sleeve through the rail thickness for each shaft.
            # Then machine a central Ø44 through-bore and two Ø50.1 x 14.2 clearance pockets.
            for site in group:
                rail_center_y = (site["base_bbox"]["min"][1] + site["base_bbox"]["max"][1]) / 2.0
                rail_width_y = float(site["base_bbox"]["dimensions"][1])
                sleeve_center = (float(site["center_x_mm"]), rail_center_y, float(site["center_z_mm"]))
                sleeve = create_y_cylinder(
                    f"TEMP_{platform}_{site['code']}_OD64_FULL_RAIL_SLEEVE",
                    HOUSING_LAND_OD_MM / 2.0, rail_width_y, sleeve_center
                )
                sleeve_stats = topology(sleeve)
                if not sleeve_stats["closed_manifold"] or sleeve_stats["connected_components"] != 1:
                    raise RuntimeError(f"Solid housing sleeve topology invalid: {sleeve.name}: {sleeve_stats}")
                apply_boolean(candidate, sleeve, "UNION")
                housing_records.append({
                    "platform": platform, "shaft_code": site["code"],
                    "center_x_mm": site["center_x_mm"], "center_z_mm": site["center_z_mm"],
                    "sleeve_center_y_mm": rail_center_y, "sleeve_outer_diameter_mm": HOUSING_LAND_OD_MM,
                    "sleeve_axial_length_mm": rail_width_y,
                    "bearing_seat_diameter_mm": HOUSING_BORE_MM,
                    "bearing_seat_depth_per_side_mm": BEARING_WIDTH_MM,
                    "nominal_sleeve_radial_wall_mm": HOUSING_RADIAL_WALL_MM,
                    "source_rail_top_overhang_mm": max(0.0, site["center_z_mm"] + HOUSING_LAND_OD_MM / 2.0 - site["base_bbox"]["max"][2]),
                    "source_rail_bottom_margin_mm": site["center_z_mm"] - HOUSING_LAND_OD_MM / 2.0 - site["base_bbox"]["min"][2],
                    "standalone_sleeve_topology": sleeve_stats, "integrated_by_boolean_union": True,
                })

            for site in group:
                rail_center_y = (site["base_bbox"]["min"][1] + site["base_bbox"]["max"][1]) / 2.0
                rail_width_y = float(site["base_bbox"]["dimensions"][1])
                central_bore = create_y_cylinder(
                    f"TEMP_{platform}_{site['code']}_CENTRAL_D44_THROUGH_BORE",
                    22.0, rail_width_y + 2.0,
                    (float(site["center_x_mm"]), rail_center_y, float(site["center_z_mm"]))
                )
                apply_boolean(candidate, central_bore, "DIFFERENCE")
                for side in ("INBOARD", "OUTBOARD"):
                    seat_center = land_center(site, side)
                    seat_cutter = create_y_cylinder(
                        f"TEMP_{platform}_{site['code']}_{side}_D50X14_COUNTERBORE",
                        HOUSING_BORE_MM / 2.0, SEAT_CUT_DEPTH_MM, seat_center
                    )
                    apply_boolean(candidate, seat_cutter, "DIFFERENCE", solver="MANIFOLD")

            rail_stats = topology(candidate)
            if not rail_stats["closed_manifold"] or rail_stats["connected_components"] != 1 or rail_stats["signed_world_volume_mm3"] <= 0:
                raise RuntimeError(f"Bearing-housing rail topology invalid: {candidate.name}: {rail_stats}")
            rail_records.append({"platform": platform, "rail_suffix": suffix,
                "source_relief_rail": source_base.name, "candidate_rail": candidate.name,
                "topology": rail_stats, "housing_count": 4, "candidate_bbox_mm": world_bbox_mm(candidate)})
            source_base.hide_set(True); source_base.hide_render = True

    # Check the full OD64/ID44/Ø50-seat sleeve envelope against adjacent gearbox, hub and carrier solids.
    for site in sites:
        rail_width = float(site["base_bbox"]["dimensions"][1])
        rail_center_y = (site["base_bbox"]["min"][1] + site["base_bbox"]["max"][1]) / 2.0
        center = (float(site["center_x_mm"]), rail_center_y, float(site["center_z_mm"]))
        sleeve_probe = create_y_cylinder(
            f"TEMP_{site['platform']}_{site['code']}_OD64_ID44_FULL_SLEEVE_PROBE",
            HOUSING_LAND_OD_MM / 2.0, rail_width, center
        )
        central = create_y_cylinder("TEMP_SLEEVE_PROBE_CENTRAL_D44", 22.0, rail_width + 2.0, center)
        apply_boolean(sleeve_probe, central, "DIFFERENCE")
        for side in ("INBOARD", "OUTBOARD"):
            seat = create_y_cylinder("TEMP_SLEEVE_PROBE_D50_SEAT", HOUSING_BORE_MM / 2.0, SEAT_CUT_DEPTH_MM, land_center(site, side))
            apply_boolean(sleeve_probe, seat, "DIFFERENCE")
        sleeve_topology = topology(sleeve_probe)
        if not sleeve_topology["closed_manifold"] or sleeve_topology["connected_components"] != 1:
            raise RuntimeError(f"Standalone bearing sleeve probe topology invalid: {site['shaft_name']}: {sleeve_topology}")
        adjacent = [site["gearbox"], site["hub"], *site["carriers"]]
        checks = {obj.name: exact_intersection(sleeve_probe, obj) for obj in adjacent}
        for neighbor_name, check in checks.items():
            if check["classification"] in ("POSITIVE_VOLUME_INTERSECTION", "EXACT_BOOLEAN_ERROR"):
                neighbor_checks.append({"sleeve_probe": sleeve_probe.name, "neighbor": neighbor_name, **check})
        sleeve_clearance_records.append({
            "platform": site["platform"], "shaft_code": site["code"],
            "sleeve_dimensions_mm": {"outer_diameter": HOUSING_LAND_OD_MM, "central_bore": 44.0, "seat_diameter": HOUSING_BORE_MM, "axial_length": rail_width, "seat_depth": SEAT_CUT_DEPTH_MM},
            "sleeve_topology": sleeve_topology, "adjacent_mesh_checks": checks,
        })
        bpy.data.objects.remove(sleeve_probe, do_unlink=True)
        bpy.context.view_layer.update()

    # Independently verify all eight output shafts remain clear of the modified rail solids.
    for site in sites:
        rail = candidate_rails[(site["platform"], site["suffix"])]
        check = exact_intersection(site["shaft"], rail)
        if check["classification"] != "NO_POSITIVE_VOLUME_INTERSECTION":
            raise RuntimeError(f"Output shaft intersects bearing-housing rail: {site['shaft_name']}: {check}")
        shaft_clearance_records.append({"shaft": site["shaft_name"], "candidate_rail": rail.name, **check})

    # Create 16 SKF 62/22 dimensional envelopes nested in the new Ø50 seats.
    for site in sites:
        rail = candidate_rails[(site["platform"], site["suffix"])]
        for side in ("INBOARD", "OUTBOARD"):
            center = land_center(site, side)
            name = f"{BEARING_PREFIX} {site['platform']} | {site['code']} | {side}"
            bearing = create_y_cylinder(name, BEARING_OD_MM / 2.0, BEARING_WIDTH_MM, center)
            bore = create_y_cylinder(f"TEMP_{site['platform']}_{site['code']}_{side}_BORE22",
                                     BEARING_ID_MM / 2.0, BEARING_WIDTH_MM + 2.0, center)
            apply_boolean(bearing, bore, "DIFFERENCE")
            stats = topology(bearing)
            if not stats["closed_manifold"] or stats["connected_components"] != 1:
                raise RuntimeError(f"Bearing envelope topology invalid: {name}: {stats}")
            seat_check = exact_intersection(bearing, rail)
            if seat_check["classification"] not in ("NO_POSITIVE_VOLUME_INTERSECTION", "NUMERICALLY_SMALL_CONTACT_RESIDUAL"):
                raise RuntimeError(f"Bearing envelope penetrates its housing: {name}: {seat_check}")
            interface_checks.append({"bearing_envelope": name, "housing_rail": rail.name,
                                     "bearing_to_housing_exact_boolean": seat_check,
                                     "nominal_radial_envelope_clearance_mm": (HOUSING_BORE_MM - BEARING_OD_MM) / 2.0,
                                     "nominal_seat_fit_selected": False})
            # Check all local surrounding solids except the shaft bore itself; d=22 is a nominal catalogue bore,
            # and the shaft/bearing interference fit must be resolved from tolerances, not this mesh boolean.
            neighbors = [site["gearbox"], site["hub"], *site["carriers"]]
            checks = {}
            for neighbor in neighbors:
                result = exact_intersection(bearing, neighbor)
                checks[neighbor.name] = result
                if result["classification"] in ("POSITIVE_VOLUME_INTERSECTION", "EXACT_BOOLEAN_ERROR"):
                    neighbor_checks.append({"bearing": name, "neighbor": neighbor.name, **result})
            bearing_records.append({
                "bearing_envelope": name, "platform": site["platform"], "shaft_code": site["code"],
                "side": side, "center_mm": list(center), "dimensions_mm": {
                    "bore": BEARING_ID_MM, "outside_diameter": BEARING_OD_MM, "width": BEARING_WIDTH_MM},
                "top_overhang_beyond_source_rail_mm": max(0.0, center[2] + BEARING_OD_MM / 2.0 - 54.0),
                "bottom_margin_to_source_rail_mm": center[2] - BEARING_OD_MM / 2.0 - 12.0,
                "seat_interface": seat_check, "adjacent_mesh_checks": checks,
                "nominal_shaft_bore_difference_mm": BEARING_ID_MM - 22.0,
                "nominal_radial_clearance_to_housing_envelope_mm": (HOUSING_BORE_MM - BEARING_OD_MM) / 2.0,
                "shaft_fit_evaluated_by_mesh_boolean": False,
                "bearing_selected": False, "physical_bearing": False,
            })

    # Paired bearings occupy 14+14 mm of a 40 mm rail, leaving a 12 mm central web.
    pair_records = []
    for site in sites:
        sign = int(site["sign"])
        y_in = land_center(site, "INBOARD")[1]
        y_out = land_center(site, "OUTBOARD")[1]
        in_box = (y_in - BEARING_WIDTH_MM / 2.0, y_in + BEARING_WIDTH_MM / 2.0)
        out_box = (y_out - BEARING_WIDTH_MM / 2.0, y_out + BEARING_WIDTH_MM / 2.0)
        gap = max(0.0, max(in_box[0], out_box[0]) - min(in_box[1], out_box[1])) if in_box[1] <= out_box[0] else max(0.0, in_box[0] - out_box[1])
        # The support span is the distance between the two axial bearing center planes.
        span = abs(y_out - y_in)
        rail_width = float(site["base_bbox"]["dimensions"][1])
        if gap < 0.0: raise RuntimeError("Unexpected negative bearing-pair gap")
        pair_records.append({"platform": site["platform"], "shaft_code": site["code"],
            "rail_width_mm": rail_width, "inboard_center_y_mm": y_in, "outboard_center_y_mm": y_out,
            "bearing_centerline_span_mm": span, "clear_central_web_between_bearings_mm": rail_width - 2.0 * BEARING_WIDTH_MM,
            "bearing_pair_axially_nonoverlapping": rail_width >= 2.0 * BEARING_WIDTH_MM})

    bpy.context.scene["SKF_62_22_is_catalog_dimension_reference_only"] = True
    bpy.context.scene["bearing_selected"] = False
    bpy.context.scene["housing_fit_selected"] = False
    bpy.context.scene["shaft_fit_selected"] = False
    bpy.context.scene["axial_retention_defined"] = False
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))
    input_hash_after = sha256(INPUT_SCENE)
    if input_hash != input_hash_after: raise RuntimeError("Input PR #53 candidate scene changed")

    report = {
        "audit": "compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1",
        "date": date.today().isoformat(),
        "status": "SKF_62_22_DIMENSIONAL_HOUSING_CANDIDATE_GEOMETRICALLY_SCREENED_BEARING_FIT_AND_RETENTION_OPEN",
        "source_files": {"input_scene": str(INPUT_SCENE.relative_to(ROOT)),
            "input_scene_sha256_before": input_hash, "input_scene_sha256_after": input_hash_after,
            "input_scene_unchanged": input_hash == input_hash_after,
            "upstream_source_scene_unchanged": parent.get("source_files", {}).get("source_scene_unchanged")},
        "catalog_reference": {
            "manufacturer": "SKF", "designation": "62/22", "type": "single-row deep-groove ball bearing",
            "product_url": "https://www.skf.com/group/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-62%2F22?Information=true",
            "sealed_variant_url": "https://www.skf.com/uk/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-62%2F22-2RS1",
            "dimensions_mm": {"bore": BEARING_ID_MM, "outside_diameter": BEARING_OD_MM, "width": BEARING_WIDTH_MM},
            "manufacturer_dimensional_deviations_mm": {"bore": BEARING_BORE_TOLERANCE_MM,
                "outside_diameter": BEARING_OD_TOLERANCE_MM, "width": BEARING_WIDTH_TOLERANCE_MM},
            "basic_dynamic_load_rating_N": BEARING_C_MM, "basic_static_load_rating_N": BEARING_C0_MM,
            "reference_speed_open_rpm": BEARING_REFERENCE_SPEED_RPM,
            "limiting_speed_open_rpm": BEARING_LIMIT_SPEED_OPEN_RPM,
            "limiting_speed_2RS1_rpm": BEARING_LIMIT_SPEED_SEALED_RPM,
            "radial_internal_clearance": "CN", "material": "bearing steel",
            "open_variant_sealing": "none", "open_variant_lubricant": "none listed",
            "catalog_ratings_are_not_design_allowables": True,
            "bearing_selected_or_purchase_approved": False,
        },
        "inventory": {"output_shafts": len(sites), "candidate_rails": len(rail_records),
            "integrated_housing_lands": len(housing_records), "bearing_envelopes": len(bearing_records),
            "paired_bearing_sites": len(pair_records), "superseded_ring_markers_hidden": hidden_old_rings},
        "housing_architecture": {
            "housing_bore_clearance_envelope_mm": HOUSING_BORE_MM, "catalog_bearing_od_mm": BEARING_OD_MM,
            "nominal_radial_clearance_envelope_mm": (HOUSING_BORE_MM - BEARING_OD_MM) / 2.0,
            "housing_land_od_mm": HOUSING_LAND_OD_MM,
            "housing_sleeve_length_mm": 40.0, "bearing_seat_depth_per_side_mm": SEAT_CUT_DEPTH_MM,
            "central_bore_diameter_mm": 44.0, "housing_radial_wall_mm": HOUSING_RADIAL_WALL_MM,
            "bearing_width_pair_total_mm": 2.0 * BEARING_WIDTH_MM,
            "central_sleeve_gap_between_bearings_mm": 40.0 - 2.0 * BEARING_WIDTH_MM,
            "bearing_centerline_span_mm": 40.0 - BEARING_WIDTH_MM,
            "bearing_pair_fits_rail_axial_thickness_nominally": all(x["bearing_pair_axially_nonoverlapping"] for x in pair_records),
            "housing_sleeve_top_overhang_beyond_proxy_rail_mm": max(x["source_rail_top_overhang_mm"] for x in housing_records),
            "housing_sleeve_bottom_margin_to_proxy_rail_mm": min(x["source_rail_bottom_margin_mm"] for x in housing_records),
        },
        "rail_geometry": rail_records,
        "housing_geometry": housing_records,
        "bearing_envelopes": bearing_records,
        "bearing_to_housing_interfaces": {"count": len(interface_checks),
            "max_contact_residual_mm3": max(float(x["bearing_to_housing_exact_boolean"]["volume_mm3"] or 0.0) for x in interface_checks),
            "all_within_contact_threshold": all(x["bearing_to_housing_exact_boolean"]["classification"] in ("NO_POSITIVE_VOLUME_INTERSECTION", "NUMERICALLY_SMALL_CONTACT_RESIDUAL") for x in interface_checks),
            "records": interface_checks},
        "adjacent_mesh_clearance": {"positive_intersections_or_boolean_errors": len(neighbor_checks),
            "all_adjacent_envelope_checks_clear": len(neighbor_checks) == 0,
            "sleeve_probes": sleeve_clearance_records, "failing_records": neighbor_checks},
        "shaft_clearance": {"count": len(shaft_clearance_records), "all_clear": True, "records": shaft_clearance_records},
        "paired_support_layout": {"records": pair_records,
            "minimum_bearing_centerline_span_mm": min(x["bearing_centerline_span_mm"] for x in pair_records),
            "maximum_bearing_centerline_span_mm": max(x["bearing_centerline_span_mm"] for x in pair_records),
            "central_bore_span_between_bearings_mm": min(x["clear_central_web_between_bearings_mm"] for x in pair_records)},
        "decision": {
            "bearing_selected": False, "shaft_fit_selected": False, "housing_fit_selected": False,
            "outer_race_axial_retention_defined": False, "inner_race_axial_retention_defined": False,
            "lubrication_or_sealing_selected": False, "material_or_process_selected": False,
            "carrier_to_chassis_load_path_closed": False, "structural_fea_ready": False,
            "structural_release": False, "manufacturing_release": False, "loaded_operation": False,
            "conclusion": "The SKF 62/22 catalogue envelope (22 x 50 x 14 mm) can be represented as a paired, inboard-housed concept in the nominal 40 mm rail thickness: two 14 mm bearings leave a 12 mm central sleeve section and have 26 mm bearing-centre spacing. The derived geometry uses a continuous OD64/ID44 housing sleeve through the rail, with Ø50.1 x 14.2 clearance pockets at both ends and 6.95 mm nominal radial wall around the pockets. A 0.05 mm nominal radial envelope gap is used only for deterministic packaging checks and does not select a bearing fit. This is a packaging candidate only: the actual bearing bore tolerance is -0.010/0 mm, while the shaft fit and housing fit are not defined; outer/inner race axial retention, material, manufacturing method, measured load/speed, bearing life and structural capability remain open.",
            "next_gate": [
                "establish the 22 mm shaft dimensional tolerance, surface hardness/finish and the required inner-ring fit for the actual rotation ownership",
                "derive a compatible Ø50 housing-seat tolerance, roundness, coaxiality and surface-finish stack for the selected bearing variant",
                "define outer-race outward axial retention and inner-race shaft retention without assuming the catalog envelope creates them",
                "verify that the OD64 land with its approximately 23 mm top overhang can be manufactured and connected to the real chassis section",
                "measure radial/axial reactions, speed, duty and environment before evaluating C/C0, static safety, life and lubrication",
                "reconcile the new 26 mm bearing support span with shaft bending and the full gearbox/hub/carrier arrangement",
            ],
        },
        "limitations": [
            "The 62/22 catalogue dimensions, dimensional deviations and ratings are taken from the current SKF product page; this study does not prove local stock, supply chain or application approval.",
            "The Ø50.1 seats are clearance-envelope proxies around the Ø50 catalogue OD, leaving 0.05 mm nominal radial clearance for deterministic packaging checks. This is not a selected bearing fit or a manufacturing tolerance; no housing roughness, roundness or coaxiality is defined.",
            "The catalogue bore is nominally Ø22 with a -0.010/0 mm deviation. The shaft tolerance and operating fit are unresolved; mesh coincidence is not a fit analysis.",
            "The OD64 housing sleeves are geometry-only proxies spanning the rail's full 40 mm axial thickness, with Ø50.1 x 14.2 mm clearance pockets at both ends and a Ø44 central bore. Their 6.95 mm nominal radial wall has about 23 mm top overhang above the 42 mm rail proxy.",
            "The 14+14 mm bearing pair leaves a 12 mm central Ø44 sleeve section and 26 mm support-centre span, changing the previous external-ring span (~44 mm); shaft bending/load share must be re-evaluated.",
            "No positive axial retention is provided for either race; no seals, lubricant, preload, temperature, speed duty, load spectrum or life are established.",
            "Catalog C, C0 and speed ratings are not design allowables; no measured reactions, fatigue, FEA, physical test or release is included.",
            "The rail is still a simplified proxy, not an authoritative chassis section. The top overhang, local material, machine access and global assembly service route are not validated.",
        ],
        "candidate_scene": {"path": str(OUTPUT_SCENE.relative_to(ROOT)),
            "sha256": sha256(OUTPUT_SCENE), "input_scene_modified": False},
    }
    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    fields = ["platform", "shaft_code", "side", "bearing_envelope", "housing_rail", "bearing_bore_mm",
        "bearing_od_mm", "bearing_width_mm", "housing_bore_mm", "housing_land_od_mm", "housing_sleeve_length_mm", "bearing_seat_depth_mm",
        "nominal_housing_radial_wall_mm", "bearing_center_y_mm", "pair_support_centerline_span_mm",
        "central_web_mm", "seat_boolean_classification", "adjacent_clear"]
    rows_out = []
    for b in bearing_records:
        pair = next(x for x in pair_records if x["platform"] == b["platform"] and x["shaft_code"] == b["shaft_code"])
        rows_out.append({"platform": b["platform"], "shaft_code": b["shaft_code"], "side": b["side"],
            "bearing_envelope": b["bearing_envelope"], "housing_rail": next(x["candidate_rail"] for x in rail_records if x["platform"] == b["platform"] and x["rail_suffix"] == next(s["suffix"] for s in sites if s["platform"] == b["platform"] and s["code"] == b["shaft_code"])),
            "bearing_bore_mm": BEARING_ID_MM, "bearing_od_mm": BEARING_OD_MM, "bearing_width_mm": BEARING_WIDTH_MM,
            "housing_bore_mm": HOUSING_BORE_MM, "housing_land_od_mm": HOUSING_LAND_OD_MM,
            "housing_sleeve_length_mm": 40.0, "bearing_seat_depth_mm": SEAT_CUT_DEPTH_MM,
            "nominal_housing_radial_wall_mm": HOUSING_RADIAL_WALL_MM,
            "bearing_center_y_mm": b["center_mm"][1], "pair_support_centerline_span_mm": pair["bearing_centerline_span_mm"],
            "central_web_mm": pair["clear_central_web_between_bearings_mm"],
            "seat_boolean_classification": next(x["bearing_to_housing_exact_boolean"]["classification"] for x in interface_checks if x["bearing_envelope"] == b["bearing_envelope"]),
            "adjacent_clear": all(v["classification"] in ("NO_POSITIVE_VOLUME_INTERSECTION", "NUMERICALLY_SMALL_CONTACT_RESIDUAL") for v in b["adjacent_mesh_checks"].values())})
    with OUT_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields); writer.writeheader(); writer.writerows(rows_out)
    print(json.dumps({"status": report["status"], "rails": len(rail_records),
        "housing_lands": len(housing_records), "bearing_envelopes": len(bearing_records),
        "all_rails_manifold": all(x["topology"]["closed_manifold"] and x["topology"]["connected_components"] == 1 for x in rail_records),
        "interfaces_clear": report["bearing_to_housing_interfaces"]["all_within_contact_threshold"],
        "adjacent_mesh_clear": report["adjacent_mesh_clearance"]["all_adjacent_envelope_checks_clear"],
        "support_span_mm": report["paired_support_layout"]["minimum_bearing_centerline_span_mm"],
        "top_overhang_mm": report["housing_architecture"]["housing_sleeve_top_overhang_beyond_proxy_rail_mm"],
        "scene_sha256": report["candidate_scene"]["sha256"], "json": str(OUT_JSON), "csv": str(OUT_CSV)}, indent=2))


if __name__ == "__main__":
    main()
