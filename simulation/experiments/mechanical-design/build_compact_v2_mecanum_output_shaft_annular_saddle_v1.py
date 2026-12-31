#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a derived integrated annular saddle/backing-land geometry screen.

The PR #53 candidate scene is preserved. Each relieved rail receives four
integrated annular lands (two shafts x two rail faces), nominally OD40/ID22.4
and 6 mm deep. This is geometry only, not a bearing, fit, joint or strength
qualification.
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
OUTPUT_SCENE = BASE_DIR / "compact_v2_mecanum_output_shaft_annular_saddle_candidate_v1.blend"
INPUT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_paired_support_envelope_v1.json"
OUT_JSON = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_annular_saddle_v1.json"
OUT_CSV = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_annular_saddle_v1.csv"

PLATFORMS = ("Front", "Rear")
RAIL_SUFFIXES = ("00", "03")
SHAFT_CODES = {"00": ("8", "18"), "03": ("13", "23")}
SHAFT_PREFIX = "CONTINUOUS_OUTPUT_SHAFT |"
GEARBOX_PREFIX = "GEARBOX_ENVELOPE |"
HUB_PREFIX = "MECANUM_HOLLOW_HUB_SLEEVE |"
CARRIER_PREFIX = "MECANUM_THROUGH_PIN_CARRIER_SCREEN_V1 |"
RING_PREFIX = "MECANUM_OUTPUT_SHAFT_SUPPORT_RING_ENVELOPE_V1 |"
OLD_BASE_PREFIX = "MECANUM_OUTPUT_SHAFT_RELIEVED_BASE_CANDIDATE_V1 |"
NEW_BASE_PREFIX = "MECANUM_OUTPUT_SHAFT_ANNULAR_SADDLE_BASE_CANDIDATE_V1 |"
BOSS_PREFIX = "MECANUM_OUTPUT_SHAFT_ANNULAR_SADDLE_LAND_V1 |"

SHAFT_DIAMETER_MM = 22.0
RING_OD_MM = 32.0
RING_ID_MM = 22.4
BOSS_OD_MM = 40.0
BOSS_ID_MM = 22.4
BOSS_DEPTH_MM = 6.0
BOSS_SEGMENTS = 128
VOLUME_EPS_MM3 = 1e-4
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
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    unseen = set(bm.verts)
    components = 0
    while unseen:
        components += 1
        seed = unseen.pop()
        stack = [seed]
        while stack:
            vert = stack.pop()
            for edge in vert.link_edges:
                other = edge.other_vert(vert)
                if other in unseen:
                    unseen.remove(other)
                    stack.append(other)
    nonmanifold = sum(not e.is_manifold for e in bm.edges)
    boundary = sum(e.is_boundary for e in bm.edges)
    signed_local = bm.calc_volume(signed=True) if bm.faces else 0.0
    signed_world = signed_local * obj.matrix_world.to_3x3().determinant() * 1e9
    out = {
        "vertices": len(bm.verts), "edges": len(bm.edges), "faces": len(bm.faces),
        "connected_components": components, "nonmanifold_edges": nonmanifold,
        "boundary_edges": boundary, "signed_world_volume_mm3": signed_world,
        "closed_manifold": bool(bm.faces) and nonmanifold == 0 and boundary == 0,
    }
    bm.free()
    return out


def create_y_cylinder(name: str, radius_mm: float, depth_mm: float,
                      center_mm: tuple[float, float, float]) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=BOSS_SEGMENTS, radius=radius_mm * 0.001,
        depth=depth_mm * 0.001,
        location=tuple(v * 0.001 for v in center_mm),
        rotation=(math.pi / 2.0, 0.0, 0.0),
    )
    obj = bpy.context.object
    obj.name = name
    return obj


def apply_boolean(target: bpy.types.Object, operand: bpy.types.Object, operation: str) -> None:
    mod = target.modifiers.new(name=f"ANNULAR_SADDLE_{operation}", type="BOOLEAN")
    mod.operation = operation
    mod.solver = "EXACT"
    mod.object = operand
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(operand, do_unlink=True)
    bpy.context.view_layer.update()


def exact_intersection_volume_mm3(a: bpy.types.Object, b: bpy.types.Object) -> dict[str, Any]:
    probe = a.copy()
    probe.data = a.data.copy()
    bpy.context.scene.collection.objects.link(probe)
    mod = probe.modifiers.new(name="ANNULAR_SADDLE_EXACT_INTERSECTION", type="BOOLEAN")
    mod.operation = "INTERSECT"
    mod.solver = "EXACT"
    mod.object = b
    bpy.ops.object.select_all(action="DESELECT")
    probe.select_set(True)
    bpy.context.view_layer.objects.active = probe
    try:
        bpy.ops.object.modifier_apply(modifier=mod.name)
        stats = topology(probe)
        volume = abs(float(stats["signed_world_volume_mm3"]))
        if volume <= VOLUME_EPS_MM3:
            classification = "NO_POSITIVE_VOLUME_INTERSECTION"
        elif volume <= CONTACT_RESIDUAL_CEILING_MM3:
            classification = "NUMERICALLY_SMALL_CONTACT_RESIDUAL"
        else:
            classification = "POSITIVE_VOLUME_INTERSECTION"
        return {
            "volume_mm3": volume,
            "classification": classification,
            "contact_residual_ceiling_mm3": CONTACT_RESIDUAL_CEILING_MM3,
            "closed_manifold": stats["closed_manifold"],
            "faces": stats["faces"],
        }
    except Exception as exc:
        return {"volume_mm3": None, "classification": "EXACT_BOOLEAN_ERROR", "error": f"{type(exc).__name__}: {exc}"}
    finally:
        bpy.data.objects.remove(probe, do_unlink=True)
        bpy.context.view_layer.update()


def make_sites() -> list[dict[str, Any]]:
    sites = []
    for platform in PLATFORMS:
        for suffix in RAIL_SUFFIXES:
            rail_name = f"{OLD_BASE_PREFIX} {platform} | {suffix}"
            old_base = bpy.data.objects.get(rail_name)
            if old_base is None or old_base.type != "MESH":
                raise RuntimeError(f"Missing PR #53 relieved base: {rail_name}")
            bbox = world_bbox_mm(old_base)
            y_min, y_max = bbox["min"][1], bbox["max"][1]
            for code in SHAFT_CODES[suffix]:
                shaft_name = f"{SHAFT_PREFIX} {platform} | {code}"
                shaft = bpy.data.objects.get(shaft_name)
                if shaft is None or shaft.type != "MESH" or shaft.parent is None:
                    raise RuntimeError(f"Missing output shaft/root: {shaft_name}")
                sb = world_bbox_mm(shaft)
                cx = (sb["min"][0] + sb["max"][0]) / 2.0
                cz = (sb["min"][2] + sb["max"][2]) / 2.0
                sign = 1 if (sb["min"][1] + sb["max"][1]) / 2.0 > 0 else -1
                inner_face = y_min if sign > 0 else y_max
                outer_face = y_max if sign > 0 else y_min
                root = shaft.parent
                gearbox = bpy.data.objects.get(f"{GEARBOX_PREFIX} {platform} | {code}")
                hub = next((o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(HUB_PREFIX) and o.parent == root), None)
                carriers = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(CARRIER_PREFIX) and o.parent == root]
                if gearbox is None or hub is None or len(carriers) != 2:
                    raise RuntimeError(f"Missing adjacent assembly envelopes for {shaft_name}")
                rings = {}
                for side in ("INBOARD", "OUTBOARD"):
                    ring_name = f"{RING_PREFIX} {platform} | {code} | {side}"
                    ring = bpy.data.objects.get(ring_name)
                    if ring is None:
                        raise RuntimeError(f"Missing paired support ring: {ring_name}")
                    rings[side] = ring
                sites.append({
                    "platform": platform, "rail_suffix": suffix, "shaft_code": code,
                    "shaft": shaft, "shaft_name": shaft_name, "wheel_root": root.name,
                    "center_x_mm": cx, "center_z_mm": cz, "outboard_sign": sign,
                    "old_base": old_base, "old_base_name": rail_name,
                    "base_bbox_mm": bbox, "inner_face_y_mm": inner_face,
                    "outer_face_y_mm": outer_face, "gearbox": gearbox,
                    "hub": hub, "carriers": carriers, "rings": rings,
                })
    if len(sites) != 8:
        raise RuntimeError(f"Expected eight shaft sites, got {len(sites)}")
    return sites


def build_annular_boss(site: dict[str, Any], side: str, target: bpy.types.Object) -> dict[str, Any]:
    sign = int(site["outboard_sign"])
    if side == "INBOARD":
        y_face = float(site["inner_face_y_mm"])
        y_center = y_face + sign * BOSS_DEPTH_MM / 2.0
        adjacent = [site["gearbox"]]
    else:
        y_face = float(site["outer_face_y_mm"])
        y_center = y_face - sign * BOSS_DEPTH_MM / 2.0
        adjacent = [site["hub"], *site["carriers"]]
    cx, cz = float(site["center_x_mm"]), float(site["center_z_mm"])
    boss_name = f"{BOSS_PREFIX} {site['platform']} | {site['shaft_code']} | {side}"
    boss = create_y_cylinder(boss_name, BOSS_OD_MM / 2.0, BOSS_DEPTH_MM, (cx, y_center, cz))
    bore = create_y_cylinder(
        f"TEMP_{site['platform']}_{site['shaft_code']}_{side}_ID{BOSS_ID_MM}",
        BOSS_ID_MM / 2.0, BOSS_DEPTH_MM + 2.0, (cx, y_center, cz),
    )
    apply_boolean(boss, bore, "DIFFERENCE")
    boss_stats = topology(boss)
    if not boss_stats["closed_manifold"] or boss_stats["connected_components"] != 1 or boss_stats["signed_world_volume_mm3"] <= 0:
        raise RuntimeError(f"Annular land topology invalid: {boss_name}: {boss_stats}")

    shaft_check = exact_intersection_volume_mm3(boss, site["shaft"])
    adjacent_checks = {o.name: exact_intersection_volume_mm3(boss, o) for o in adjacent}
    if shaft_check["classification"] != "NO_POSITIVE_VOLUME_INTERSECTION":
        raise RuntimeError(f"Saddle land intersects output shaft: {boss_name}: {shaft_check}")
    if any(c["classification"] != "NO_POSITIVE_VOLUME_INTERSECTION" for c in adjacent_checks.values()):
        raise RuntimeError(f"Saddle land collides with adjacent assembly: {boss_name}: {adjacent_checks}")

    pad_bbox = world_bbox_mm(boss)
    # The land is fully contained in the rail's Y-thickness and flush at the side face.
    rail_y = site["base_bbox_mm"]
    if pad_bbox["min"][1] < rail_y["min"][1] - 1e-3 or pad_bbox["max"][1] > rail_y["max"][1] + 1e-3:
        raise RuntimeError(f"Annular land protrudes beyond rail axial envelope: {boss_name}: {pad_bbox}")

    apply_boolean(target, boss, "UNION")
    return {
        "boss_name": boss_name, "platform": site["platform"], "shaft_code": site["shaft_code"],
        "shaft_name": site["shaft_name"], "base_name": target.name, "side": side,
        "center_x_mm": cx, "center_z_mm": cz, "face_y_mm": y_face,
        "boss_y_center_mm": y_center, "boss_bbox_mm": pad_bbox,
        "outer_diameter_mm": BOSS_OD_MM, "inner_diameter_mm": BOSS_ID_MM,
        "axial_depth_mm": BOSS_DEPTH_MM, "radial_wall_mm": (BOSS_OD_MM - BOSS_ID_MM) / 2.0,
        "radial_overhang_beyond_ring_od_mm": (BOSS_OD_MM - RING_OD_MM) / 2.0,
        "nominal_radial_clearance_to_22mm_shaft_mm": (BOSS_ID_MM - SHAFT_DIAMETER_MM) / 2.0,
        "top_overhang_beyond_source_rail_mm": max(0.0, cz + BOSS_OD_MM / 2.0 - 54.0),
        "shaft_intersection": shaft_check, "adjacent_component_intersections": adjacent_checks,
        "standalone_boss_topology_before_union": boss_stats,
        "integrated_into_rail_boolean_union": True,
    }


def main() -> None:
    input_hash_before = sha256(INPUT_SCENE)
    parent_report = load_json(INPUT_REPORT)
    if parent_report.get("candidate_scene", {}).get("sha256") != input_hash_before:
        raise RuntimeError("Input paired-support scene hash does not match its upstream report")
    if parent_report.get("source_files", {}).get("source_scene_modified"):
        raise RuntimeError("Upstream study indicates the original source scene was modified")

    bpy.ops.wm.open_mainfile(filepath=str(INPUT_SCENE))
    sites = make_sites()
    rail_records = []
    boss_records = []
    candidates = {}

    for platform in PLATFORMS:
        for suffix in RAIL_SUFFIXES:
            group = [s for s in sites if s["platform"] == platform and s["rail_suffix"] == suffix]
            if len(group) != 2:
                raise RuntimeError(f"Expected two shaft sites on {platform}/{suffix}")
            old_base = group[0]["old_base"]
            candidate = old_base.copy()
            candidate.data = old_base.data.copy()
            candidate.name = f"{NEW_BASE_PREFIX} {platform} | {suffix}"
            bpy.context.scene.collection.objects.link(candidate)
            candidates[(platform, suffix)] = candidate
            for side in ("INBOARD", "OUTBOARD"):
                for site in group:
                    boss_records.append(build_annular_boss(site, side, candidate))
            old_base.hide_set(True)
            old_base.hide_render = True
            stats = topology(candidate)
            if not stats["closed_manifold"] or stats["connected_components"] != 1 or stats["signed_world_volume_mm3"] <= 0:
                raise RuntimeError(f"Integrated saddle rail topology invalid: {candidate.name}: {stats}")
            candidate["annular_saddle_lands_integrated"] = 4
            candidate["annular_saddle_boss_od_mm"] = BOSS_OD_MM
            candidate["annular_saddle_boss_id_mm"] = BOSS_ID_MM
            candidate["annular_saddle_boss_depth_mm"] = BOSS_DEPTH_MM
            rail_records.append({
                "platform": platform, "rail_suffix": suffix,
                "source_relief_base": old_base.name, "candidate_base": candidate.name,
                "candidate_topology": stats, "boss_count": 4,
                "candidate_bbox_mm": world_bbox_mm(candidate),
            })

    # Reopen all 16 ring interfaces against the integrated rail candidates.
    ring_checks = []
    for site in sites:
        candidate = candidates[(site["platform"], site["rail_suffix"])]
        for side, ring in site["rings"].items():
            check = exact_intersection_volume_mm3(ring, candidate)
            if check["classification"] == "POSITIVE_VOLUME_INTERSECTION":
                raise RuntimeError(f"Ring envelope has a material intersection with integrated saddle rail: {ring.name}: {check}")
            coverage_area = math.pi * ((RING_OD_MM / 2.0) ** 2 - (RING_ID_MM / 2.0) ** 2)
            land_area = math.pi * ((BOSS_OD_MM / 2.0) ** 2 - (BOSS_ID_MM / 2.0) ** 2)
            supported_area = math.pi * (
                min(RING_OD_MM, BOSS_OD_MM) ** 2 / 4.0 - max(RING_ID_MM, BOSS_ID_MM) ** 2 / 4.0
            )
            coverage = supported_area / coverage_area
            ring_checks.append({
                "platform": site["platform"], "shaft_code": site["shaft_code"],
                "shaft_name": site["shaft_name"], "side": side, "ring_name": ring.name,
                "candidate_base": candidate.name, "ring_to_base_intersection": check,
                "contact_residual_accepted_below_0p05mm3": check["classification"] in ("NO_POSITIVE_VOLUME_INTERSECTION", "NUMERICALLY_SMALL_CONTACT_RESIDUAL"),
                "ring_annular_face_area_mm2": coverage_area,
                "land_annular_face_area_mm2": land_area,
                "shared_annular_support_area_mm2": supported_area,
                "projected_ring_face_support_fraction": coverage,
                "projected_ring_face_unbacked_fraction": 1.0 - coverage,
                "ring_radial_clearance_inside_boss_od_mm": (BOSS_OD_MM - RING_OD_MM) / 2.0,
                "ring_inner_diameter_matches_boss_bore_mm": abs(RING_ID_MM - BOSS_ID_MM) < 1e-9,
            })

    # Independently confirm every shaft remains clear of its integrated rail.
    shaft_checks = []
    for site in sites:
        candidate = candidates[(site["platform"], site["rail_suffix"])]
        check = exact_intersection_volume_mm3(site["shaft"], candidate)
        shaft_checks.append({"shaft": site["shaft_name"], "candidate_base": candidate.name, **check})
        if check["classification"] != "NO_POSITIVE_VOLUME_INTERSECTION":
            raise RuntimeError(f"Output shaft intersects annular saddle rail: {site['shaft_name']}: {check}")

    bpy.context.scene["annular_saddle_geometry_only"] = True
    bpy.context.scene["annular_saddle_bearing_selected"] = False
    bpy.context.scene["annular_saddle_attachment_defined"] = False
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))
    input_hash_after = sha256(INPUT_SCENE)
    if input_hash_before != input_hash_after:
        raise RuntimeError("The PR #53 input candidate scene changed during this derived build")

    report = {
        "audit": "compact_v2_mecanum_output_shaft_annular_saddle_v1",
        "date": date.today().isoformat(),
        "status": "INTEGRATED_ANNULAR_SADDLE_LANDS_GEOMETRICALLY_BUILT_ATTACHMENT_AND_FIT_VALIDATION_OPEN",
        "source_files": {
            "input_paired_support_scene": str(INPUT_SCENE.relative_to(ROOT)),
            "input_paired_support_scene_sha256_before": input_hash_before,
            "input_paired_support_scene_sha256_after": input_hash_after,
            "input_scene_unchanged": input_hash_before == input_hash_after,
            "upstream_source_scene_unchanged": parent_report.get("source_files", {}).get("source_scene_unchanged"),
            "original_source_scene_modified": False,
        },
        "inventory": {
            "output_shafts": len(sites), "integrated_saddle_rails": len(rail_records),
            "annular_lands": len(boss_records), "paired_ring_interfaces": len(ring_checks),
            "bosses_per_rail": 4,
        },
        "design_parameters": {
            "ring_envelope_outer_diameter_mm": RING_OD_MM,
            "ring_envelope_inner_diameter_mm": RING_ID_MM,
            "boss_outer_diameter_mm": BOSS_OD_MM,
            "boss_inner_diameter_mm": BOSS_ID_MM,
            "boss_axial_depth_mm": BOSS_DEPTH_MM,
            "boss_radial_wall_mm": (BOSS_OD_MM - BOSS_ID_MM) / 2.0,
            "radial_land_beyond_ring_envelope_mm": (BOSS_OD_MM - RING_OD_MM) / 2.0,
            "nominal_radial_shaft_clearance_mm": (BOSS_ID_MM - SHAFT_DIAMETER_MM) / 2.0,
            "bosses_are_integrated_into_existing_relief_rails": True,
            "bosses_extend_outside_rail_axial_faces": False,
            "bosses_extend_above_rail_top_mm": max(x["top_overhang_beyond_source_rail_mm"] for x in boss_records),
        },
        "rail_geometry": rail_records,
        "boss_geometry": boss_records,
        "ring_interface_screen": {
            "method": "annular face area overlap plus exact Blender mesh Boolean intersection between each ring envelope and integrated rail candidate",
            "support_fraction_min": min(x["projected_ring_face_support_fraction"] for x in ring_checks),
            "support_fraction_max": max(x["projected_ring_face_support_fraction"] for x in ring_checks),
            "unbacked_fraction_max": max(x["projected_ring_face_unbacked_fraction"] for x in ring_checks),
            "all_16_ring_interfaces_fully_backed_in_projection": all(x["projected_ring_face_support_fraction"] >= 1.0 - 1e-9 for x in ring_checks),
            "all_16_ring_envelopes_have_no_material_intersection_with_integrated_rail": all(x["contact_residual_accepted_below_0p05mm3"] for x in ring_checks),
            "maximum_ring_to_rail_contact_residual_mm3": max(float(x["ring_to_base_intersection"]["volume_mm3"] or 0.0) for x in ring_checks),
            "accepted_contact_residual_ceiling_mm3": CONTACT_RESIDUAL_CEILING_MM3,
            "records": ring_checks,
        },
        "shaft_clearance_screen": {
            "all_eight_shafts_clear_of_integrated_rails_by_positive_volume_boolean": all(x["classification"] == "NO_POSITIVE_VOLUME_INTERSECTION" for x in shaft_checks),
            "records": shaft_checks,
        },
        "decision": {
            "bearing_selected": False, "bearing_seat_fit_selected": False,
            "fastener_pattern_selected": False, "anchor_holes_created": False,
            "weld_or_bond_specified": False, "carrier_to_chassis_load_path_closed": False,
            "structural_fea_ready": False, "structural_release": False,
            "manufacturing_release": False, "loaded_operation": False,
            "conclusion": "The OD40/ID22.4 x 6 mm annular saddle-land concept is geometrically integrated into all four relieved rail proxies. Its projected annular backing face covers the complete OD32/ID22.4 support-ring envelope at all 16 shaft/side interfaces. Exact mesh Boolean screens find no positive-volume collision between the integrated rails and the eight Ø22 shaft meshes, and no material intersection between the 16 ring envelopes and their rail candidates (coplanar Boolean residuals are accepted only up to 0.05 mm3). This closes the previous 62% projected-face backing gap at the nominal geometry level only; the 0.2 mm radial shaft clearance, rail proxy geometry, load transfer, material, tolerances and attachment remain unqualified.",
            "next_gate": [
                "review the 0.2 mm nominal radial shaft clearance and establish a tolerance/coaxiality stack before treating the bore as manufacturable",
                "replace the rail proxy with an authoritative chassis cross-section and verify that the annular boss can be machined, cast or welded as intended",
                "define a positive axial retention strategy for the actual bearing outer race and a separate inner-race/shaft retention strategy",
                "select a real bearing/bushing and verify OD/ID/width, fit, speed, lubrication, sealing, load and life",
                "define the boss-to-rail manufacturing route and verify the local wall/ligament geometry",
                "measure wheel reactions and torque, then analyse the complete support path and correlate with physical tests",
            ],
        },
        "limitations": [
            "The source rail is still a simplified 560 x 40 x 42 mm proxy, not a verified production chassis section.",
            "The nominal boss bore is Ø22.4 around a nominal Ø22 shaft, leaving only 0.2 mm radial clearance; no tolerance stack, coaxiality, runout, thermal growth or deflection is included.",
            "The OD32/ID22.4 ring remains a rigid envelope only. No bearing races, rolling elements, bushing material, seal or lubricant are modeled.",
            "The 100% coverage is an ideal projected annular-face geometry calculation, not contact pressure, stiffness, fatigue or load capacity.",
            "Coplanar ring-to-land Boolean checks accept residual volumes <= 0.05 mm3 as numerical contact artifacts; larger positive volumes fail. Shaft and adjacent-part collision checks retain the strict 1e-4 mm3 threshold.",
            "The boss is unioned into the rail proxy, but the manufacturing route (integral, machined, cast or welded) and local process details are not selected.",
            "No fastener holes, threads, weld sizes, axial retainers, material allowables, FEA, physical test or manufacturing release are included.",
            "The complete assembly insertion path and service access are not validated.",
        ],
        "candidate_scene": {
            "path": str(OUTPUT_SCENE.relative_to(ROOT)),
            "sha256": sha256(OUTPUT_SCENE),
            "source_scene_modified": False,
        },
    }
    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    fields = [
        "platform", "shaft_code", "side", "ring_name", "candidate_base",
        "boss_outer_diameter_mm", "boss_inner_diameter_mm", "boss_axial_depth_mm",
        "nominal_radial_shaft_clearance_mm", "radial_land_beyond_ring_envelope_mm",
        "ring_annular_face_area_mm2", "shared_annular_support_area_mm2",
        "projected_ring_face_support_fraction", "projected_ring_face_unbacked_fraction",
        "ring_boolean_classification",
    ]
    rows = []
    for row in ring_checks:
        rows.append({
            "platform": row["platform"], "shaft_code": row["shaft_code"], "side": row["side"],
            "ring_name": row["ring_name"], "candidate_base": row["candidate_base"],
            "boss_outer_diameter_mm": BOSS_OD_MM, "boss_inner_diameter_mm": BOSS_ID_MM,
            "boss_axial_depth_mm": BOSS_DEPTH_MM,
            "nominal_radial_shaft_clearance_mm": (BOSS_ID_MM - SHAFT_DIAMETER_MM) / 2.0,
            "radial_land_beyond_ring_envelope_mm": (BOSS_OD_MM - RING_OD_MM) / 2.0,
            "ring_annular_face_area_mm2": row["ring_annular_face_area_mm2"],
            "shared_annular_support_area_mm2": row["shared_annular_support_area_mm2"],
            "projected_ring_face_support_fraction": row["projected_ring_face_support_fraction"],
            "projected_ring_face_unbacked_fraction": row["projected_ring_face_unbacked_fraction"],
            "ring_boolean_classification": row["ring_to_base_intersection"]["classification"],
        })
    with OUT_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({
        "status": report["status"], "rails": len(rail_records), "bosses": len(boss_records),
        "ring_interfaces": len(ring_checks), "support_fraction_min": report["ring_interface_screen"]["support_fraction_min"],
        "shaft_checks_clear": report["shaft_clearance_screen"]["all_eight_shafts_clear_of_integrated_rails_by_positive_volume_boolean"],
        "scene_sha256": report["candidate_scene"]["sha256"], "json": str(OUT_JSON), "csv": str(OUT_CSV),
    }, indent=2))


if __name__ == "__main__":
    main()
