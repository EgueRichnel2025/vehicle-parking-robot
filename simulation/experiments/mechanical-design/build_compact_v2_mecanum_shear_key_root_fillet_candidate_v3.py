#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a geometry-only Mecanum shear-key root-fillet candidate with matching mortise entry reliefs."""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE_DIR = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
SOURCE_SCENE = SCENE_DIR / "compact_v2_platforms_mecanum_integral_positive_shear_key_candidate_v1.blend"
OUTPUT_SCENE = SCENE_DIR / "compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
SOURCE_REPORT = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json"
SOURCE_VALIDATION = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1_validation.json"
OUTPUT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v3.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK"
PLATE_PREFIX = "MECANUM_SIDE_PLATE"
FASTENER_PREFIX = "MECANUM_OUTBOARD_DRIVE_FASTENER"
KEY_COUNT = 9
KEY_RADIAL_LENGTH_MM = 5.0
KEY_TANGENTIAL_WIDTH_MM = 3.0
MORTISE_SIDE_CLEARANCE_MM = 0.15
ROOT_FILLET_RADIUS_MM = 0.175
ROOT_FILLET_SEGMENTS = 4
MORTISE_MOUTH_RADIAL_LENGTH_MM = KEY_RADIAL_LENGTH_MM + 2 * (MORTISE_SIDE_CLEARANCE_MM + ROOT_FILLET_RADIUS_MM)
MORTISE_MOUTH_TANGENTIAL_WIDTH_MM = KEY_TANGENTIAL_WIDTH_MM + 2 * (MORTISE_SIDE_CLEARANCE_MM + ROOT_FILLET_RADIUS_MM)
MORTISE_MOUTH_RELIEF_DEPTH_MM = ROOT_FILLET_RADIUS_MM
FASTENER_COUNTERBORE_RADIUS_MM = 8.4 / 2
MIN_COUNTERBORE_TO_MOUTH_GAP_MM = 1.0
PLATE_OUTER_RADIUS_MM = 87.4 / 2
PLATE_CENTRAL_BORE_RADIUS_MM = 38.2 / 2
MIN_OUTER_LIGAMENT_MM = 2.0
MIN_INNER_LIGAMENT_MM = 2.0
FACE_SAMPLE_STEP_MM = 0.5
FACE_SAMPLE_OFFSET_MM = 0.05
FACE_SAMPLE_DEPTH_MM = 0.15
ROOT_EDGE_PLANE_TOLERANCE_M = 1e-7
ROOT_EDGE_FOOTPRINT_TOLERANCE_MM = 0.02


def object_identity(obj):
    parts = [part.strip() for part in obj.name.split("|")]
    if len(parts) < 4:
        raise RuntimeError(f"Unrecognized interface object name: {obj.name}")
    return tuple(parts[1:4])


def mesh_tree(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    return tree


def interface_plane_mm(monoblock, side):
    ys = [vert.co.y * 1000.0 for vert in monoblock.data.vertices]
    return max(ys) if side == "LEFT" else min(ys)


def face_hit(tree, x_mm, z_mm, side, interface_y_mm, component):
    if side == "LEFT":
        start_y = interface_y_mm + FACE_SAMPLE_OFFSET_MM if component == "mono" else interface_y_mm - FACE_SAMPLE_OFFSET_MM
        direction_y = -1.0 if component == "mono" else 1.0
    else:
        start_y = interface_y_mm - FACE_SAMPLE_OFFSET_MM if component == "mono" else interface_y_mm + FACE_SAMPLE_OFFSET_MM
        direction_y = 1.0 if component == "mono" else -1.0
    hit, _normal, _index, _distance = tree.ray_cast(
        Vector((x_mm / 1000.0, start_y / 1000.0, z_mm / 1000.0)),
        Vector((0.0, direction_y, 0.0)),
        FACE_SAMPLE_DEPTH_MM / 1000.0,
    )
    return hit is not None


def rectangle_samples(cx, cz, angle_deg, radial_length, tangential_width):
    angle = math.radians(angle_deg)
    ux, uz = math.cos(angle), math.sin(angle)
    tx, tz = -uz, ux
    n_radial = max(1, math.ceil(radial_length / FACE_SAMPLE_STEP_MM))
    n_tangent = max(1, math.ceil(tangential_width / FACE_SAMPLE_STEP_MM))
    for i in range(n_radial + 1):
        dr = -radial_length / 2 + radial_length * i / n_radial
        for j in range(n_tangent + 1):
            dt = -tangential_width / 2 + tangential_width * j / n_tangent
            yield dr, dt, cx + dr * ux + dt * tx, cz + dr * uz + dt * tz


def rectangle_point_gap_mm(cx, cz, angle_deg, radial_length, tangential_width, px, pz):
    angle = math.radians(angle_deg)
    ux, uz = math.cos(angle), math.sin(angle)
    tx, tz = -uz, ux
    dx, dz = px - cx, pz - cz
    dr = dx * ux + dz * uz
    dt = dx * tx + dz * tz
    outside_r = max(abs(dr) - radial_length / 2, 0.0)
    outside_t = max(abs(dt) - tangential_width / 2, 0.0)
    return math.hypot(outside_r, outside_t)


def append_box(vertices, faces, cx_mm, cz_mm, angle_deg, radial_length_mm, tangential_width_mm, y_min_mm, y_max_mm):
    angle = math.radians(angle_deg)
    ux, uz = math.cos(angle), math.sin(angle)
    tx, tz = -uz, ux
    base = len(vertices)
    for y_mm in (y_min_mm, y_max_mm):
        for dr, dt in (
            (-radial_length_mm / 2, -tangential_width_mm / 2),
            (radial_length_mm / 2, -tangential_width_mm / 2),
            (radial_length_mm / 2, tangential_width_mm / 2),
            (-radial_length_mm / 2, tangential_width_mm / 2),
        ):
            vertices.append(((cx_mm + dr * ux + dt * tx) / 1000.0, y_mm / 1000.0, (cz_mm + dr * uz + dt * tz) / 1000.0))
    faces.extend(((base, base + 1, base + 2, base + 3), (base + 4, base + 7, base + 6, base + 5),
                  (base, base + 4, base + 5, base + 1), (base + 1, base + 5, base + 6, base + 2),
                  (base + 2, base + 6, base + 7, base + 3), (base + 3, base + 7, base + 4, base)))


def create_compound_box_object(name, boxes, parent):
    vertices, faces = [], []
    for box in boxes:
        append_box(vertices, faces, *box)
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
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


def apply_boolean(target, cutter, name):
    modifier = target.modifiers.new(name, "BOOLEAN")
    modifier.operation = "DIFFERENCE"
    modifier.solver = "EXACT"
    modifier.object = cutter
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def mesh_topology(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    unseen = set(bm.verts)
    components = 0
    while unseen:
        components += 1
        stack = [unseen.pop()]
        while stack:
            vert = stack.pop()
            for edge in vert.link_edges:
                other = edge.other_vert(vert)
                if other in unseen:
                    unseen.remove(other)
                    stack.append(other)
    result = {"vertices": len(bm.verts), "edges": len(bm.edges), "faces": len(bm.faces),
              "connected_components": components, "nonmanifold_edges": sum(not edge.is_manifold for edge in bm.edges),
              "boundary_edges": sum(edge.is_boundary for edge in bm.edges), "signed_volume_mm3": bm.calc_volume(signed=True) * 1e9}
    bm.free()
    return result


def select_root_edges(bm, interface_y_mm, sites):
    plane_m = interface_y_mm / 1000.0
    selected = set()
    per_site = []
    for site in sites:
        cx = float(site["key_centre_x_mm"]) / 1000.0
        cz = float(site["key_centre_z_mm"]) / 1000.0
        angle = math.radians(float(site["key_angle_deg"]))
        ux, uz = math.cos(angle), math.sin(angle)
        tx, tz = -uz, ux
        site_edges = []
        for edge in bm.edges:
            va, vb = edge.verts
            if abs(va.co.y - plane_m) > ROOT_EDGE_PLANE_TOLERANCE_M or abs(vb.co.y - plane_m) > ROOT_EDGE_PLANE_TOLERANCE_M:
                continue
            local = []
            for vert in (va, vb):
                dx, dz = vert.co.x - cx, vert.co.z - cz
                dr = (dx * ux + dz * uz) * 1000.0
                dt = (dx * tx + dz * tz) * 1000.0
                local.append((dr, dt))
            on_key_perimeter = True
            for dr, dt in local:
                on_boundary = min(abs(abs(dr) - KEY_RADIAL_LENGTH_MM / 2), abs(abs(dt) - KEY_TANGENTIAL_WIDTH_MM / 2)) <= ROOT_EDGE_FOOTPRINT_TOLERANCE_MM
                if abs(dr) > KEY_RADIAL_LENGTH_MM / 2 + ROOT_EDGE_FOOTPRINT_TOLERANCE_MM or abs(dt) > KEY_TANGENTIAL_WIDTH_MM / 2 + ROOT_EDGE_FOOTPRINT_TOLERANCE_MM or not on_boundary:
                    on_key_perimeter = False
                    break
            if on_key_perimeter and any(abs(face.normal.y) < 0.1 for face in edge.link_faces):
                site_edges.append(edge)
        if len(site_edges) != 8:
            raise RuntimeError(f"{site['site_index']}: expected 8 split perimeter edges at key root, found {len(site_edges)}")
        selected.update(site_edges)
        per_site.append({"site_index": int(site["site_index"]), "root_perimeter_edges": len(site_edges)})
    if len(selected) != len(sites) * 8:
        raise RuntimeError("Duplicate or missing root perimeter edges across key sites")
    return list(selected), per_site


def main():
    source = json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
    source_validation = json.loads(SOURCE_VALIDATION.read_text(encoding="utf-8"))
    source_scene_sha256 = sha256(SOURCE_SCENE)
    if source.get("status") != "INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_BUILT_NOT_STRUCTURAL":
        raise RuntimeError("V1 source build report is not in the expected geometry-only state")
    if source_validation.get("status") != "INDEPENDENT_REOPEN_VALIDATION_PASSED_INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_ONLY":
        raise RuntimeError("V1 independent reopen validation has not passed")
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE))
    bpy.context.scene.name = "Mecanum_Shear_Key_Root_Fillet_Candidate_V3"

    monoblocks, plates, fasteners = {}, {}, {}
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        prefix = obj.name.split("|")[0].strip()
        if prefix in (MONOBLOCK_PREFIX, PLATE_PREFIX, FASTENER_PREFIX):
            identity = object_identity(obj)
            if prefix == MONOBLOCK_PREFIX:
                monoblocks[identity] = obj
            elif prefix == PLATE_PREFIX:
                plates[identity] = obj
            else:
                fasteners.setdefault(identity, []).append(obj)
    if not (len(monoblocks) == len(plates) == len(fasteners) == 16):
        raise RuntimeError(f"Expected 16 matched interfaces; found {len(monoblocks)}/{len(plates)}/{len(fasteners)}")

    interface_rows = []
    for index, source_row in enumerate(source["interfaces"], start=1):
        identity = (source_row["robot_end"], source_row["wheel_position"], source_row["face_side"])
        mono, plate = monoblocks[identity], plates[identity]
        site_objects = sorted(fasteners[identity], key=lambda obj: int(obj["reference_candidate_index"]))
        if len(site_objects) != KEY_COUNT:
            raise RuntimeError(f"{identity}: expected {KEY_COUNT} fastener references")
        interface_y = float(source_row["interface_plane_local_y_mm"])
        mono_before = mesh_topology(mono)
        bm = bmesh.new()
        bm.from_mesh(mono.data)
        bm.normal_update()
        root_edges, edge_rows = select_root_edges(bm, interface_y, source_row["sites"])
        bevel_result = bmesh.ops.bevel(
            bm, geom=root_edges, offset=ROOT_FILLET_RADIUS_MM / 1000.0,
            segments=ROOT_FILLET_SEGMENTS, profile=0.5, affect="EDGES",
            clamp_overlap=False, loop_slide=True,
        )
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mono.data)
        mono.data.update()
        bm.free()
        mono_after = mesh_topology(mono)
        if mono_after["connected_components"] != 1 or mono_after["nonmanifold_edges"] or mono_after["boundary_edges"] or mono_after["signed_volume_mm3"] <= 0:
            raise RuntimeError(f"{identity}: root fillet produced an invalid monoblock mesh")

        plate_tree = mesh_tree(plate)
        mouth_boxes = []
        mouth_ring_samples_total = 0
        min_counter_gap, min_outer_ligament, min_inner_ligament = float("inf"), float("inf"), float("inf")
        mouth_site_rows = []
        for site in source_row["sites"]:
            cx, cz = float(site["key_centre_x_mm"]), float(site["key_centre_z_mm"])
            angle_deg = float(site["key_angle_deg"])
            # The shallow mouth is enlarged by R0.175 plus the retained 0.15 mm nominal side clearance.
            all_samples = list(rectangle_samples(cx, cz, angle_deg, MORTISE_MOUTH_RADIAL_LENGTH_MM, MORTISE_MOUTH_TANGENTIAL_WIDTH_MM))
            ring = []
            for dr, dt, x, z in all_samples:
                in_main_mortise = abs(dr) <= (KEY_RADIAL_LENGTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM + 1e-6) and abs(dt) <= (KEY_TANGENTIAL_WIDTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM + 1e-6)
                if not in_main_mortise:
                    ring.append((x, z))
            if not ring or not all(face_hit(plate_tree, x, z, identity[2], interface_y, "plate") for x, z in ring):
                raise RuntimeError(f"{identity} site {site['site_index']}: enlarged mortise entry relief crosses a face opening")
            mouth_ring_samples_total += len(ring)

            gaps = []
            for other in site_objects:
                ox, oz = float(other["centre_x_mm"]), float(other["centre_z_mm"])
                gaps.append(rectangle_point_gap_mm(cx, cz, angle_deg, MORTISE_MOUTH_RADIAL_LENGTH_MM, MORTISE_MOUTH_TANGENTIAL_WIDTH_MM, ox, oz) - FASTENER_COUNTERBORE_RADIUS_MM)
            counter_gap = min(gaps)
            corner_radius = math.hypot(MORTISE_MOUTH_RADIAL_LENGTH_MM / 2, MORTISE_MOUTH_TANGENTIAL_WIDTH_MM / 2)
            outer_ligament = PLATE_OUTER_RADIUS_MM - (float(source_row["sites"][0]["key_pitch_radius_mm"]) + corner_radius)
            inner_ligament = (float(source_row["sites"][0]["key_pitch_radius_mm"]) - corner_radius) - PLATE_CENTRAL_BORE_RADIUS_MM
            if counter_gap < MIN_COUNTERBORE_TO_MOUTH_GAP_MM:
                raise RuntimeError(f"{identity} site {site['site_index']}: mouth relief too close to counterbore ({counter_gap:.3f} mm)")
            if outer_ligament < MIN_OUTER_LIGAMENT_MM or inner_ligament < MIN_INNER_LIGAMENT_MM:
                raise RuntimeError(f"{identity} site {site['site_index']}: mouth relief radial ligament screen failed")
            min_counter_gap = min(min_counter_gap, counter_gap)
            min_outer_ligament = min(min_outer_ligament, outer_ligament)
            min_inner_ligament = min(min_inner_ligament, inner_ligament)

            if identity[2] == "LEFT":
                relief_y0, relief_y1 = interface_y - 0.02, interface_y + MORTISE_MOUTH_RELIEF_DEPTH_MM
            else:
                relief_y0, relief_y1 = interface_y - MORTISE_MOUTH_RELIEF_DEPTH_MM, interface_y + 0.02
            mouth_boxes.append((cx, cz, angle_deg, MORTISE_MOUTH_RADIAL_LENGTH_MM, MORTISE_MOUTH_TANGENTIAL_WIDTH_MM, relief_y0, relief_y1))
            mouth_site_rows.append({
                "site_index": int(site["site_index"]),
                "mouth_relief_ring_samples_passed": len(ring),
                "minimum_counterbore_edge_gap_mm": counter_gap,
                "minimum_outer_radial_ligament_mm": outer_ligament,
                "minimum_inner_radial_ligament_mm": inner_ligament,
            })

        mouth_obj = create_compound_box_object(f"TEMP_ROOT_FILLET_MOUTH_RELIEFS_{index:02d}", mouth_boxes, plate.parent)
        plate_before = mesh_topology(plate)
        apply_boolean(plate, mouth_obj, f"ROOT_FILLET_MORTISE_ENTRY_RELIEFS_{index:02d}")
        plate_after = mesh_topology(plate)
        if plate_after["connected_components"] != 1 or plate_after["nonmanifold_edges"] or plate_after["boundary_edges"] or plate_after["signed_volume_mm3"] <= 0:
            raise RuntimeError(f"{identity}: entry relief produced an invalid side-plate mesh")

        mono["positive_shear_key_root_fillet_radius_mm"] = ROOT_FILLET_RADIUS_MM
        mono["positive_shear_key_root_fillet_segments"] = ROOT_FILLET_SEGMENTS
        mono["positive_shear_key_root_fillet_geometry_only"] = True
        plate["positive_shear_key_mortise_entry_relief_depth_mm"] = MORTISE_MOUTH_RELIEF_DEPTH_MM
        plate["positive_shear_key_mortise_entry_relief_radial_length_mm"] = MORTISE_MOUTH_RADIAL_LENGTH_MM
        plate["positive_shear_key_mortise_entry_relief_tangential_width_mm"] = MORTISE_MOUTH_TANGENTIAL_WIDTH_MM
        plate["positive_shear_key_mortise_entry_relief_geometry_only"] = True

        interface_rows.append({
            "robot_end": identity[0], "wheel_position": identity[1], "face_side": identity[2],
            "monoblock": mono.name, "side_plate": plate.name,
            "interface_plane_local_y_mm": interface_y,
            "root_fillet_radius_mm": ROOT_FILLET_RADIUS_MM,
            "root_fillet_segments": ROOT_FILLET_SEGMENTS,
            "root_perimeter_edges_beveled": len(root_edges),
            "root_perimeter_edges_by_site": edge_rows,
            "monoblock_volume_before_mm3": mono_before["signed_volume_mm3"],
            "monoblock_volume_after_mm3": mono_after["signed_volume_mm3"],
            "monoblock_volume_delta_mm3": mono_after["signed_volume_mm3"] - mono_before["signed_volume_mm3"],
            "monoblock_topology_after": mono_after,
            "mortise_entry_reliefs_cut": len(mouth_boxes),
            "mortise_entry_relief_radial_length_mm": MORTISE_MOUTH_RADIAL_LENGTH_MM,
            "mortise_entry_relief_tangential_width_mm": MORTISE_MOUTH_TANGENTIAL_WIDTH_MM,
            "mortise_entry_relief_depth_mm": MORTISE_MOUTH_RELIEF_DEPTH_MM,
            "mortise_entry_relief_ring_face_samples_passed": mouth_ring_samples_total,
            "minimum_counterbore_edge_gap_mm": min_counter_gap,
            "minimum_outer_radial_ligament_mm": min_outer_ligament,
            "minimum_inner_radial_ligament_mm": min_inner_ligament,
            "side_plate_topology_before": plate_before,
            "side_plate_topology_after": plate_after,
            "sites": mouth_site_rows,
        })
        print(f"[{index:02d}/16] {identity}: root edges={len(root_edges)}, ΔV={mono_after['signed_volume_mm3']-mono_before['signed_volume_mm3']:.4f} mm³, mouth reliefs={len(mouth_boxes)}", flush=True)

    bpy.context.scene["mecanum_shear_key_root_fillet_candidate_v3"] = True
    bpy.context.scene["root_fillet_radius_mm"] = ROOT_FILLET_RADIUS_MM
    bpy.context.scene["root_fillet_segments"] = ROOT_FILLET_SEGMENTS
    bpy.context.scene["mortise_entry_relief_depth_mm"] = MORTISE_MOUTH_RELIEF_DEPTH_MM
    bpy.context.scene["structural_release"] = False
    bpy.context.scene["manufacturing_release"] = False
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))

    all_meshes_valid = all(
        row["monoblock_topology_after"]["connected_components"] == 1
        and row["side_plate_topology_after"]["connected_components"] == 1
        and row["monoblock_topology_after"]["nonmanifold_edges"] == 0
        and row["side_plate_topology_after"]["nonmanifold_edges"] == 0
        and row["monoblock_topology_after"]["boundary_edges"] == 0
        and row["side_plate_topology_after"]["boundary_edges"] == 0
        for row in interface_rows
    )
    report = {
        "audit": "compact_v2_mecanum_shear_key_root_fillet_candidate_v3",
        "status": "MECANUM_SHEAR_KEY_ROOT_FILLET_V3_GEOMETRY_BUILT_NOT_STRUCTURAL",
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "source_scene_sha256": source_scene_sha256,
        "source_scene_unchanged": sha256(SOURCE_SCENE) == source_scene_sha256,
        "output_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "source_v1_report": str(SOURCE_REPORT.relative_to(ROOT)),
        "source_v1_independent_validation": str(SOURCE_VALIDATION.relative_to(ROOT)),
        "counts": {"interfaces": len(interface_rows), "keys_per_interface": KEY_COUNT, "total_root_fillets": len(interface_rows) * KEY_COUNT,
                   "mortise_entry_reliefs_per_interface": KEY_COUNT, "total_mortise_entry_reliefs": len(interface_rows) * KEY_COUNT},
        "geometry": {"root_fillet_radius_mm": ROOT_FILLET_RADIUS_MM, "root_fillet_segments": ROOT_FILLET_SEGMENTS,
                     "key_radial_length_mm": KEY_RADIAL_LENGTH_MM, "key_tangential_width_mm": KEY_TANGENTIAL_WIDTH_MM,
                     "main_mortise_radial_length_mm": KEY_RADIAL_LENGTH_MM + 2 * MORTISE_SIDE_CLEARANCE_MM,
                     "main_mortise_tangential_width_mm": KEY_TANGENTIAL_WIDTH_MM + 2 * MORTISE_SIDE_CLEARANCE_MM,
                     "main_mortise_side_clearance_per_side_mm": MORTISE_SIDE_CLEARANCE_MM,
                     "mortise_entry_relief_radial_length_mm": MORTISE_MOUTH_RADIAL_LENGTH_MM,
                     "mortise_entry_relief_tangential_width_mm": MORTISE_MOUTH_TANGENTIAL_WIDTH_MM,
                     "mortise_entry_relief_extra_clearance_per_side_mm": ROOT_FILLET_RADIUS_MM,
                     "mortise_entry_relief_depth_mm": MORTISE_MOUTH_RELIEF_DEPTH_MM,
                     "main_mortise_depth_mm": float(source["geometry"]["mortise_depth_mm"]),
                     "side_plate_thickness_mm": 3.0,
                     "side_plate_residual_floor_below_main_mortise_mm": 3.0 - float(source["geometry"]["mortise_depth_mm"]),
                     "side_plate_residual_floor_below_entry_relief_mm": 3.0 - MORTISE_MOUTH_RELIEF_DEPTH_MM},
        "method": {"root_edge_selection": "Only split perimeter edges at the key-root interface plane, identified in each key's radial/tangential frame and verified against the rectangular tongue footprint.",
                   "root_fillet_operation": "Blender BMesh edge bevel, 0.175 mm offset, 4 segments, unclamped; topology checked after each monoblock.",
                   "mortise_relief_operation": "Boolean difference of a shallow 5.65 x 3.65 mm mouth relief around each existing 5.3 x 3.3 mm, 1.2 mm-deep mortise.",
                   "face_support_screen": "0.5 mm grid on the enlarged entry-relief ring, ray-cast from outside the actual V1 side-plate mating face.",
                   "counterbore_and_ligament_screen": "Conservative radial-corner and point-to-rectangle distance checks on every enlarged mouth."},
        "interfaces": interface_rows,
        "authorizations": {"root_fillet_geometry_created": True, "matching_mortise_entry_reliefs_created": True,
                           "entry_relief_face_support_screen_passed": True, "counterbore_clearance_screen_passed": all(row["minimum_counterbore_edge_gap_mm"] >= MIN_COUNTERBORE_TO_MOUTH_GAP_MM for row in interface_rows),
                           "radial_ligament_screen_passed": all(row["minimum_outer_radial_ligament_mm"] >= MIN_OUTER_LIGAMENT_MM and row["minimum_inner_radial_ligament_mm"] >= MIN_INNER_LIGAMENT_MM for row in interface_rows),
                           "all_modified_meshes_closed_manifold_single_component": all_meshes_valid,
                           "root_stress_concentration_validated": False, "root_stress_capacity_validated": False,
                           "key_bearing_capacity_validated": False, "side_plate_mortise_bearing_validated": False,
                           "fatigue_validated": False, "joint_strength_validated": False,
                           "structural_release": False, "manufacturing_release": False, "loaded_operation_authorized": False},
        "limitations": [
            "This candidate changes geometry only; no stress concentration factor or material stress has been calculated.",
            "The 0.175 mm root radius is an analyst-selected geometry sensitivity point, not a qualified design radius or manufacturing tolerance.",
            "The shallow enlarged mortise mouth is a clearance relief, not a contact or strength feature; the main 5.3 x 3.3 mm mortise remains 1.2 mm deep.",
            "The 0.15 mm nominal main-mortise side clearance is retained below the shallow entry relief; fit, tolerance stack and actual engagement remain unqualified.",
            "Boolean/manifold topology does not establish absence of all self-intersections, surface defects, stress concentrations, fatigue damage or manufacturing constraints.",
            "No alloy, temper, certified allowable, drive torque ceiling or validated key load-sharing distribution is available.",
            "No structural, manufacturing or loaded-operation release is authorized."],
    }
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "counts": report["counts"], "all_meshes_valid": all_meshes_valid,
                      "min_counterbore_gap_mm": min(row["minimum_counterbore_edge_gap_mm"] for row in interface_rows),
                      "min_outer_ligament_mm": min(row["minimum_outer_radial_ligament_mm"] for row in interface_rows),
                      "min_inner_ligament_mm": min(row["minimum_inner_radial_ligament_mm"] for row in interface_rows)}, indent=2), flush=True)


if __name__ == "__main__":
    main()
