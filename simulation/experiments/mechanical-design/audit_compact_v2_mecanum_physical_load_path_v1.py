#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reconstruct the current Mecanum wheel load path and identify unclosed physical interfaces."""
from __future__ import annotations
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
LOAD_REPORT = ROOT / "simulation/results/compact_v2_mecanum_captive_nut_torque_only_fastener_group_screen_v1.json"
PIN_SUPPORT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_roller_support_architectures_v1.json"
D2_DEMAND_REPORT = ROOT / "simulation/results/compact_v2_mecanum_d2_integral_shear_key_structural_demand_v1.json"
OLD_CONTACT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_contact_geometry_v1.json"
OVERLAP_SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_compact_v2_mecanum_monoblock_sideplate_projected_overlap_v1.py"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_physical_load_path_v1.json"

PREFIX = {
    "roller": "MECANUM_ROLLER |",
    "pin": "MECANUM_ROLLER_AXLE_PIN |",
    "cartridge": "MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE |",
    "standoff": "MECANUM_INBOARD_AXIAL_STANDOFF_INTEGRATED |",
    "monoblock": "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |",
    "plate": "MECANUM_SIDE_PLATE |",
    "fastener": "MECANUM_OUTBOARD_DRIVE_FASTENER |",
    "nut": "MECANUM_OUTBOARD_DRIVE_CAPTIVE_NUT |",
    "hub": "WHEEL_HUB_RING |",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def name_identity(obj):
    parts = [part.strip() for part in obj.name.split("|")]
    if len(parts) < 4:
        raise RuntimeError(f"Unexpected object identity: {obj.name}")
    return parts[1], parts[2], parts[3]


def wheel_identity(obj):
    parts = [part.strip() for part in obj.name.split("|")]
    if len(parts) < 3:
        raise RuntimeError(f"Unexpected wheel identity: {obj.name}")
    return parts[1], parts[2]


def prop(obj, key, default=None):
    try:
        return obj[key]
    except (KeyError, TypeError):
        return default


def radial_bounds(obj, centre):
    values = []
    for vertex in obj.data.vertices:
        point = obj.matrix_world @ vertex.co
        values.append(math.hypot((point.x - centre.x) * 1000.0, (point.z - centre.z) * 1000.0))
    if not values:
        return None
    return {"minimum_mm": min(values), "maximum_mm": max(values)}


def find_overlap_on_current_scene():
    """Reuse the proven triangle clipper, selecting the true base face below the tongue tip."""
    spec = importlib.util.spec_from_file_location("mecanum_overlap_current", OVERLAP_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load the existing projected-overlap audit module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    monoblocks = [obj for obj in meshes if obj.name.startswith(module.MONOBLOCK_PREFIX)]
    plates = [obj for obj in meshes if obj.name.startswith(module.PLATE_PREFIX)]
    plate_by_key = {module.identity(obj): obj for obj in plates}
    rows = []
    for monoblock in sorted(monoblocks, key=lambda obj: obj.name):
        key = module.identity(monoblock)
        plate = plate_by_key.get(key)
        if plate is None:
            raise RuntimeError(f"No matching side plate for {monoblock.name}")
        side = key[2]
        plate_y = [float(v.co.y) * 1000.0 for v in plate.data.vertices]
        plate_plane = min(plate_y) if side == "LEFT" else max(plate_y)
        # The male tongue projects 1 mm beyond the base face. The original
        # audit chose the extreme monoblock Y coordinate (the tongue tip),
        # not the base mating face. Select the planar base face coincident
        # with the side-plate inner face instead.
        candidate_planes = []
        for polygon in monoblock.data.polygons:
            ys = [float(monoblock.data.vertices[index].co.y) * 1000.0 for index in polygon.vertices]
            if max(ys) - min(ys) <= module.PLANE_TOLERANCE_MM:
                candidate_planes.append(sum(ys) / len(ys))
        if not candidate_planes:
            raise RuntimeError(f"No planar base face found on {monoblock.name}")
        mono_plane = min(candidate_planes, key=lambda y: abs(y - plate_plane))
        deviation = abs(mono_plane - plate_plane)
        if deviation > module.PLANE_TOLERANCE_MM:
            raise RuntimeError(f"No coplanar base mating face for {monoblock.name}: {deviation} mm")
        plane = 0.5 * (mono_plane + plate_plane)
        mono_triangles = module.planar_triangles(monoblock, plane)
        plate_triangles = module.planar_triangles(plate, plane)
        area, candidate_pairs, intersections, coverage = module.overlap_area(mono_triangles, plate_triangles)
        mono_area = sum(row["area"] for row in mono_triangles)
        if not mono_triangles or not plate_triangles or area <= 0:
            raise RuntimeError(f"No positive projected overlap for {monoblock.name}")
        rows.append({
            "interface": list(key),
            "contact_plane_deviation_mm": deviation,
            "monoblock_planar_area_mm2": mono_area,
            "side_plate_planar_area_mm2": sum(row["area"] for row in plate_triangles),
            "projected_overlap_area_mm2": area,
            "overlap_fraction_of_monoblock_face": area / mono_area,
            "unbacked_monoblock_area_mm2": coverage["unbacked_area_mm2"],
            "fully_unbacked_monoblock_triangles": coverage["unbacked_triangles"],
            "partially_backed_monoblock_triangles": coverage["partially_backed_triangles"],
            "candidate_triangle_pairs": candidate_pairs,
            "positive_triangle_intersections": intersections,
        })
    overlap_values = [row["projected_overlap_area_mm2"] for row in rows]
    return {
        "status": "CURRENT_V3_BASE_FACE_PROJECTED_OVERLAP_PASS_GEOMETRY_ONLY",
        "method": "Existing local-XZ triangle tessellation and convex triangle clipping; corrected to use the actual monoblock base face coplanar with the side-plate inner face, not the 1.0 mm protruding key-tip plane.",
        "counts": {"monoblocks": len(monoblocks), "side_plates": len(plates), "paired_interfaces": len(rows)},
        "summary": {
            "maximum_contact_plane_deviation_mm": max(row["contact_plane_deviation_mm"] for row in rows),
            "minimum_projected_overlap_area_mm2": min(overlap_values),
            "maximum_projected_overlap_area_mm2": max(overlap_values),
            "mean_projected_overlap_area_mm2": sum(overlap_values) / len(overlap_values),
            "minimum_overlap_fraction_of_monoblock_face": min(row["overlap_fraction_of_monoblock_face"] for row in rows),
            "maximum_overlap_fraction_of_monoblock_face": max(row["overlap_fraction_of_monoblock_face"] for row in rows),
            "minimum_unbacked_monoblock_area_mm2": min(row["unbacked_monoblock_area_mm2"] for row in rows),
            "maximum_unbacked_monoblock_area_mm2": max(row["unbacked_monoblock_area_mm2"] for row in rows),
            "total_fully_unbacked_triangles": sum(row["fully_unbacked_monoblock_triangles"] for row in rows),
            "total_partially_backed_triangles": sum(row["partially_backed_monoblock_triangles"] for row in rows),
        },
        "interfaces": rows,
    }


def main() -> None:
    scene_hash_before = sha256(SCENE)
    load = load_json(LOAD_REPORT)
    support = load_json(PIN_SUPPORT_REPORT)
    d2 = load_json(D2_DEMAND_REPORT)
    old_contact = load_json(OLD_CONTACT_REPORT)

    overlap = find_overlap_on_current_scene()
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    objects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    indexed = {label: [obj for obj in objects if obj.name.startswith(prefix)] for label, prefix in PREFIX.items()}
    expected_counts = {"roller": 72, "pin": 72, "cartridge": 144, "standoff": 144,
                       "monoblock": 16, "plate": 16, "fastener": 144, "nut": 144, "hub": 8}
    for label, expected in expected_counts.items():
        if len(indexed[label]) != expected:
            raise RuntimeError(f"Expected {expected} {label} objects, found {len(indexed[label])}")

    roots = {obj.parent.name: obj.parent for label in ("roller", "pin", "cartridge", "standoff", "monoblock", "plate") for obj in indexed[label] if obj.parent}
    if len(roots) != 8:
        raise RuntimeError(f"Expected eight wheel transform roots, found {len(roots)}")
    wheel_centres = {}
    for obj in indexed["roller"]:
        wheel_centres[wheel_identity(obj)] = obj.parent.matrix_world.translation
    if len(wheel_centres) != 8:
        raise RuntimeError(f"Expected eight named wheel groups, found {len(wheel_centres)}")
    wheel_rows = []
    for identity, centre in sorted(wheel_centres.items()):
        robot_end, wheel_position = identity
        group = {}
        for label in ("roller", "pin", "cartridge", "standoff", "monoblock", "plate"):
            group[label] = [obj for obj in indexed[label] if wheel_identity(obj) == identity]
        if [len(group[k]) for k in group] != [9, 9, 18, 18, 2, 2]:
            raise RuntimeError(f"Unexpected per-wheel object counts for {identity}: {[len(group[k]) for k in group]}")
        radial = {label: [radial_bounds(obj, centre) for obj in group[label]] for label in ("roller", "plate", "monoblock")}
        wheel_rows.append({
            "robot_end": robot_end,
            "wheel_position": wheel_position,
            "object_counts": {label: len(value) for label, value in group.items()},
            "roller_tread_radial_max_mm": max(item["maximum_mm"] for item in radial["roller"]),
            "side_plate_radial_max_mm": max(item["maximum_mm"] for item in radial["plate"]),
            "monoblock_radial_max_mm": max(item["maximum_mm"] for item in radial["monoblock"]),
            "roller_to_plate_radial_clearance_mm": max(item["maximum_mm"] for item in radial["roller"]) - max(item["maximum_mm"] for item in radial["plate"]),
            "roller_to_monoblock_radial_clearance_mm": max(item["maximum_mm"] for item in radial["roller"]) - max(item["maximum_mm"] for item in radial["monoblock"]),
        })

    representative_pin = indexed["pin"][0]
    representative_roller = indexed["roller"][0]
    representative_cartridge = indexed["cartridge"][0]
    representative_standoff = indexed["standoff"][0]
    representative_plate = indexed["plate"][0]
    representative_monoblock = indexed["monoblock"][0]
    representative_hub = indexed["hub"][0]
    support_geo = support["preferred_candidate"]
    span_mm = float(support_geo["support_span_mm"])
    load_span_mm = float(support["wheel_geometry"]["roller_axis_length_mm"])
    pin_d_mm = float(prop(representative_pin, "pin_diameter_mm"))
    pin_length_mm = float(prop(representative_pin, "pin_length_mm"))
    roller_bore_mm = float(prop(representative_roller, "through_bore_diameter_mm"))
    cartridge_id_mm = float(prop(representative_cartridge, "bore_diameter_mm"))
    cartridge_od_mm = float(prop(representative_cartridge, "outer_diameter_mm"))
    cartridge_width_mm = float(prop(representative_cartridge, "axial_width_mm"))
    pin_support_span_mm = float(prop(representative_pin, "bearing_support_span_mm"))
    pin_station_mm = float(prop(representative_cartridge, "support_station_absolute_mm"))
    roller_end_gap_mm = float(prop(representative_cartridge, "inner_face_clearance_to_roller_end_mm"))
    standoff_wall_mm = float(prop(representative_standoff, "minimum_radial_wall_at_clipped_end_mm"))
    standoff_axial_mm = float(prop(representative_standoff, "axial_length_mm"))
    standoff_od_cartridge_mm = float(prop(representative_standoff, "outer_diameter_at_cartridge_mm"))
    standoff_od_plate_mm = float(prop(representative_standoff, "outer_diameter_at_sideplate_mm"))
    standoff_plate_touch = bool(prop(representative_standoff, "nominal_end_contact_is_sideplate_inner_face", False))
    plate_t_mm = float(prop(representative_plate, "plate_thickness_mm"))
    plate_ligament_mm = float(prop(representative_plate, "minimum_hole_to_outer_edge_ligament_mm"))
    monoblock_keys = int(prop(representative_monoblock, "positive_shear_key_candidate_count"))
    key_pitch_radius_mm = float(prop(representative_monoblock, "positive_shear_key_pitch_radius_mm"))
    key_radial_mm = float(prop(representative_monoblock, "positive_shear_key_radial_length_mm"))
    key_tangential_mm = float(prop(representative_monoblock, "positive_shear_key_tangential_width_mm"))
    key_projection_mm = float(prop(representative_monoblock, "positive_shear_key_projection_mm"))
    key_root_radius_mm = float(prop(representative_monoblock, "positive_shear_key_root_fillet_radius_mm"))
    fasteners_per_interface = int(prop(representative_monoblock, "clearance_hole_count_added"))

    front_load = float(load["vehicle_load_context"]["front_platform_wheel_normal_load_n"])
    rear_load = float(load["vehicle_load_context"]["rear_platform_wheel_normal_load_n"])
    wheel_loads = {"front": front_load, "rear": rear_load}
    reaction_cases = []
    for platform, wheel_load in wheel_loads.items():
        for rollers_sharing in (1, 2, 4):
            roller_load = wheel_load / rollers_sharing
            for dynamic_factor in (1.0, 1.5, 2.0):
                applied_roller_load = roller_load * dynamic_factor
                bearing_reaction = applied_roller_load / 2.0
                moment_uniform = applied_roller_load * (2.0 * span_mm - load_span_mm) / 8.0
                moment_point = applied_roller_load * span_mm / 4.0
                stress_uniform = 32.0 * moment_uniform / (math.pi * pin_d_mm ** 3)
                stress_point = 32.0 * moment_point / (math.pi * pin_d_mm ** 3)
                reaction_cases.append({
                    "platform": platform,
                    "wheel_normal_load_basis_n": wheel_load,
                    "assumed_simultaneously_load_sharing_rollers": rollers_sharing,
                    "dynamic_sensitivity_multiplier": dynamic_factor,
                    "load_per_roller_n": applied_roller_load,
                    "symmetric_reaction_per_inboard_cartridge_n": bearing_reaction,
                    "pin_max_bending_moment_uniform_load_nmm": moment_uniform,
                    "pin_nominal_bending_stress_uniform_load_mpa": stress_uniform,
                    "pin_max_bending_moment_central_point_bound_nmm": moment_point,
                    "pin_nominal_bending_stress_central_point_bound_mpa": stress_point,
                    "interpretation": "Static simply-supported beam sensitivity using a centred uniform load over roller axial length or a concentrated central point-load bound. Roller sharing and dynamic multiplier are assumptions, not measured loads.",
                })

    all_relevant = [obj for label in indexed for obj in indexed[label]]
    physical_flags = {label: all(prop(obj, "physical_component", False) is True for obj in rows)
                      for label, rows in indexed.items()}
    cartridge_selected = all(prop(obj, "bearing_selected", False) is True for obj in indexed["cartridge"])
    pin_retention_selected = all(prop(obj, "axial_retention_defined", False) is True for obj in indexed["pin"])
    scene_hash_after = sha256(SCENE)
    if scene_hash_before != scene_hash_after:
        raise RuntimeError("The source Blender scene changed during this read-only audit")

    old_flange_radius = float(old_contact["side_plate_outer_radius_mm"])
    old_tread_radius = float(old_contact["roller_tread_envelope_radius_mm"])
    current_plate_radii = [row["side_plate_radial_max_mm"] for row in wheel_rows]
    current_tread_radii = [row["roller_tread_radial_max_mm"] for row in wheel_rows]
    current_monoblock_radii = [row["monoblock_radial_max_mm"] for row in wheel_rows]
    current_plate_radius = sum(current_plate_radii) / len(current_plate_radii)
    current_tread_radius = sum(current_tread_radii) / len(current_tread_radii)
    current_monoblock_radius = sum(current_monoblock_radii) / len(current_monoblock_radii)

    report = {
        "audit": "compact_v2_mecanum_physical_load_path_v1",
        "status": "MECANUM_WHEEL_LOAD_PATH_RECONSTRUCTED_WITH_OPEN_INTERFACES_NOT_STRUCTURAL",
        "date": "2026-12-28",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "source_scene_sha256_before": scene_hash_before,
        "source_scene_sha256_after": scene_hash_after,
        "source_scene_unchanged": scene_hash_before == scene_hash_after,
        "source_reports": {
            "nominal_wheel_load_and_torque": str(LOAD_REPORT.relative_to(ROOT)),
            "inboard_pin_support_scenario": str(PIN_SUPPORT_REPORT.relative_to(ROOT)),
            "D2_key_torque_demand": str(D2_DEMAND_REPORT.relative_to(ROOT)),
            "legacy_wheel_contact_geometry_comparison": str(OLD_CONTACT_REPORT.relative_to(ROOT)),
            "current_scene_sideplate_monoblock_overlap": "computed in this audit with the existing planar triangle overlap algorithm corrected to identify the actual base mating face beneath the 1 mm projecting key tongue",
        },
        "object_inventory": {
            **{label: len(rows) for label, rows in indexed.items()},
            "wheel_transform_roots": len(roots),
            "all_relevant_meshes_flagged_as_physical_components": physical_flags,
            "physical_component_false_counts": {label: sum(prop(obj, "physical_component", None) is False for obj in rows) for label, rows in indexed.items()},
            "cartridges_bearing_selected_count": sum(prop(obj, "bearing_selected", False) is True for obj in indexed["cartridge"]),
            "pins_axial_retention_defined_count": sum(prop(obj, "axial_retention_defined", False) is True for obj in indexed["pin"]),
            "hub_ring_reference_objects": len(indexed["hub"]),
            "hub_ring_reference_objects_preserved_hidden": sum(bool(prop(obj, "preserved_hidden_reference", False)) for obj in indexed["hub"]),
            "all_relevant_objects_share_transform_parenting_only": all(obj.parent is not None for obj in all_relevant),
            "parenting_is_physical_joint_evidence": False,
        },
        "current_scene_geometry": {
            "per_wheel_radial_envelopes": wheel_rows,
            "mean_side_plate_outer_radial_extent_mm": current_plate_radius,
            "mean_roller_tread_outer_radial_extent_mm": current_tread_radius,
            "mean_external_spider_monoblock_outer_radial_extent_mm": current_monoblock_radius,
            "minimum_roller_to_side_plate_radial_clearance_mm": min(row["roller_to_plate_radial_clearance_mm"] for row in wheel_rows),
            "minimum_roller_to_monoblock_radial_clearance_mm": min(row["roller_to_monoblock_radial_clearance_mm"] for row in wheel_rows),
            "nominal_kinematic_radius_mm": 44.2,
            "actual_scene_tread_extent_minus_nominal_kinematic_radius_mm": current_tread_radius - 44.2,
            "legacy_contact_report_side_plate_outer_radius_mm": old_flange_radius,
            "legacy_contact_report_tread_radius_mm": old_tread_radius,
            "legacy_report_flange_protrusion_mm": old_flange_radius - old_tread_radius,
            "current_scene_vs_legacy_report_status": "GEOMETRY_VERSION_MISMATCH_REQUIRES_MODEL_AND_SCENE_RECONCILIATION" if abs(old_flange_radius-current_plate_radius)>1.0 else "CONSISTENT",
            "interpretation": "Current root-fillet v3 assembly vertex extents are measured directly. The older shared contact-geometry report describes a different 94 mm side-plate envelope; it must not be reused as a current-v3 geometry assertion. Current-v3 radial packaging is compatible in nominal mesh extents only; no floor contact patch or tolerance/deformation clearance is validated.",
        },
        "roller_pin_and_support_geometry": {
            "rollers_per_wheel": 9,
            "roller_axis_angle_deg": 45.0,
            "roller_axis_length_mm": float(prop(representative_roller, "roller_axis_length_mm")),
            "roller_bore_diameter_mm": roller_bore_mm,
            "pin_diameter_mm": pin_d_mm,
            "pin_length_mm": pin_length_mm,
            "pin_to_roller_bore_diametral_clearance_mm": roller_bore_mm - pin_d_mm,
            "cartridges_per_roller": 2,
            "cartridge_count_per_wheel": 18,
            "cartridge_outer_diameter_mm": cartridge_od_mm,
            "cartridge_bore_diameter_mm": cartridge_id_mm,
            "cartridge_axial_width_mm": cartridge_width_mm,
            "cartridge_bore_to_pin_diametral_clearance_mm": cartridge_id_mm - pin_d_mm,
            "bearing_support_span_mm": pin_support_span_mm,
            "bearing_support_station_from_roller_midplane_mm": pin_station_mm,
            "roller_end_to_cartridge_inner_face_gap_mm": roller_end_gap_mm,
            "pin_length_excess_over_support_span_mm": pin_length_mm - pin_support_span_mm,
            "pin_nominal_end_overhang_beyond_support_centres_mm": (pin_length_mm - pin_support_span_mm) / 2.0,
            "bearing_is_selected": False,
            "cartridge_is_a_solid_envelope_not_a_rolling_element_bearing_model": True,
            "pin_axial_retention_defined": False,
            "interpretation": "The roller bore and cartridge bore are simple clearance envelopes around the pin. No inner/outer race, rolling elements, bushing, lubricant, seal, fit, preload or axial retention hardware is identified in the current object metadata.",
        },
        "hub_and_drive_interface_geometry": {
            "separate_wheel_hub_ring_reference_count": len(indexed["hub"]),
            "hub_ring_outer_diameter_mm": float(prop(representative_hub, "outer_diameter_mm")),
            "hub_ring_bore_diameter_mm": float(prop(representative_hub, "bore_diameter_mm")),
            "hub_ring_axial_width_mm": float(prop(representative_hub, "axial_width_mm")),
            "nominal_shaft_diameter_implied_by_clearance_mm": float(prop(representative_hub, "bore_diameter_mm")) - float(prop(representative_hub, "bore_clearance_to_shaft_diametral_mm")),
            "scenario_diametral_clearance_to_shaft_mm": float(prop(representative_hub, "bore_clearance_to_shaft_diametral_mm")),
            "hub_to_shaft_torque_transfer_defined": bool(prop(representative_hub, "hub_to_shaft_torque_transfer_defined", False)),
            "hub_to_wheel_retention_defined": bool(prop(representative_hub, "hub_to_wheel_retention_defined", False)),
            "monoblock_annular_hub_region_inner_radius_mm": float(prop(representative_monoblock, "inner_radius_mm")),
            "monoblock_annular_hub_region_outer_radius_mm": float(prop(representative_monoblock, "outer_radius_mm")),
            "monoblock_annular_hub_region_is_a_shaft_coupling": False,
            "interpretation": "The WHEEL_HUB_RING is a preserved hidden packaging reference. Its nominal 0.2 mm diametral clearance around a Ø22 mm shaft does not transmit torque or provide axial retention. The fused spider hub annulus has an envelope but no selected key, spline, clamp, bolt, interference fit or shaft connection.",
        },
        "inboard_standoff_geometry": {
            "outer_diameter_at_cartridge_mm": standoff_od_cartridge_mm,
            "outer_diameter_at_sideplate_mm": standoff_od_plate_mm,
            "through_bore_diameter_mm": float(prop(representative_standoff, "through_bore_diameter_mm")),
            "axial_length_mm": standoff_axial_mm,
            "minimum_radial_wall_at_clipped_end_mm": standoff_wall_mm,
            "nominal_end_contact_is_sideplate_inner_face": standoff_plate_touch,
            "carrier_load_path_validated": False,
            "interpretation": "The tapered standoff envelope terminates at the inner side-plate face in the nominal mesh. Its minimum clipped-end wall is very thin and the contact is not an engineered attachment or a verified bearing-seat load path.",
        },
        "sideplate_monoblock_interface": {
            "current_scene_projected_overlap": overlap["summary"],
            "current_scene_overlap_status": overlap["status"],
            "overlap_method": overlap["method"],
            "sideplate_thickness_mm": plate_t_mm,
            "minimum_hole_to_outer_edge_ligament_mm": plate_ligament_mm,
            "positive_shear_keys_per_interface": monoblock_keys,
            "key_pitch_radius_mm": key_pitch_radius_mm,
            "saved_scene_key_radial_length_mm": key_radial_mm,
            "saved_scene_key_tangential_width_mm": key_tangential_mm,
            "saved_scene_key_projection_mm": key_projection_mm,
            "saved_scene_key_root_fillet_radius_mm": key_root_radius_mm,
            "fastener_envelopes_per_interface": fasteners_per_interface,
            "nominal_key_to_mortise_side_clearance_per_side_mm": 0.15,
            "D2_in_memory_geometry_radial_tangential_dimensions_mm": [5.15, 3.15],
            "D2_in_memory_geometry_is_saved_to_current_scene": False,
            "M3_preload_or_tightening_torque_defined": False,
            "key_load_sharing_validated": False,
            "interpretation": "The current saved v3 scene contains the original 5 x 3 x 1 mm filleted key feature and 5.3 x 3.3 mm mortise. The zero-clearance D2 geometry analysed in the recent sensitivity reports exists only as transformed in-memory coupons and has not replaced the saved scene. The key/mortise pair is a positive anti-rotation geometry after clearance take-up, but the number of engaged keys and capacity are unresolved.",
        },
        "wheel_normal_load_basis": {
            "source": str(LOAD_REPORT.relative_to(ROOT)),
            "vehicle_mass_kg": float(load["vehicle_load_context"]["vehicle_mass_kg"]),
            "front_share_assumption": float(load["vehicle_load_context"]["front_static_share_assumption"]),
            "cg_height_assumption_m": float(load["vehicle_load_context"]["cg_height_m_assumption"]),
            "front_mecanum_wheel_normal_load_n": front_load,
            "rear_mecanum_wheel_normal_load_n": rear_load,
            "measured_physical_wheel_reaction": False,
            "roller_load_sharing_known": False,
            "dynamic_load_factors_are_sensitivity_only": True,
        },
        "idealized_bearing_and_pin_reaction_sensitivities": {
            "equations": {
                "roller_load": "wheel normal load / assumed simultaneously load-sharing roller count x dynamic sensitivity multiplier",
                "symmetric_end_reaction": "roller load / 2",
                "uniform_distributed_load_bending_moment": "F_roll * (2 * support_span - roller_load_span) / 8",
                "central_point_load_bound_bending_moment": "F_roll * support_span / 4",
                "circular_pin_bending_stress": "32 * M / (pi * pin_diameter^3)",
            },
            "support_span_mm": span_mm,
            "roller_load_span_mm": load_span_mm,
            "pin_diameter_mm": pin_d_mm,
            "cases": reaction_cases,
            "key_observation": "The current Ø7.8885 mm pin is exactly at approximately 150 MPa nominal bending for the front single-roller, uniform-load, 1.0x case by construction. The point-load bound for the same case is approximately 275.8 MPa; at 2.0x it is approximately 551.6 MPa. Neither case is a qualified design load or a material capacity check.",
            "bearing_reaction_status": "REACTION_SENSITIVITY_ONLY_NOT_A_BEARING_RATING_OR_LIFE_CALCULATION",
        },
        "physical_load_path_segments": [
            {"order": 1, "segment": "floor / vehicle support surface -> roller tread", "status": "GEOMETRY_RECONCILED_CURRENT_SCENE_CONTACT_NOT_VALIDATED", "transfer": "Normal and tangential roller contact resultants", "evidence": "Current scene roller vertices and side-plate radial extents; provisional wheel reactions from the synthetic support model", "open_items": ["physical floor contact patch and friction", "roller load share", "deformation, runout, tread compliance and tolerances", "reconcile wheel radius in the mobility model to current CAD mesh envelope"]},
            {"order": 2, "segment": "roller barrel / bore -> axle pin", "status": "CLEARANCE_JOURNAL_ENVELOPE_ONLY", "transfer": "Roller contact force into the Ø7.8885 mm pin through a Ø8.0885 mm bore", "evidence": "Current roller and pin metadata; 0.200 mm diametral clearance", "open_items": ["no roller bearing or bushing selected", "journal pressure, lubrication, wear, temperature and surface finish", "roller shell local stress and contact deformation"]},
            {"order": 3, "segment": "axle pin -> two inboard support cartridges", "status": "SUPPORT_LOCATIONS_DEFINED_BEARING_NOT_SELECTED", "transfer": "Two nominally symmetric end reactions at ±14.2466 mm from roller midplane", "evidence": "72 pin proxies and 144 cartridge envelopes; 28.493 mm span", "open_items": ["cartridges are Ø12 x 2 mm proxy envelopes, not selected bearings", "no races, rolling elements, bushing, fit, preload, lubricant or seals", "bearing static/dynamic ratings and life", "pin axial retention and axial load reaction"]},
            {"order": 4, "segment": "support cartridge -> tapered axial standoff", "status": "NOMINAL_ENVELOPE_ADJACENCY_ONLY", "transfer": "Radial cartridge reaction into tapered support sleeve", "evidence": "144 cartridge and 144 standoff envelope objects; 0.25 mm roller-end gap", "open_items": ["bearing outer-race seat and retention not designed", "standoff-to-cartridge joint or interference fit not specified", "minimum clipped-end radial wall only 0.288 mm"]},
            {"order": 5, "segment": "tapered standoff -> side plate", "status": "NOMINAL_END_CONTACT_ONLY", "transfer": "Standoff reaction into 3 mm side plate at inner face", "evidence": "Standoff property identifies nominal end contact with side-plate inner face", "open_items": ["no weld, fastener, integral solid or positive seat specification", "local plate bending, bearing, tear-out and fatigue", "edge stiffness and local ligament"]},
            {"order": 6, "segment": "side plate -> external-spider monoblock", "status": "POSITIVE_KEY_GEOMETRY_PLUS_FASTENER_ENVELOPES_NOT_RATED", "transfer": "Wheel torque and in-plane shear via nine keys after backlash take-up; M3 fasteners retain/clamp the stack in the concept", "evidence": "Current-scene projected overlap recomputed in this audit; nine integral keys and nine M3 fastener/nut envelopes per interface", "open_items": ["key clearance and real engagement sequence", "M3 grade, preload, tightening, friction and fatigue", "key flank/root, mortise floor, plate ligament and monoblock stresses", "no proof that both wheel-side interfaces share torque equally"]},
            {"order": 7, "segment": "external-spider monoblock -> wheel hub / drive shaft", "status": "TORQUE_TRANSFER_COUPLING_UNDEFINED", "transfer": "Transfer the wheel-frame torque between the spider hub ring and motor/reducer shaft", "evidence": "Monoblock contains an annular spider hub region; separate WHEEL_HUB_RING proxy is Ø38 mm OD / Ø22.2 mm bore", "open_items": ["separate WHEEL_HUB_RING is a hidden reference object with 0.2 mm diametral clearance scenario around an implied Ø22 mm shaft", "no spline, key, cross-bolt, clamp hub, press fit or interference fit specified", "hub-to-shaft torque transfer explicitly undefined in object metadata", "hub axial retention explicitly undefined", "no motor/reducer bearing boundary or shaft support model"]},
            {"order": 8, "segment": "wheel assembly -> robot chassis / lift carriage", "status": "CHASSIS_INTERFACE_OUTSIDE_CURRENT_WHEEL_LOAD_PATH", "transfer": "Transmit wheel normal, longitudinal and lateral resultants into the platform frame", "evidence": "No physically defined hub bearing / motor mount / chassis joint appears in the current Mecanum wheel scene inventory", "open_items": ["bearing support spacing and preload", "motor mount and gearbox reaction path", "wheel frame to chassis fastener geometry", "combined vehicle support, traction and impact load cases"]},
        ],
        "separate_retention_and_torque_gates": {
            "roller_pin_axial_retention_defined": False,
            "bearing_cartridge_axial_retention_defined": False,
            "spider_hub_to_shaft_torque_transfer_defined": False,
            "spider_hub_to_shaft_axial_retention_defined": False,
            "sideplate_to_monoblock_positive_key_geometry_present": True,
            "sideplate_to_monoblock_fastener_preload_defined": False,
        },
        "conflicts_and_version_alignment": [
            {"topic": "side-plate radial envelope", "older_report": {"path": str(OLD_CONTACT_REPORT.relative_to(ROOT)), "side_plate_outer_radius_mm": old_flange_radius, "roller_tread_envelope_radius_mm": old_tread_radius}, "current_scene": {"mean_side_plate_outer_radius_mm": current_plate_radius, "mean_roller_outer_radius_mm": current_tread_radius}, "status": "OLDER_94MM_FLANGE_REPORT_DOES_NOT_DESCRIBE_CURRENT_87P4MM_V3_SIDE_PLATE_GEOMETRY"},
            {"topic": "D2 zero-clearance key variant", "older_report": str(D2_DEMAND_REPORT.relative_to(ROOT)), "current_scene": {"saved_key_radial_length_mm": key_radial_mm, "saved_key_tangential_width_mm": key_tangential_mm, "saved_key_projection_mm": key_projection_mm}, "status": "D2_IS_AN_IN_MEMORY_SENSITIVITY_COUPON_NOT_THE_SAVED_V3_ASSEMBLY"},
            {"topic": "wheel rolling radius", "mobility_scenario_radius_mm": 44.2, "current_scene_measured_tread_outer_extent_mm": current_tread_radius, "status": "0.063MM_RADIAL_DIFFERENCE_TO_RECONCILE_IN_THE_SHARED_MOBILITY_GEOMETRY"},
        ],
        "required_inputs_before_a_structural_fea": [
            "Freeze the exact current roller/side-plate/monoblock CAD revision and reconcile it with shared mobility geometry constants.",
            "Define the motor shaft to spider/hub coupling, including torque transfer, axial retention and bearing boundaries.",
            "Select actual roller support bearings or bushings and define their races, fits, lubrication, sealing and axial retention.",
            "Specify a physical attachment or one-piece integration from each cartridge/standoff into the side plate/carrier.",
            "Define the complete vehicle-to-wheel load envelope: measured corner reactions, resolved Mecanum roller contact forces, torque ceiling, lateral/radial components and impact spectrum.",
            "Determine roller contact sharing and the pin load distribution, then obtain actual support reactions for each bearing.",
            "Select material/process certificates for pin, roller, cartridge, standoff, side plate, monoblock and fasteners.",
            "Define design life, cycles, reversals, lubrication and environment for bearing-life and fatigue analysis.",
        ],
        "limitations": [
            "The assembly is a geometry/packaging study; all relevant meshes are flagged physical_component=False.",
            "Blender parent relationships are transform hierarchy, not physical joints or load-transfer definitions.",
            "Wheel normal loads originate from an unmeasured, synthetic vehicle support scenario and are divided by assumed roller counts only for sensitivity.",
            "The inboard cartridge and standoff envelopes are not bearing or joint selections.",
            "The pin reaction and stress calculations are elementary beam sensitivities; the concentrated point-load bound is not a measured contact distribution.",
            "No material, stress concentration, pressure contact, wear, fatigue, bearing life, FEA, physical proof test, structural release or manufacturing release is established.",
        ],
        "authorizations": {
            "current_scene_radial_envelopes_measured": True,
            "current_scene_sideplate_monoblock_overlap_recomputed": True,
            "idealized_pin_and_bearing_reaction_sensitivity_calculated": True,
            "physical_load_path_fully_closed": False,
            "bearings_selected": False,
            "pin_axial_retention_defined": False,
            "hub_to_shaft_torque_coupling_defined": False,
            "material_allowables_selected": False,
            "structural_fea_ready": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
    }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("LOAD_PATH_AUDIT", json.dumps({
        "status": report["status"],
        "objects": report["object_inventory"],
        "current_radial_clearances_mm": {
            "roller_to_plate": report["current_scene_geometry"]["minimum_roller_to_side_plate_radial_clearance_mm"],
            "roller_to_monoblock": report["current_scene_geometry"]["minimum_roller_to_monoblock_radial_clearance_mm"],
        },
        "bearing_pin_geometry": report["roller_pin_and_support_geometry"],
        "overlap": overlap["summary"],
        "front_single_roller_pin_stress_mpa": {"uniform": reaction_cases[0]["pin_nominal_bending_stress_uniform_load_mpa"], "point_bound": reaction_cases[0]["pin_nominal_bending_stress_central_point_bound_mpa"]},
        "source_scene_unchanged": report["source_scene_unchanged"],
    }, indent=2))


if __name__ == "__main__":
    main()
