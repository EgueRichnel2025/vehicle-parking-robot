#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build an isolated nine-lug positive shear-key geometry candidate on every Mecanum interface."""
from __future__ import annotations
import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE_DIR = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
SOURCE_SCENE = SCENE_DIR / "compact_v2_platforms_mecanum_outboard_drive_threaded_captive_nut_candidate_v4.blend"
OUTPUT_SCENE = SCENE_DIR / "compact_v2_platforms_mecanum_integral_positive_shear_key_candidate_v1.blend"
V4_VALIDATION = ROOT / "simulation/results/compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v4_validation.json"
OUTPUT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json"

MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK"
PLATE_PREFIX = "MECANUM_SIDE_PLATE"
FASTENER_PREFIX = "MECANUM_OUTBOARD_DRIVE_FASTENER"
KEY_COUNT = 9
KEY_PITCH_RADIUS_MM = 35.0
KEY_RADIAL_LENGTH_MM = 5.0
KEY_TANGENTIAL_WIDTH_MM = 3.0
KEY_PROJECTION_MM = 1.0
KEY_ROOT_OVERLAP_MM = 0.10
MORTISE_SIDE_CLEARANCE_MM = 0.15
MORTISE_DEPTH_CLEARANCE_MM = 0.20
MORTISE_RADIAL_LENGTH_MM = KEY_RADIAL_LENGTH_MM + 2 * MORTISE_SIDE_CLEARANCE_MM
MORTISE_TANGENTIAL_WIDTH_MM = KEY_TANGENTIAL_WIDTH_MM + 2 * MORTISE_SIDE_CLEARANCE_MM
MORTISE_DEPTH_MM = KEY_PROJECTION_MM + MORTISE_DEPTH_CLEARANCE_MM
FASTENER_COUNTERBORE_RADIUS_MM = 8.4 / 2
MIN_COUNTERBORE_TO_MORTISE_GAP_MM = 1.0
PLATE_OUTER_RADIUS_MM = 87.4 / 2
PLATE_CENTRAL_BORE_RADIUS_MM = 38.2 / 2
MIN_OUTER_LIGAMENT_MM = 2.0
MIN_INNER_LIGAMENT_MM = 2.0
FACE_SAMPLE_STEP_MM = 0.5
FACE_SAMPLE_OFFSET_MM = 0.05
FACE_SAMPLE_DEPTH_MM = 0.15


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
            yield cx + dr * ux + dt * tx, cz + dr * uz + dt * tz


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
            x_mm = cx_mm + dr * ux + dt * tx
            z_mm = cz_mm + dr * uz + dt * tz
            vertices.append((x_mm / 1000.0, y_mm / 1000.0, z_mm / 1000.0))
    faces.extend((
        (base, base + 1, base + 2, base + 3),
        (base + 4, base + 7, base + 6, base + 5),
        (base, base + 4, base + 5, base + 1),
        (base + 1, base + 5, base + 6, base + 2),
        (base + 2, base + 6, base + 7, base + 3),
        (base + 3, base + 7, base + 4, base),
    ))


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
    # All source interface meshes use identity matrix_local; the parent carries vehicle placement.
    obj.matrix_local = Matrix.Identity(4)
    return obj


def apply_boolean(target, cutter, operation, name):
    modifier = target.modifiers.new(name, "BOOLEAN")
    modifier.operation = operation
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
    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "connected_components": components,
        "nonmanifold_edges": sum(not edge.is_manifold for edge in bm.edges),
        "boundary_edges": sum(edge.is_boundary for edge in bm.edges),
        "signed_volume_mm3": bm.calc_volume(signed=True) * 1e9,
    }
    bm.free()
    return result


def main():
    validation = json.loads(V4_VALIDATION.read_text(encoding="utf-8"))
    if validation.get("status") != "INDEPENDENT_REOPEN_VALIDATION_PASSED_OUTBOARD_DRIVE_THREADED_CAPTIVE_NUT_V4_GEOMETRY_ONLY":
        raise RuntimeError("V4 independent geometry validation is not in its expected passed state")
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE))
    scene = bpy.context.scene
    scene.name = "Mecanum_Integral_Positive_Shear_Key_Candidate_V1"

    monoblocks, plates, fasteners = {}, {}, {}
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        prefix = obj.name.split("|")[0].strip()
        if prefix in (MONOBLOCK_PREFIX, PLATE_PREFIX, FASTENER_PREFIX):
            key = object_identity(obj)
            if prefix == MONOBLOCK_PREFIX:
                monoblocks[key] = obj
            elif prefix == PLATE_PREFIX:
                plates[key] = obj
            elif prefix == FASTENER_PREFIX:
                fasteners.setdefault(key, []).append(obj)
    if not (len(monoblocks) == len(plates) == len(fasteners) == 16):
        raise RuntimeError(f"Expected 16 matched interfaces; found {len(monoblocks)}/{len(plates)}/{len(fasteners)}")

    interface_rows = []
    for index, key in enumerate(sorted(monoblocks), start=1):
        mono, plate = monoblocks[key], plates[key]
        site_objects = sorted(fasteners[key], key=lambda obj: int(obj["reference_candidate_index"]))
        side = key[2]
        if len(site_objects) != KEY_COUNT:
            raise RuntimeError(f"{key}: expected {KEY_COUNT} fastener sites; got {len(site_objects)}")
        interface_y = interface_plane_mm(mono, side)
        plate_ys = [vert.co.y * 1000.0 for vert in plate.data.vertices]
        plate_plane = min(plate_ys) if side == "LEFT" else max(plate_ys)
        if abs(interface_y - plate_plane) > 0.001:
            raise RuntimeError(f"{key}: side-plate/monoblock planes do not coincide")

        mono_tree, plate_tree = mesh_tree(mono), mesh_tree(plate)
        tongues, mortises, site_rows = [], [], []
        for site_obj in site_objects:
            bx = float(site_obj["centre_x_mm"])
            bz = float(site_obj["centre_z_mm"])
            bolt_radius = math.hypot(bx, bz)
            angle_deg = math.degrees(math.atan2(bz, bx)) % 360.0
            cx = KEY_PITCH_RADIUS_MM * bx / bolt_radius
            cz = KEY_PITCH_RADIUS_MM * bz / bolt_radius

            # Root footprint must exist on the true monoblock interface face.
            mono_points = list(rectangle_samples(cx, cz, angle_deg, KEY_RADIAL_LENGTH_MM, KEY_TANGENTIAL_WIDTH_MM))
            if not all(face_hit(mono_tree, x, z, side, interface_y, "mono") for x, z in mono_points):
                raise RuntimeError(f"{key} site {site_obj['reference_candidate_index']}: tongue root is not fully backed at the contact face")
            # Expanded mortise footprint must be fully backed on the mating side-plate face.
            slot_points = list(rectangle_samples(cx, cz, angle_deg, MORTISE_RADIAL_LENGTH_MM, MORTISE_TANGENTIAL_WIDTH_MM))
            if not all(face_hit(plate_tree, x, z, side, interface_y, "plate") for x, z in slot_points):
                raise RuntimeError(f"{key} site {site_obj['reference_candidate_index']}: mortise crosses a face opening or unsupported edge")

            bolt_clearances = []
            for other in site_objects:
                ox, oz = float(other["centre_x_mm"]), float(other["centre_z_mm"])
                gap = rectangle_point_gap_mm(cx, cz, angle_deg, MORTISE_RADIAL_LENGTH_MM, MORTISE_TANGENTIAL_WIDTH_MM, ox, oz) - FASTENER_COUNTERBORE_RADIUS_MM
                bolt_clearances.append(gap)
            min_counterbore_gap = min(bolt_clearances)
            if min_counterbore_gap < MIN_COUNTERBORE_TO_MORTISE_GAP_MM:
                raise RuntimeError(f"{key} site {site_obj['reference_candidate_index']}: mortise too close to M3 counterbore ({min_counterbore_gap:.3f} mm)")

            corner_radius = math.hypot(MORTISE_RADIAL_LENGTH_MM / 2, MORTISE_TANGENTIAL_WIDTH_MM / 2)
            outer_ligament = PLATE_OUTER_RADIUS_MM - (KEY_PITCH_RADIUS_MM + corner_radius)
            inner_ligament = (KEY_PITCH_RADIUS_MM - corner_radius) - PLATE_CENTRAL_BORE_RADIUS_MM
            if outer_ligament < MIN_OUTER_LIGAMENT_MM or inner_ligament < MIN_INNER_LIGAMENT_MM:
                raise RuntimeError(f"{key} site {site_obj['reference_candidate_index']}: radial ligament screen failed")

            if side == "LEFT":
                tongue_y0, tongue_y1 = interface_y - KEY_ROOT_OVERLAP_MM, interface_y + KEY_PROJECTION_MM
                mortise_y0, mortise_y1 = interface_y - 0.02, interface_y + MORTISE_DEPTH_MM
            else:
                tongue_y0, tongue_y1 = interface_y - KEY_PROJECTION_MM, interface_y + KEY_ROOT_OVERLAP_MM
                mortise_y0, mortise_y1 = interface_y - MORTISE_DEPTH_MM, interface_y + 0.02
            tongues.append((cx, cz, angle_deg, KEY_RADIAL_LENGTH_MM, KEY_TANGENTIAL_WIDTH_MM, tongue_y0, tongue_y1))
            mortises.append((cx, cz, angle_deg, MORTISE_RADIAL_LENGTH_MM, MORTISE_TANGENTIAL_WIDTH_MM, mortise_y0, mortise_y1))
            site_rows.append({
                "site_index": int(site_obj["reference_candidate_index"]),
                "source_fastener_centre_x_mm": bx,
                "source_fastener_centre_z_mm": bz,
                "key_centre_x_mm": cx,
                "key_centre_z_mm": cz,
                "key_angle_deg": angle_deg,
                "key_pitch_radius_mm": KEY_PITCH_RADIUS_MM,
                "minimum_counterbore_edge_gap_mm": min_counterbore_gap,
                "minimum_outer_radial_ligament_mm": outer_ligament,
                "minimum_inner_radial_ligament_mm": inner_ligament,
                "monoblock_face_samples_passed": len(mono_points),
                "side_plate_mortise_face_samples_passed": len(slot_points),
            })

        lug_obj = create_compound_box_object(f"TEMP_POSITIVE_KEYS_{index:02d}", tongues, mono.parent)
        slot_obj = create_compound_box_object(f"TEMP_POSITIVE_KEY_MORTISES_{index:02d}", mortises, plate.parent)
        before_mono = mesh_topology(mono)
        before_plate = mesh_topology(plate)
        apply_boolean(mono, lug_obj, "UNION", f"INTEGRAL_POSITIVE_SHEAR_KEYS_{index:02d}")
        apply_boolean(plate, slot_obj, "DIFFERENCE", f"POSITIVE_SHEAR_KEY_MORTISES_{index:02d}")
        after_mono = mesh_topology(mono)
        after_plate = mesh_topology(plate)

        mono["positive_shear_key_candidate_count"] = KEY_COUNT
        mono["positive_shear_key_pitch_radius_mm"] = KEY_PITCH_RADIUS_MM
        mono["positive_shear_key_radial_length_mm"] = KEY_RADIAL_LENGTH_MM
        mono["positive_shear_key_tangential_width_mm"] = KEY_TANGENTIAL_WIDTH_MM
        mono["positive_shear_key_projection_mm"] = KEY_PROJECTION_MM
        mono["positive_shear_key_geometry_only"] = True
        plate["positive_shear_key_mortise_count"] = KEY_COUNT
        plate["positive_shear_key_mortise_side_clearance_mm"] = MORTISE_SIDE_CLEARANCE_MM
        plate["positive_shear_key_mortise_depth_mm"] = MORTISE_DEPTH_MM
        plate["positive_shear_key_geometry_only"] = True

        interface_rows.append({
            "robot_end": key[0],
            "wheel_position": key[1],
            "face_side": side,
            "monoblock": mono.name,
            "side_plate": plate.name,
            "interface_plane_local_y_mm": interface_y,
            "tongues_added": len(tongues),
            "mortises_cut": len(mortises),
            "minimum_counterbore_edge_gap_mm": min(row["minimum_counterbore_edge_gap_mm"] for row in site_rows),
            "minimum_outer_ligament_mm": min(row["minimum_outer_radial_ligament_mm"] for row in site_rows),
            "minimum_inner_ligament_mm": min(row["minimum_inner_radial_ligament_mm"] for row in site_rows),
            "monoblock_topology_before": before_mono,
            "monoblock_topology_after": after_mono,
            "side_plate_topology_before": before_plate,
            "side_plate_topology_after": after_plate,
            "sites": site_rows,
        })
        print(f"[{index:02d}/16] {key}: added 9 keys and cut 9 mortises; components mono/plate={after_mono['connected_components']}/{after_plate['connected_components']}", flush=True)

    bpy.context.scene["positive_shear_key_candidate_v1"] = True
    bpy.context.scene["positive_shear_key_count_per_interface"] = KEY_COUNT
    bpy.context.scene["positive_shear_key_pitch_radius_mm"] = KEY_PITCH_RADIUS_MM
    bpy.context.scene["structural_release"] = False
    bpy.context.scene["manufacturing_release"] = False
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))

    report = {
        "audit": "compact_v2_mecanum_integral_positive_shear_key_candidate_v1",
        "status": "INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_BUILT_NOT_STRUCTURAL",
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "output_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "source_v4_independent_validation": str(V4_VALIDATION.relative_to(ROOT)),
        "counts": {
            "interfaces": len(interface_rows),
            "keys_per_interface": KEY_COUNT,
            "total_integral_keys": len(interface_rows) * KEY_COUNT,
            "mortises_per_interface": KEY_COUNT,
            "total_mortises": len(interface_rows) * KEY_COUNT,
        },
        "geometry": {
            "key_pitch_radius_mm": KEY_PITCH_RADIUS_MM,
            "key_radial_length_mm": KEY_RADIAL_LENGTH_MM,
            "key_tangential_width_mm": KEY_TANGENTIAL_WIDTH_MM,
            "key_projection_into_side_plate_mm": KEY_PROJECTION_MM,
            "root_overlap_into_monoblock_mm": KEY_ROOT_OVERLAP_MM,
            "mortise_radial_length_mm": MORTISE_RADIAL_LENGTH_MM,
            "mortise_tangential_width_mm": MORTISE_TANGENTIAL_WIDTH_MM,
            "mortise_side_clearance_per_side_mm": MORTISE_SIDE_CLEARANCE_MM,
            "mortise_depth_mm": MORTISE_DEPTH_MM,
            "nominal_axial_clearance_at_mortise_floor_mm": MORTISE_DEPTH_CLEARANCE_MM,
            "side_plate_thickness_mm": 3.0,
            "side_plate_residual_floor_mm": 3.0 - MORTISE_DEPTH_MM,
            "key_bearing_flank_area_per_key_mm2": KEY_RADIAL_LENGTH_MM * KEY_PROJECTION_MM,
            "total_nominal_bearing_flank_area_per_interface_mm2": KEY_COUNT * KEY_RADIAL_LENGTH_MM * KEY_PROJECTION_MM,
        },
        "method": {
            "location_source": "V4 M3 fastener centres; key centres moved radially out to 35 mm while preserving each site's exact polar angle.",
            "contact_face_screen": "0.5 mm grid ray-cast from outside each true mating plane, with only 0.15 mm search depth into the monoblock/plate face.",
            "monoblock_operation": "Boolean union of nine overlapping integral rectangular tongues into each monoblock mesh.",
            "side_plate_operation": "Boolean difference of nine oversized, shallow matching mortises from each side-plate mesh.",
            "boolean_solver": "EXACT",
            "sample_spacing_mm": FACE_SAMPLE_STEP_MM,
        },
        "interfaces": interface_rows,
        "authorizations": {
            "positive_shear_path_geometry_defined": True,
            "all_key_roots_backed_by_mating_face_samples": True,
            "all_mortises_backed_by_mating_face_samples": True,
            "fastener_counterbore_clearance_screen_passed": True,
            "radial_ligament_screen_passed": True,
            "all_modified_meshes_closed_manifold_single_component": all(
                row["monoblock_topology_after"]["connected_components"] == 1
                and row["side_plate_topology_after"]["connected_components"] == 1
                and row["monoblock_topology_after"]["nonmanifold_edges"] == 0
                and row["side_plate_topology_after"]["nonmanifold_edges"] == 0
                and row["monoblock_topology_after"]["boundary_edges"] == 0
                and row["side_plate_topology_after"]["boundary_edges"] == 0
                for row in interface_rows
            ),
            "key_bearing_capacity_validated": False,
            "monoblock_root_stress_validated": False,
            "side_plate_mortise_bearing_validated": False,
            "side_plate_floor_strength_validated": False,
            "fatigue_validated": False,
            "joint_strength_validated": False,
            "loaded_operation_authorized": False,
            "structural_release": False,
            "manufacturing_release": False,
        },
        "limitations": [
            "This is a nominal geometry-only CAD candidate; Boolean topology does not establish strength or manufacturing feasibility.",
            "The 0.15 mm side clearance means key flank bearing begins only after relative movement consumes fit clearance; no key backlash/impact load is qualified.",
            "Equal sharing across nine keys is not assumed for capacity; actual load sharing depends on fit, compliance, tolerances and deformation.",
            "The 1.0 mm key engagement, 6 x 4 mm section and 1.8 mm residual side-plate floor need material-specific bearing, shear, bending, fatigue and local stress checks.",
            "The 0.5 mm face sampling is a screening resolution, not physical metrology; small-scale edge conditions and as-built tolerances are not represented.",
            "No friction contribution is credited and no preload or material is selected.",
            "No structural, manufacturing or loaded-operation release is authorized.",
        ],
    }
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Saved candidate scene: {OUTPUT_SCENE.relative_to(ROOT)}", flush=True)
    print(f"Wrote report: {OUTPUT_REPORT.relative_to(ROOT)}", flush=True)


if __name__ == "__main__":
    main()
