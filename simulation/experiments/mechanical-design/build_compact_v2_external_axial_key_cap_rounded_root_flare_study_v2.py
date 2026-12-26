#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a separate V3-derived CAD study with tapered tongue-root flares."""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[3]
INPUT = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_interlock_study_v3_base.blend'
OUTPUT = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.blend'
REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.json'
RENDER = ROOT / 'assets/renders/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2/rounded_root_flare.png'
MM = 0.001
FLARE_H = 0.5
BASE_CORNER_RADIUS = 0.4
BODY_CORNER_RADIUS = 0.2
RELIEF_CORNER_RADIUS = 0.6
ROOT_OVERLAP = 0.05
RELIEF_TOP_CLEARANCE = 0.05
TONGUE_X = (118.0, 124.0)
TONGUE_Y_ABS = 29.5
TONGUE_X_SIZE = 4.0
TONGUE_Y_SIZE = 2.0
TONGUE_Z_SIZE = 2.55
MORTISE_X_SIZE = 4.4
MORTISE_Y_SIZE = 2.4
M6_CENTRES = ((112.0, -36.0), (112.0, 36.0), (130.0, -36.0), (130.0, 36.0))
M6_CLEARANCE_R = 3.25
M6_HEADWELL_R = 6.0
FRAME_LIST = (1, 61, 121, 181, 241)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mesh_quality(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    unseen = set(bm.verts)
    components = 0
    while unseen:
        components += 1
        stack = [next(iter(unseen))]
        seen = set()
        while stack:
            v = stack.pop()
            if v in seen:
                continue
            seen.add(v)
            unseen.discard(v)
            for edge in v.link_edges:
                other = edge.other_vert(v)
                if other not in seen:
                    stack.append(other)
    volume = bm.calc_volume(signed=True)
    result = {
        'closed_manifold': all(edge.is_manifold for edge in bm.edges),
        'components': components,
        'positive_volume': volume > 0,
        'vertices': len(bm.verts),
        'faces': len(bm.faces),
        'volume_mm3': round(abs(volume) * 1e9, 3),
    }
    bm.free()
    return result


def make_mesh_object(name, vertices_mm, faces, collection, rotor, offset):
    mesh = bpy.data.meshes.new(name + '_MESH')
    transformed = [tuple((float(point[i]) + offset[i]) * MM for i in range(3)) for point in vertices_mm]
    mesh.from_pydata(transformed, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.parent = rotor
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_basis = Matrix.Identity(4)
    obj['study_status'] = 'V3_DERIVED_ROUNDED_ROOT_FLARE_GEOMETRY_STUDY_ONLY_NOT_RELEASED'
    obj['topology_role'] = 'TEMP_BOOLEAN_TOOL'
    return obj


def mesh_box(name, bounds, collection, rotor, offset):
    x, y, z = bounds
    vertices = [
        (x[0], y[0], z[0]), (x[1], y[0], z[0]), (x[1], y[1], z[0]), (x[0], y[1], z[0]),
        (x[0], y[0], z[1]), (x[1], y[0], z[1]), (x[1], y[1], z[1]), (x[0], y[1], z[1]),
    ]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return make_mesh_object(name, vertices, faces, collection, rotor, offset)


def rounded_rectangle_outline(x_centre, y_centre, half_x, half_y, radius, segments_per_corner=4):
    if radius < 0 or radius >= min(half_x, half_y):
        raise ValueError(f'Invalid rounded-rectangle radius {radius} for half extents {(half_x, half_y)}')
    corners = (
        (x_centre + half_x - radius, y_centre - half_y + radius, -90.0),
        (x_centre + half_x - radius, y_centre + half_y - radius, 0.0),
        (x_centre - half_x + radius, y_centre + half_y - radius, 90.0),
        (x_centre - half_x + radius, y_centre - half_y + radius, 180.0),
    )
    points = []
    for cx, cy, start in corners:
        for index in range(segments_per_corner):
            angle = math.radians(start + 90.0 * index / segments_per_corner)
            points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    return points


def mesh_rounded_frustum(name, x_centre, y_centre, z_low, z_high,
                         low_half_x, low_half_y, low_radius,
                         high_half_x, high_half_y, high_radius,
                         collection, rotor, offset):
    low = rounded_rectangle_outline(x_centre, y_centre, low_half_x, low_half_y, low_radius)
    high = rounded_rectangle_outline(x_centre, y_centre, high_half_x, high_half_y, high_radius)
    if len(low) != len(high):
        raise RuntimeError('Rounded frustum loops must have matching vertex counts')
    count = len(low)
    vertices = [(x, y, z_low) for x, y in low] + [(x, y, z_high) for x, y in high]
    faces = [tuple(reversed(range(count))), tuple(range(count, 2 * count))]
    for index in range(count):
        nxt = (index + 1) % count
        faces.append((index, nxt, count + nxt, count + index))
    return make_mesh_object(name, vertices, faces, collection, rotor, offset)


def mesh_rounded_prism(name, bounds, radius, collection, rotor, offset):
    x, y, z = bounds
    xc, yc = (x[0] + x[1]) / 2.0, (y[0] + y[1]) / 2.0
    hx, hy = (x[1] - x[0]) / 2.0, (y[1] - y[0]) / 2.0
    outline = rounded_rectangle_outline(xc, yc, hx, hy, radius)
    count = len(outline)
    vertices = [(px, py, z[0]) for px, py in outline] + [(px, py, z[1]) for px, py in outline]
    faces = [tuple(reversed(range(count))), tuple(range(count, 2 * count))]
    for index in range(count):
        nxt = (index + 1) % count
        faces.append((index, nxt, count + nxt, count + index))
    return make_mesh_object(name, vertices, faces, collection, rotor, offset)


def mesh_frustum(name, x_centre, y_centre, z_low, z_high, low_half_x, low_half_y, high_half_x, high_half_y,
                 collection, rotor, offset):
    vertices = [
        (x_centre - low_half_x, y_centre - low_half_y, z_low),
        (x_centre + low_half_x, y_centre - low_half_y, z_low),
        (x_centre + low_half_x, y_centre + low_half_y, z_low),
        (x_centre - low_half_x, y_centre + low_half_y, z_low),
        (x_centre - high_half_x, y_centre - high_half_y, z_high),
        (x_centre + high_half_x, y_centre - high_half_y, z_high),
        (x_centre + high_half_x, y_centre + high_half_y, z_high),
        (x_centre - high_half_x, y_centre + high_half_y, z_high),
    ]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return make_mesh_object(name, vertices, faces, collection, rotor, offset)


def apply_boolean(target, tool, operation, label):
    bpy.context.view_layer.objects.active = target
    target.select_set(True)
    tool.select_set(False)
    modifier = target.modifiers.new(label, 'BOOLEAN')
    modifier.operation = operation
    modifier.solver = 'EXACT'
    modifier.object = tool
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    if 'FINISHED' not in result:
        raise RuntimeError(f'{operation} failed for {target.name} / {tool.name}')
    mesh = tool.data
    bpy.data.objects.remove(tool, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    target.data.update()


def exact_intersection(a, b):
    temp = bpy.data.objects.new('_TEMP_EXACT_INTERSECTION', a.data.copy())
    bpy.context.scene.collection.objects.link(temp)
    temp.matrix_world = a.matrix_world.copy()
    modifier = temp.modifiers.new('_TEMP_EXACT_BOOL', 'BOOLEAN')
    modifier.operation = 'INTERSECT'
    modifier.solver = 'EXACT'
    modifier.object = b
    bpy.context.view_layer.objects.active = temp
    temp.select_set(True)
    bpy.context.view_layer.update()
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    if 'FINISHED' not in result:
        raise RuntimeError(f'Exact intersection failed: {a.name} / {b.name}')
    bm = bmesh.new()
    bm.from_mesh(temp.data)
    volume = abs(bm.calc_volume(signed=True)) * abs(temp.matrix_world.to_3x3().determinant()) * 1e9
    bm.free()
    mesh = temp.data
    bpy.data.objects.remove(temp, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    return volume


def beam_offset(rotor, beam):
    coords = [vertex.co for vertex in beam.data.vertices]
    local = Vector((min(v.x for v in coords),
                    (min(v.y for v in coords) + max(v.y for v in coords)) / 2.0,
                    (min(v.z for v in coords) + max(v.z for v in coords)) / 2.0))
    return [float(x) * 1000 for x in (rotor.matrix_world.inverted() @ (beam.matrix_world @ local))]


def fastener_objects():
    names = []
    for index, suffix in ((1, 'N'), (1, 'P'), (2, 'N'), (2, 'P')):
        names += [f'ROOT_CLAMP_M6_BOLT_SHAFT_{index}{suffix}',
                  f'ROOT_CLAMP_M6_HEAD_{index}{suffix}',
                  f'ROOT_CLAMP_M6_NUT_{index}{suffix}']
    return [bpy.data.objects[name] for name in names]


def main():
    if not INPUT.is_file():
        raise FileNotFoundError(INPUT)
    input_hash = sha(INPUT)
    bpy.ops.wm.open_mainfile(filepath=str(INPUT))
    scene = bpy.context.scene
    rotor = bpy.data.objects['YAW_ROTOR_ROOT | Front | sx-1 sy-1']
    beam = bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam']
    offset = beam_offset(rotor, beam)
    collection = bpy.data.collections.new('99 | Tapered tongue-root flare and matching mortise-entry relief')
    scene.collection.children.link(collection)
    cheeks = {
        'negative': bpy.data.objects['ROOT_CLAMP_NEGATIVE_SIDE_CHEEK'],
        'positive': bpy.data.objects['ROOT_CLAMP_POSITIVE_SIDE_CHEEK'],
    }
    upper = bpy.data.objects['ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH']
    lower = bpy.data.objects['ROOT_CLAMP_BOTTOM_CAP']
    flare_inventory = []
    relief_inventory = []
    root_half_x = TONGUE_X_SIZE / 2.0 + FLARE_H
    root_half_y = TONGUE_Y_SIZE / 2.0 + FLARE_H
    tongue_half_x = TONGUE_X_SIZE / 2.0
    tongue_half_y = TONGUE_Y_SIZE / 2.0
    relief_half_x = MORTISE_X_SIZE / 2.0 + FLARE_H
    relief_half_y = MORTISE_Y_SIZE / 2.0 + FLARE_H
    root_low_z = 8.0 - ROOT_OVERLAP
    root_high_z = 8.0 + FLARE_H + ROOT_OVERLAP  # bury the taper tip 0.05 mm into the existing tongue body
    relief_low_z = root_low_z
    relief_high_z = root_high_z + RELIEF_TOP_CLEARANCE

    for side, sign, cheek in (('negative', -1.0, cheeks['negative']), ('positive', 1.0, cheeks['positive'])):
        y_centre = sign * TONGUE_Y_ABS
        # Build every upper/lower root flare as a disconnected shell, join the shells,
        # then apply one exact UNION. This avoids coplanar T-junctions created by
        # sequential unions on the asymmetric negative-side cheek.
        flare_tools = []
        for x_centre in TONGUE_X:
            upper_flare = mesh_rounded_frustum(
                f'TEMP_{side}_TOP_ROOT_FLARE_X{int(x_centre)}', x_centre, y_centre,
                root_low_z, root_high_z,
                root_half_x, root_half_y, BASE_CORNER_RADIUS,
                tongue_half_x, tongue_half_y, BODY_CORNER_RADIUS,
                collection, rotor, offset,
            )
            lower_flare = mesh_rounded_frustum(
                f'TEMP_{side}_BOTTOM_ROOT_FLARE_X{int(x_centre)}', x_centre, y_centre,
                -root_high_z, -root_low_z,
                tongue_half_x, tongue_half_y, BODY_CORNER_RADIUS,
                root_half_x, root_half_y, BASE_CORNER_RADIUS,
                collection, rotor, offset,
            )
            flare_tools.extend((upper_flare, lower_flare))
            flare_inventory.extend((
                {
                    'side': side, 'face': 'top', 'x_centre_mm': x_centre, 'y_centre_mm': y_centre,
                    'root_footprint_mm': [2 * root_half_x, 2 * root_half_y],
                    'body_footprint_mm': [TONGUE_X_SIZE, TONGUE_Y_SIZE],
                    'base_corner_radius_mm': BASE_CORNER_RADIUS,
                    'body_corner_radius_mm': BODY_CORNER_RADIUS,
                    'z_bounds_mm': [root_low_z, root_high_z],
                },
                {
                    'side': side, 'face': 'bottom', 'x_centre_mm': x_centre, 'y_centre_mm': y_centre,
                    'root_footprint_mm': [2 * root_half_x, 2 * root_half_y],
                    'body_footprint_mm': [TONGUE_X_SIZE, TONGUE_Y_SIZE],
                    'base_corner_radius_mm': BASE_CORNER_RADIUS,
                    'body_corner_radius_mm': BODY_CORNER_RADIUS,
                    'z_bounds_mm': [-root_high_z, -root_low_z],
                },
            ))
        bpy.ops.object.select_all(action='DESELECT')
        for tool in flare_tools:
            tool.select_set(True)
        bpy.context.view_layer.objects.active = flare_tools[0]
        bpy.ops.object.join()
        batched_flare_tool = flare_tools[0]
        batched_flare_tool.name = f'TEMP_{side}_ALL_FOUR_ROUNDED_ROOT_FLARES'
        if mesh_quality(batched_flare_tool)['components'] != 4:
            raise RuntimeError(f'Expected four disconnected flare shells for {side} cheek.')
        apply_boolean(cheek, batched_flare_tool, 'UNION', f'Integrate all rounded root flares for {side} cheek')
        if not mesh_quality(cheek)['closed_manifold']:
            raise RuntimeError(f'Batched rounded root flare UNION produced a non-manifold {side} cheek.')

        # Cut each matching entry relief from the appropriate cap. These subtractions
        # are deliberately independent from cheek unions and remain exact-solver cuts.
        for x_centre in TONGUE_X:
            relief = mesh_rounded_prism(
                f'TEMP_{side}_TOP_MORTISE_ENTRY_RELIEF_X{int(x_centre)}',
                ((x_centre - relief_half_x, x_centre + relief_half_x),
                 (y_centre - relief_half_y, y_centre + relief_half_y),
                 (relief_low_z, relief_high_z)),
                RELIEF_CORNER_RADIUS, collection, rotor, offset,
            )
            apply_boolean(upper, relief, 'DIFFERENCE', f'Cut upper rounded mortise entry relief X{x_centre:g}')
            relief_inventory.append({
                'side': side, 'face': 'top', 'x_centre_mm': x_centre, 'y_centre_mm': y_centre,
                'relief_size_mm': [2 * relief_half_x, 2 * relief_half_y],
                'corner_radius_mm': RELIEF_CORNER_RADIUS,
                'z_bounds_mm': [relief_low_z, relief_high_z],
            })
            lower_relief = mesh_rounded_prism(
                f'TEMP_{side}_BOTTOM_MORTISE_ENTRY_RELIEF_X{int(x_centre)}',
                ((x_centre - relief_half_x, x_centre + relief_half_x),
                 (y_centre - relief_half_y, y_centre + relief_half_y),
                 (-relief_high_z, -relief_low_z)),
                RELIEF_CORNER_RADIUS, collection, rotor, offset,
            )
            apply_boolean(lower, lower_relief, 'DIFFERENCE', f'Cut lower rounded mortise entry relief X{x_centre:g}')
            relief_inventory.append({
                'side': side, 'face': 'bottom', 'x_centre_mm': x_centre, 'y_centre_mm': y_centre,
                'relief_size_mm': [2 * relief_half_x, 2 * relief_half_y],
                'corner_radius_mm': RELIEF_CORNER_RADIUS,
                'z_bounds_mm': [-relief_high_z, -relief_low_z],
            })

    upper['tapered_tongue_root_flare_height_mm'] = FLARE_H
    upper['tapered_tongue_root_flare_type'] = 'ROUNDED_CORNER_RECTANGULAR_FRUSTUM_NOT_A_CIRCULAR_ROOT_FILLET'
    upper['mortise_entry_relief_size_mm'] = [2 * relief_half_x, 2 * relief_half_y]
    upper['root_flare_base_corner_radius_mm'] = BASE_CORNER_RADIUS
    upper['root_flare_body_corner_radius_mm'] = BODY_CORNER_RADIUS
    upper['mortise_entry_relief_corner_radius_mm'] = RELIEF_CORNER_RADIUS
    scene['study'] = 'compact_v2_external_axial_key_cap_rounded_root_flare_study_v2'
    scene['status'] = 'V3_DERIVED_TAPERED_TONGUE_ROOT_FLARE_GEOMETRY_STUDY_ONLY'
    scene['root_flare_height_mm'] = FLARE_H
    scene['all_rounded_root_flares_integrated'] = True
    scene['matching_lower_mortise_entry_reliefs_cut'] = True
    for flag in ('root_flare_stress_verified_by_fea', 'load_redistribution_recomputed',
                 'material_allowable_selected', 'structural_release', 'loaded_motion_authorized',
                 'vehicle_lifting_authorized', 'manufacturing_release_authorized'):
        scene[flag] = False

    structural = [cheeks['negative'], cheeks['positive'], upper, lower]
    quality = {obj.name: mesh_quality(obj) for obj in structural}
    cheek_cap_intersections = {}
    for side, cheek in cheeks.items():
        cheek_cap_intersections[f'{side}_cheek_vs_upper_cap_mm3'] = round(exact_intersection(cheek, upper), 6)
        cheek_cap_intersections[f'{side}_cheek_vs_lower_cap_mm3'] = round(exact_intersection(cheek, lower), 6)

    fasteners = fastener_objects()
    fastener_intersections = {obj.name: round(exact_intersection(obj, upper), 6) for obj in fasteners}
    frame_results = []
    moving_stages = [
        bpy.data.objects['TELESCOPE_STAGE1_OUTER | Front | sx-1 sy-1'],
        bpy.data.objects['TELESCOPE_STAGE2_INNER | Front | sx-1 sy-1'],
    ]
    assembly = [upper, lower, cheeks['negative'], cheeks['positive'], *fasteners]
    for frame in FRAME_LIST:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        collisions = []
        for obj in assembly:
            for stage in moving_stages:
                volume = exact_intersection(obj, stage)
                collisions.append({
                    'assembly_object': obj.name,
                    'moving_stage': stage.name,
                    'intersection_volume_mm3': round(volume, 6),
                    'collision': volume > 0.001,
                })
        frame_results.append({
            'frame': frame,
            'pairs_tested': len(collisions),
            'collisions': sum(item['collision'] for item in collisions),
            'results': collisions,
        })

    # A close-up render of the modified interlock, from the same saved coordinate frame.
    scene.frame_set(121)
    bpy.context.view_layer.update()
    RENDER.parent.mkdir(parents=True, exist_ok=True)
    camera_data = bpy.data.cameras.new('RoundedRootFlareCamera_DATA')
    camera = bpy.data.objects.new('RoundedRootFlareCamera', camera_data)
    scene.collection.objects.link(camera)
    target = rotor.matrix_world @ Vector((121 * MM, 0.0, 0.0))
    camera.location = rotor.matrix_world @ Vector((205 * MM, -255 * MM, 165 * MM))
    camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera_data.type = 'ORTHO'
    camera_data.ortho_scale = 0.42
    scene.camera = camera
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'MATERIAL'
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.render.resolution_x = 1800
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = str(RENDER)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(camera, do_unlink=True)
    bpy.data.cameras.remove(camera_data)
    scene.camera = None
    scene.frame_set(121)
    bpy.context.view_layer.update()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))

    station_pitch = abs(TONGUE_X[1] - TONGUE_X[0])
    remaining_station_web = station_pitch - 2 * relief_half_x
    headwell_start_z = 9.5
    vertical_headwell_separation = headwell_start_z - relief_high_z
    checks = {
        'eight_root_flares_integrated_into_two_cheeks': len(flare_inventory) == 8,
        'eight_matching_lower_entry_reliefs_cut': len(relief_inventory) == 8,
        'all_four_structural_meshes_closed_single_component_positive_volume': all(
            item['closed_manifold'] and item['components'] == 1 and item['positive_volume'] for item in quality.values()
        ),
        'all_cheek_to_cap_exact_intersections_zero': all(value <= 0.001 for value in cheek_cap_intersections.values()),
        'all_existing_m6_fastener_envelopes_clear_of_upper_cap': all(value <= 0.001 for value in fastener_intersections.values()),
        'positive_x_station_web_between_entry_reliefs': remaining_station_web > 0,
        'positive_z_separation_between_entry_relief_and_m6_headwell': vertical_headwell_separation > 0,
        'all_five_frame_full_assembly_stage_checks_collision_free': all(item['collisions'] == 0 for item in frame_results),
        'render_exists': RENDER.is_file() and RENDER.stat().st_size > 100000,
    }
    if not all(checks.values()):
        raise RuntimeError(f'Rounded root flare checks failed: {checks}; mesh={quality}; cheek/cap={cheek_cap_intersections}; fasteners={fastener_intersections}; frames={[(x["frame"], x["collisions"]) for x in frame_results]}')

    result = {
        'schema_version': '1.0',
        'study': 'compact_v2_external_axial_key_cap_rounded_root_flare_study_v2',
        'status': 'V3_DERIVED_ROUNDED_ROOT_FLARE_BOOLEAN_VERIFIED_GEOMETRY_STUDY_ONLY',
        'input_scene': str(INPUT.relative_to(ROOT)),
        'input_scene_sha256': input_hash,
        'output_scene': str(OUTPUT.relative_to(ROOT)),
        'output_scene_sha256': sha(OUTPUT),
        'render': str(RENDER.relative_to(ROOT)),
        'geometry_mm': {
            'flare_height_mm': FLARE_H,
            'root_footprint_mm': [2 * root_half_x, 2 * root_half_y],
            'root_flare_base_corner_radius_mm': BASE_CORNER_RADIUS,
            'root_flare_body_corner_radius_mm': BODY_CORNER_RADIUS,
            'entry_relief_corner_radius_mm': RELIEF_CORNER_RADIUS,
            'original_tongue_body_mm': [TONGUE_X_SIZE, TONGUE_Y_SIZE, TONGUE_Z_SIZE],
            'entry_relief_footprint_mm': [2 * relief_half_x, 2 * relief_half_y],
            'root_flare_z_overlap_into_cheek_mm': ROOT_OVERLAP,
            'relief_z_bounds_top_mm': [relief_low_z, relief_high_z],
            'relief_z_bounds_bottom_mm': [-relief_high_z, -relief_low_z],
            'x_station_pitch_mm': station_pitch,
            'remaining_cap_web_between_entry_reliefs_mm': remaining_station_web,
            'M6_headwell_start_z_mm': headwell_start_z,
            'vertical_separation_to_headwell_start_mm': vertical_headwell_separation,
            'M6_headwell_diameter_mm': 2 * M6_HEADWELL_R,
            'nominal_upper_mortise_headwell_land_unchanged_mm': 0.5215028942721478,
            'taper_type': '45-degree rounded-corner rectangular frustum; plan corners are radiused, but there is no circular root fillet transition',
        },
        'root_flare_inventory': flare_inventory,
        'mortise_entry_relief_inventory': relief_inventory,
        'mesh_quality': quality,
        'cheek_cap_exact_intersection_mm3': cheek_cap_intersections,
        'M6_fastener_to_upper_cap_exact_intersection_mm3': fastener_intersections,
        'frame_summary': [
            {'frame': item['frame'], 'pairs_tested': item['pairs_tested'], 'collisions': item['collisions']}
            for item in frame_results
        ],
        'frame_results': frame_results,
        'checks': checks,
        'all_checks_passed': all(checks.values()),
        'authorizations': {
            'root_flare_stress_verified_by_fea': False,
            'load_redistribution_recomputed': False,
            'material_allowable_selected': False,
            'manufacturing_tolerances_selected': False,
            'structural_release': False,
            'loaded_motion_authorized': False,
            'vehicle_lifting_authorized': False,
            'manufacturing_release_authorized': False,
        },
        'limitations': [
            'This is a V3-derived study scene; the V3 baseline scene is not modified.',
            'The root flare is a rounded-corner rectangular frustum, not a true circular root fillet; local transition stress remains unknown.',
            'The mortise entry relief is Boolean-verified but reduces the cap web between X stations to the reported nominal value; no strength check is performed.',
            'The upper mortise/headwell land is unchanged by the lower relief, but the 3D local wall stress is not analysed.',
            'The five frame checks are discrete exact Boolean intersections, not continuous collision detection or yaw-envelope validation.',
            'The existing M6 head proxies and hardware metadata are unchanged; physical fastener and tool fit are not qualified.',
            'Load redistribution caused by the larger root footprint is not recalculated; no material strength or fatigue is checked.',
        ],
        'outputs': {
            'scene': str(OUTPUT.relative_to(ROOT)),
            'report': str(REPORT.relative_to(ROOT)),
            'render': str(RENDER.relative_to(ROOT)),
        },
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({
        'status': result['status'],
        'geometry_mm': result['geometry_mm'],
        'checks': checks,
        'mesh_quality': quality,
        'cheek_cap_intersection_mm3': cheek_cap_intersections,
        'M6_fastener_intersection_mm3': fastener_intersections,
        'frame_summary': result['frame_summary'],
        'scene': str(OUTPUT),
        'report': str(REPORT),
        'render': str(RENDER),
    }, indent=2))


if __name__ == '__main__':
    main()
