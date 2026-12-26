#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build root-only fillet variants for the 6x3 mm deep-embed yaw-stop bosses.

Only the concave boss-to-bridge perimeter edges are bevel-weighted. Dog
contact faces, the 1.5 mm embed, and the 4.0 mm exposed boss height are kept.
Radii are limited to 1.5 mm so the tangent of the root fillet does not enter
the nominal 3 mm-high rotating dog envelope. Geometry study only.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import math
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
DEEP_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_6x3_deep_root_1p5_study_v1.blend"
DEEP_BUILD = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_study_v1.json"
DEEP_VALIDATION = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_study_v1_validation.json"
SOURCE_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_bearing_cartridge_study_v1.json"
BASE_BUILDER_PATH = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_positive_stops_study_v1.py"
VARIANTS = ((0.5, "r0p5"), (1.0, "r1p0"), (1.5, "r1p5"))
DOG_WIDTH_MM = 6.0
DOG_THICKNESS_MM = 3.0
BOSS_RADIAL_MM = 6.0
BOSS_TANGENTIAL_MM = 8.0
BOSS_LOWER_Z_MM = -1.0
ROOT_EMBED_MM = 1.5
BOSS_UPPER_Z_MM = BOSS_LOWER_Z_MM + 4.0 + ROOT_EMBED_MM
BRIDGE_ROOT_Z_MM = BOSS_UPPER_Z_MM - ROOT_EMBED_MM
DOG_UPPER_Z_MM = DOG_THICKNESS_MM / 2.0
DOG_LOWER_Z_MM = -DOG_THICKNESS_MM / 2.0
FILLET_SEGMENTS = 8
EDGE_TOL_MM = 0.01
PLANE_TOL_M = 1e-7
CONTACT_AREA_TOL_MM2 = 0.02


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_base_builder():
    spec = importlib.util.spec_from_file_location("compact_v2_yaw_root_fillet_base_builder", BASE_BUILDER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load base yaw-stop builder: {BASE_BUILDER_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def bounds_in_yoke_mm(obj: bpy.types.Object, yoke: bpy.types.Object) -> tuple[list[float], list[float]]:
    inverse = yoke.matrix_world.inverted()
    points = [inverse @ (obj.matrix_world @ Vector(corner)) for corner in obj.bound_box]
    return (
        [min(float(point[i]) for point in points) * 1000.0 for i in range(3)],
        [max(float(point[i]) for point in points) * 1000.0 for i in range(3)],
    )


def mesh_quality(obj: bpy.types.Object) -> dict[str, Any]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    boundary = sum(len(edge.link_faces) == 1 for edge in bm.edges)
    loose = sum(len(edge.link_faces) == 0 for edge in bm.edges)
    non_manifold = sum(not edge.is_manifold for edge in bm.edges)
    seen: set[int] = set()
    components = 0
    for vertex in bm.verts:
        if vertex.index in seen:
            continue
        components += 1
        seen.add(vertex.index)
        stack = [vertex]
        while stack:
            current = stack.pop()
            for edge in current.link_edges:
                other = edge.other_vert(current)
                if other.index not in seen:
                    seen.add(other.index)
                    stack.append(other)
    volume = abs(float(bm.calc_volume(signed=True))) * abs(float(obj.matrix_world.to_3x3().determinant())) * 1e9
    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "boundary_edges": boundary,
        "loose_edges": loose,
        "non_manifold_edges": non_manifold,
        "connected_components": components,
        "volume_mm3": round(volume, 6),
        "closed_manifold": boundary == 0 and loose == 0 and non_manifold == 0,
        "single_component": components == 1,
        "positive_volume": volume > 0.0,
    }
    bm.free()
    return result


def clip_polygon_z(poly: list[tuple[float, float]], bound: float, keep_less: bool) -> list[tuple[float, float]]:
    if not poly:
        return []
    out: list[tuple[float, float]] = []
    for index, point in enumerate(poly):
        following = poly[(index + 1) % len(poly)]
        inside = point[1] <= bound + 1e-8 if keep_less else point[1] >= bound - 1e-8
        next_inside = following[1] <= bound + 1e-8 if keep_less else following[1] >= bound - 1e-8
        if inside:
            out.append(point)
        if inside != next_inside:
            ratio = (bound - point[1]) / (following[1] - point[1])
            out.append((point[0] + ratio * (following[0] - point[0]), bound))
    return out


def polygon_area_2d(poly: list[tuple[float, float]]) -> float:
    if len(poly) < 3:
        return 0.0
    return abs(sum(
        poly[index][0] * poly[(index + 1) % len(poly)][1]
        - poly[(index + 1) % len(poly)][0] * poly[index][1]
        for index in range(len(poly))
    ) / 2.0)


def contact_face_areas(obj: bpy.types.Object, yoke: bpy.types.Object, centres: dict[str, list[float]]) -> list[dict[str, Any]]:
    inverse = yoke.matrix_world.inverted()
    results = []
    for label, centre in centres.items():
        cx, cy = float(centre[0]), float(centre[1])
        hx, hy = (BOSS_RADIAL_MM / 2.0, BOSS_TANGENTIAL_MM / 2.0) if label == "start" else (BOSS_TANGENTIAL_MM / 2.0, BOSS_RADIAL_MM / 2.0)
        sides = (
            ("x_min", "x", cx - hx, cy - hy, cy + hy, 2.0 * hy),
            ("x_max", "x", cx + hx, cy - hy, cy + hy, 2.0 * hy),
            ("y_min", "y", cy - hy, cx - hx, cx + hx, 2.0 * hx),
            ("y_max", "y", cy + hy, cx - hx, cx + hx, 2.0 * hx),
        )
        for side, axis, plane, along_min, along_max, side_length in sides:
            area = 0.0
            face_count = 0
            for polygon in obj.data.polygons:
                points = [inverse @ (obj.matrix_world @ obj.data.vertices[index].co) for index in polygon.vertices]
                normal_axis = 0 if axis == "x" else 1
                if not all(abs(float(point[normal_axis]) * 1000.0 - plane) < 1e-3 for point in points):
                    continue
                along = [float(point[1 if axis == "x" else 0]) * 1000.0 for point in points]
                if min(along) < along_min - 1e-3 or max(along) > along_max + 1e-3:
                    continue
                profile = [(along[index], float(points[index].z) * 1000.0) for index in range(len(points))]
                profile = clip_polygon_z(profile, DOG_UPPER_Z_MM, True)
                profile = clip_polygon_z(profile, BOSS_LOWER_Z_MM, False)
                face_area = polygon_area_2d(profile)
                if face_area > 1e-8:
                    area += face_area
                    face_count += 1
            expected_area = side_length * (DOG_UPPER_Z_MM - BOSS_LOWER_Z_MM)
            results.append({
                "boss_end": label,
                "side": side,
                "flat_contact_face_area_mm2_in_dog_vertical_band": round(area, 6),
                "expected_unfilleted_face_area_mm2": round(expected_area, 6),
                "face_count": face_count,
                "area_preserved": abs(area - expected_area) <= CONTACT_AREA_TOL_MM2,
            })
    return results


def select_root_edges(obj: bpy.types.Object, yoke: bpy.types.Object, centres: dict[str, list[float]]) -> tuple[set[int], list[dict[str, Any]]]:
    inverse = yoke.matrix_world.inverted()
    selected: set[int] = set()
    boss_rows = []
    for label, centre in centres.items():
        cx, cy = float(centre[0]), float(centre[1])
        hx, hy = (BOSS_RADIAL_MM / 2.0, BOSS_TANGENTIAL_MM / 2.0) if label == "start" else (BOSS_TANGENTIAL_MM / 2.0, BOSS_RADIAL_MM / 2.0)
        indices: list[int] = []
        lengths: list[float] = []
        for edge in obj.data.edges:
            vertex_a = obj.data.vertices[edge.vertices[0]].co
            vertex_b = obj.data.vertices[edge.vertices[1]].co
            point_a = inverse @ (obj.matrix_world @ vertex_a)
            point_b = inverse @ (obj.matrix_world @ vertex_b)
            if abs(float(point_a.z) - BRIDGE_ROOT_Z_MM * 0.001) > PLANE_TOL_M or abs(float(point_b.z) - BRIDGE_ROOT_Z_MM * 0.001) > PLANE_TOL_M:
                continue
            ax, ay = float(point_a.x) * 1000.0, float(point_a.y) * 1000.0
            bx, by = float(point_b.x) * 1000.0, float(point_b.y) * 1000.0
            def inside(x: float, y: float) -> bool:
                return cx - hx - EDGE_TOL_MM <= x <= cx + hx + EDGE_TOL_MM and cy - hy - EDGE_TOL_MM <= y <= cy + hy + EDGE_TOL_MM
            if not (inside(ax, ay) and inside(bx, by)):
                continue
            on_x_side = abs(abs(ax - cx) - hx) <= EDGE_TOL_MM and abs(abs(bx - cx) - hx) <= EDGE_TOL_MM
            on_y_side = abs(abs(ay - cy) - hy) <= EDGE_TOL_MM and abs(abs(by - cy) - hy) <= EDGE_TOL_MM
            if not (on_x_side or on_y_side):
                continue
            indices.append(int(edge.index))
            lengths.append(float((vertex_a - vertex_b).length) * 1000.0)
        perimeter = sum(lengths)
        if not indices or abs(perimeter - 2.0 * (2.0 * hx + 2.0 * hy)) > 0.02:
            raise RuntimeError(f"Root perimeter selection incomplete for {obj.name} {label}: {len(indices)} edges / {perimeter:.6f} mm")
        if selected.intersection(indices):
            raise RuntimeError(f"Overlapping root edge selections in {obj.name}: {label}")
        selected.update(indices)
        boss_rows.append({
            "boss_end": label,
            "selected_root_edge_count": len(indices),
            "selected_root_edge_length_sum_mm": round(perimeter, 6),
            "expected_rectangular_perimeter_mm": round(2.0 * (2.0 * hx + 2.0 * hy), 6),
            "root_plane_yoke_local_mm": BRIDGE_ROOT_Z_MM,
            "boss_centre_yoke_local_mm": [cx, cy, float(centre[2])],
            "half_extent_x_mm": hx,
            "half_extent_y_mm": hy,
        })
    return selected, boss_rows


def mesh_signature(obj: bpy.types.Object) -> str:
    digest = hashlib.sha256()
    for vertex in obj.data.vertices:
        digest.update((float(vertex.co.x).hex() + "," + float(vertex.co.y).hex() + "," + float(vertex.co.z).hex() + ";").encode())
    for polygon in obj.data.polygons:
        digest.update((",".join(str(int(index)) for index in polygon.vertices) + ";").encode())
    return digest.hexdigest()


def main() -> None:
    for path in (DEEP_SCENE, DEEP_BUILD, DEEP_VALIDATION, SOURCE_REPORT):
        if not path.is_file():
            raise FileNotFoundError(path)
    deep_build = json.loads(DEEP_BUILD.read_text(encoding="utf-8"))
    deep_validation = json.loads(DEEP_VALIDATION.read_text(encoding="utf-8"))
    deep_hash = sha256(DEEP_SCENE)
    if deep_hash != deep_build.get("output_scene_sha256") or deep_validation.get("scene_sha256") != deep_hash or deep_validation.get("all_checks_passed") is not True:
        raise RuntimeError("Deep-root source scene/report/independent validation must match and pass.")
    if abs(BRIDGE_ROOT_Z_MM - (BOSS_UPPER_Z_MM - ROOT_EMBED_MM)) > 1e-9:
        raise RuntimeError("Root plane and embed datums are inconsistent.")
    if max(radius for radius, _ in VARIANTS) > DOG_UPPER_Z_MM:
        raise RuntimeError("Root fillet radius would enter the nominal dog contact-height band.")

    base = load_base_builder()
    source_report = json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
    source_modules = source_report["system"]["modules"]
    build_module_records = deep_build["stop_architecture"]["module_positions"]
    if len(source_modules) != 8 or len(build_module_records) != 8:
        raise RuntimeError("Exactly eight independently validated yaw modules are required.")

    source_spindle_signatures = {}
    bpy.ops.wm.open_mainfile(filepath=str(DEEP_SCENE))
    for module in source_modules:
        sx, sy = int(module["sx"]), int(module["sy"])
        spindle_name = f"YAW_ROTATING_SPINDLE_D10 | {module['robot']} | sx{sx:+d} sy{sy:+d}"
        source_spindle_signatures[spindle_name] = mesh_signature(bpy.data.objects[spindle_name])

    outputs = []
    for radius_mm, radius_tag in VARIANTS:
        bpy.ops.wm.open_mainfile(filepath=str(DEEP_SCENE))
        scene = bpy.context.scene
        bridge_records = []
        all_root_edges = 0
        for module_record in build_module_records:
            yoke = bpy.data.objects[module_record["yoke"]]
            bridge = bpy.data.objects[module_record["bridge"]]
            centres = module_record["stop_boss_centres_yoke_local_mm"]
            before = mesh_quality(bridge)
            selected, boss_edges = select_root_edges(bridge, yoke, centres)
            attr = bridge.data.attributes.get("bevel_weight_edge")
            if attr is None:
                attr = bridge.data.attributes.new(name="bevel_weight_edge", type="FLOAT", domain="EDGE")
            if len(attr.data) != len(bridge.data.edges):
                raise RuntimeError(f"Bevel weight attribute does not cover all edges on {bridge.name}")
            for datum in attr.data:
                datum.value = 0.0
            for edge_index in selected:
                attr.data[edge_index].value = 1.0
            modifier = bridge.modifiers.new(f"YAW_STOP_ROOT_FILLET_{radius_tag}", "BEVEL")
            modifier.limit_method = "WEIGHT"
            modifier.width = radius_mm * 0.001
            modifier.segments = FILLET_SEGMENTS
            modifier.profile = 0.5
            modifier.harden_normals = True
            # Tiny mesh-split root edges at the rectangle corners would clamp
            # every candidate to the same sub-0.1 mm radius. Disable automatic
            # overlap clamping, then require manifold and contact-area checks.
            modifier.use_clamp_overlap = False
            bpy.context.view_layer.objects.active = bridge
            bridge.select_set(True)
            result = bpy.ops.object.modifier_apply(modifier=modifier.name)
            bridge.select_set(False)
            if "FINISHED" not in result:
                raise RuntimeError(f"Root-only fillet could not be applied to {bridge.name}: {result}")
            weight_attr = bridge.data.attributes.get("bevel_weight_edge")
            if weight_attr is not None:
                bridge.data.attributes.remove(weight_attr)
            after = mesh_quality(bridge)
            if not after["closed_manifold"] or not after["single_component"] or not after["positive_volume"]:
                raise RuntimeError(f"Root fillet broke bridge topology: {bridge.name}: {after}")
            contact = contact_face_areas(bridge, yoke, centres)
            if len(contact) != 8 or not all(row["area_preserved"] for row in contact):
                raise RuntimeError(f"Fillet reduced a dog-height contact face on {bridge.name}: {contact}")
            bridge["yaw_stop_root_fillet_radius_mm"] = radius_mm
            bridge["yaw_stop_root_fillet_segments"] = FILLET_SEGMENTS
            bridge["yaw_stop_root_fillet_use_clamp_overlap"] = False
            bridge["yaw_stop_root_fillet_weighted_edge_count"] = len(selected)
            bridge["yaw_stop_root_fillet_scope"] = "concave boss-to-bridge root perimeter edges only"
            bridge["yaw_stop_dog_contact_face_area_preserved"] = True
            bridge_records.append({
                "bridge": bridge.name,
                "yoke": yoke.name,
                "selected_root_edge_count": len(selected),
                "boss_root_edge_selection": boss_edges,
                "mesh_quality_before": before,
                "mesh_quality_after": after,
                "dog_height_contact_face_area_audit": contact,
                "minimum_contact_face_area_margin_mm2": round(min(row["flat_contact_face_area_mm2_in_dog_vertical_band"] - row["expected_unfilleted_face_area_mm2"] for row in contact), 6),
            })
            all_root_edges += len(selected)

        spindle_signatures = {}
        for module in source_modules:
            sx, sy = int(module["sx"]), int(module["sy"])
            spindle_name = f"YAW_ROTATING_SPINDLE_D10 | {module['robot']} | sx{sx:+d} sy{sy:+d}"
            spindle_signatures[spindle_name] = mesh_signature(bpy.data.objects[spindle_name])
        if spindle_signatures != source_spindle_signatures:
            raise RuntimeError("Root fillet operation unexpectedly changed a rotating spindle/dog mesh.")

        scene["study"] = f"compact_v2_mecanum_yaw_stop_root_fillet_{radius_tag}_study_v1"
        scene["status"] = "YAW_STOP_ROOT_FILLET_CAD_GEOMETRY_STUDY_ONLY_NOT_RELEASED"
        scene["yaw_stop_root_fillet_radius_mm"] = radius_mm
        scene["yaw_stop_root_fillet_segments"] = FILLET_SEGMENTS
        scene["yaw_stop_root_fillet_use_clamp_overlap"] = False
        scene["yaw_stop_root_fillet_weighted_edge_count"] = all_root_edges
        scene["yaw_stop_root_fillet_scope"] = "concave boss-to-bridge perimeter edges only"
        scene["yaw_stop_root_fillet_source_deep_root_scene_sha256"] = deep_hash
        scene["yaw_stop_dog_contact_faces_preserved_through_z_mm"] = DOG_UPPER_Z_MM
        scene["yaw_stop_dog_contact_face_area_preserved"] = True
        scene["physical_boss_bridge_joint_defined"] = False
        scene["boss_root_capacity_verified"] = False
        scene["structural_design_approved"] = False
        scene["loaded_motion_authorized"] = False
        scene["vehicle_lifting_authorized"] = False
        scene["manufacturing_release_authorized"] = False

        representative = next(m for m in source_modules if m["robot"] == "Front" and int(m["sx"]) == -1 and int(m["sy"]) == 1)
        render_path = ROOT / "assets/renders/compact_v2_mecanum_yaw_stop_root_fillet_variants_v1" / f"yaw_stop_root_fillet_{radius_tag}.png"
        scene_path = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2" / f"compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_6x3_deep_root_1p5_fillet_{radius_tag}_study_v1.blend"
        report_path = ROOT / "cad/reports/robot" / f"compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_fillet_{radius_tag}_study_v1.json"
        base.RENDER = render_path
        base.render_detail(representative)
        scene_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(scene_path))

        report = copy.deepcopy(deep_build)
        report["study"] = f"compact_v2_mecanum_yaw_stop_root_fillet_{radius_tag}_study_v1"
        report["status"] = "YAW_STOP_ROOT_FILLET_CAD_GEOMETRY_STUDY_BUILT_PENDING_INDEPENDENT_VALIDATION"
        report["source_scene"] = str(DEEP_SCENE.relative_to(ROOT))
        report["source_scene_sha256"] = deep_hash
        report["output_scene"] = str(scene_path.relative_to(ROOT))
        report["output_scene_sha256"] = sha256(scene_path)
        report["output_render"] = str(render_path.relative_to(ROOT))
        report["root_fillet_study"] = {
            "radius_mm": radius_mm,
            "segments": FILLET_SEGMENTS,
            "profile": 0.5,
            "use_clamp_overlap": False,
            "algorithm": "Blender Bevel modifier limited to weighted 90-degree concave boss-to-bridge root perimeter edges; automatic width clamping disabled and resulting topology/contact faces checked independently",
            "bosses_per_module": 2,
            "modules": 8,
            "total_bosses": 16,
            "total_weighted_root_edges": all_root_edges,
            "boss_contact_footprint_mm": [BOSS_RADIAL_MM, BOSS_TANGENTIAL_MM],
            "bridge_root_plane_yoke_local_mm": BRIDGE_ROOT_Z_MM,
            "boss_lower_contact_datum_mm": BOSS_LOWER_Z_MM,
            "dog_vertical_band_yoke_local_mm": [DOG_LOWER_Z_MM, DOG_UPPER_Z_MM],
            "fillet_tangent_plane_yoke_local_mm": BRIDGE_ROOT_Z_MM - radius_mm,
            "contact_face_area_band_mm": [BOSS_LOWER_Z_MM, DOG_UPPER_Z_MM],
            "contact_face_area_preserved_in_build_screen": True,
            "rotating_spindle_meshes_unchanged": True,
            "total_bridge_volume_increment_mm3": round(sum(
                row["mesh_quality_after"]["volume_mm3"] - row["mesh_quality_before"]["volume_mm3"]
                for row in bridge_records
            ), 6),
            "bridge_audits": bridge_records,
            "physical_joint_or_capacity_established": False,
        }
        report["limitations"] = list(report.get("limitations", [])) + [
            f"A {radius_mm:.1f} mm root-only bevel was applied to the concave perimeter between each stop boss and the underside of its support bridge, with automatic bevel-width clamping disabled so the requested radius is retained. Resulting topology and contact faces are independently checked. The rotating dog geometry and the 1.5 mm embed were not modified.",
            "The dog-height flat boss contact faces were checked geometrically over the nominal -1.0 to +1.5 mm vertical band; this does not establish local contact stress, pressure distribution or impact capacity.",
            "The fillet is a CAD geometry study on an ideal Boolean-integrated solid. Material grade, manufacturing process, weld/monolithic interpretation, local stress, fatigue and boss-root capacity remain unresolved.",
            "No loaded motion, vehicle lifting, structural release or manufacturing release is authorized.",
        ]
        report["authorizations"]["root_fillet_geometry_built"] = True
        report["authorizations"]["dog_contact_face_area_geometrically_preserved"] = True
        report["authorizations"]["physical_boss_bridge_joint_defined"] = False
        report["authorizations"]["boss_root_capacity_verified"] = False
        report["authorizations"]["structural_design_approved"] = False
        report["authorizations"]["loaded_motion_authorized"] = False
        report["authorizations"]["vehicle_lifting_authorized"] = False
        report["authorizations"]["manufacturing_release_authorized"] = False
        report["outputs"] = {
            "builder": "simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_stop_root_fillet_variants_v1.py",
            "scene": str(scene_path.relative_to(ROOT)),
            "report": str(report_path.relative_to(ROOT)),
            "render": str(render_path.relative_to(ROOT)),
        }
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        outputs.append({
            "radius_mm": radius_mm,
            "tag": radius_tag,
            "total_weighted_root_edges": all_root_edges,
            "scene": str(scene_path.relative_to(ROOT)),
            "scene_sha256": report["output_scene_sha256"],
            "report": str(report_path.relative_to(ROOT)),
            "render": str(render_path.relative_to(ROOT)),
        })

    print(json.dumps({"status": "ROOT_FILLET_VARIANTS_BUILT_PENDING_INDEPENDENT_VALIDATION", "source_deep_root_scene_sha256": deep_hash, "variants": outputs}, indent=2))


if __name__ == "__main__":
    main()
