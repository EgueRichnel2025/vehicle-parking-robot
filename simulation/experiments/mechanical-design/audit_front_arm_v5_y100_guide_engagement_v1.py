#!/usr/bin/env python3
"""Independently audit Y100 guide-block containment over the nominal 36 mm lift.

Reads the saved concept scene, changes only the in-memory lift-controller
transform, and writes a measurement report. It does not save or modify the
Blender scene. Results concern envelope containment only, not guide ratings.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
SCENE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v5_y100_transverse_carriage_concept_v1.blend'
OUTPUT = ROOT / 'cad/reports/robot/front_arm_v5_y100_guide_engagement_v1.json'
STROKE_MM = 36.0


def bounds_mm(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return [
        [round(min(point[axis] for point in points) * 1000.0, 6),
         round(max(point[axis] for point in points) * 1000.0, 6)]
        for axis in range(3)
    ]


def main():
    if not SCENE.is_file():
        raise FileNotFoundError(SCENE)
    source_hash_before = hashlib.sha256(SCENE.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    lift = bpy.data.objects['Front_Left_Lift_Control_V5']
    rails = [
        bpy.data.objects['V5_Y100_Vertical_Rail_Envelope_A'],
        bpy.data.objects['V5_Y100_Vertical_Rail_Envelope_B'],
    ]
    blocks = [
        bpy.data.objects['V5_Y100_Moving_Guide_Block_A_Proxy'],
        bpy.data.objects['V5_Y100_Moving_Guide_Block_B_Proxy'],
    ]
    if any(block.parent != lift for block in blocks):
        raise AssertionError('Both guide block envelopes must be children of the V5 lift control')
    if any(rail.parent is not None for rail in rails):
        raise AssertionError('Guide rail envelopes are expected to remain fixed')

    scene.frame_set(1)
    bpy.context.view_layer.update()
    lift_start = tuple(float(v) for v in lift.location)
    rail_bounds = [bounds_mm(rail) for rail in rails]
    start_block_bounds = [bounds_mm(block) for block in blocks]
    states = []
    for travel_mm in range(int(STROKE_MM) + 1):
        lift.location.z = lift_start[2] + travel_mm / 1000.0
        bpy.context.view_layer.update()
        block_rows = []
        for rail, block, rb in zip(rails, blocks, rail_bounds):
            bb = bounds_mm(block)
            overlap_z = max(0.0, min(rb[2][1], bb[2][1]) - max(rb[2][0], bb[2][0]))
            bottom_margin = bb[2][0] - rb[2][0]
            top_margin = rb[2][1] - bb[2][1]
            fully_contained = bb[2][0] >= rb[2][0] and bb[2][1] <= rb[2][1]
            block_rows.append({
                'rail': rail.name,
                'block': block.name,
                'block_bounds_mm': bb,
                'rail_bounds_mm': rb,
                'axial_overlap_mm': round(overlap_z, 6),
                'rail_end_margin_bottom_mm': round(bottom_margin, 6),
                'rail_end_margin_top_mm': round(top_margin, 6),
                'block_fully_within_rail_span': fully_contained,
            })
        states.append({'travel_mm': travel_mm, 'blocks': block_rows})

    min_engagement = min(row['axial_overlap_mm'] for state in states for row in state['blocks'])
    min_bottom_margin = min(row['rail_end_margin_bottom_mm'] for state in states for row in state['blocks'])
    min_top_margin = min(row['rail_end_margin_top_mm'] for state in states for row in state['blocks'])
    max_bottom_margin = max(row['rail_end_margin_bottom_mm'] for state in states for row in state['blocks'])
    max_top_margin = max(row['rail_end_margin_top_mm'] for state in states for row in state['blocks'])
    all_contained = all(row['block_fully_within_rail_span'] for state in states for row in state['blocks'])
    unique_engagement = sorted({row['axial_overlap_mm'] for state in states for row in state['blocks']})
    lift.location = lift_start
    bpy.context.view_layer.update()
    source_hash_after = hashlib.sha256(SCENE.read_bytes()).hexdigest()

    report = {
        'schema_version': '1.0',
        'study': 'front_arm_v5_y100_guide_engagement_v1',
        'status': 'PASS_ENVELOPE_CONTAINMENT_ONLY' if all_contained else 'FAIL_GUIDE_BLOCK_EXITS_RAIL_SPAN',
        'scene': str(SCENE.relative_to(ROOT)),
        'source_scene_sha256_before': source_hash_before,
        'source_scene_sha256_after': source_hash_after,
        'source_scene_unchanged': source_hash_before == source_hash_after,
        'lift_control': lift.name,
        'lift_control_parent_start_mm': [round(v * 1000.0, 6) for v in lift_start],
        'nominal_stroke_mm': STROKE_MM,
        'sampled_states': len(states),
        'rail_bounds_mm': {rail.name: rb for rail, rb in zip(rails, rail_bounds)},
        'block_start_bounds_mm': {block.name: bb for block, bb in zip(blocks, start_block_bounds)},
        'summary': {
            'rail_axial_length_mm': round(rail_bounds[0][2][1] - rail_bounds[0][2][0], 6),
            'guide_block_axial_height_mm': round(start_block_bounds[0][2][1] - start_block_bounds[0][2][0], 6),
            'stroke_plus_block_height_mm': round(STROKE_MM + (start_block_bounds[0][2][1] - start_block_bounds[0][2][0]), 6),
            'unused_rail_length_after_stroke_and_block_mm': round((rail_bounds[0][2][1] - rail_bounds[0][2][0]) - STROKE_MM - (start_block_bounds[0][2][1] - start_block_bounds[0][2][0]), 6),
            'minimum_axial_overlap_per_block_mm': round(min_engagement, 6),
            'unique_axial_overlap_values_mm': unique_engagement,
            'minimum_bottom_end_margin_over_sweep_mm': round(min_bottom_margin, 6),
            'maximum_bottom_end_margin_over_sweep_mm': round(max_bottom_margin, 6),
            'minimum_top_end_margin_over_sweep_mm': round(min_top_margin, 6),
            'maximum_top_end_margin_over_sweep_mm': round(max_top_margin, 6),
            'all_blocks_fully_contained_in_rail_span': all_contained,
            'nominal_rail_cross_section_mm': [20.0, 20.0],
            'nominal_block_window_mm': [21.0, 21.0],
            'nominal_side_clearance_each_side_mm': 0.5,
            'transverse_rail_center_spacing_mm': 100.0,
        },
        'states': states,
        'authorization': {
            'guide_supplier_selected': False,
            'guide_rating_approved': False,
            'moment_capacity_established': False,
            'tolerance_stack_approved': False,
            'lubrication_or_contamination_suitability_approved': False,
            'manufacturing_release_authorized': False,
            'loaded_motion_authorized': False,
            'vehicle_lifting_authorized': False,
        },
        'limitations': [
            'The rails are generic 20x20 mm envelopes and the blocks are generic 34x34x16 mm hollow envelopes, not supplier components.',
            'Axial overlap is the AABB/geometric overlap of the block envelope with the rail length; it is not a rated bearing engagement length.',
            'The model has no rolling elements, preload, bearing contact geometry, seals, lubrication specification, rail mounting fasteners or ratings.',
            'The nominal 0.5 mm side clearance is not a tolerance stack and does not account for straightness, parallelism, deflection, wear, dirt or thermal expansion.',
            'The check is limited to block-to-own-rail envelope containment during pure Z translation; it does not establish cross-rail alignment, load capacity, stiffness, moment resistance, stability or safe lifting.',
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('GUIDE_ENGAGEMENT_STATUS', report['status'])
    print('SAMPLED_STATES', len(states))
    print('RAIL_LENGTH_MM', report['summary']['rail_axial_length_mm'])
    print('BLOCK_HEIGHT_MM', report['summary']['guide_block_axial_height_mm'])
    print('MINIMUM_OVERLAP_MM', report['summary']['minimum_axial_overlap_per_block_mm'])
    print('END_MARGINS_MIN_BOTTOM_TOP_MM', report['summary']['minimum_bottom_end_margin_over_sweep_mm'], report['summary']['minimum_top_end_margin_over_sweep_mm'])
    print('SOURCE_SCENE_UNCHANGED', report['source_scene_unchanged'])
    print('REPORT', OUTPUT.relative_to(ROOT))
    if report['status'] != 'PASS_ENVELOPE_CONTAINMENT_ONLY' or not report['source_scene_unchanged']:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
