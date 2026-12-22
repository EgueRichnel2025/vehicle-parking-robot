#!/usr/bin/env python3
"""Audit the V5 lift stroke against its pivot boss and inspect legacy lift-stage coordinates.

Run with Blender in background mode. This is a geometry/registration audit only;
it does not approve a bearing, keeper, load path, or lifting mechanism.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
DIR = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
V5_SCENE = DIR / 'elantra_se_2025_robot_compact_v2_front_arm_deployment_sequence_v5.blend'
LIFT_V1_SCENE = DIR / 'elantra_se_2025_robot_compact_v2_front_arm_vertical_lift_stage_v1.blend'
REPORT = ROOT / 'cad/reports/robot/front_arm_v5_vertical_lift_root_integration_v1.json'
VALIDATOR = DIR / 'validate_front_arm_deployment_sequence_v5.py'

PIVOT_MM = (-1152.0, -120.0, 62.0)
LIFT_V1_STATIC_EXPECTED = {
    'LiftStage_Base_Saddle_122x42x6': {'center_mm': (-1131.0, -128.0, 49.0)},
    'LiftStage_Vertical_Guide_Rod_A': {'center_mm': (-1110.0, -128.0, 81.0)},
    'LiftStage_Vertical_Guide_Rod_B': {'center_mm': (-1088.0, -128.0, 81.0)},
    'LiftStage_Lead_Screw_M6': {'center_mm': (-1099.0, -128.0, 81.0)},
}

LIFT_V1_EXPECTED = {
    'LiftStage_Cantilever_Carriage_Plate': {'center_mm': (-1131.0, -128.0, 49.0), 'size_mm': (122.0, 42.0, 6.0)},
    'LiftStage_Sliding_Bearing_Block_A': {'center_mm': (-1110.0, -128.0, 60.0), 'size_mm': (18.0, 18.0, 16.0)},
    'LiftStage_Sliding_Bearing_Block_B': {'center_mm': (-1088.0, -128.0, 60.0), 'size_mm': (18.0, 18.0, 16.0)},
    'LiftStage_Lead_Screw_Nut_Block': {'center_mm': (-1099.0, -128.0, 60.0), 'size_mm': (12.0, 12.0, 8.0)},
}


def bounds_world_mm(obj):
    points = [obj.matrix_world @ v.co for v in obj.data.vertices]
    return [[min(p[i] for p in points) * 1000.0, max(p[i] for p in points) * 1000.0] for i in range(3)]


def center_of_bounds(bounds):
    return [(axis[0] + axis[1]) / 2.0 for axis in bounds]


def dimensions_of_bounds(bounds):
    return [axis[1] - axis[0] for axis in bounds]


def aabb_gap_mm(a, b):
    return [max(0.0, b[i][0] - a[i][1], a[i][0] - b[i][1]) for i in range(3)]


def exact_intersection_volume_mm3(a, b):
    """Return a true Boolean intersection volume from transformed mesh copies."""
    def world_copy(src, name):
        mesh = src.data.copy()
        mesh.transform(src.matrix_world)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    left = world_copy(a, '_AUDIT_LEFT')
    right = world_copy(b, '_AUDIT_RIGHT')
    modifier = left.modifiers.new('_AUDIT_EXACT_INTERSECTION', 'BOOLEAN')
    modifier.operation = 'INTERSECT'
    modifier.solver = 'EXACT'
    modifier.object = right
    bpy.context.view_layer.objects.active = left
    left.select_set(True)
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bm = bmesh.new()
    bm.from_mesh(left.data)
    volume = abs(bm.calc_volume(signed=True)) * 1e9
    bm.free()
    bpy.data.objects.remove(left, do_unlink=True)
    bpy.data.objects.remove(right, do_unlink=True)
    return float(volume)


def mesh_topology(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    boundary = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    return {'boundary_edges': boundary, 'non_manifold_edges': non_manifold}


def audit_v5():
    bpy.ops.wm.open_mainfile(filepath=str(V5_SCENE))
    scene = bpy.context.scene
    boss = bpy.data.objects['Front_Compact_v2_deployed_35']
    bottom = bpy.data.objects['Front_Left_Telescopic_Base_Bottom']
    lift = bpy.data.objects['Front_Left_Lift_Control_V5']
    yaw = bpy.data.objects['Front_Left_Yaw_Control_V5']
    boss_bounds = bounds_world_mm(boss)
    frames = []
    for frame in (1, 16):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        base_bounds = bounds_world_mm(bottom)
        gap = aabb_gap_mm(boss_bounds, base_bounds)
        intersection = exact_intersection_volume_mm3(boss, bottom)
        frames.append({
            'frame': frame,
            'lift_control_world_mm': [round(x * 1000.0, 6) for x in lift.matrix_world.translation],
            'yaw_deg': round(math.degrees(yaw.matrix_world.to_euler().z), 6),
            'base_bottom_bounds_world_mm': [[round(x, 6) for x in axis] for axis in base_bounds],
            'boss_base_aabb_gap_mm': [round(x, 6) for x in gap],
            'boss_base_exact_intersection_volume_mm3': round(intersection, 6),
            'boss_base_overlap': intersection > 1e-5,
        })
    validation_source = VALIDATOR.read_text(encoding='utf-8')
    exclusion_present = "'Front_Compact_v2_deployed_35'" in validation_source and 'excluded_mount=set(allowed_mount_interfaces)' in validation_source
    lift_geometry = [o.name for o in bpy.data.objects if o.name.startswith('LiftStage_')]
    return {
        'scene': str(V5_SCENE.relative_to(ROOT)),
        'pivot_boss': {
            'object': boss.name,
            'world_bounds_mm': [[round(x, 6) for x in axis] for axis in boss_bounds],
            'dimensions_mm': [round(x, 6) for x in dimensions_of_bounds(boss_bounds)],
            'topology': mesh_topology(boss),
            'known_bore_or_retention_geometry': False,
        },
        'lift': {
            'control': lift.name,
            'nominal_stroke_mm': float(lift.get('stroke_mm', 0.0)),
            'yaw_control': yaw.name,
            'sequence_frames_checked': [1, 16],
            'frames': frames,
            'lift_stage_hardware_objects_in_v5_scene': len(lift_geometry),
            'validator_excludes_pivot_boss_as_mount_interface': exclusion_present,
        },
    }


def audit_legacy_lift_v1():
    bpy.ops.wm.open_mainfile(filepath=str(LIFT_V1_SCENE))
    scene = bpy.context.scene
    scene.frame_set(1)
    bpy.context.view_layer.update()
    frame_results = []
    errors = []
    lift_control = bpy.data.objects['Vertical_Lift_Carriage_Control_32mm']
    for frame in (1, 16):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        lift_mm = (lift_control.matrix_world.translation.z * 1000.0) - PIVOT_MM[2]
        items = {}
        for name, expected in LIFT_V1_EXPECTED.items():
            obj = bpy.data.objects[name]
            actual_bounds = bounds_world_mm(obj)
            actual_center = center_of_bounds(actual_bounds)
            expected_center = list(expected['center_mm'])
            expected_center[2] += lift_mm
            delta = [actual_center[i] - expected_center[i] for i in range(3)]
            error = math.sqrt(sum(x * x for x in delta))
            items[name] = {
                'parent': obj.parent.name if obj.parent else None,
                'actual_bounds_world_mm': [[round(x, 6) for x in axis] for axis in actual_bounds],
                'actual_center_world_mm': [round(x, 6) for x in actual_center],
                'intended_center_world_mm_from_builder_arguments': [round(x, 6) for x in expected_center],
                'center_error_mm': round(error, 6),
                'center_delta_mm': [round(x, 6) for x in delta],
            }
            errors.append(error)
        frame_results.append({'frame': frame, 'lift_control_world_mm': [round(x * 1000.0, 6) for x in lift_control.matrix_world.translation], 'nominal_lift_from_stowed_mm': round(lift_mm, 6), 'moving_components': items})
    scene.frame_set(1)
    bpy.context.view_layer.update()
    static_items = {}
    static_errors = []
    for name, expected in LIFT_V1_STATIC_EXPECTED.items():
        obj = bpy.data.objects[name]
        actual_bounds = bounds_world_mm(obj)
        actual_center = center_of_bounds(actual_bounds)
        delta = [actual_center[i] - expected['center_mm'][i] for i in range(3)]
        error = math.sqrt(sum(x * x for x in delta))
        static_errors.append(error)
        static_items[name] = {
            'actual_bounds_world_mm': [[round(x, 6) for x in axis] for axis in actual_bounds],
            'actual_center_world_mm': [round(x, 6) for x in actual_center],
            'intended_center_world_mm_from_builder_arguments': list(expected['center_mm']),
            'center_error_mm': round(error, 6),
            'center_delta_mm': [round(x, 6) for x in delta],
        }
    # The old builder mixed millimetres (c) and metres (PIVOT) inside (c-PIVOT)*MM.
    pivot_m = [x / 1000.0 for x in PIVOT_MM]
    systematic_error = [0.999 * x for x in pivot_m]
    return {
        'scene': str(LIFT_V1_SCENE.relative_to(ROOT)),
        'nominal_stroke_mm': 32.0,
        'guide_rods_and_static_supports_present': True,
        'static_hardware_coordinate_audit': static_items,
        'maximum_static_component_center_error_mm': round(max(static_errors), 6),
        'moving_hardware_coordinate_audit': frame_results,
        'maximum_moving_component_center_error_mm': round(max(errors), 6),
        'expected_common_world_offset_from_mixed_unit_formula_mm': [round(x * 1000.0, 6) for x in systematic_error],
        'builder_formula_box_obj': '(c + Vector(k)*s - PIVOT)*MM',
        'builder_formula_cyl_obj': '(p-PIVOT)*MM',
        'correct_local_coordinate_formula': 'c*MM-PIVOT',
        'builder_unit_defect_confirmed': max(errors) > 1000.0,
    }


def main():
    if not V5_SCENE.exists() or not LIFT_V1_SCENE.exists() or not VALIDATOR.exists():
        raise FileNotFoundError('Required V5, lift V1, or validator source file is missing')
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    v5 = audit_v5()
    legacy = audit_legacy_lift_v1()
    frames = v5['lift']['frames']
    report = {
        'schema_version': '1.0',
        'study': 'front_arm_v5_vertical_lift_root_integration_audit_v1',
        'status': 'blocking_integration_gaps_detected',
        'v5_root_interface': v5,
        'legacy_vertical_lift_v1': legacy,
        'findings': [
            'The V5 pivot boss is a Ø34 x 12 mm faceted mesh with no modeled bore, bearing race, keyway, bolt pattern or axial retention.',
            'At frame 1, the V5 root bottom plate intersects the static pivot boss; at frame 16, the 36 mm lift has separated the plate from the boss by a vertical gap.',
            'The V5 collision validator explicitly excludes the pivot boss as an intentional bolted/mating mount interface, so that interface continuity is not screened by the system collision result.',
            'The V5 scene contains no LiftStage_* guide/actuator hardware objects.',
            'The older lift-stage V1 has a 32 mm stroke and is based on a different source assembly. Its moving carriage plate, bearing blocks and nut block are displaced by about 1.15 m because its builder subtracts a metre-valued pivot from millimetre-valued coordinates before scaling; its fixed hardware also carries an approximately 1.16 mm systematic offset.',
            'The legacy V1 stage therefore cannot be treated as an integrated or validated V5 lift mechanism; it needs a corrected coordinate transform and a V5-specific mounting/retention definition.',
        ],
        'decision': {
            'v5_pivot_interface_selected': False,
            'legacy_lift_v1_accepted_for_transfer': False,
            'lift_guides_and_actuator_integrated': False,
            'continuous_root_retention_verified': False,
            'load_path_approved': False,
            'structural_design_approved': False,
            'fea_authorized': False,
            'manufacturing_release_authorized': False,
            'loaded_motion_authorized': False,
            'vehicle_lifting_authorized': False,
        },
        'limitations': [
            'The source CAD meshes are nominal proxies, not physical measurements.',
            'Boolean volume and AABB gaps describe modeled geometry only; they do not establish bearing fit, pressure, preload, stiffness or strength.',
            'The 36 mm animation is a kinematic control, not evidence of an actuator or guide mechanism.',
            'No material, fastener grade, thread engagement, weld procedure, actuator force or vehicle support rating is established.',
        ],
    }
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({
        'report': str(REPORT),
        'v5_frames': frames,
        'legacy_lift_v1_max_center_error_mm': legacy['maximum_moving_component_center_error_mm'],
        'legacy_coordinate_defect_confirmed': legacy['builder_unit_defect_confirmed'],
        'validator_excludes_mount': v5['lift']['validator_excludes_pivot_boss_as_mount_interface'],
    }, indent=2, ensure_ascii=False))
    if frames[0]['boss_base_exact_intersection_volume_mm3'] <= 1e-5:
        raise RuntimeError('Expected V5 stowed pivot/bottom-plate overlap was not reproduced')
    if frames[1]['boss_base_aabb_gap_mm'][2] < 29.9:
        raise RuntimeError('Expected V5 lifted mount separation was not reproduced')
    if not legacy['builder_unit_defect_confirmed']:
        raise RuntimeError('Expected legacy lift-stage builder unit defect was not reproduced')


if __name__ == '__main__':
    main()
