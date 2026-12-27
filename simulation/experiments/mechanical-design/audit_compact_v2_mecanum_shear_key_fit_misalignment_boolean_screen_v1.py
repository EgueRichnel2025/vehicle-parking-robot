#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exact-Boolean screen of actual Mecanum shear-key/mortise engagement under XZ offsets."""
from __future__ import annotations

import hashlib
import json
import math
import struct
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
BUILD = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v3.json"
VALIDATION = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v3_validation.json"
SOURCE = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_fit_misalignment_boolean_screen_v1.json"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK"
PLATE_PREFIX = "MECANUM_SIDE_PLATE"
INSERTION_CROP_MARGIN_MM = 0.002
INSERTION_CROP_FAR_MARGIN_MM = 0.002
OFFSET_MAGNITUDES_MM = (0.10, 0.14, 0.15, 0.16, 0.175, 0.20)
OFFSET_DIRECTIONS_DEG = tuple(range(0, 360, 45))
VOLUME_EPSILON_MM3 = 1e-8
SITE_MAPPING_MAX_DISTANCE_MM = 4.0


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


def mesh_hash(obj):
    digest = hashlib.sha256()
    for vert in obj.data.vertices:
        digest.update(struct.pack("!3d", *vert.co))
    for polygon in obj.data.polygons:
        digest.update(struct.pack("!I", len(polygon.vertices)))
        digest.update(struct.pack(f"!{len(polygon.vertices)}I", *polygon.vertices))
    return digest.hexdigest()


def duplicate_mesh(obj, suffix):
    duplicate = obj.copy()
    duplicate.data = obj.data.copy()
    duplicate.name = obj.name + suffix
    bpy.context.scene.collection.objects.link(duplicate)
    return duplicate


def make_local_box(name, parent, x0, x1, y0, y1, z0, z1):
    if y0 > y1:
        y0, y1 = y1, y0
    vertices_mm = [
        (x, y, z)
        for y in (y0, y1)
        for z in (z0, z1)
        for x in (x0, x1)
    ]
    faces = (
        (0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
        (1, 5, 7, 3), (3, 7, 6, 2), (2, 6, 4, 0),
    )
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata([(x / 1000.0, y / 1000.0, z / 1000.0) for x, y, z in vertices_mm], [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    obj.matrix_local = Matrix.Identity(4)
    return obj


def apply_boolean(target, operand, operation, name):
    modifier = target.modifiers.new(name, "BOOLEAN")
    modifier.operation = operation
    modifier.solver = "EXACT"
    modifier.object = operand
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def mesh_stats_and_components(obj, site_rows):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    vertex_count, edge_count, face_count = len(bm.verts), len(bm.edges), len(bm.faces)
    boundary_edges = sum(edge.is_boundary for edge in bm.edges)
    nonmanifold_edges = sum(not edge.is_manifold for edge in bm.edges)
    unseen = set(bm.verts)
    components = []
    while unseen:
        stack = [unseen.pop()]
        vertices = set(stack)
        while stack:
            vertex = stack.pop()
            for edge in vertex.link_edges:
                other = edge.other_vert(vertex)
                if other in unseen:
                    unseen.remove(other)
                    vertices.add(other)
                    stack.append(other)
        faces = [face for face in bm.faces if all(vertex in vertices for vertex in face.verts)]
        signed_volume_m3 = 0.0
        for face in faces:
            points = [vertex.co for vertex in face.verts]
            if len(points) < 3:
                continue
            origin = points[0]
            for index in range(1, len(points) - 1):
                signed_volume_m3 += origin.dot(points[index].cross(points[index + 1])) / 6.0
        centre_x = sum(vertex.co.x for vertex in vertices) / len(vertices) * 1000.0
        centre_z = sum(vertex.co.z for vertex in vertices) / len(vertices) * 1000.0
        nearest = min(
            site_rows,
            key=lambda row: math.hypot(centre_x - float(row["key_centre_x_mm"]), centre_z - float(row["key_centre_z_mm"])),
        )
        nearest_distance = math.hypot(
            centre_x - float(nearest["key_centre_x_mm"]),
            centre_z - float(nearest["key_centre_z_mm"]),
        )
        components.append({
            "vertex_count": len(vertices),
            "face_count": len(faces),
            "signed_volume_mm3": signed_volume_m3 * 1e9,
            "absolute_volume_mm3": abs(signed_volume_m3) * 1e9,
            "centroid_x_mm": centre_x,
            "centroid_z_mm": centre_z,
            "nearest_site_index": int(nearest["site_index"]),
            "nearest_site_centre_distance_mm": nearest_distance,
            "mapped_to_key_site": nearest_distance <= SITE_MAPPING_MAX_DISTANCE_MM,
        })
    signed_volume_mm3 = bm.calc_volume(signed=True) * 1e9 if bm.faces else 0.0
    bm.free()
    return {
        "vertices": vertex_count,
        "edges": edge_count,
        "faces": face_count,
        "connected_components": len(components),
        "boundary_edges": boundary_edges,
        "nonmanifold_edges": nonmanifold_edges,
        "signed_volume_mm3": signed_volume_mm3,
        "absolute_component_volume_sum_mm3": sum(row["absolute_volume_mm3"] for row in components),
        "components": components,
    }


def key_objects_by_identity():
    monoblocks, plates = {}, {}
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        prefix = obj.name.split("|")[0].strip()
        if prefix == MONOBLOCK_PREFIX:
            monoblocks[identity(obj)] = obj
        elif prefix == PLATE_PREFIX:
            plates[identity(obj)] = obj
    return monoblocks, plates


def extract_male_projection(monoblock, interface_y_mm, side):
    sign = 1.0 if side == "LEFT" else -1.0
    near_y = interface_y_mm + sign * INSERTION_CROP_MARGIN_MM
    far_y = interface_y_mm + sign * (1.0 - INSERTION_CROP_FAR_MARGIN_MM)
    coupon = duplicate_mesh(monoblock, "_TEMP_MALE_PROJECTION_COUPON")
    slab = make_local_box(
        "TEMP_MALE_PROJECTION_CROP",
        monoblock.parent,
        -50.0, 50.0,
        min(near_y, far_y), max(near_y, far_y),
        -50.0, 50.0,
    )
    apply_boolean(coupon, slab, "INTERSECT", "CROP_TO_KEY_INSERTION_VOLUME")
    bpy.data.objects.remove(slab, do_unlink=True)
    return coupon


def run_case(coupon_template, plate_source, offset_x_mm, offset_z_mm, site_rows):
    coupon = duplicate_mesh(coupon_template, "_TEMP_OFFSET_CASE")
    plate = duplicate_mesh(plate_source, "_TEMP_OFFSET_OPERAND")
    plate.location.x += offset_x_mm / 1000.0
    plate.location.z += offset_z_mm / 1000.0
    apply_boolean(coupon, plate, "INTERSECT", "EXACT_MALE_FEMALE_INTERSECTION")
    result = mesh_stats_and_components(coupon, site_rows)
    bpy.data.objects.remove(coupon, do_unlink=True)
    bpy.data.objects.remove(plate, do_unlink=True)
    volume = result["absolute_component_volume_sum_mm3"]
    if volume > VOLUME_EPSILON_MM3:
        if result["boundary_edges"] == 0 and result["nonmanifold_edges"] == 0:
            classification = "VOLUMETRIC_INTERFERENCE"
        else:
            classification = "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"
    elif result["vertices"] == 0:
        classification = "EMPTY_NO_INTERSECTION"
    else:
        classification = "CONTACT_OR_BOOLEAN_TOPOLOGY_ONLY"
    mapped_sites = sorted({
        row["nearest_site_index"] for row in result["components"] if row["mapped_to_key_site"]
    })
    unmapped_components = sum(not row["mapped_to_key_site"] for row in result["components"])
    return {
        "offset_x_mm": offset_x_mm,
        "offset_z_mm": offset_z_mm,
        "offset_magnitude_mm": math.hypot(offset_x_mm, offset_z_mm),
        "intersection": result,
        "volumetric_interference": volume > VOLUME_EPSILON_MM3,
        "classification": classification,
        "interfering_site_indices": mapped_sites,
        "unmapped_intersection_components": unmapped_components,
    }


def main():
    scene_hash_before = sha256(SCENE)
    build = json.loads(BUILD.read_text(encoding="utf-8"))
    validation = json.loads(VALIDATION.read_text(encoding="utf-8"))
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    if build.get("status") != "MECANUM_SHEAR_KEY_ROOT_FILLET_V3_GEOMETRY_BUILT_NOT_STRUCTURAL":
        raise RuntimeError("R0.175 candidate build report is absent or not in the expected state")
    if validation.get("status") != "INDEPENDENT_REOPEN_VALIDATION_PASSED_MECANUM_SHEAR_KEY_ROOT_FILLET_V3_GEOMETRY_ONLY":
        raise RuntimeError("R0.175 independent reopen validation has not passed")
    if validation["counts"]["unique_local_mesh_pair_templates"] != 4:
        raise RuntimeError("Expected four proven repeated mesh-pair templates")
    if source.get("geometry", {}).get("key_projection_into_side_plate_mm") != 1.0:
        raise RuntimeError("Unexpected positive-key projection depth")

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    monoblocks, plates = key_objects_by_identity()
    if len(monoblocks) != 16 or len(plates) != 16:
        raise RuntimeError(f"Expected 16 matching interfaces, got {len(monoblocks)}/{len(plates)}")
    build_rows = {
        (row["robot_end"], row["wheel_position"], row["face_side"]): row
        for row in build["interfaces"]
    }
    source_rows = {
        (row["robot_end"], row["wheel_position"], row["face_side"]): row
        for row in source["interfaces"]
    }

    groups = []
    for template in validation["mesh_pair_templates"]:
        keys = [tuple(value) for value in template["interfaces"]]
        if len(keys) != 4:
            raise RuntimeError(f"Expected each mesh-pair template to repeat four times, found {len(keys)}")
        representative = keys[0]
        mono, plate = monoblocks[representative], plates[representative]
        if mesh_hash(mono) != template["monoblock_mesh_sha256"] or mesh_hash(plate) != template["side_plate_mesh_sha256"]:
            raise RuntimeError(f"Reopened mesh hash mismatch for template {representative}")
        relative = mono.matrix_world.inverted() @ plate.matrix_world
        transform_error = max(
            abs(relative[i][j] - (1.0 if i == j else 0.0))
            for i in range(4) for j in range(4)
        )
        if transform_error > 1e-7:
            raise RuntimeError(f"Relative interface transform is not identity for {representative}: {transform_error}")
        groups.append({"keys": keys, "representative": representative, "mono": mono, "plate": plate, "transform_error": transform_error})

    template_results = []
    all_cases = []
    for template_index, group in enumerate(groups, start=1):
        key = group["representative"]
        build_row = build_rows[key]
        source_row = source_rows[key]
        site_rows = source_row["sites"]
        interface_y = float(build_row["interface_plane_local_y_mm"])
        coupon_template = extract_male_projection(group["mono"], interface_y, key[2])
        coupon_stats = mesh_stats_and_components(coupon_template, site_rows)
        if coupon_stats["vertices"] == 0 or coupon_stats["absolute_component_volume_sum_mm3"] <= VOLUME_EPSILON_MM3:
            raise RuntimeError(f"Male insertion crop is empty for template {key}")
        if coupon_stats["connected_components"] != 9:
            raise RuntimeError(f"Expected nine isolated key coupons for {key}; got {coupon_stats['connected_components']}")

        offsets = [(0.0, 0.0, "NOMINAL")]
        for angle_deg in OFFSET_DIRECTIONS_DEG:
            angle = math.radians(angle_deg)
            for magnitude in OFFSET_MAGNITUDES_MM:
                offsets.append((magnitude * math.cos(angle), magnitude * math.sin(angle), f"{angle_deg:03d}deg"))
        cases = []
        for case_index, (dx, dz, direction) in enumerate(offsets, start=1):
            result = run_case(coupon_template, group["plate"], dx, dz, site_rows)
            result["case_index"] = case_index
            result["direction_label"] = direction
            cases.append(result)
            all_cases.append(result)
            print(
                f"[{template_index}/4] {key} case {case_index}/{len(offsets)} "
                f"offset=({dx:+.4f},{dz:+.4f}) mm {result['classification']} "
                f"V={result['intersection']['absolute_component_volume_sum_mm3']:.8g} mm3",
                flush=True,
            )
        nominal = cases[0]
        if nominal["classification"] != "EMPTY_NO_INTERSECTION":
            raise RuntimeError(f"Nominal actual male/female coupon intersection is not empty for {key}")
        if any(row["unmapped_intersection_components"] for row in cases if row["volumetric_interference"]):
            raise RuntimeError(f"One or more interference components could not be mapped to a key site for {key}")

        direction_rows = []
        for angle_deg in OFFSET_DIRECTIONS_DEG:
            rows = [row for row in cases if row["direction_label"] == f"{angle_deg:03d}deg"]
            first = next((row for row in rows if row["volumetric_interference"]), None)
            direction_rows.append({
                "direction_deg": angle_deg,
                "first_tested_interference_magnitude_mm": None if first is None else first["offset_magnitude_mm"],
                "first_tested_interference_sites": [] if first is None else first["interfering_site_indices"],
                "cases": [{
                    "offset_magnitude_mm": row["offset_magnitude_mm"],
                    "classification": row["classification"],
                    "intersection_volume_mm3": row["intersection"]["absolute_component_volume_sum_mm3"],
                    "interfering_site_indices": row["interfering_site_indices"],
                } for row in rows],
            })
        template_results.append({
            "representative_interface": list(key),
            "repeated_interfaces": [list(item) for item in group["keys"]],
            "repeat_count": len(group["keys"]),
            "relative_transform_max_identity_error": group["transform_error"],
            "male_projection_coupon": {
                "insertion_depth_screened_mm": 1.0 - INSERTION_CROP_MARGIN_MM - INSERTION_CROP_FAR_MARGIN_MM,
                "connected_key_components": coupon_stats["connected_components"],
                "signed_volume_mm3": coupon_stats["signed_volume_mm3"],
                "key_site_mapping_passed": all(row["mapped_to_key_site"] for row in coupon_stats["components"]),
            },
            "case_count": len(cases),
            "nominal_no_interference": nominal["classification"] == "EMPTY_NO_INTERSECTION",
            "direction_sensitivity": direction_rows,
            "cases": cases,
        })
        bpy.data.objects.remove(coupon_template, do_unlink=True)

    scene_hash_after = sha256(SCENE)
    if scene_hash_after != scene_hash_before:
        raise RuntimeError("The source candidate .blend changed during the read-only screen")
    interfering_cases = [row for row in all_cases if row["volumetric_interference"]]
    nonnominal_cases = [row for row in all_cases if row["offset_magnitude_mm"] > 0]
    magnitude_summary = {}
    for magnitude in OFFSET_MAGNITUDES_MM:
        sampled = [row for row in all_cases if abs(row["offset_magnitude_mm"] - magnitude) <= 1e-8]
        volumes = [row["intersection"]["absolute_component_volume_sum_mm3"] for row in sampled if row["volumetric_interference"]]
        magnitude_summary[f"{magnitude:.3f}"] = {
            "boolean_cases": len(sampled),
            "empty_no_intersection_cases": sum(row["classification"] == "EMPTY_NO_INTERSECTION" for row in sampled),
            "volumetric_interference_cases": sum(row["volumetric_interference"] for row in sampled),
            "minimum_interference_volume_mm3": min(volumes) if volumes else None,
            "maximum_interference_volume_mm3": max(volumes) if volumes else None,
        }

    report = {
        "audit": "compact_v2_mecanum_shear_key_fit_misalignment_boolean_screen_v1",
        "status": "ACTUAL_MALE_FEMALE_BOOLEAN_FIT_SCREEN_COMPLETED_GEOMETRY_ONLY",
        "candidate_scene": str(SCENE.relative_to(ROOT)),
        "candidate_scene_sha256_before": scene_hash_before,
        "candidate_scene_sha256_after": scene_hash_after,
        "candidate_scene_unchanged": scene_hash_after == scene_hash_before,
        "source_build_report": str(BUILD.relative_to(ROOT)),
        "source_validation_report": str(VALIDATION.relative_to(ROOT)),
        "source_key_geometry_report": str(SOURCE.relative_to(ROOT)),
        "counts": {
            "interfaces": len(monoblocks),
            "unique_mesh_pair_templates": len(template_results),
            "interfaces_covered_by_templates": sum(row["repeat_count"] for row in template_results),
            "key_sites_per_interface": 9,
            "actual_key_sites_covered": 16 * 9,
            "offset_directions_per_template": len(OFFSET_DIRECTIONS_DEG),
            "offset_magnitudes_per_direction_mm": list(OFFSET_MAGNITUDES_MM),
            "boolean_cases_per_template": 1 + len(OFFSET_DIRECTIONS_DEG) * len(OFFSET_MAGNITUDES_MM),
            "exact_boolean_cases_total": len(all_cases),
            "nominal_cases_without_interference": sum(row["offset_magnitude_mm"] == 0 and not row["volumetric_interference"] for row in all_cases),
            "offset_cases_with_volumetric_interference": len(interfering_cases),
        },
        "nominal_geometry": {
            "male_key_radial_length_mm": float(source["geometry"]["key_radial_length_mm"]),
            "male_key_tangential_width_mm": float(source["geometry"]["key_tangential_width_mm"]),
            "male_key_projection_mm": float(source["geometry"]["key_projection_into_side_plate_mm"]),
            "female_main_mortise_radial_length_mm": float(build["geometry"]["main_mortise_radial_length_mm"]),
            "female_main_mortise_tangential_width_mm": float(build["geometry"]["main_mortise_tangential_width_mm"]),
            "nominal_side_clearance_per_side_mm": float(build["geometry"]["main_mortise_side_clearance_per_side_mm"]),
            "root_fillet_radius_mm": float(build["geometry"]["root_fillet_radius_mm"]),
            "mouth_relief_depth_mm": float(build["geometry"]["mortise_entry_relief_depth_mm"]),
        },
        "method": {
            "male_coupon": "Exact Boolean intersection of each saved monoblock mesh with a local slab spanning only the 1.0 mm tongue insertion zone; the crop was proven to contain nine disconnected key components per template.",
            "female_geometry": "The saved side-plate solid is used directly as the female-material operand; its actual main mortises and shallow R0.175 entry reliefs remain in the mesh.",
            "misalignment": "The complete female side plate is translated relative to the male monoblock in its local XZ interface plane. Translation magnitudes are 0.10, 0.14, 0.15, 0.16, 0.175 and 0.20 mm, sampled at eight directions spaced 45 degrees apart.",
            "intersection": "Blender Exact Boolean INTERSECT between the cropped saved male projection and the translated saved female side-plate solid. Only volumetric intersection indicates a geometric collision; empty intersection is not interpreted as a manufacturing tolerance approval.",
            "template_coverage": "All four independent exact mesh-pair templates from the prior reopened validator are rechecked; each template repeats four times across the 16 interfaces.",
            "volume_threshold_mm3": VOLUME_EPSILON_MM3,
            "site_attribution": "Connected Boolean intersection components are mapped to the nearest source key centre in the XZ plane; any unmapped positive-volume component aborts the audit.",
        },
        "summary": {
            "all_nominal_templates_have_empty_volumetric_intersection": all(row["nominal_no_interference"] for row in template_results),
            "all_positive_volume_intersections_map_to_key_sites": all(row["unmapped_intersection_components"] == 0 for row in all_cases),
            "first_tested_interference_magnitude_mm_global": min((row["offset_magnitude_mm"] for row in interfering_cases), default=None),
            "largest_tested_offset_without_interference_mm": max((row["offset_magnitude_mm"] for row in nonnominal_cases if not row["volumetric_interference"]), default=None),
            "all_templates_and_directions_empty_at_0_15mm": magnitude_summary["0.150"]["empty_no_intersection_cases"] == len(template_results) * len(OFFSET_DIRECTIONS_DEG),
            "all_templates_and_directions_interfere_at_0_16mm": magnitude_summary["0.160"]["volumetric_interference_cases"] == len(template_results) * len(OFFSET_DIRECTIONS_DEG),
            "interference_volume_by_tested_magnitude_mm3": magnitude_summary,
        },
        "templates": template_results,
        "authorizations": {
            "nominal_actual_male_female_volumetric_interference_absent": all(row["nominal_no_interference"] for row in template_results),
            "translation_sensitivity_screen_completed": True,
            "fit_or_tolerance_class_selected": False,
            "manufacturing_fit_approved": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
        "limitations": [
            "This is a geometry-only interference screen of the saved meshes, not a manufacturing fit qualification.",
            "The 0.10-0.20 mm translation values are analyst-selected sensitivity points, not specified process tolerances or acceptance limits.",
            "Only in-plane XZ translation is varied; yaw, tilt, flatness, perpendicularity, position, size tolerances, thermal effects, coatings, burrs and elastic deformation are not included.",
            "The 1.0 mm tongue insertion zone is checked; no axial assembly force, contact pressure, load transfer, stress, wear, fatigue or service life is inferred.",
            "The exact Boolean volume threshold is a numerical screening threshold; contact topology at zero-volume tangency is not a qualified physical contact model.",
            "Four exact mesh-pair templates cover the 16 interfaces because each prior reopened validation template repeats four times with identity relative transforms.",
            "No material, manufacturing process, tolerance class, structural capacity or physical fit test is established.",
        ],
    }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("\nSUMMARY", json.dumps({
        "status": report["status"],
        "counts": report["counts"],
        "summary": report["summary"],
        "source_scene_unchanged": report["candidate_scene_unchanged"],
    }, indent=2), flush=True)


if __name__ == "__main__":
    main()
