#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exact-Boolean geometric sensitivity screen for Mecanum key/mortise size and depth stacks."""
from __future__ import annotations

import hashlib
import json
import math
import struct
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
BUILD = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v3.json"
VALIDATION = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v3_validation.json"
SOURCE = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json"
ANGULAR_SCREEN = ROOT / "simulation/results/compact_v2_mecanum_key_fit_angular_combined_screen_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_key_mortise_dimensional_stack_v1.json"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK"
PLATE_PREFIX = "MECANUM_SIDE_PLATE"
KEY_RADIAL_LENGTH_MM = 5.0
KEY_TANGENTIAL_WIDTH_MM = 3.0
KEY_PROJECTION_MM = 1.0
MORTISE_RADIAL_LENGTH_MM = 5.3
MORTISE_TANGENTIAL_WIDTH_MM = 3.3
MORTISE_DEPTH_MM = 1.2
MOUTH_RELIEF_DEPTH_MM = 0.175
PLATE_THICKNESS_MM = 3.0
KEY_COUNT = 9
CROP_NEAR_INTERFACE_MM = 0.002
BOX_OVERLAP_MM = 0.002
FLOOR_FILL_JOIN_OVERLAP_MM = 0.02
VOLUME_EPSILON_MM3 = 1e-8
LOW_VOLUME_FLAG_MM3 = 1e-2
DIMENSION_RAY_TOLERANCE_MM = 0.005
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
    mesh.from_pydata([(x / 1000.0, y / 1000.0, z / 1000.0) for x, y, z in coordinates], [], faces)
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


def make_ring_object(name, parent, site_rows, angle_dims, interface_y_mm, side, q0_mm, q1_mm):
    """Build one closed rectangular annular solid per site in the key's radial/tangent frame."""
    vertices, faces = [], []
    sign = 1.0 if side == "LEFT" else -1.0
    for site in site_rows:
        cx, cz = float(site["key_centre_x_mm"]), float(site["key_centre_z_mm"])
        angle = math.radians(float(site["key_angle_deg"]))
        ux, uz = math.cos(angle), math.sin(angle)
        tx, tz = -uz, ux
        inner_r, inner_t, outer_r, outer_t = angle_dims
        base = len(vertices)
        for q in (q0_mm, q1_mm):
            y = interface_y_mm + sign * q
            for radial, tangential in (
                (-outer_r, -outer_t), (outer_r, -outer_t),
                (outer_r, outer_t), (-outer_r, outer_t),
                (-inner_r, -inner_t), (inner_r, -inner_t),
                (inner_r, inner_t), (-inner_r, inner_t),
            ):
                x = cx + radial * ux + tangential * tx
                z = cz + radial * uz + tangential * tz
                vertices.append((x / 1000.0, y / 1000.0, z / 1000.0))
        # Outer wall, inner wall, top ring and bottom ring, all consistently closed.
        for i in range(4):
            j = (i + 1) % 4
            faces.extend((
                (base + i, base + j, base + 4 + j, base + 4 + i),
                (base + 8 + i, base + 12 + i, base + 12 + j, base + 8 + j),
                (base + 4 + i, base + 4 + j, base + 12 + j, base + 12 + i),
                (base + i, base + 8 + i, base + 8 + j, base + j),
            ))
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


def make_compound_boxes(name, parent, site_rows, boxes, interface_y_mm, side):
    """Create disjoint local boxes per site; each box tuple is (dr0, dr1, dt0, dt1, q0, q1)."""
    vertices, faces = [], []
    sign = 1.0 if side == "LEFT" else -1.0
    for site in site_rows:
        cx, cz = float(site["key_centre_x_mm"]), float(site["key_centre_z_mm"])
        angle = math.radians(float(site["key_angle_deg"]))
        ux, uz = math.cos(angle), math.sin(angle)
        tx, tz = -uz, ux
        for dr0, dr1, dt0, dt1, q0, q1 in boxes:
            base = len(vertices)
            for q in (q0, q1):
                y = interface_y_mm + sign * q
                for dr, dt in ((dr0, dt0), (dr1, dt0), (dr1, dt1), (dr0, dt1)):
                    x = cx + dr * ux + dt * tx
                    z = cz + dr * uz + dt * tz
                    vertices.append((x / 1000.0, y / 1000.0, z / 1000.0))
            # Vertex order is radial/tangential around each q-plane, not the
            # x/z nested-loop order used by make_local_box(). Keep each face
            # perimeter contiguous (0-1-2-3), otherwise the bottom/top faces
            # become bow-ties and a Boolean union can destroy the host plate.
            faces.extend((
                (base, base + 1, base + 2, base + 3),
                (base + 4, base + 7, base + 6, base + 5),
                (base, base + 4, base + 5, base + 1),
                (base + 1, base + 5, base + 6, base + 2),
                (base + 2, base + 6, base + 7, base + 3),
                (base + 3, base + 7, base + 4, base),
            ))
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


def connected_components(bm):
    unseen = set(bm.verts)
    groups = []
    while unseen:
        stack = [unseen.pop()]
        group = set(stack)
        while stack:
            vertex = stack.pop()
            for edge in vertex.link_edges:
                other = edge.other_vert(vertex)
                if other in unseen:
                    unseen.remove(other)
                    group.add(other)
                    stack.append(other)
        groups.append(group)
    return groups


def validate_closed_operand(obj, expected_components, label):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    groups = connected_components(bm)
    result = {
        "vertices": len(bm.verts),
        "faces": len(bm.faces),
        "connected_components": len(groups),
        "boundary_edges": sum(edge.is_boundary for edge in bm.edges),
        "nonmanifold_edges": sum(not edge.is_manifold for edge in bm.edges),
        "signed_volume_mm3": bm.calc_volume(signed=True) * 1e9 if bm.faces else 0.0,
    }
    bm.free()
    if (
        result["connected_components"] != expected_components
        or result["boundary_edges"] != 0
        or result["nonmanifold_edges"] != 0
        or result["signed_volume_mm3"] <= 0
    ):
        raise RuntimeError(f"{label} is not a closed positive-volume manifold: {result}")
    return result


def verify_female_geometry(plate, site_rows, interface_y_mm, side, case):
    female_radial = (MORTISE_RADIAL_LENGTH_MM + float(case["female_radial_delta_mm"])) / 2
    female_tangential = (MORTISE_TANGENTIAL_WIDTH_MM + float(case["female_tangential_delta_mm"])) / 2
    female_depth = MORTISE_DEPTH_MM + float(case["female_depth_delta_mm"])
    bm = bmesh.new()
    bm.from_mesh(plate.data)
    groups = connected_components(bm)
    topology = {
        "vertices": len(bm.verts),
        "faces": len(bm.faces),
        "connected_components": len(groups),
        "boundary_edges": sum(edge.is_boundary for edge in bm.edges),
        "nonmanifold_edges": sum(not edge.is_manifold for edge in bm.edges),
        "signed_volume_mm3": bm.calc_volume(signed=True) * 1e9 if bm.faces else 0.0,
    }
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    if topology["connected_components"] != 1 or topology["boundary_edges"] or topology["nonmanifold_edges"] or topology["signed_volume_mm3"] <= 0:
        raise RuntimeError(f"Modified female plate is not a single closed solid: {topology}")

    sign = 1.0 if side == "LEFT" else -1.0
    q_size_probe = 0.60
    q_depth_probe = 2.00
    rows = []
    errors = []
    for site in site_rows:
        cx, cz = float(site["key_centre_x_mm"]), float(site["key_centre_z_mm"])
        angle = math.radians(float(site["key_angle_deg"]))
        ux, uz = math.cos(angle), math.sin(angle)
        tx, tz = -uz, ux
        origin = (cx / 1000.0, (interface_y_mm + sign * q_size_probe) / 1000.0, cz / 1000.0)
        radial = tree.ray_cast(Vector(origin), Vector((ux, 0.0, uz)), 0.02)
        tangent = tree.ray_cast(Vector(origin), Vector((tx, 0.0, tz)), 0.02)
        floor_origin = (cx / 1000.0, (interface_y_mm + sign * q_depth_probe) / 1000.0, cz / 1000.0)
        floor_hit = tree.ray_cast(Vector(floor_origin), Vector((0.0, -sign, 0.0)), 0.003)
        distances = {
            "radial_half_opening_mm": None if radial[3] is None else radial[3] * 1000.0,
            "tangential_half_opening_mm": None if tangent[3] is None else tangent[3] * 1000.0,
            "floor_depth_mm": None if floor_hit[3] is None else q_depth_probe - floor_hit[3] * 1000.0,
        }
        expected = {
            "radial_half_opening_mm": female_radial,
            "tangential_half_opening_mm": female_tangential,
            "floor_depth_mm": female_depth,
        }
        deltas = {}
        for name, target in expected.items():
            measured = distances[name]
            if measured is None:
                raise RuntimeError(f"Female plate ray failed at site {site['site_index']} for {name}")
            deltas[name] = measured - target
            errors.append(abs(measured - target))
            if abs(measured - target) > DIMENSION_RAY_TOLERANCE_MM:
                raise RuntimeError(
                    f"Female plate dimension verification failed at site {site['site_index']} "
                    f"for {name}: measured={measured:.6f}, expected={target:.6f} mm"
                )
        rows.append({"site_index": int(site["site_index"]), "measured_mm": distances, "expected_mm": expected, "deviation_mm": deltas})
    return {
        "passed": True,
        "mesh_topology": topology,
        "ray_count": len(rows) * 3,
        "ray_tolerance_mm": DIMENSION_RAY_TOLERANCE_MM,
        "maximum_absolute_dimension_error_mm": max(errors, default=0.0),
        "sites": rows,
    }


def transform_male_coupon(coupon, site_rows, interface_y_mm, side, case):
    bm = bmesh.new()
    bm.from_mesh(coupon.data)
    groups = connected_components(bm)
    if len(groups) != KEY_COUNT:
        bm.free()
        raise RuntimeError(f"Expected {KEY_COUNT} male key components before size perturbation; got {len(groups)}")
    sign = 1.0 if side == "LEFT" else -1.0
    radial_factor = (KEY_RADIAL_LENGTH_MM + float(case["male_radial_delta_mm"])) / KEY_RADIAL_LENGTH_MM
    tangential_factor = (KEY_TANGENTIAL_WIDTH_MM + float(case["male_tangential_delta_mm"])) / KEY_TANGENTIAL_WIDTH_MM
    projection_factor = (KEY_PROJECTION_MM + float(case["male_projection_delta_mm"])) / KEY_PROJECTION_MM
    if min(radial_factor, tangential_factor, projection_factor) <= 0:
        bm.free()
        raise RuntimeError("A male dimension variation produced a non-positive scaling factor")
    for group in groups:
        centre_x = sum(vertex.co.x for vertex in group) / len(group) * 1000.0
        centre_z = sum(vertex.co.z for vertex in group) / len(group) * 1000.0
        nearest = min(site_rows, key=lambda row: math.hypot(centre_x - float(row["key_centre_x_mm"]), centre_z - float(row["key_centre_z_mm"])))
        site_distance = math.hypot(centre_x - float(nearest["key_centre_x_mm"]), centre_z - float(nearest["key_centre_z_mm"]))
        if site_distance > SITE_MAPPING_MAX_DISTANCE_MM:
            bm.free()
            raise RuntimeError(f"Male component is not mapped to a key site ({site_distance:.3f} mm)")
        cx, cz = float(nearest["key_centre_x_mm"]), float(nearest["key_centre_z_mm"])
        angle = math.radians(float(nearest["key_angle_deg"]))
        ux, uz = math.cos(angle), math.sin(angle)
        tx, tz = -uz, ux
        for vertex in group:
            x_mm, y_mm, z_mm = vertex.co.x * 1000.0, vertex.co.y * 1000.0, vertex.co.z * 1000.0
            dx, dz = x_mm - cx, z_mm - cz
            dr, dt = dx * ux + dz * uz, dx * tx + dz * tz
            new_x = cx + dr * radial_factor * ux + dt * tangential_factor * tx
            new_z = cz + dr * radial_factor * uz + dt * tangential_factor * tz
            q = sign * (y_mm - interface_y_mm)
            new_y = interface_y_mm + sign * q * projection_factor
            vertex.co = (new_x / 1000.0, new_y / 1000.0, new_z / 1000.0)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(coupon.data)
    coupon.data.update()
    bm.free()


def make_case_specs():
    cases = []

    def add(case_id, family, **kwargs):
        cases.append({
            "case_id": case_id, "family": family,
            "male_radial_delta_mm": 0.0,
            "male_tangential_delta_mm": 0.0,
            "female_radial_delta_mm": 0.0,
            "female_tangential_delta_mm": 0.0,
            "male_projection_delta_mm": 0.0,
            "female_depth_delta_mm": 0.0,
            **kwargs,
        })

    add("NOMINAL", "NOMINAL")
    for axis, label in (("male_radial_delta_mm", "MALE_RADIAL"), ("male_tangential_delta_mm", "MALE_TANGENTIAL")):
        for value in (-0.10, -0.05, 0.05, 0.10):
            add(f"{label}_{value:+.2f}", "MALE_SIZE_ONLY", **{axis: value})
    for axis, label in (("female_radial_delta_mm", "FEMALE_MORTISE_RADIAL"), ("female_tangential_delta_mm", "FEMALE_MORTISE_TANGENTIAL")):
        for value in (-0.10, -0.05, 0.05, 0.10):
            add(f"{label}_{value:+.2f}", "FEMALE_MORTISE_SIZE_ONLY", **{axis: value})
    for axis_m, axis_f, label in (
        ("male_radial_delta_mm", "female_radial_delta_mm", "RADIAL_SIZE_STACK"),
        ("male_tangential_delta_mm", "female_tangential_delta_mm", "TANGENTIAL_SIZE_STACK"),
    ):
        for delta in (0.10, 0.15, 0.16):
            add(f"{label}_MPLUS{delta:.2f}_FMINUS{delta:.2f}", "OPPOSING_SIZE_STACK", **{axis_m: delta, axis_f: -delta})
    for delta in (0.10, 0.15, 0.16, 0.18):
        add(
            f"BOTH_AXES_STACK_{delta:.2f}", "OPPOSING_SIZE_STACK",
            male_radial_delta_mm=delta, male_tangential_delta_mm=delta,
            female_radial_delta_mm=-delta, female_tangential_delta_mm=-delta,
        )
    add("RADIAL_SIZE_STACK_MPLUS0.18_FMINUS0.18", "OPPOSING_SIZE_STACK", male_radial_delta_mm=0.18, female_radial_delta_mm=-0.18)
    add("TANGENTIAL_SIZE_STACK_MPLUS0.18_FMINUS0.18", "OPPOSING_SIZE_STACK", male_tangential_delta_mm=0.18, female_tangential_delta_mm=-0.18)
    for value in (-0.10, -0.05, 0.05, 0.10, 0.12):
        add(f"MALE_PROJECTION_{value:+.2f}", "MALE_PROJECTION_ONLY", male_projection_delta_mm=value)
    for value in (-0.10, -0.05, 0.05, 0.10):
        add(f"FEMALE_MORTISE_DEPTH_{value:+.2f}", "FEMALE_DEPTH_ONLY", female_depth_delta_mm=value)
    add("AXIAL_STACK_MPLUS010_FMINUS010", "AXIAL_DEPTH_STACK", male_projection_delta_mm=0.10, female_depth_delta_mm=-0.10)
    add("AXIAL_STACK_MPLUS012_FMINUS010", "AXIAL_DEPTH_STACK", male_projection_delta_mm=0.12, female_depth_delta_mm=-0.10)
    add("AXIAL_STACK_MPLUS010_FMINUS005", "AXIAL_DEPTH_STACK", male_projection_delta_mm=0.10, female_depth_delta_mm=-0.05)
    add(
        "FULL_STACK_SIZE010_AXIAL010", "FULL_DIMENSIONAL_STACK",
        male_radial_delta_mm=0.10, male_tangential_delta_mm=0.10,
        female_radial_delta_mm=-0.10, female_tangential_delta_mm=-0.10,
        male_projection_delta_mm=0.10, female_depth_delta_mm=-0.10,
    )
    add(
        "FULL_STACK_SIZE016_AXIAL012", "FULL_DIMENSIONAL_STACK",
        male_radial_delta_mm=0.16, male_tangential_delta_mm=0.16,
        female_radial_delta_mm=-0.16, female_tangential_delta_mm=-0.16,
        male_projection_delta_mm=0.12, female_depth_delta_mm=-0.10,
    )
    return cases


def modify_female_plate(plate, site_rows, interface_y_mm, side, case):
    female_dr = float(case["female_radial_delta_mm"])
    female_dt = float(case["female_tangential_delta_mm"])
    female_depth = MORTISE_DEPTH_MM + float(case["female_depth_delta_mm"])
    if female_depth <= MOUTH_RELIEF_DEPTH_MM or female_depth >= PLATE_THICKNESS_MM:
        raise RuntimeError(f"Female mortise depth outside useful geometric range: {female_depth}")

    combined_shallow_undersize_fill = (
        female_depth < MORTISE_DEPTH_MM - 1e-9
        and female_dr <= 1e-9 and female_dt <= 1e-9
        and (female_dr < -1e-9 or female_dt < -1e-9)
    )

    if combined_shallow_undersize_fill:
        # First unite the sidewall ring and the shallow-floor filler into one
        # closed tool. Applying two sequential UNION operations directly to
        # the host plate produced non-manifold seams at their shared step.
        old_r, old_t = MORTISE_RADIAL_LENGTH_MM / 2, MORTISE_TANGENTIAL_WIDTH_MM / 2
        target_r, target_t = (MORTISE_RADIAL_LENGTH_MM + female_dr) / 2, (MORTISE_TANGENTIAL_WIDTH_MM + female_dt) / 2
        if min(target_r, target_t) <= 0:
            raise RuntimeError("Female mortise variation produced a non-positive dimension")
        ring = make_ring_object(
            "TEMP_COMBINED_FEMALE_UNDERSIZE_RING", plate.parent, site_rows,
            (target_r, target_t, old_r + BOX_OVERLAP_MM, old_t + BOX_OVERLAP_MM),
            interface_y_mm, side,
            MOUTH_RELIEF_DEPTH_MM + 0.001, MORTISE_DEPTH_MM + 0.005,
        )
        validate_closed_operand(ring, KEY_COUNT, "Combined female undersize ring")
        half_r = target_r + FLOOR_FILL_JOIN_OVERLAP_MM
        half_t = target_t + FLOOR_FILL_JOIN_OVERLAP_MM
        boxes = [(-half_r, half_r, -half_t, half_t, female_depth, MORTISE_DEPTH_MM + 0.005)]
        filler = make_compound_boxes("TEMP_COMBINED_FEMALE_SHALLOW_FLOOR", plate.parent, site_rows, boxes, interface_y_mm, side)
        validate_closed_operand(filler, KEY_COUNT, "Combined female shallow-floor filler")
        apply_boolean(ring, filler, "UNION", "MERGE_FEMALE_SIDEWALL_AND_FLOOR_FILL")
        validate_closed_operand(ring, KEY_COUNT, "Merged female undersize/floor fill")
        apply_boolean(plate, ring, "UNION", "UNITE_COMBINED_FEMALE_MORTISE_FILL")
        bpy.data.objects.remove(filler, do_unlink=True)
        bpy.data.objects.remove(ring, do_unlink=True)

    elif abs(female_dr) > 1e-9 or abs(female_dt) > 1e-9:
        old_r, old_t = MORTISE_RADIAL_LENGTH_MM / 2, MORTISE_TANGENTIAL_WIDTH_MM / 2
        target_r, target_t = (MORTISE_RADIAL_LENGTH_MM + female_dr) / 2, (MORTISE_TANGENTIAL_WIDTH_MM + female_dt) / 2
        if min(target_r, target_t) <= 0:
            raise RuntimeError("Female mortise variation produced a non-positive dimension")
        if female_dr < 0 or female_dt < 0:
            # Fill the annular gap between the current slot and the smaller target slot.
            inner_r, inner_t = target_r, target_t
            outer_r, outer_t = old_r + BOX_OVERLAP_MM, old_t + BOX_OVERLAP_MM
            ring = make_ring_object(
                "TEMP_FEMALE_MORTISE_UNDERSIZE_FILL", plate.parent, site_rows,
                (inner_r, inner_t, outer_r, outer_t), interface_y_mm, side,
                MOUTH_RELIEF_DEPTH_MM + 0.001, MORTISE_DEPTH_MM + 0.005,
            )
            validate_closed_operand(ring, KEY_COUNT, "Female undersize ring operand")
            apply_boolean(plate, ring, "UNION", "FILL_MORTISE_TO_UNDERSIZE")
            bpy.data.objects.remove(ring, do_unlink=True)
        if female_dr > 0 or female_dt > 0:
            # Remove a rectangular annulus around the old slot to enlarge its deeper section.
            inner_r = max(0.01, old_r - BOX_OVERLAP_MM)
            inner_t = max(0.01, old_t - BOX_OVERLAP_MM)
            outer_r = target_r if female_dr > 0 else old_r + BOX_OVERLAP_MM
            outer_t = target_t if female_dt > 0 else old_t + BOX_OVERLAP_MM
            ring = make_ring_object(
                "TEMP_FEMALE_MORTISE_OVERSIZE_CUT", plate.parent, site_rows,
                (inner_r, inner_t, outer_r, outer_t), interface_y_mm, side,
                MOUTH_RELIEF_DEPTH_MM - 0.001, MORTISE_DEPTH_MM + 0.005,
            )
            validate_closed_operand(ring, KEY_COUNT, "Female oversize ring operand")
            apply_boolean(plate, ring, "DIFFERENCE", "CUT_MORTISE_TO_OVERSIZE")
            bpy.data.objects.remove(ring, do_unlink=True)

    if female_depth < MORTISE_DEPTH_MM - 1e-9 and not combined_shallow_undersize_fill:
        # Extend the floor filler slightly into the annular sidewall filler so
        # the Boolean union has a finite overlap instead of coincident boundary
        # faces. This extension exists only below the requested floor depth;
        # the side-opening dimensions are measured above this transition.
        half_r = (MORTISE_RADIAL_LENGTH_MM + female_dr) / 2 + FLOOR_FILL_JOIN_OVERLAP_MM
        half_t = (MORTISE_TANGENTIAL_WIDTH_MM + female_dt) / 2 + FLOOR_FILL_JOIN_OVERLAP_MM
        boxes = [(-half_r, half_r, -half_t, half_t, female_depth, MORTISE_DEPTH_MM + 0.005)]
        filler = make_compound_boxes("TEMP_FEMALE_MORTISE_SHALLOW_FLOOR_FILL", plate.parent, site_rows, boxes, interface_y_mm, side)
        validate_closed_operand(filler, KEY_COUNT, "Female shallow-depth filler operand")
        apply_boolean(plate, filler, "UNION", "FILL_MORTISE_TO_SHALLOW_DEPTH")
        bpy.data.objects.remove(filler, do_unlink=True)
    elif female_depth > MORTISE_DEPTH_MM + 1e-9:
        half_r = max(0.01, (MORTISE_RADIAL_LENGTH_MM + female_dr) / 2 - BOX_OVERLAP_MM)
        half_t = max(0.01, (MORTISE_TANGENTIAL_WIDTH_MM + female_dt) / 2 - BOX_OVERLAP_MM)
        boxes = [(-half_r, half_r, -half_t, half_t, MORTISE_DEPTH_MM - BOX_OVERLAP_MM, female_depth + BOX_OVERLAP_MM)]
        cutter = make_compound_boxes("TEMP_FEMALE_MORTISE_DEEP_FLOOR_CUT", plate.parent, site_rows, boxes, interface_y_mm, side)
        validate_closed_operand(cutter, KEY_COUNT, "Female deeper-depth cutter operand")
        apply_boolean(plate, cutter, "DIFFERENCE", "CUT_MORTISE_TO_DEEPER_DEPTH")
        bpy.data.objects.remove(cutter, do_unlink=True)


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
    q0 = CROP_NEAR_INTERFACE_MM
    q1 = KEY_PROJECTION_MM + 0.02  # Include the actual saved key tip; no far-end crop for axial-floor checks.
    coupon = duplicate_mesh(monoblock, "_TEMP_FULL_MALE_KEY_COUPON")
    slab = make_local_box(
        "TEMP_MALE_FULL_PROJECTION_CROP", monoblock.parent,
        -50.0, 50.0,
        min(interface_y_mm + sign * q0, interface_y_mm + sign * q1),
        max(interface_y_mm + sign * q0, interface_y_mm + sign * q1),
        -50.0, 50.0,
    )
    apply_boolean(coupon, slab, "INTERSECT", "CROP_FULL_MALE_PROJECTION")
    bpy.data.objects.remove(slab, do_unlink=True)
    return coupon


def run_case(male_template, plate_source, case, site_rows, interface_y_mm, side):
    male = duplicate_mesh(male_template, "_TEMP_DIMENSION_CASE_MALE")
    plate = duplicate_mesh(plate_source, "_TEMP_DIMENSION_CASE_FEMALE")
    transform_male_coupon(male, site_rows, interface_y_mm, side, case)
    modify_female_plate(plate, site_rows, interface_y_mm, side, case)
    female_verification = verify_female_geometry(plate, site_rows, interface_y_mm, side, case)
    apply_boolean(male, plate, "INTERSECT", "EXACT_DIMENSIONAL_MALE_FEMALE_INTERSECTION")
    intersection = mesh_stats_and_components(male, site_rows)
    bpy.data.objects.remove(male, do_unlink=True)
    bpy.data.objects.remove(plate, do_unlink=True)

    volume = intersection["absolute_component_volume_sum_mm3"]
    if volume > VOLUME_EPSILON_MM3:
        classification = "VOLUMETRIC_INTERFERENCE" if intersection["boundary_edges"] == 0 and intersection["nonmanifold_edges"] == 0 else "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"
    elif intersection["vertices"] == 0:
        classification = "EMPTY_NO_INTERSECTION"
    else:
        classification = "CONTACT_OR_BOOLEAN_TOPOLOGY_ONLY"
    mapped_sites = sorted({row["nearest_site_index"] for row in intersection["components"] if row["mapped_to_key_site"]})
    unmapped = sum(not row["mapped_to_key_site"] for row in intersection["components"])
    positive_volume_output = volume > VOLUME_EPSILON_MM3
    robust_volumetric_interference = classification == "VOLUMETRIC_INTERFERENCE"
    male_r = KEY_RADIAL_LENGTH_MM + float(case["male_radial_delta_mm"])
    male_t = KEY_TANGENTIAL_WIDTH_MM + float(case["male_tangential_delta_mm"])
    female_r = MORTISE_RADIAL_LENGTH_MM + float(case["female_radial_delta_mm"])
    female_t = MORTISE_TANGENTIAL_WIDTH_MM + float(case["female_tangential_delta_mm"])
    male_depth = KEY_PROJECTION_MM + float(case["male_projection_delta_mm"])
    female_depth = MORTISE_DEPTH_MM + float(case["female_depth_delta_mm"])
    return {
        **case,
        "actual_dimensions_mm": {
            "male_key_radial_length": male_r,
            "male_key_tangential_width": male_t,
            "female_main_mortise_radial_length": female_r,
            "female_main_mortise_tangential_width": female_t,
            "male_key_projection": male_depth,
            "female_mortise_depth": female_depth,
            "female_entry_relief_dimensions_unchanged": [5.65, 3.65, MOUTH_RELIEF_DEPTH_MM],
        },
        "analytical_clearances_mm": {
            "radial_clearance_per_side": (female_r - male_r) / 2,
            "tangential_clearance_per_side": (female_t - male_t) / 2,
            "axial_floor_clearance": female_depth - male_depth,
        },
        "female_plate_geometry_verification": female_verification,
        "intersection": intersection,
        "classification": classification,
        "positive_volume_boolean_output": positive_volume_output,
        "volumetric_interference": robust_volumetric_interference,
        "topology_uncertain_positive_volume": classification == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN",
        "low_volume_near_tangency": robust_volumetric_interference and VOLUME_EPSILON_MM3 < volume <= LOW_VOLUME_FLAG_MM3,
        "interfering_site_indices": mapped_sites,
        "unmapped_intersection_components": unmapped,
    }


def main():
    scene_hash_before = sha256(SCENE)
    build = json.loads(BUILD.read_text(encoding="utf-8"))
    validation = json.loads(VALIDATION.read_text(encoding="utf-8"))
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    angular = json.loads(ANGULAR_SCREEN.read_text(encoding="utf-8"))
    if build.get("status") != "MECANUM_SHEAR_KEY_ROOT_FILLET_V3_GEOMETRY_BUILT_NOT_STRUCTURAL":
        raise RuntimeError("Expected built R0.175 candidate report")
    if validation.get("status") != "INDEPENDENT_REOPEN_VALIDATION_PASSED_MECANUM_SHEAR_KEY_ROOT_FILLET_V3_GEOMETRY_ONLY":
        raise RuntimeError("R0.175 independent reopen validation must pass")
    if angular.get("status") != "ACTUAL_MALE_FEMALE_ANGULAR_COMBINED_BOOLEAN_SCREEN_COMPLETED_GEOMETRY_ONLY":
        raise RuntimeError("Prior angular fit screen must pass before dimensional work")

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    monoblocks, plates = key_objects_by_identity()
    if len(monoblocks) != 16 or len(plates) != 16:
        raise RuntimeError("Expected 16 matched monoblock/side-plate interfaces")
    build_rows = {(r["robot_end"], r["wheel_position"], r["face_side"]): r for r in build["interfaces"]}
    source_rows = {(r["robot_end"], r["wheel_position"], r["face_side"]): r for r in source["interfaces"]}
    templates, all_cases = [], []
    specs = make_case_specs()

    for template_index, template in enumerate(validation["mesh_pair_templates"], start=1):
        keys = [tuple(item) for item in template["interfaces"]]
        if len(keys) != 4:
            raise RuntimeError("Each geometry template must represent four repeated interfaces")
        key = keys[0]
        mono, plate = monoblocks[key], plates[key]
        if mesh_hash(mono) != template["monoblock_mesh_sha256"] or mesh_hash(plate) != template["side_plate_mesh_sha256"]:
            raise RuntimeError(f"Reopened mesh hash mismatch for dimensional template {key}")
        relative = mono.matrix_world.inverted() @ plate.matrix_world
        transform_error = max(abs(relative[i][j] - (1.0 if i == j else 0.0)) for i in range(4) for j in range(4))
        if transform_error > 1e-7:
            raise RuntimeError(f"Relative interface transform is not identity for {key}")
        build_row, source_row = build_rows[key], source_rows[key]
        interface_y = float(build_row["interface_plane_local_y_mm"])
        site_rows = source_row["sites"]
        male_template = extract_male_projection(mono, interface_y, key[2])
        coupon_stats = mesh_stats_and_components(male_template, site_rows)
        if coupon_stats["connected_components"] != KEY_COUNT or coupon_stats["absolute_component_volume_sum_mm3"] <= VOLUME_EPSILON_MM3:
            raise RuntimeError(f"Full male-key projection extraction failed for {key}")
        if any(not component["mapped_to_key_site"] for component in coupon_stats["components"]):
            raise RuntimeError(f"Full male coupon has an unmapped component for {key}")

        rows = []
        for case_index, case in enumerate(specs, start=1):
            result = run_case(male_template, plate, case, site_rows, interface_y, key[2])
            result["case_index"] = case_index
            rows.append(result)
            all_cases.append(result)
            print(
                f"[{template_index}/4] {key} {case_index}/{len(specs)} {case['case_id']} "
                f"{result['classification']} V={result['intersection']['absolute_component_volume_sum_mm3']:.8g} mm3 "
                f"Cr={result['analytical_clearances_mm']['radial_clearance_per_side']:+.3f} "
                f"Ct={result['analytical_clearances_mm']['tangential_clearance_per_side']:+.3f} "
                f"Ca={result['analytical_clearances_mm']['axial_floor_clearance']:+.3f}",
                flush=True,
            )
        nominal = rows[0]
        if nominal["classification"] != "EMPTY_NO_INTERSECTION":
            raise RuntimeError(f"Nominal male/female dimensional intersection is not empty for {key}")
        if any(row["unmapped_intersection_components"] for row in rows if row["volumetric_interference"]):
            raise RuntimeError(f"Interference component not attributable to a key site in {key}")
        templates.append({
            "representative_interface": list(key),
            "repeated_interfaces": [list(item) for item in keys],
            "repeat_count": len(keys),
            "relative_transform_max_identity_error": transform_error,
            "male_coupon": {
                "full_saved_key_projection_included": True,
                "near_interface_crop_mm": CROP_NEAR_INTERFACE_MM,
                "far_tip_crop_mm": 0.0,
                "key_components": coupon_stats["connected_components"],
                "component_site_mapping_passed": True,
            },
            "cases": rows,
        })
        bpy.data.objects.remove(male_template, do_unlink=True)

    scene_hash_after = sha256(SCENE)
    if scene_hash_before != scene_hash_after:
        raise RuntimeError("Saved candidate scene changed during dimensional screening")

    family_summary = {}
    for family in sorted({row["family"] for row in specs}):
        rows = [row for row in all_cases if row["family"] == family]
        family_summary[family] = {
            "cases": len(rows),
            "volumetric_interference_cases": sum(row["volumetric_interference"] for row in rows),
            "empty_no_intersection_cases": sum(row["classification"] == "EMPTY_NO_INTERSECTION" for row in rows),
            "contact_or_topology_only_cases": sum(row["classification"] == "CONTACT_OR_BOOLEAN_TOPOLOGY_ONLY" for row in rows),
            "low_volume_near_tangency_cases": sum(row["low_volume_near_tangency"] for row in rows),
            "first_interfering_case_ids": sorted({row["case_id"] for row in rows if row["volumetric_interference"]}),
            "maximum_interference_volume_mm3": max((row["intersection"]["absolute_component_volume_sum_mm3"] for row in rows if row["volumetric_interference"]), default=0.0),
            "maximum_positive_boolean_output_volume_mm3": max((row["intersection"]["absolute_component_volume_sum_mm3"] for row in rows if row["positive_volume_boolean_output"]), default=0.0),
        }
    interfering = [row for row in all_cases if row["volumetric_interference"]]
    uncertain = [row for row in all_cases if row["classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"]
    female_checks = [row["female_plate_geometry_verification"] for row in all_cases]
    report = {
        "audit": "compact_v2_mecanum_key_mortise_dimensional_stack_v1",
        "status": "ACTUAL_MALE_FEMALE_DIMENSIONAL_BOOLEAN_SCREEN_COMPLETED_GEOMETRY_ONLY",
        "candidate_scene": str(SCENE.relative_to(ROOT)),
        "candidate_scene_sha256_before": scene_hash_before,
        "candidate_scene_sha256_after": scene_hash_after,
        "candidate_scene_unchanged": scene_hash_before == scene_hash_after,
        "source_build_report": str(BUILD.relative_to(ROOT)),
        "source_validation_report": str(VALIDATION.relative_to(ROOT)),
        "source_angular_fit_report": str(ANGULAR_SCREEN.relative_to(ROOT)),
        "counts": {
            "interfaces": len(monoblocks),
            "unique_mesh_pair_templates": len(templates),
            "interfaces_covered_by_templates": sum(row["repeat_count"] for row in templates),
            "key_sites_per_interface": KEY_COUNT,
            "actual_key_sites_covered": 16 * KEY_COUNT,
            "cases_per_template": len(specs),
            "exact_boolean_cases_total": len(all_cases),
            "nominal_cases_without_interference": sum(row["case_id"] == "NOMINAL" and not row["volumetric_interference"] for row in all_cases),
            "volumetric_interference_cases": len(interfering),
            "positive_volume_boolean_output_cases": sum(row["positive_volume_boolean_output"] for row in all_cases),
            "low_volume_near_tangency_cases": sum(row["low_volume_near_tangency"] for row in all_cases),
            "topology_uncertain_positive_volume_cases": len(uncertain),
            "unmapped_interference_components": sum(row["unmapped_intersection_components"] for row in all_cases),
            "female_plate_variants_geometry_verified": sum(row["passed"] for row in female_checks),
            "female_plate_dimension_rays_checked": sum(row["ray_count"] for row in female_checks),
            "maximum_female_dimension_ray_error_mm": max(row["maximum_absolute_dimension_error_mm"] for row in female_checks),
        },
        "nominal_geometry": {
            "male_key_radial_length_mm": KEY_RADIAL_LENGTH_MM,
            "male_key_tangential_width_mm": KEY_TANGENTIAL_WIDTH_MM,
            "female_main_mortise_radial_length_mm": MORTISE_RADIAL_LENGTH_MM,
            "female_main_mortise_tangential_width_mm": MORTISE_TANGENTIAL_WIDTH_MM,
            "male_key_projection_mm": KEY_PROJECTION_MM,
            "female_mortise_depth_mm": MORTISE_DEPTH_MM,
            "nominal_side_clearance_radial_per_side_mm": (MORTISE_RADIAL_LENGTH_MM - KEY_RADIAL_LENGTH_MM) / 2,
            "nominal_side_clearance_tangential_per_side_mm": (MORTISE_TANGENTIAL_WIDTH_MM - KEY_TANGENTIAL_WIDTH_MM) / 2,
            "nominal_axial_floor_clearance_mm": MORTISE_DEPTH_MM - KEY_PROJECTION_MM,
            "female_entry_relief_dimensions_unchanged_mm": [5.65, 3.65, MOUTH_RELIEF_DEPTH_MM],
        },
        "dimension_variation_model": {
            "male_key_size": "The actual saved male coupon mesh is scaled in the local radial and tangential axes of each of the nine key sites. The root fillet is transformed with those axes; its radius is therefore not varied independently.",
            "female_main_mortise_size": "The saved female plate is modified by exact-Boolean union of a closed rectangular annulus for undersize mortises, or Boolean difference of a closed annulus for oversize mortises. The R0.175 entry-mouth relief remains unchanged.",
            "male_projection": "The saved full 1.0 mm key projection, including its tip, is scaled along the local insertion axis about the mating plane. Only a 0.002 mm near-interface crop is used; there is no far-tip crop.",
            "female_mortise_depth": "Shallow floors are formed by Boolean union of a solid fill block; deeper floors by Boolean difference of a block that enters the saved floor. The entry-mouth relief remains 0.175 mm deep.",
            "side_and_axial_clearance": "Analytical signed dimensional clearances are reported per case and cross-checked against exact Boolean intersection of the perturbed saved male coupon and modified saved female solid.",
            "boolean": "Blender Exact Boolean INTERSECT; positive closed volume indicates geometric interference. Small positive volumes are flagged for numerical refinement.",
            "box_overlap_guard_mm": BOX_OVERLAP_MM,
            "floor_fill_join_overlap_mm": FLOOR_FILL_JOIN_OVERLAP_MM,
            "dimension_ray_validation_tolerance_mm": DIMENSION_RAY_TOLERANCE_MM,
            "dimension_ray_sections": "Radial and tangential half-opening measured at local insertion depth q=0.60 mm; floor depth measured on the key centreline from q=2.00 mm toward the mating plane.",
            "volume_epsilon_mm3": VOLUME_EPSILON_MM3,
            "low_volume_flag_mm3": LOW_VOLUME_FLAG_MM3,
            "tolerance_values_are_not_selected_process_tolerances": True,
        },
        "family_summary": family_summary,
        "templates": templates,
        "authorizations": {
            "nominal_actual_male_female_no_volumetric_interference": all(row["case_id"] != "NOMINAL" or not row["volumetric_interference"] for row in all_cases),
            "dimensional_sensitivity_screen_completed": True,
            "drawing_tolerances_selected": False,
            "tolerance_stack_qualified": False,
            "manufacturing_fit_approved": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
        "limitations": [
            "All dimensional variation magnitudes are analyst-selected sensitivity values, not drawing tolerances, supplier capabilities or acceptance limits.",
            "The root fillet radius scales together with male key radial/tangential dimensions; it is not an independently toleranced radius in this screen.",
            "The female R0.175 entry-mouth relief dimensions and depth are held fixed while the deeper main mortise is varied.",
            "Male and female variations are deterministic rectangular sensitivity cases, not a statistical or worst-case production tolerance distribution.",
            "The dimensional screen does not yet combine size/depth variation with plate translation, yaw or tilt; the earlier angular/translation reports remain separate.",
            "The 0.002 mm box-overlap guard and 0.020 mm floor-fill join overlap are Boolean construction aids only, not specified fit allowances or physical design clearances.",
            "Small positive volumes near the 0.001 mm3 flag require numerical refinement; no contact pressure or contact mechanics is computed.",
            "No material, manufacturing process, surface finish, coating, burr allowance, temperature, elastic deformation, assembly force, load transfer, stress, strength or fatigue is assessed.",
            "No drawing tolerance, fit class, physical fit test or manufacturing release is established.",
        ],
    }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("\nSUMMARY", json.dumps({
        "status": report["status"], "counts": report["counts"],
        "family_summary": family_summary, "scene_unchanged": report["candidate_scene_unchanged"],
    }, indent=2), flush=True)


if __name__ == "__main__":
    main()
