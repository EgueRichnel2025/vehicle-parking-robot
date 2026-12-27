#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a geometry-only Mecanum shear-key root-fillet candidate with matching mortise entry reliefs."""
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
SOURCE_SCENE = SCENE_DIR / "compact_v2_platforms_mecanum_integral_positive_shear_key_candidate_v1.blend"
OUTPUT_SCENE = SCENE_DIR / "compact_v2_platforms_mecanum_shear_key_site3_local_relief_candidate_v1.blend"
SOURCE_REPORT = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json"
SOURCE_VALIDATION = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1_validation.json"
OUTPUT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_site3_local_relief_candidate_v1.json"

MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK"
PLATE_PREFIX = "MECANUM_SIDE_PLATE"
FASTENER_PREFIX = "MECANUM_OUTBOARD_DRIVE_FASTENER"
KEY_COUNT = 9
KEY_RADIAL_LENGTH_MM = 5.0
KEY_TANGENTIAL_WIDTH_MM = 3.0
MORTISE_SIDE_CLEARANCE_MM = 0.15
ROOT_FILLET_RADIUS_MM = 0.402
ROOT_FILLET_SEGMENTS = 4
LOCAL_RELIEF_SITE_INDEX = 3
LOCAL_RELIEF_CORNER_CUTBACK_MM = 0.10
LOCAL_SITE_SAMPLE_STEP_MM = 0.025
OTHER_SITE_SAMPLE_STEP_MM = 0.10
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



def rectangle_polygon(half_r, half_t):
    return [(-half_r, -half_t), (half_r, -half_t), (half_r, half_t), (-half_r, half_t)]


def clip_rectangle_corner(half_r, half_t, corner_index, cutback_mm):
    corners = rectangle_polygon(half_r, half_t)
    if corner_index not in range(4):
        raise ValueError(f"Invalid relief corner index: {corner_index}")
    if cutback_mm <= 0 or cutback_mm >= min(2 * half_r, 2 * half_t):
        raise ValueError(f"Invalid local corner cutback: {cutback_mm} mm")
    corner = corners[corner_index]
    previous = corners[(corner_index - 1) % 4]
    following = corners[(corner_index + 1) % 4]

    def point_toward(point):
        length = math.dist(corner, point)
        fraction = cutback_mm / length
        return (corner[0] + (point[0] - corner[0]) * fraction,
                corner[1] + (point[1] - corner[1]) * fraction)

    polygon = []
    for index, point in enumerate(corners):
        if index == corner_index:
            polygon.extend((point_toward(previous), point_toward(following)))
        else:
            polygon.append(point)
    return polygon


def point_in_polygon(x, y, polygon):
    inside = False
    previous = len(polygon) - 1
    for current in range(len(polygon)):
        x0, y0 = polygon[current]
        x1, y1 = polygon[previous]
        if ((y0 > y) != (y1 > y)) and x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-30) + x0:
            inside = not inside
        previous = current
    return inside


def relief_ring_samples(polygon, main_half_r, main_half_t, step_mm):
    min_r = min(point[0] for point in polygon)
    max_r = max(point[0] for point in polygon)
    min_t = min(point[1] for point in polygon)
    max_t = max(point[1] for point in polygon)
    n_r = max(1, math.ceil((max_r - min_r) / step_mm))
    n_t = max(1, math.ceil((max_t - min_t) / step_mm))
    for i in range(n_r + 1):
        dr = min_r + (max_r - min_r) * i / n_r
        for j in range(n_t + 1):
            dt = min_t + (max_t - min_t) * j / n_t
            if point_in_polygon(dr, dt, polygon) and not (abs(dr) <= main_half_r + 1e-9 and abs(dt) <= main_half_t + 1e-9):
                yield dr, dt
    for start, end in zip(polygon, polygon[1:] + polygon[:1]):
        count = max(1, math.ceil(math.dist(start, end) / step_mm))
        for index in range(count + 1):
            fraction = index / count
            dr = start[0] + (end[0] - start[0]) * fraction
            dt = start[1] + (end[1] - start[1]) * fraction
            if not (abs(dr) <= main_half_r + 1e-9 and abs(dt) <= main_half_t + 1e-9):
                yield dr, dt


def detect_unsupported_relief_corner(site, plate_tree, side, interface_y_mm, half_r, half_t):
    angle = math.radians(float(site["key_angle_deg"]))
    ux, uz = math.cos(angle), math.sin(angle)
    tx, tz = -uz, ux
    cx, cz = float(site["key_centre_x_mm"]), float(site["key_centre_z_mm"])
    unsupported = []
    for index, (dr, dt) in enumerate(rectangle_polygon(half_r, half_t)):
        x = cx + dr * ux + dt * tx
        z = cz + dr * uz + dt * tz
        if not face_hit(plate_tree, x, z, side, interface_y_mm, "plate"):
            unsupported.append(index)
    if len(unsupported) != 1:
        raise RuntimeError(f"Site {site['site_index']}: expected exactly one unsupported relief corner, found {unsupported}")
    return unsupported[0]


def append_polygon_prism(vertices, faces, cx_mm, cz_mm, angle_deg, polygon, y_min_mm, y_max_mm):
    angle = math.radians(angle_deg)
    ux, uz = math.cos(angle), math.sin(angle)
    tx, tz = -uz, ux
    base = len(vertices)
    count = len(polygon)
    for y_mm in (y_min_mm, y_max_mm):
        for dr, dt in polygon:
            x_mm = cx_mm + dr * ux + dt * tx
            z_mm = cz_mm + dr * uz + dt * tz
            vertices.append((x_mm / 1000.0, y_mm / 1000.0, z_mm / 1000.0))
    faces.append(tuple(base + index for index in range(count)))
    faces.append(tuple(base + count + index for index in reversed(range(count))))
    for index in range(count):
        following = (index + 1) % count
        faces.append((base + index, base + following, base + count + following, base + count + index))


def create_compound_polygon_prism_object(name, prisms, parent):
    vertices, faces = [], []
    for prism in prisms:
        append_polygon_prism(vertices, faces, *prism)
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
    if source.get("status") != "INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_BUILT_NOT_STRUCTURAL":
        raise RuntimeError("V1 source build report is not in the expected geometry-only state")
    if source_validation.get("status") != "INDEPENDENT_REOPEN_VALIDATION_PASSED_INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_ONLY":
        raise RuntimeError("V1 independent reopen validation has not passed")
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE))
    bpy.context.scene.name = "Mecanum_Shear_Key_Site3_Local_Relief_Candidate_V1"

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
        mouth_prisms = []
        mouth_ring_samples_total = 0
        local_clip_rows = []
        min_counter_gap, min_outer_ligament, min_inner_ligament = float("inf"), float("inf"), float("inf")
        mouth_site_rows = []
        for site in source_row["sites"]:
            cx, cz = float(site["key_centre_x_mm"]), float(site["key_centre_z_mm"])
            angle_deg = float(site["key_angle_deg"])
            half_r = MORTISE_MOUTH_RADIAL_LENGTH_MM / 2
            half_t = MORTISE_MOUTH_TANGENTIAL_WIDTH_MM / 2
            polygon = rectangle_polygon(half_r, half_t)
            corner_index = None
            sample_step = OTHER_SITE_SAMPLE_STEP_MM
            if int(site["site_index"]) == LOCAL_RELIEF_SITE_INDEX:
                corner_index = detect_unsupported_relief_corner(site, plate_tree, identity[2], interface_y, half_r, half_t)
                polygon = clip_rectangle_corner(half_r, half_t, corner_index, LOCAL_RELIEF_CORNER_CUTBACK_MM)
                sample_step = LOCAL_SITE_SAMPLE_STEP_MM
            ring = []
            for dr, dt in relief_ring_samples(
                polygon,
                KEY_RADIAL_LENGTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM,
                KEY_TANGENTIAL_WIDTH_MM / 2 + MORTISE_SIDE_CLEARANCE_MM,
                sample_step,
            ):
                x = cx + dr * math.cos(math.radians(angle_deg)) - dt * math.sin(math.radians(angle_deg))
                z = cz + dr * math.sin(math.radians(angle_deg)) + dt * math.cos(math.radians(angle_deg))
                ring.append((x, z))
            if not ring or not all(face_hit(plate_tree, x, z, identity[2], interface_y, "plate") for x, z in ring):
                raise RuntimeError(f"{identity} site {site['site_index']}: local entry-relief polygon crosses a face opening")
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
            mouth_prisms.append((cx, cz, angle_deg, polygon, relief_y0, relief_y1))
            if corner_index is not None:
                local_clip_rows.append({"site_index": int(site["site_index"]), "corner_index": corner_index,
                                        "corner_cutback_mm": LOCAL_RELIEF_CORNER_CUTBACK_MM,
                                        "sample_pitch_mm": LOCAL_SITE_SAMPLE_STEP_MM,
                                        "polygon_vertex_count": len(polygon)})
            mouth_site_rows.append({
                "site_index": int(site["site_index"]),
                "local_corner_clip_applied": corner_index is not None,
                "local_corner_index": corner_index,
                "local_corner_cutback_mm": LOCAL_RELIEF_CORNER_CUTBACK_MM if corner_index is not None else 0.0,
                "mouth_relief_ring_samples_passed": len(ring),
                "minimum_counterbore_edge_gap_mm": counter_gap,
                "minimum_outer_radial_ligament_mm": outer_ligament,
                "minimum_inner_radial_ligament_mm": inner_ligament,
            })

        mouth_obj = create_compound_polygon_prism_object(f"TEMP_SITE3_LOCAL_MOUTH_RELIEFS_{index:02d}", mouth_prisms, plate.parent)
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
        plate["positive_shear_key_site3_local_corner_clip_count"] = len(local_clip_rows)
        plate["positive_shear_key_site3_local_corner_clip_cutback_mm"] = LOCAL_RELIEF_CORNER_CUTBACK_MM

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
            "mortise_entry_reliefs_cut": len(mouth_prisms),
            "site3_local_corner_clip": local_clip_rows,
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
        print(f"[{index:02d}/16] {identity}: root edges={len(root_edges)}, ΔV={mono_after['signed_volume_mm3']-mono_before['signed_volume_mm3']:.4f} mm³, mouth reliefs={len(mouth_prisms)}, local clips={len(local_clip_rows)}", flush=True)

    bpy.context.scene["mecanum_shear_key_site3_local_relief_candidate_v1"] = True
    bpy.context.scene["root_fillet_radius_mm"] = ROOT_FILLET_RADIUS_MM
    bpy.context.scene["root_fillet_segments"] = ROOT_FILLET_SEGMENTS
    bpy.context.scene["mortise_entry_relief_depth_mm"] = MORTISE_MOUTH_RELIEF_DEPTH_MM
    bpy.context.scene["site3_local_corner_cutback_mm"] = LOCAL_RELIEF_CORNER_CUTBACK_MM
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
        "audit": "compact_v2_mecanum_shear_key_site3_local_relief_candidate_v1",
        "status": "MECANUM_SHEAR_KEY_SITE3_LOCAL_RELIEF_V1_GEOMETRY_BUILT_NOT_STRUCTURAL",
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "output_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "source_v1_report": str(SOURCE_REPORT.relative_to(ROOT)),
        "source_v1_independent_validation": str(SOURCE_VALIDATION.relative_to(ROOT)),
        "counts": {"interfaces": len(interface_rows), "keys_per_interface": KEY_COUNT, "total_root_fillets": len(interface_rows) * KEY_COUNT,
                   "mortise_entry_reliefs_per_interface": KEY_COUNT, "total_mortise_entry_reliefs": len(interface_rows) * KEY_COUNT,
        "site3_local_corner_clips": sum(len(row["site3_local_corner_clip"]) for row in interface_rows)},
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
        "method": {"site3_local_relief": "Each interface's single unsupported outer corner on site 3 is detected against the original side-plate mesh and clipped locally; the other eight reliefs remain rectangular.",
                   "site3_corner_screen_pitch_mm": LOCAL_SITE_SAMPLE_STEP_MM,
                   "other_site_ring_screen_pitch_mm": OTHER_SITE_SAMPLE_STEP_MM,
                   "root_edge_selection": "Only split perimeter edges at the key-root interface plane, identified in each key's radial/tangential frame and verified against the rectangular tongue footprint.",
                   "root_fillet_operation": f"Blender BMesh edge bevel, {ROOT_FILLET_RADIUS_MM:.3f} mm offset, {ROOT_FILLET_SEGMENTS} segments, unclamped; topology checked after each monoblock.",
                   "mortise_relief_operation": f"Boolean difference of shallow {MORTISE_MOUTH_RADIAL_LENGTH_MM:.3f} x {MORTISE_MOUTH_TANGENTIAL_WIDTH_MM:.3f} mm polygonal mouth reliefs; site 3 has one locally clipped corner on each interface.",
                   "face_support_screen": f"Site 3 ring area and boundary at {LOCAL_SITE_SAMPLE_STEP_MM:.3f} mm pitch; other sites at {OTHER_SITE_SAMPLE_STEP_MM:.3f} mm pitch, ray-cast from outside the actual V1 side-plate mating face.",
                   "counterbore_and_ligament_screen": "Conservative radial-corner and point-to-rectangle distance checks on every enlarged mouth."},
        "interfaces": interface_rows,
        "authorizations": {"root_fillet_geometry_created": True, "matching_mortise_entry_reliefs_created": True,
                           "site3_local_corner_clip_created_on_all_16_interfaces": sum(len(row["site3_local_corner_clip"]) for row in interface_rows) == 16,
                           "entry_relief_face_support_screen_passed": True, "counterbore_clearance_screen_passed": all(row["minimum_counterbore_edge_gap_mm"] >= MIN_COUNTERBORE_TO_MOUTH_GAP_MM for row in interface_rows),
                           "radial_ligament_screen_passed": all(row["minimum_outer_radial_ligament_mm"] >= MIN_OUTER_LIGAMENT_MM and row["minimum_inner_radial_ligament_mm"] >= MIN_INNER_LIGAMENT_MM for row in interface_rows),
                           "all_modified_meshes_closed_manifold_single_component": all_meshes_valid,
                           "root_stress_concentration_validated": False, "root_stress_capacity_validated": False,
                           "key_bearing_capacity_validated": False, "side_plate_mortise_bearing_validated": False,
                           "fatigue_validated": False, "joint_strength_validated": False,
                           "structural_release": False, "manufacturing_release": False, "loaded_operation_authorized": False},
        "limitations": [
            "This candidate changes geometry only; no stress concentration factor or material stress has been calculated.",
            "The 0.402 mm root radius is an analyst-selected geometry sensitivity point, not a qualified design radius or manufacturing tolerance.",
            "The shallow enlarged mortise mouth is a clearance relief, not a contact or strength feature; the main 5.3 x 3.3 mm mortise remains 1.2 mm deep.",
            "A 0.10 mm local corner clip is an exploratory geometry adjustment for the nominal site-3 opening; it is not a positional tolerance or production allowance.",
            "The site-3 local support screen uses a 0.025 mm grid; other sites use 0.10 mm. Discrete sampling does not prove continuous face support.",
            "The 0.15 mm nominal main-mortise side clearance is retained below the shallow entry relief; fit, tolerance stack and actual engagement remain unqualified.",
            "Boolean/manifold topology does not establish absence of all self-intersections, surface defects, stress concentrations, fatigue damage or manufacturing constraints.",
            "No alloy, temper, certified allowable, drive torque ceiling or validated key load-sharing distribution is available.",
            "No structural, manufacturing or loaded-operation release is authorized."],
    }
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "counts": report["counts"], "all_meshes_valid": all_meshes_valid,
                      "site3_local_corner_clips": sum(len(row["site3_local_corner_clip"]) for row in interface_rows),
                      "min_counterbore_gap_mm": min(row["minimum_counterbore_edge_gap_mm"] for row in interface_rows),
                      "min_outer_ligament_mm": min(row["minimum_outer_radial_ligament_mm"] for row in interface_rows),
                      "min_inner_ligament_mm": min(row["minimum_inner_radial_ligament_mm"] for row in interface_rows)}, indent=2), flush=True)


if __name__ == "__main__":
    main()
