#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Blender stage: export unique dimension-state meshes and pose transforms for OCCT B-Rep audit."""
from __future__ import annotations

import hashlib
import json
import struct
import sys
from pathlib import Path

import bmesh
import bpy

ROOT = Path(__file__).resolve().parents[3]
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import audit_compact_v2_mecanum_key_mortise_dimensional_stack_v1 as dim
import audit_compact_v2_mecanum_dimensional_pose_interaction_v1 as combined


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_ascii_stl(obj, path: Path) -> int:
    """Write triangulated world-coordinate STL in mm with decimal double-readable coordinates."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method="FIXED", ngon_method="EAR_CLIP")
    triangles = []
    for face in bm.faces:
        if len(face.verts) != 3:
            raise RuntimeError(f"STL exporter left a non-triangle face in {obj.name}")
        points = [tuple(float(component) * 1000.0 for component in vertex.co) for vertex in face.verts]
        triangles.append((tuple(float(component) for component in face.normal), points))
    bm.free()
    with path.open("w", encoding="ascii", newline="\n") as stream:
        stream.write(f"solid {path.stem}\n")
        for normal, points in triangles:
            stream.write("  facet normal {:.12g} {:.12g} {:.12g}\n".format(*normal))
            stream.write("    outer loop\n")
            for point in points:
                stream.write("      vertex {:.9f} {:.9f} {:.9f}\n".format(*point))
            stream.write("    endloop\n  endfacet\n")
        stream.write(f"endsolid {path.stem}\n")
    return len(triangles)


def matrix_world_delta_mm(base_world, posed_world):
    delta = posed_world @ base_world.inverted()
    return [
        [float(delta[row][column]) if column < 3 else float(delta[row][column]) * 1000.0 for column in range(4)]
        for row in range(3)
    ]


def main():
    if "--" not in sys.argv:
        raise RuntimeError("Usage: blender -b --python export_compact_v2_mecanum_opencascade_inputs_v1.py -- OUTPUT_DIR")
    output_dir = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    scene_hash_before = sha256(dim.SCENE)

    build = json.loads(dim.BUILD.read_text(encoding="utf-8"))
    validation = json.loads(dim.VALIDATION.read_text(encoding="utf-8"))
    source = json.loads(dim.SOURCE.read_text(encoding="utf-8"))
    combined_report = json.loads(combined.OUTPUT.read_text(encoding="utf-8"))
    if combined_report.get("counts", {}).get("exact_boolean_cases_total") != 140:
        raise RuntimeError("Expected the complete 140-case dimensions/pose source matrix")

    bpy.ops.wm.open_mainfile(filepath=str(dim.SCENE))
    monoblocks, plates = dim.key_objects_by_identity()
    if len(monoblocks) != 16 or len(plates) != 16:
        raise RuntimeError("Expected 16 male/female interfaces")
    build_rows = {(row["robot_end"], row["wheel_position"], row["face_side"]): row for row in build["interfaces"]}
    source_rows = {(row["robot_end"], row["wheel_position"], row["face_side"]): row for row in source["interfaces"]}
    cases = combined.compose_cases()
    dimension_states = combined.dimension_states()
    pose_states = combined.pose_states()
    templates = []

    for template_index, template in enumerate(validation["mesh_pair_templates"], start=1):
        interface_keys = [tuple(item) for item in template["interfaces"]]
        if len(interface_keys) != 4:
            raise RuntimeError("Each saved template must repeat across four interfaces")
        representative = interface_keys[0]
        mono, plate_source = monoblocks[representative], plates[representative]
        if dim.mesh_hash(mono) != template["monoblock_mesh_sha256"] or dim.mesh_hash(plate_source) != template["side_plate_mesh_sha256"]:
            raise RuntimeError(f"Reopened source mesh hash mismatch for {representative}")
        relative = mono.matrix_world.inverted() @ plate_source.matrix_world
        identity_error = max(abs(relative[r][c] - (1.0 if r == c else 0.0)) for r in range(4) for c in range(4))
        if identity_error > 1e-7:
            raise RuntimeError(f"Relative interface transform is not identity for {representative}")

        build_row = build_rows[representative]
        source_row = source_rows[representative]
        sites = source_row["sites"]
        interface_y_mm = float(build_row["interface_plane_local_y_mm"])
        male_template = dim.extract_male_projection(mono, interface_y_mm, representative[2])
        male_template_stats = dim.mesh_stats_and_components(male_template, sites)
        if male_template_stats["connected_components"] != dim.KEY_COUNT or male_template_stats["boundary_edges"] or male_template_stats["nonmanifold_edges"]:
            raise RuntimeError(f"Extracted male template is not nine closed solids: {representative}")

        dimension_meshes = []
        for d_state in dimension_states:
            base_case = next(case for case in cases if case["dimension_state_id"] == d_state["dimension_state_id"] and case["pose_state_id"] == "P0_NOMINAL")
            male = dim.duplicate_mesh(male_template, f"_OCCT_MALE_T{template_index}_{d_state['dimension_state_id']}")
            female = dim.duplicate_mesh(plate_source, f"_OCCT_FEMALE_T{template_index}_{d_state['dimension_state_id']}")
            dim.transform_male_coupon(male, sites, interface_y_mm, representative[2], base_case)
            dim.modify_female_plate(female, sites, interface_y_mm, representative[2], base_case)
            female_check = dim.verify_female_geometry(female, sites, interface_y_mm, representative[2], base_case)
            if not female_check["passed"]:
                raise RuntimeError(f"Female plate failed pre-export geometry check: {base_case['case_id']}")
            male_stats = dim.mesh_stats_and_components(male, sites)
            female_stats = dim.mesh_stats_and_components(female, sites)
            if male_stats["connected_components"] != dim.KEY_COUNT or male_stats["boundary_edges"] or male_stats["nonmanifold_edges"]:
                raise RuntimeError(f"Dimensionally modified male coupon is not nine closed solids: {base_case['case_id']}")

            stem = f"template_{template_index}_{d_state['dimension_state_id']}"
            male_path = output_dir / f"{stem}_male.stl"
            female_path = output_dir / f"{stem}_female_base.stl"
            male_triangles = write_ascii_stl(male, male_path)
            female_triangles = write_ascii_stl(female, female_path)
            base_world = female.matrix_world.copy()
            dimension_meshes.append({
                "dimension_state_id": d_state["dimension_state_id"],
                "male_stl": str(male_path),
                "female_base_stl": str(female_path),
                "male_sha256": sha256(male_path),
                "female_base_sha256": sha256(female_path),
                "male_triangle_count": male_triangles,
                "female_triangle_count": female_triangles,
                "male_mesh_volume_mm3": male_stats["absolute_component_volume_sum_mm3"],
                "female_mesh_volume_mm3": female_stats["absolute_component_volume_sum_mm3"],
                "female_dimension_check": female_check,
                "male_input_components": male_stats["connected_components"],
            })

            case_rows = []
            for pose_state in pose_states:
                case = next(case for case in cases if case["dimension_state_id"] == d_state["dimension_state_id"] and case["pose_state_id"] == pose_state["pose_state_id"])
                posed_female = dim.duplicate_mesh(female, f"_OCCT_POSED_FEMALE_T{template_index}_{case['case_id']}")
                posed_female.matrix_local = combined.pose_matrix(case, interface_y_mm) @ posed_female.matrix_local
                bpy.context.view_layer.update()
                pose_delta_mm = matrix_world_delta_mm(base_world, posed_female.matrix_world.copy())
                case_rows.append({
                    "case_id": case["case_id"],
                    "dimension_state_id": case["dimension_state_id"],
                    "pose_state_id": case["pose_state_id"],
                    "analytical_clearances_mm": {
                        "radial_clearance_per_side": (dim.MORTISE_RADIAL_LENGTH_MM + case["female_radial_delta_mm"] - dim.KEY_RADIAL_LENGTH_MM - case["male_radial_delta_mm"]) / 2,
                        "tangential_clearance_per_side": (dim.MORTISE_TANGENTIAL_WIDTH_MM + case["female_tangential_delta_mm"] - dim.KEY_TANGENTIAL_WIDTH_MM - case["male_tangential_delta_mm"]) / 2,
                        "axial_floor_clearance": (dim.MORTISE_DEPTH_MM + case["female_depth_delta_mm"] - dim.KEY_PROJECTION_MM - case["male_projection_delta_mm"]),
                    },
                    "pose_matrix_world_delta_mm": pose_delta_mm,
                    "pose_parameters": {key: case[key] for key in ("dx_mm", "dz_mm", "yaw_deg", "tilt_x_deg", "tilt_z_deg")},
                })
                bpy.data.objects.remove(posed_female, do_unlink=True)
            dimension_meshes[-1]["pose_cases"] = case_rows
            bpy.data.objects.remove(male, do_unlink=True)
            bpy.data.objects.remove(female, do_unlink=True)
        templates.append({
            "template_index": template_index,
            "representative_interface": list(representative),
            "repeated_interfaces": [list(item) for item in interface_keys],
            "repeat_count": len(interface_keys),
            "relative_transform_max_identity_error": identity_error,
            "interface_y_mm": interface_y_mm,
            "sites": sites,
            "male_template_mesh_stats": male_template_stats,
            "dimension_states": dimension_meshes,
        })
        bpy.data.objects.remove(male_template, do_unlink=True)

    scene_hash_after = sha256(dim.SCENE)
    if scene_hash_before != scene_hash_after:
        raise RuntimeError("Source candidate scene changed during OCCT input export")

    manifest = {
        "audit": "compact_v2_mecanum_opencascade_inputs_v1",
        "status": "BLENDER_GEOMETRY_EXPORTED_FOR_EXTERNAL_OCCT_REFINEMENT",
        "source_scene": str(dim.SCENE.relative_to(ROOT)),
        "source_scene_sha256_before": scene_hash_before,
        "source_scene_sha256_after": scene_hash_after,
        "source_scene_unchanged": scene_hash_before == scene_hash_after,
        "units": "millimetres",
        "stl_format": "ASCII STL with nine decimal places in mm; transformed object world coordinates are baked into vertices.",
        "templates": templates,
        "counts": {
            "interfaces": 16,
            "unique_mesh_pair_templates": 4,
            "interfaces_covered_by_templates": 16,
            "key_sites": 144,
            "dimension_states": len(dimension_states),
            "pose_states": len(pose_states),
            "unique_male_base_meshes": sum(len(row["dimension_states"]) for row in templates),
            "unique_female_base_meshes": sum(len(row["dimension_states"]) for row in templates),
            "pose_transform_cases": sum(len(d["pose_cases"]) for t in templates for d in t["dimension_states"]),
        },
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("OCCT_INPUT_EXPORT_COMPLETE", json.dumps(manifest["counts"], indent=2), "SCENE_UNCHANGED", manifest["source_scene_unchanged"], flush=True)


if __name__ == "__main__":
    main()
