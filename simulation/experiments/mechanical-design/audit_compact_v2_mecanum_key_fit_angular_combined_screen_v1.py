#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exact-Boolean screen of Mecanum key/mortise fit under yaw, tilt and combined rigid offsets."""
from __future__ import annotations

import hashlib
import json
import math
import struct
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
BUILD = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v3.json"
VALIDATION = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v3_validation.json"
SOURCE = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json"
TRANSLATION_SCREEN = ROOT / "simulation/results/compact_v2_mecanum_shear_key_fit_misalignment_boolean_screen_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_key_fit_angular_combined_screen_v1.json"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK"
PLATE_PREFIX = "MECANUM_SIDE_PLATE"
INSERTION_CROP_MARGIN_MM = 0.002
INSERTION_CROP_FAR_MARGIN_MM = 0.002
ANGLE_MAGNITUDES_DEG = (0.10, 0.20, 0.25, 0.30, 0.50)
TILT_MAGNITUDES_DEG = (0.10, 0.20, 0.25, 0.35, 0.50)
VOLUME_EPSILON_MM3 = 1e-8
LOW_VOLUME_NEAR_TANGENCY_MM3 = 1e-3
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
    coordinates = [(x, y, z) for y in (y0, y1) for z in (z0, z1) for x in (x0, x1)]
    faces = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (1, 5, 7, 3), (3, 7, 6, 2), (2, 6, 4, 0))
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata([(x / 1000, y / 1000, z / 1000) for x, y, z in coordinates], [], faces)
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
    counts = {"vertices": len(bm.verts), "edges": len(bm.edges), "faces": len(bm.faces)}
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
            if len(points) >= 3:
                origin = points[0]
                for index in range(1, len(points) - 1):
                    signed_volume_m3 += origin.dot(points[index].cross(points[index + 1])) / 6.0
        centre_x = sum(vertex.co.x for vertex in vertices) / len(vertices) * 1000.0
        centre_z = sum(vertex.co.z for vertex in vertices) / len(vertices) * 1000.0
        nearest = min(site_rows, key=lambda row: math.hypot(centre_x - float(row["key_centre_x_mm"]), centre_z - float(row["key_centre_z_mm"])))
        distance = math.hypot(centre_x - float(nearest["key_centre_x_mm"]), centre_z - float(nearest["key_centre_z_mm"]))
        components.append({
            "vertex_count": len(vertices), "face_count": len(faces),
            "signed_volume_mm3": signed_volume_m3 * 1e9,
            "absolute_volume_mm3": abs(signed_volume_m3) * 1e9,
            "centroid_x_mm": centre_x, "centroid_z_mm": centre_z,
            "nearest_site_index": int(nearest["site_index"]),
            "nearest_site_centre_distance_mm": distance,
            "mapped_to_key_site": distance <= SITE_MAPPING_MAX_DISTANCE_MM,
        })
    signed_volume = bm.calc_volume(signed=True) * 1e9 if bm.faces else 0.0
    bm.free()
    return {
        **counts, "connected_components": len(components),
        "boundary_edges": boundary_edges, "nonmanifold_edges": nonmanifold_edges,
        "signed_volume_mm3": signed_volume,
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
    coupon = duplicate_mesh(monoblock, "_TEMP_ANGULAR_MALE_COUPON")
    slab = make_local_box("TEMP_ANGULAR_INSERTION_CROP", monoblock.parent, -50, 50, min(near_y, far_y), max(near_y, far_y), -50, 50)
    apply_boolean(coupon, slab, "INTERSECT", "CROP_MALE_KEY_INSERTION_VOLUME")
    bpy.data.objects.remove(slab, do_unlink=True)
    return coupon


def make_case_specs():
    cases = [{"case_id": "NOMINAL", "family": "NOMINAL", "dx_mm": 0.0, "dz_mm": 0.0, "yaw_deg": 0.0, "tilt_x_deg": 0.0, "tilt_z_deg": 0.0}]
    for magnitude in ANGLE_MAGNITUDES_DEG:
        for sign in (-1, 1):
            cases.append({"case_id": f"YAW_{sign:+d}_{magnitude:.2f}deg", "family": "YAW_ONLY", "dx_mm": 0.0, "dz_mm": 0.0, "yaw_deg": sign * magnitude, "tilt_x_deg": 0.0, "tilt_z_deg": 0.0})
    for axis in ("tilt_x_deg", "tilt_z_deg"):
        label = "TILT_X_ONLY" if axis == "tilt_x_deg" else "TILT_Z_ONLY"
        for magnitude in TILT_MAGNITUDES_DEG:
            for sign in (-1, 1):
                values = {"tilt_x_deg": 0.0, "tilt_z_deg": 0.0}
                values[axis] = sign * magnitude
                cases.append({"case_id": f"{label}_{sign:+d}_{magnitude:.2f}deg", "family": label, "dx_mm": 0.0, "dz_mm": 0.0, "yaw_deg": 0.0, **values})
    combined = (
        (0.05, 0.00, 0.10, 0.10, 0.00),
        (-0.05, 0.00, -0.10, -0.10, 0.00),
        (0.00, 0.05, 0.10, 0.00, 0.10),
        (0.00, -0.05, -0.10, 0.00, -0.10),
        (0.05, 0.05, 0.10, 0.10, 0.10),
        (-0.05, -0.05, -0.10, -0.10, -0.10),
        (0.10, 0.00, 0.20, 0.10, -0.10),
        (-0.10, 0.00, -0.20, -0.10, 0.10),
    )
    for index, (dx, dz, yaw, tilt_x, tilt_z) in enumerate(combined, start=1):
        cases.append({
            "case_id": f"COMBINED_{index:02d}", "family": "COMBINED_TRANSLATION_YAW_TILT",
            "dx_mm": dx, "dz_mm": dz, "yaw_deg": yaw,
            "tilt_x_deg": tilt_x, "tilt_z_deg": tilt_z,
        })
    return cases


def pose_matrix(case, interface_y_mm):
    yaw = Matrix.Rotation(math.radians(case["yaw_deg"]), 4, "Y")
    tilt_x = Matrix.Rotation(math.radians(case["tilt_x_deg"]), 4, "X")
    tilt_z = Matrix.Rotation(math.radians(case["tilt_z_deg"]), 4, "Z")
    rotation = yaw @ tilt_x @ tilt_z
    pivot = Vector((0.0, interface_y_mm / 1000.0, 0.0))
    translate_to_origin = Matrix.Translation(-pivot)
    translate_back = Matrix.Translation(pivot)
    in_plane_shift = Matrix.Translation(Vector((case["dx_mm"] / 1000.0, 0.0, case["dz_mm"] / 1000.0)))
    return in_plane_shift @ translate_back @ rotation @ translate_to_origin


def run_case(coupon_template, plate_source, case, interface_y_mm, site_rows):
    coupon = duplicate_mesh(coupon_template, "_TEMP_ANGULAR_CASE")
    plate = duplicate_mesh(plate_source, "_TEMP_ANGULAR_OPERAND")
    plate.matrix_local = pose_matrix(case, interface_y_mm) @ plate.matrix_local
    bpy.context.view_layer.update()
    apply_boolean(coupon, plate, "INTERSECT", "EXACT_ANGULAR_MALE_FEMALE_INTERSECTION")
    intersection = mesh_stats_and_components(coupon, site_rows)
    bpy.data.objects.remove(coupon, do_unlink=True)
    bpy.data.objects.remove(plate, do_unlink=True)
    volume = intersection["absolute_component_volume_sum_mm3"]
    if volume > VOLUME_EPSILON_MM3:
        classification = "VOLUMETRIC_INTERFERENCE" if intersection["boundary_edges"] == 0 and intersection["nonmanifold_edges"] == 0 else "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"
    elif intersection["vertices"] == 0:
        classification = "EMPTY_NO_INTERSECTION"
    else:
        classification = "CONTACT_OR_BOOLEAN_TOPOLOGY_ONLY"
    mapped_sites = sorted({row["nearest_site_index"] for row in intersection["components"] if row["mapped_to_key_site"]})
    return {
        **case,
        "intersection": intersection,
        "volumetric_interference": volume > VOLUME_EPSILON_MM3,
        "classification": classification,
        "interfering_site_indices": mapped_sites,
        "unmapped_intersection_components": sum(not row["mapped_to_key_site"] for row in intersection["components"]),
        "low_volume_near_tangency": VOLUME_EPSILON_MM3 < volume <= LOW_VOLUME_NEAR_TANGENCY_MM3,
    }


def main():
    scene_hash_before = sha256(SCENE)
    build = json.loads(BUILD.read_text(encoding="utf-8"))
    validation = json.loads(VALIDATION.read_text(encoding="utf-8"))
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    translation = json.loads(TRANSLATION_SCREEN.read_text(encoding="utf-8"))
    if build.get("status") != "MECANUM_SHEAR_KEY_ROOT_FILLET_V3_GEOMETRY_BUILT_NOT_STRUCTURAL":
        raise RuntimeError("R0.175 build report is absent or in an unexpected state")
    if validation.get("status") != "INDEPENDENT_REOPEN_VALIDATION_PASSED_MECANUM_SHEAR_KEY_ROOT_FILLET_V3_GEOMETRY_ONLY":
        raise RuntimeError("R0.175 independent reopen validation has not passed")
    if translation.get("status") != "ACTUAL_MALE_FEMALE_BOOLEAN_FIT_SCREEN_COMPLETED_GEOMETRY_ONLY":
        raise RuntimeError("Preceding translation fit screen is absent or invalid")
    if validation["counts"]["unique_local_mesh_pair_templates"] != 4 or source["geometry"]["key_projection_into_side_plate_mm"] != 1.0:
        raise RuntimeError("Unexpected template count or key insertion depth")

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    monoblocks, plates = key_objects_by_identity()
    if len(monoblocks) != 16 or len(plates) != 16:
        raise RuntimeError("Candidate scene must contain 16 matched interfaces")
    build_rows = {(r["robot_end"], r["wheel_position"], r["face_side"]): r for r in build["interfaces"]}
    source_rows = {(r["robot_end"], r["wheel_position"], r["face_side"]): r for r in source["interfaces"]}
    specs = make_case_specs()
    template_results = []
    all_results = []
    for template_index, template in enumerate(validation["mesh_pair_templates"], start=1):
        keys = [tuple(item) for item in template["interfaces"]]
        if len(keys) != 4:
            raise RuntimeError("Mesh-pair template repetition is not four")
        key = keys[0]
        mono, plate = monoblocks[key], plates[key]
        if mesh_hash(mono) != template["monoblock_mesh_sha256"] or mesh_hash(plate) != template["side_plate_mesh_sha256"]:
            raise RuntimeError(f"Mesh hash mismatch for representative {key}")
        relative = mono.matrix_world.inverted() @ plate.matrix_world
        identity_error = max(abs(relative[i][j] - (1.0 if i == j else 0.0)) for i in range(4) for j in range(4))
        if identity_error > 1e-7:
            raise RuntimeError(f"Relative transform not identity for {key}")
        build_row, source_row = build_rows[key], source_rows[key]
        interface_y = float(build_row["interface_plane_local_y_mm"])
        site_rows = source_row["sites"]
        coupon_template = extract_male_projection(mono, interface_y, key[2])
        coupon_stats = mesh_stats_and_components(coupon_template, site_rows)
        if coupon_stats["connected_components"] != 9 or coupon_stats["absolute_component_volume_sum_mm3"] <= VOLUME_EPSILON_MM3:
            raise RuntimeError(f"Male coupon extraction failed for {key}: {coupon_stats['connected_components']} components")
        if any(not component["mapped_to_key_site"] for component in coupon_stats["components"]):
            raise RuntimeError(f"Male coupon components could not be mapped to nine keys for {key}")

        case_results = []
        for case_index, case in enumerate(specs, start=1):
            result = run_case(coupon_template, plate, case, interface_y, site_rows)
            result["case_index"] = case_index
            case_results.append(result)
            all_results.append(result)
            print(
                f"[{template_index}/4] {key} {case_index}/{len(specs)} {case['case_id']} "
                f"{result['classification']} V={result['intersection']['absolute_component_volume_sum_mm3']:.8g} mm3",
                flush=True,
            )
        if case_results[0]["classification"] != "EMPTY_NO_INTERSECTION":
            raise RuntimeError(f"Nominal transformed test is not empty for {key}")
        if any(row["unmapped_intersection_components"] for row in case_results if row["volumetric_interference"]):
            raise RuntimeError(f"An interference component cannot be attributed to a key at {key}")
        template_results.append({
            "representative_interface": list(key),
            "repeated_interfaces": [list(item) for item in keys],
            "repeat_count": len(keys),
            "relative_transform_max_identity_error": identity_error,
            "male_projection_coupon": {
                "screened_insertion_depth_mm": 1.0 - INSERTION_CROP_MARGIN_MM - INSERTION_CROP_FAR_MARGIN_MM,
                "connected_key_components": coupon_stats["connected_components"],
                "volume_mm3": coupon_stats["absolute_component_volume_sum_mm3"],
                "key_site_mapping_passed": True,
            },
            "cases": case_results,
        })
        bpy.data.objects.remove(coupon_template, do_unlink=True)

    scene_hash_after = sha256(SCENE)
    if scene_hash_after != scene_hash_before:
        raise RuntimeError("Saved source candidate changed during read-only angular screen")
    family_summary = {}
    for family in ("YAW_ONLY", "TILT_X_ONLY", "TILT_Z_ONLY", "COMBINED_TRANSLATION_YAW_TILT"):
        rows = [row for row in all_results if row["family"] == family]
        family_summary[family] = {
            "cases": len(rows),
            "volumetric_interference_cases": sum(row["volumetric_interference"] for row in rows),
            "clear_cases": sum(row["classification"] == "EMPTY_NO_INTERSECTION" for row in rows),
            "first_interference_case_ids": sorted({row["case_id"] for row in rows if row["volumetric_interference"]}),
            "maximum_interference_volume_mm3": max((row["intersection"]["absolute_component_volume_sum_mm3"] for row in rows), default=0.0),
            "low_volume_near_tangency_cases": sum(row["low_volume_near_tangency"] for row in rows),
            "low_volume_near_tangency_case_ids": sorted({row["case_id"] for row in rows if row["low_volume_near_tangency"]}),
        }
    interfering = [row for row in all_results if row["volumetric_interference"]]
    uncertain = [row for row in all_results if row["classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"]
    report = {
        "audit": "compact_v2_mecanum_key_fit_angular_combined_screen_v1",
        "status": "ACTUAL_MALE_FEMALE_ANGULAR_COMBINED_BOOLEAN_SCREEN_COMPLETED_GEOMETRY_ONLY",
        "candidate_scene": str(SCENE.relative_to(ROOT)),
        "candidate_scene_sha256_before": scene_hash_before,
        "candidate_scene_sha256_after": scene_hash_after,
        "candidate_scene_unchanged": scene_hash_before == scene_hash_after,
        "source_build_report": str(BUILD.relative_to(ROOT)),
        "source_validation_report": str(VALIDATION.relative_to(ROOT)),
        "translation_screen_report": str(TRANSLATION_SCREEN.relative_to(ROOT)),
        "counts": {
            "interfaces": len(monoblocks),
            "unique_mesh_pair_templates": len(template_results),
            "interfaces_covered_by_templates": sum(row["repeat_count"] for row in template_results),
            "actual_key_sites_covered": 16 * 9,
            "cases_per_template": len(specs),
            "exact_boolean_cases_total": len(all_results),
            "nominal_cases_without_interference": sum(row["family"] == "NOMINAL" and not row["volumetric_interference"] for row in all_results),
            "angular_or_combined_interference_cases": len(interfering),
            "low_volume_near_tangency_cases": sum(row["low_volume_near_tangency"] for row in all_results),
            "low_volume_near_tangency_threshold_mm3": LOW_VOLUME_NEAR_TANGENCY_MM3,
            "topology_uncertain_positive_volume_cases": len(uncertain),
            "unmapped_interference_components": sum(row["unmapped_intersection_components"] for row in all_results),
        },
        "sensitivity_axes": {
            "yaw_only_degrees": [-value for value in ANGLE_MAGNITUDES_DEG] + list(ANGLE_MAGNITUDES_DEG),
            "tilt_x_only_degrees": [-value for value in TILT_MAGNITUDES_DEG] + list(TILT_MAGNITUDES_DEG),
            "tilt_z_only_degrees": [-value for value in TILT_MAGNITUDES_DEG] + list(TILT_MAGNITUDES_DEG),
            "combined_cases": [row for row in specs if row["family"] == "COMBINED_TRANSLATION_YAW_TILT"],
        },
        "method": {
            "male_geometry": "Saved male monoblock mesh is cropped by exact Boolean to the 0.996 mm insertion region; each template must contain nine isolated, site-mapped key components.",
            "female_geometry": "Saved female side-plate mesh, including actual main mortises and R0.175 entry reliefs, is rigidly transformed as one body.",
            "rotation_pivot": "Local interface centre at X=0, Z=0 and the reported mating plane Y; common parent-local axes are used.",
            "rotation_order": "R = Ry(yaw) @ Rx(tilt_x) @ Rz(tilt_z); active transform is applied around the interface pivot, then local XZ translation is added.",
            "boolean": "Blender Exact Boolean INTERSECT between the saved male insertion coupon and the transformed saved female plate. Positive closed intersection volume is geometric interference.",
            "template_coverage": "Four previously validated exact mesh-pair templates repeat four times each over all 16 interfaces.",
            "sensitivity_values_are_not_tolerances": True,
            "volume_epsilon_mm3": VOLUME_EPSILON_MM3,
            "low_volume_near_tangency_flag_threshold_mm3": LOW_VOLUME_NEAR_TANGENCY_MM3,
        },
        "family_summary": family_summary,
        "templates": template_results,
        "authorizations": {
            "nominal_actual_male_female_no_volumetric_interference": all(row["family"] != "NOMINAL" or not row["volumetric_interference"] for row in all_results),
            "yaw_tilt_and_combined_sensitivity_screen_completed": True,
            "tolerance_stack_selected": False,
            "manufacturing_fit_approved": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
        "limitations": [
            "This finite geometry-only rigid-pose screen is not a continuous tolerance proof or a manufacturing fit qualification.",
            "Angles and translations are analyst-selected sensitivity points, not process tolerances, drawing requirements or acceptance limits.",
            "Yaw and tilt are applied to the entire side plate about the local interface centre. The model does not measure actual datum, flatness, perpendicularity or positional capability.",
            "Combined cases are selected illustrative sign combinations, not a statistical, worst-case or Monte Carlo tolerance stack.",
            "The screen excludes size variation, key/mortise dimensional tolerances, edge radii beyond saved candidate geometry, burrs, coating, surface roughness, temperature and elastic deformation.",
            "The 0.996 mm male insertion coupon intentionally excludes the 0.002 mm interface-side and 0.002 mm far-end crop margins; no assembly force or axial clamping behaviour is simulated.",
            "Small positive Boolean volumes at the low-volume near-tangency flag threshold (0.001 mm3) require numerical refinement; they are not treated as a robust production collision margin.",
            "Positive Boolean volume is a geometry collision indicator only; it does not establish contact pressure, force, stress, strength, wear, fatigue or service life.",
            "No material, manufacturing process, fit class or structural design is selected; no physical fit test or loaded operation is validated.",
        ],
    }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("\nSUMMARY", json.dumps({"status": report["status"], "counts": report["counts"], "family_summary": family_summary, "scene_unchanged": report["candidate_scene_unchanged"]}, indent=2), flush=True)


if __name__ == "__main__":
    main()
