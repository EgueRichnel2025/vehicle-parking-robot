#!/usr/bin/env python3
"""Build a non-destructive, geometry-only pin keeper-cap packaging study.

The candidate is added to a copy of the V3 study scene. It uses four M2-size
fastener envelopes and a narrow axial boss passing through each integrated
standoff to approach the flush pin end. It is not a released design.
"""
from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SOURCE_SCENE = Path("cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend")
OUTPUT_SCENE = Path("cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_pin_keeper_cap_packaging_v1.blend")
OUTPUT_REPORT = Path("simulation/results/compact_v2_mecanum_pin_keeper_cap_packaging_v1.json")
MM = 0.001

PARAMS = {
    "keeper_plate_width_mm": 14.0,
    "keeper_plate_thickness_mm": 2.0,
    "keeper_boss_diameter_mm": 7.95,
    "pin_end_clearance_mm": 0.10,
    "fastener_pattern_half_pitch_mm": 4.20,
    "fastener_clearance_hole_diameter_mm": 2.20,
    "fastener_counterbore_diameter_mm": 4.10,
    "fastener_counterbore_depth_mm": 1.55,
    "fastener_shank_diameter_mm": 2.00,
    "fastener_head_diameter_mm": 3.80,
    "fastener_head_height_mm": 1.50,
    "illustrative_thread_engagement_mm": 5.50,
    "bore_radial_samples": 48,
    "bore_axial_stations_mm": [0.50, 2.50, 5.00, 7.50, 10.00],
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def mesh_stats(mesh: bpy.types.Mesh) -> dict[str, Any]:
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    nonmanifold = sum(1 for e in bm.edges if not e.is_manifold)
    # Count connected vertex components.
    unseen = set(bm.verts)
    components = 0
    while unseen:
        components += 1
        stack = [unseen.pop()]
        while stack:
            v = stack.pop()
            for e in v.link_edges:
                other = e.other_vert(v)
                if other in unseen:
                    unseen.remove(other)
                    stack.append(other)
    volume = abs(bm.calc_volume(signed=True)) if bm.faces else 0.0
    result = {"vertices": len(bm.verts), "edges": len(bm.edges), "faces": len(bm.faces),
              "nonmanifold_edges": nonmanifold, "connected_components": components,
              "volume_mm3": round(volume / (MM ** 3), 6)}
    bm.free()
    return result


def set_active(obj: bpy.types.Object) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def apply_boolean(target: bpy.types.Object, cutter: bpy.types.Object, operation: str) -> None:
    mod = target.modifiers.new(name=f"study_{operation.lower()}", type="BOOLEAN")
    mod.operation = operation
    mod.solver = "EXACT"
    mod.object = cutter
    set_active(target)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def make_box(name: str, dims_mm: tuple[float, float, float], center_mm: tuple[float, float, float]) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=tuple(v * MM for v in center_mm))
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = tuple(v * MM for v in dims_mm)
    set_active(obj)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj


def make_cylinder(name: str, diameter_mm: float, depth_mm: float, center_z_mm: float,
                  x_mm: float = 0.0, y_mm: float = 0.0, vertices: int = 96) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=diameter_mm * MM / 2.0,
                                        depth=depth_mm * MM,
                                        location=(x_mm * MM, y_mm * MM, center_z_mm * MM))
    obj = bpy.context.object
    obj.name = name
    return obj


def build_cap_mesh(boss_length_mm: float) -> bpy.types.Mesh:
    p = PARAMS
    plate_w = p["keeper_plate_width_mm"]
    plate_t = p["keeper_plate_thickness_mm"]
    cap = make_box("__KEEPER_CAP_TEMPLATE__", (plate_w, plate_w, plate_t), (0, 0, plate_t / 2))
    boss_d = p["keeper_boss_diameter_mm"]
    boss = make_cylinder("__KEEPER_BOSS_TEMPLATE__", boss_d, boss_length_mm + 0.05,
                         (-boss_length_mm + 0.05) / 2.0, vertices=128)
    apply_boolean(cap, boss, "UNION")
    # Four through holes and their shallow head counterbores.
    pitch = p["fastener_pattern_half_pitch_mm"]
    hole_d = p["fastener_clearance_hole_diameter_mm"]
    cb_d = p["fastener_counterbore_diameter_mm"]
    cb_depth = p["fastener_counterbore_depth_mm"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            cutter = make_cylinder("__CAP_HOLE__", hole_d, plate_t + 0.20, plate_t / 2,
                                   sx * pitch, sy * pitch, vertices=64)
            apply_boolean(cap, cutter, "DIFFERENCE")
            cb = make_cylinder("__CAP_COUNTERBORE__", cb_d, cb_depth + 0.02,
                               plate_t - cb_depth / 2, sx * pitch, sy * pitch, vertices=64)
            apply_boolean(cap, cb, "DIFFERENCE")
    cap.data.name = "MECANUM_PIN_KEEPER_CAP_MESH_STUDY_ONLY"
    mesh = cap.data
    bpy.data.objects.remove(cap, do_unlink=True)
    return mesh


def build_screw_mesh() -> bpy.types.Mesh:
    p = PARAMS
    head_h = p["fastener_head_height_mm"]
    head_d = p["fastener_head_diameter_mm"]
    shank_d = p["fastener_shank_diameter_mm"]
    engagement = p["illustrative_thread_engagement_mm"]
    shank_len = engagement + 0.10
    shank = make_cylinder("__SCREW_SHANK__", shank_d, shank_len,
                          (0.50 - shank_len / 2.0), vertices=48)
    head = make_cylinder("__SCREW_HEAD__", head_d, head_h,
                         (2.0 - head_h / 2.0), vertices=64)
    apply_boolean(shank, head, "UNION")
    shank.data.name = "M2_FASTENER_ENVELOPE_MESH_STUDY_ONLY"
    mesh = shank.data
    bpy.data.objects.remove(shank, do_unlink=True)
    return mesh


def evaluated_world_tree(obj: bpy.types.Object, depsgraph) -> BVHTree:
    ev = obj.evaluated_get(depsgraph)
    me = ev.to_mesh()
    verts = [ev.matrix_world @ v.co for v in me.vertices]
    polys = [tuple(poly.vertices) for poly in me.polygons]
    tree = BVHTree.FromPolygons(verts, polys, all_triangles=False)
    ev.to_mesh_clear()
    return tree


def collection_tree(objects: list[bpy.types.Object], depsgraph) -> tuple[BVHTree | None, list[str]]:
    vertices: list[Vector] = []
    polygons: list[tuple[int, ...]] = []
    polygon_owners: list[str] = []
    for obj in objects:
        ev = obj.evaluated_get(depsgraph)
        me = ev.to_mesh()
        offset = len(vertices)
        vertices.extend(ev.matrix_world @ v.co for v in me.vertices)
        polygons.extend(tuple(offset + i for i in poly.vertices) for poly in me.polygons)
        polygon_owners.extend([obj.name] * len(me.polygons))
        ev.to_mesh_clear()
    if not vertices or not polygons:
        return None, polygon_owners
    return BVHTree.FromPolygons(vertices, polygons, all_triangles=False), polygon_owners


def object_tree(obj: bpy.types.Object) -> BVHTree:
    verts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    polys = [tuple(poly.vertices) for poly in obj.data.polygons]
    return BVHTree.FromPolygons(verts, polys, all_triangles=False)


def principal_axis_and_center(obj: bpy.types.Object) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    pts = np.array([np.array(obj.matrix_world @ v.co) * 1000.0 for v in obj.data.vertices])
    center = pts.mean(axis=0)
    values, vectors = np.linalg.eigh(np.cov((pts - center).T))
    order = np.argsort(values)[::-1]
    axis = vectors[:, order[0]]
    axis = axis / np.linalg.norm(axis)
    projections = (pts - center) @ axis
    return center, axis, projections


def support_projection(obj: bpy.types.Object, pin_center: np.ndarray, axis: np.ndarray) -> tuple[float, float, float]:
    pts = np.array([np.array(obj.matrix_world @ v.co) * 1000.0 for v in obj.data.vertices])
    pr = (pts - pin_center) @ axis
    center = float(pr.mean())
    if center < 0:
        return -1.0, float(pr.min()), float(pr.max())
    return 1.0, float(pr.min()), float(pr.max())


def build_report_and_scene() -> dict[str, Any]:
    source_path = ROOT / SOURCE_SCENE
    source_hash_before = sha256(source_path)
    pins = sorted((o for o in bpy.context.scene.objects if o.name.startswith("MECANUM_ROLLER_AXLE_PIN |")), key=lambda o: o.name)
    if len(pins) != 72:
        raise RuntimeError(f"Expected 72 roller pins, got {len(pins)}")

    # Match source wheel roots and build obstacle trees before adding candidates.
    depsgraph = bpy.context.evaluated_depsgraph_get()
    roots = {o.name: o for o in bpy.context.scene.objects if o.name.startswith("DRIVE_CORNER_ROOT | ")}
    obstacles_by_root: dict[str, BVHTree | None] = {}
    for root_name, root in roots.items():
        skip = set()
        # All candidate-related components are excluded from generic collision
        # checks only for their own pin/support pair; neighboring members remain.
        objs = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.parent == root]
        obstacles_by_root[root_name] = None  # trees are built per cap after matched items are excluded

    records: list[dict[str, Any]] = []
    min_depth = float("inf")
    max_depth = 0.0
    min_pin_d = float("inf")
    max_pin_d = 0.0
    for pin in pins:
        center, axis, pin_pr = principal_axis_and_center(pin)
        pin_xyz = np.array([np.array(pin.matrix_world @ v.co) * 1000 for v in pin.data.vertices])
        pin_radial = pin_xyz - center - np.outer(pin_pr, axis)
        pin_d = float(2.0 * np.max(np.linalg.norm(pin_radial, axis=1)))
        pin_min, pin_max = float(pin_pr.min()), float(pin_pr.max())
        pin_length = pin_max - pin_min
        root_name = pin.parent.name if pin.parent else ""
        token = pin.name.split(" | ", 1)[1]
        standoffs = [bpy.data.objects.get(f"MECANUM_INBOARD_AXIAL_STANDOFF_INTEGRATED | {token} | {side}") for side in ("NEG", "POS")]
        cartridges = [bpy.data.objects.get(f"MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE | {token} | {side}") for side in ("NEG", "POS")]
        if any(o is None for o in standoffs + cartridges):
            raise RuntimeError(f"Missing end support for {pin.name}")
        for standoff, cartridge in zip(standoffs, cartridges):
            side_sign, st_min, st_max = support_projection(standoff, center, axis)
            pin_end = pin_min if side_sign < 0 else pin_max
            outer_t = st_min if side_sign < 0 else st_max
            depth = abs(outer_t - pin_end)
            min_depth = min(min_depth, depth)
            max_depth = max(max_depth, depth)
            min_pin_d = min(min_pin_d, pin_d)
            max_pin_d = max(max_pin_d, pin_d)
            records.append({
                "pin": pin.name,
                "root": root_name,
                "standoff": standoff.name,
                "cartridge": cartridge.name,
                "outward_sign": side_sign,
                "pin_diameter_mm": pin_d,
                "pin_length_mm": pin_length,
                "pin_end_station_mm": pin_end,
                "standoff_outer_station_mm": outer_t,
                "standoff_to_pin_recess_mm": depth,
                "center_mm": center.tolist(),
                "axis": axis.tolist(),
                "support_center": support_projection(standoff, center, axis)[0],
            })
    if len(records) != 144:
        raise RuntimeError(f"Expected 144 pin end sites, got {len(records)}")

    gap = PARAMS["pin_end_clearance_mm"]
    boss_len = min_depth - gap
    if boss_len <= 0:
        raise RuntimeError("Invalid boss length")
    cap_mesh = build_cap_mesh(boss_len)
    screw_mesh = build_screw_mesh()
    cap_stats = mesh_stats(cap_mesh)
    screw_stats = mesh_stats(screw_mesh)

    collection = bpy.data.collections.new("MECANUM_PIN_KEEPER_CAP_PACKAGING_V1_STUDY_ONLY")
    bpy.context.scene.collection.children.link(collection)
    for obj in pins:
        obj["source_scene_reference_only"] = True

    cap_objects: list[bpy.types.Object] = []
    screw_objects: list[bpy.types.Object] = []
    for rec in records:
        pin_center = np.array(rec["center_mm"], dtype=float)
        axis = np.array(rec["axis"], dtype=float)
        outward = float(rec["outward_sign"]) * axis
        u = np.array([1.0, 0.0, 0.0])
        u = u - np.dot(u, outward) * outward
        u = u / np.linalg.norm(u)
        v = np.cross(outward, u)
        v = v / np.linalg.norm(v)
        base = pin_center + axis * rec["standoff_outer_station_mm"]
        mat = Matrix(((u[0], v[0], outward[0], base[0] * MM),
                      (u[1], v[1], outward[1], base[1] * MM),
                      (u[2], v[2], outward[2], base[2] * MM),
                      (0.0, 0.0, 0.0, 1.0)))
        name_token = rec["pin"].split(" | ", 1)[1].replace(" | ", "_")
        cap = bpy.data.objects.new(f"PIN_KEEPER_CAP | {name_token} | {'NEG' if rec['outward_sign'] < 0 else 'POS'}", cap_mesh)
        collection.objects.link(cap)
        cap.matrix_world = mat
        cap["study_only"] = True
        cap["pin_end_clearance_mm"] = round(rec["standoff_to_pin_recess_mm"] - boss_len, 6)
        cap_objects.append(cap)
        pitch = PARAMS["fastener_pattern_half_pitch_mm"]
        for sx in (-1, 1):
            for sy in (-1, 1):
                screw = bpy.data.objects.new(f"M2_FASTENER_ENVELOPE | {name_token} | {sx:+d}{sy:+d} | {'NEG' if rec['outward_sign'] < 0 else 'POS'}", screw_mesh)
                collection.objects.link(screw)
                screw.matrix_world = mat @ Matrix.Translation((sx * pitch * MM, sy * pitch * MM, 0.0))
                screw["study_only"] = True
                screw_objects.append(screw)
        rec["basis_u"] = u.tolist()
        rec["basis_v"] = v.tolist()
        rec["boss_length_mm"] = boss_len
        rec["pin_end_clearance_after_build_mm"] = rec["standoff_to_pin_recess_mm"] - boss_len
        rec["screw_thread_engagement_scenario_mm"] = PARAMS["illustrative_thread_engagement_mm"]

    # Screen the boss through-bore radially at five axial stations and 48 angles.
    bore_min_radius = float("inf")
    bore_samples = 0
    bore_clearance_min = float("inf")
    bore_failures: list[dict[str, Any]] = []
    for rec in records:
        standoff = bpy.data.objects[rec["standoff"]]
        tree = evaluated_world_tree(standoff, depsgraph)
        c = np.array(rec["center_mm"], dtype=float)
        axis = np.array(rec["axis"], dtype=float)
        outward = float(rec["outward_sign"]) * axis
        u = np.array(rec["basis_u"])
        v = np.array(rec["basis_v"])
        outer = float(rec["standoff_outer_station_mm"])
        for station in PARAMS["bore_axial_stations_mm"]:
            centerline = c + axis * (outer - float(rec["outward_sign"]) * station)
            for angle in np.linspace(0.0, 2.0 * math.pi, PARAMS["bore_radial_samples"], endpoint=False):
                radial = u * math.cos(angle) + v * math.sin(angle)
                origin = Vector(centerline * MM)
                direction = Vector(radial)
                hit = tree.ray_cast(origin, direction, 0.020)
                if hit[0] is None:
                    continue
                radius_mm = float(hit[3] / MM)
                bore_min_radius = min(bore_min_radius, radius_mm)
                clearance = radius_mm - PARAMS["keeper_boss_diameter_mm"] / 2.0
                bore_clearance_min = min(bore_clearance_min, clearance)
                bore_samples += 1
                if clearance < -1e-4:
                    bore_failures.append({"standoff": rec["standoff"], "station_mm": station,
                                          "angle_rad": round(float(angle), 6),
                                          "measured_radius_mm": round(radius_mm, 6)})

    # Verify that proposed screw-hole axes and a surrounding material ring lie
    # inside the support mesh at three engagement depths. Odd/even ray parity is
    # used because these support meshes are closed/manifold.
    def point_inside(tree: BVHTree, point_mm: np.ndarray) -> bool:
        directions = (Vector((0.314159, 0.527117, 0.789311)).normalized(),
                      Vector((0.731239, -0.219731, 0.645127)).normalized())
        votes = []
        for direction in directions:
            origin = Vector(point_mm * MM)
            hits = 0
            for _ in range(16):
                hit = tree.ray_cast(origin, direction, 0.100)
                if hit[0] is None:
                    break
                hits += 1
                origin = hit[0] + direction * 1e-6
            votes.append(hits % 2 == 1)
        return all(votes)

    screw_sites = 0
    screw_sites_pass = 0
    screw_supported_station_samples = 0
    screw_required_station_samples = 0
    screw_failures: list[dict[str, Any]] = []
    screw_hole_radius = PARAMS["fastener_shank_diameter_mm"] / 2.0
    screw_wall_sample_radius = screw_hole_radius + 0.20
    for rec in records:
        standoff = bpy.data.objects[rec["standoff"]]
        tree = evaluated_world_tree(standoff, depsgraph)
        c = np.array(rec["center_mm"], dtype=float)
        axis = np.array(rec["axis"], dtype=float)
        sign = float(rec["outward_sign"])
        u = np.array(rec["basis_u"])
        v = np.array(rec["basis_v"])
        outer = float(rec["standoff_outer_station_mm"])
        pitch = PARAMS["fastener_pattern_half_pitch_mm"]
        for sx in (-1, 1):
            for sy in (-1, 1):
                screw_sites += 1
                passed = True
                failed_station = None
                for station in (0.50, 2.50, 5.00):
                    screw_required_station_samples += 1
                    centerline = c + axis * (outer - sign * station) + u * (sx * pitch) + v * (sy * pitch)
                    if not point_inside(tree, centerline):
                        passed = False
                        failed_station = station
                        break
                    ring_ok = True
                    for angle in np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False):
                        sample = centerline + u * (screw_wall_sample_radius * math.cos(angle)) + v * (screw_wall_sample_radius * math.sin(angle))
                        if not point_inside(tree, sample):
                            ring_ok = False
                            break
                    if not ring_ok:
                        passed = False
                        failed_station = station
                        break
                    screw_supported_station_samples += 1
                if passed:
                    screw_sites_pass += 1
                else:
                    screw_failures.append({"standoff": rec["standoff"], "screw_offset_signs": [sx, sy],
                                           "first_unsupported_station_mm": failed_station})

    # Verify screw envelope collision with other visible meshes on the same wheel.
    # The matching standoff, pin and cartridge are excluded because they are the
    # intended threaded support and axial stop interfaces; screws are not in the
    # generic collision scene because their engagement is deliberate.
    dg = bpy.context.evaluated_depsgraph_get()
    cap_by_record = {cap.name: cap for cap in cap_objects}
    collision_count = 0
    collision_caps: list[dict[str, Any]] = []
    blocker_counts: Counter[str] = Counter()
    for rec in records:
        name_token = rec["pin"].split(" | ", 1)[1].replace(" | ", "_")
        side = "NEG" if rec["outward_sign"] < 0 else "POS"
        cap_name = f"PIN_KEEPER_CAP | {name_token} | {side}"
        cap = cap_by_record[cap_name]
        root = roots[rec["root"]]
        exclusions = {rec["pin"], rec["standoff"], rec["cartridge"]}
        obstacles = [o for o in bpy.context.scene.objects
                     if o.type == "MESH" and o.parent == root and o.name not in exclusions]
        obstacle_tree, polygon_owners = collection_tree(obstacles, dg)
        if obstacle_tree is None:
            continue
        cap_tree = object_tree(cap)
        overlaps = obstacle_tree.overlap(cap_tree)
        if overlaps:
            collision_count += len(overlaps)
            local_blockers = Counter(polygon_owners[i] for i, _ in overlaps)
            blocker_counts.update(local_blockers)
            collision_caps.append({"cap": cap.name, "triangle_pair_count": len(overlaps),
                                   "obstacle_count": len(obstacles), "blockers": dict(local_blockers)})

    # Confirm positive-volume collision at one representative pin end with
    # Blender Boolean EXACT. The BVH counts above are triangle-pair counts only.
    representative_record = next(r for r in records if r["pin"].endswith("Front | front_left | 00"))
    representative_token = representative_record["pin"].split(" | ", 1)[1].replace(" | ", "_")
    representative_side = "NEG" if representative_record["outward_sign"] < 0 else "POS"
    representative_cap = cap_by_record[f"PIN_KEEPER_CAP | {representative_token} | {representative_side}"]
    representative_obstacles = [
        "MECANUM_SIDE_PLATE | Front | front_left | LEFT",
        "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK | Front | front_left | LEFT",
        "DRIVE_WHEEL_RING | Front | 8",
    ]
    exact_intersection_probes: list[dict[str, Any]] = []
    for obstacle_name in representative_obstacles:
        obstacle = bpy.data.objects[obstacle_name]
        probe = representative_cap.copy()
        probe.data = representative_cap.data.copy()
        bpy.context.scene.collection.objects.link(probe)
        modifier = probe.modifiers.new(name="keeper_cap_exact_intersection_probe", type="BOOLEAN")
        modifier.operation = "INTERSECT"
        modifier.solver = "EXACT"
        modifier.object = obstacle
        set_active(probe)
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        stats = mesh_stats(probe.data)
        exact_intersection_probes.append({
            "obstacle": obstacle_name,
            "intersection_mesh": stats,
            "positive_closed_volume_intersection": stats["volume_mm3"] > 1e-6 and stats["nonmanifold_edges"] == 0,
        })
        mesh = probe.data
        bpy.data.objects.remove(probe, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)

    source_hash_after = sha256(source_path)
    scene_output = ROOT / OUTPUT_SCENE
    scene_output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(scene_output))

    report = {
        "audit": "compact_v2_mecanum_pin_keeper_cap_packaging_v1",
        "date": "2026-12-30",
        "status": "KEEPER_CAP_LAYOUT_BLOCKED_BY_EXISTING_ASSEMBLY_COLLISIONS" if collision_caps else "KEEPER_CAP_GEOMETRY_CANDIDATE_BUILT_PACKAGING_SCREEN_ONLY",
        "source_scene": str(SOURCE_SCENE),
        "candidate_scene": str(OUTPUT_SCENE),
        "source_scene_sha256_before": source_hash_before,
        "source_scene_sha256_after": source_hash_after,
        "source_scene_unchanged": source_hash_before == source_hash_after,
        "counts": {"roller_pins": len(pins), "pin_end_sites": len(records),
                   "keeper_caps": len(cap_objects), "fastener_envelopes": len(screw_objects),
                   "wheel_interfaces": len(roots)},
        "parameters": PARAMS,
        "reconciled_pin_and_support_geometry": {
            "pin_diameter_min_max_mm": [round(min_pin_d, 6), round(max_pin_d, 6)],
            "pin_end_to_standoff_outer_face_recess_min_max_mm": [round(min_depth, 6), round(max_depth, 6)],
            "boss_length_common_mm": round(boss_len, 6),
            "resulting_pin_end_clearance_min_max_mm": [round(min(r["pin_end_clearance_after_build_mm"] for r in records), 6),
                                                        round(max(r["pin_end_clearance_after_build_mm"] for r in records), 6)],
            "cap_outer_projection_beyond_pin_end_min_max_mm": [round(min_depth + PARAMS["keeper_plate_thickness_mm"], 6),
                                                                round(max_depth + PARAMS["keeper_plate_thickness_mm"], 6)],
        },
        "cap_mesh": cap_stats,
        "fastener_mesh": screw_stats,
        "fastener_seat_material_screen": {
            "proposed_fastener_hole_sites": screw_sites,
            "sites_with_center_and_1_20mm_ring_inside_support_at_all_three_depths": screw_sites_pass,
            "required_axial_station_samples": screw_required_station_samples,
            "supported_axial_station_samples": screw_supported_station_samples,
            "sampled_ring_radius_mm": screw_wall_sample_radius,
            "failed_sites": len(screw_failures),
            "failure_examples": screw_failures[:30],
            "method": "Odd/even ray parity from two nonparallel ray directions inside the closed support mesh.",
            "interpretation": "Geometric material occupancy only; not thread pull-out, edge-distance code check or strength validation."
        },
        "boss_bore_radial_screen": {
            "sampled_rays": bore_samples,
            "sampled_minimum_bore_radius_mm": None if not math.isfinite(bore_min_radius) else round(bore_min_radius, 6),
            "boss_radius_mm": PARAMS["keeper_boss_diameter_mm"] / 2.0,
            "sampled_minimum_radial_clearance_mm": None if not math.isfinite(bore_clearance_min) else round(bore_clearance_min, 6),
            "negative_clearance_sample_count": len(bore_failures),
            "negative_clearance_samples": bore_failures[:25],
            "sampling_is_discrete_not_a_continuous_clearance_proof": True,
        },
        "same_wheel_mesh_collision_screen": {
            "caps_with_triangle_surface_overlaps": len(collision_caps),
            "triangle_pair_count": collision_count,
            "examples": collision_caps[:40],
            "obstacle_triangle_pair_totals": dict(blocker_counts.most_common()),
            "representative_blender_exact_intersection_probes": exact_intersection_probes,
            "representative_positive_closed_volume_intersection_count": sum(1 for p in exact_intersection_probes if p["positive_closed_volume_intersection"]),
            "matching_pin_standoff_cartridge_excluded_as_intended_interfaces": True,
            "screw_shank_engagement_is_intentional_and_not_collision_tested": True,
        },
        "site_records": records,
        "authorizations": {
            "pin_retention_selected": False,
            "carrier_architecture_selected": False,
            "fastener_standard_selected": False,
            "thread_engagement_qualified": False,
            "boss_bore_fit_or_tolerance_selected": False,
            "thrust_solution_selected": False,
            "measured_axial_load_available": False,
            "material_allowables_selected": False,
            "structural_fea_ready": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation": False,
        },
        "limitations": [
            "The V3 source scene consists of study meshes/proxies; no connected structural carrier or physical revolute/fixed joint is defined.",
            "Keeper geometry is a packaging envelope: a 14 mm square, 2 mm plate, Ø7.95 mm boss and four M2-size fastener envelopes.",
            "Boss clearance is sampled at five axial stations and 48 radial rays per station; it is not a continuous bore or tolerance proof.",
            "The four screw engagement locations are geometry placeholders; tapped-hole material, thread quality, pull-out, preload and edge distance are not qualified.",
            "The nominal 0.10 mm gap is illustrative and does not include axial tolerance stack, deflection, thermal growth, wear or assembly variation.",
            "The plate adds approximately 12.82 mm axial projection beyond the current pin end; surrounding assembly and service envelopes still require review.",
            "Surface-overlap tests are discrete mesh collision screens; they are not contact, stress, fatigue, stiffness, FEA or physical validation.",
        ],
        "next_gate": "Review the all-site cap collision results and screw-seat material support; if the packaging survives, refine thread-hole material margins and service access before any carrier or pin-retention decision.",
    }
    report_path = ROOT / OUTPUT_REPORT
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    result = build_report_and_scene()
    print(json.dumps({"status": result["status"], "counts": result["counts"],
                      "reconciled": result["reconciled_pin_and_support_geometry"],
                      "cap_mesh": result["cap_mesh"], "fastener_mesh": result["fastener_mesh"],
                      "fastener_support": result["fastener_seat_material_screen"],
                      "boss_bore": result["boss_bore_radial_screen"],
                      "collisions": result["same_wheel_mesh_collision_screen"],
                      "source_scene_unchanged": result["source_scene_unchanged"]}, indent=2))
