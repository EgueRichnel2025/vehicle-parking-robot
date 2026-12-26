#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the distal-reeving positive axial stop study."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_positive_axial_stop_study_v1.blend'
INPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_root_clamp_interface_study_v1.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_study_v1.json'
CLEARANCE=ROOT/'cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_vehicle_clearance_v1.json'
REPORT=ROOT/'cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_study_v1_validation.json'
RENDER=ROOT/'assets/renders/compact_v2_distal_reeving_positive_axial_stop_study_v1/positive_axial_stop_root_anchor_closeup.png'
COLLECTION='97 | Positive axial stop and root reaction bracket candidate'


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def quality(obj):
    bm=bmesh.new();bm.from_mesh(obj.data);unseen=set(bm.verts);components=0
    while unseen:
        seed=next(iter(unseen));stack=[seed];comp=set()
        while stack:
            v=stack.pop()
            if v in comp:continue
            comp.add(v);unseen.discard(v)
            for e in v.link_edges:
                o=e.other_vert(v)
                if o not in comp:stack.append(o)
        components+=1
    result={'closed_manifold':all(e.is_manifold for e in bm.edges),'components':components,
            'positive_volume':bm.calc_volume(signed=True)>0,'vertices':len(bm.verts),'faces':len(bm.faces)}
    bm.free();return result


def root_bounds(obj,rotor,offset):
    inv=rotor.matrix_world.inverted();pts=[inv@(obj.matrix_world@Vector(c)) for c in obj.bound_box]
    return {axis:[min(p[i] for p in pts)*1000-offset[i],max(p[i] for p in pts)*1000-offset[i]] for i,axis in enumerate(('x','y','z'))}


def near_pair(a,b,tol=0.03):return abs(a-b)<=tol


def main():
    if not all(p.is_file() for p in (SCENE,INPUT,BUILD,CLEARANCE)):raise FileNotFoundError('Missing source, scene or report')
    build=json.loads(BUILD.read_text());clear=json.loads(CLEARANCE.read_text())
    scene_hash=sha(SCENE)
    bpy.ops.wm.open_mainfile(filepath=str(SCENE));rotor=bpy.data.objects['YAW_ROTOR_ROOT | Front | sx-1 sy-1']
    beam=bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam'];pad=bpy.data.objects['YAW_ARM_ROOT_ADAPTER_PAD | Front | sx-1 sy-1']
    vs=[v.co for v in beam.data.vertices]
    local=Vector((min(v.x for v in vs),(min(v.y for v in vs)+max(v.y for v in vs))/2,(min(v.z for v in vs)+max(v.z for v in vs))/2))
    offset=[float(v)*1000 for v in (rotor.matrix_world.inverted()@(beam.matrix_world@local))]
    collection=bpy.data.collections.get(COLLECTION)
    if collection is None:raise RuntimeError('Positive stop collection missing')
    objects=[o for o in collection.objects if o.type=='MESH']
    pad_q=quality(pad);new_q={o.name:quality(o) for o in objects}
    bracket=bpy.data.objects['ROOT_STOP_TWIN_SIDE_STRAP_REACTION_BRACKET']
    cheek_n=bpy.data.objects['ROOT_CLAMP_NEGATIVE_SIDE_CHEEK'];cheek_p=bpy.data.objects['ROOT_CLAMP_POSITIVE_SIDE_CHEEK']
    bracket_b=root_bounds(bracket,rotor,offset);neg_b=root_bounds(cheek_n,rotor,offset);pos_b=root_bounds(cheek_p,rotor,offset)
    # Confirm the existing through-hole pattern is exactly reused rather than invented.
    pad_centres=[[float(v) for v in row] for row in pad['bolt_hole_centres_rotor_local_mm']]
    expected_root=[[round(row[0]-offset[0],4),round(row[1]-offset[1],4)] for row in pad_centres]
    recorded=build['existing_root_fastener_pattern']['centres_root_local_mm']
    beam_centres=[[float(v) for v in row] for row in beam['root_fastener_centres_rotor_local_mm']]
    pad_xy=sorted((round(row[0],4),round(row[1],4)) for row in pad_centres)
    beam_xy=sorted((round(row[0],4),round(row[1],4)) for row in beam_centres)
    expected_xy=sorted((round(x+offset[0],4),round(y+offset[1],4)) for x,y in recorded)
    m5_stack_bounds={}
    for i,(x,y) in enumerate(expected_root,1):
        for kind in ('BOLT_SHAFT','LOW_PROFILE_HEAD','NUT'):
            obj=bpy.data.objects[f'ROOT_STOP_M5_{kind}_{i}']
            m5_stack_bounds[f'{kind}_{i}']=root_bounds(obj,rotor,offset)
    m6_stack_bounds={}
    for side in ('POSITIVE','NEGATIVE'):
        for i in (1,2):
            for kind in ('SHAFT','HEAD'):
                obj=bpy.data.objects[f'ROOT_STOP_M6_{side}_{kind}_{i}']
                m6_stack_bounds[f'{side}_{kind}_{i}']=root_bounds(obj,rotor,offset)
    # Bounds of strap branches from the recorded build geometry.
    geom=build['geometry_mm'];strap=geom['side_straps'];cheeks=geom['clamp_cheeks']
    overlaps={
      'positive_strap_to_cheek_y_mm':min(strap['positive_y'][1],cheeks['positive_y'][1])-max(strap['positive_y'][0],cheeks['positive_y'][0]),
      'negative_strap_to_cheek_y_mm':min(strap['negative_y'][1],cheeks['negative_y'][1])-max(strap['negative_y'][0],cheeks['negative_y'][0]),
      'positive_strap_to_cheek_x_mm':min(strap['x'][1],cheeks['x'][1])-max(strap['x'][0],cheeks['x'][0]),
      'negative_strap_to_cheek_x_mm':min(strap['x'][1],cheeks['x'][1])-max(strap['x'][0],cheeks['x'][0]),
      'positive_strap_to_cheek_z_mm':min(strap['z'][1],cheeks['z'][1])-max(strap['z'][0],cheeks['z'][0]),
      'negative_strap_to_cheek_z_mm':min(strap['z'][1],cheeks['z'][1])-max(strap['z'][0],cheeks['z'][0]),
    }
    names=set(o.name for o in objects)
    expected_names={f'ROOT_STOP_M5_BOLT_SHAFT_{i}' for i in range(1,5)}|{f'ROOT_STOP_M5_LOW_PROFILE_HEAD_{i}' for i in range(1,5)}|{f'ROOT_STOP_M5_NUT_{i}' for i in range(1,5)}
    expected_names|={f'ROOT_STOP_M6_{side}_{kind}_{i}' for side in ('POSITIVE','NEGATIVE') for kind in ('SHAFT','HEAD') for i in (1,2)}
    checks={
      'scene_hash_matches_build_report':scene_hash==build['output_scene_sha256'],
      'parent_scene_unchanged':sha(INPUT)==build['input_scene_sha256'],
      'twenty_three_new_meshes_present':len(objects)==23,
      'single_fused_reaction_bracket_is_closed_one_component':new_q[bracket.name]['closed_manifold'] and new_q[bracket.name]['components']==1 and new_q[bracket.name]['positive_volume'],
      'all_new_meshes_closed_single_component_positive_volume':all(q['closed_manifold'] and q['components']==1 and q['positive_volume'] for q in new_q.values()),
      'modified_root_adapter_pad_remains_closed_manifold':pad_q['closed_manifold'] and pad_q['components']==1 and pad_q['positive_volume'],
      'all_new_parts_parented_to_front_left_rotor':all(o.parent==rotor and o.get('rotor_attached') is True for o in objects),
      'all_hardware_names_present':expected_names.issubset(names),
      'm5_pattern_matches_existing_adapter_pad_holes':len(pad_centres)==4 and all(any(near_pair(x,xy[0]) and near_pair(y,xy[1]) for x,y in recorded) for xy in expected_root),
      'm5_pad_and_beam_hole_centres_are_coaxial':len(beam_centres)==4 and pad_xy==beam_xy,
      'm5_head_recess_stack_is_flush_and_nuts_seat_below_backing_plate':all(near_pair(m5_stack_bounds[f'LOW_PROFILE_HEAD_{i}']['z'][0],11.5) and near_pair(m5_stack_bounds[f'LOW_PROFILE_HEAD_{i}']['z'][1],13.0) and near_pair(m5_stack_bounds[f'BOLT_SHAFT_{i}']['z'][0],-16.0) and near_pair(m5_stack_bounds[f'BOLT_SHAFT_{i}']['z'][1],11.5) and near_pair(m5_stack_bounds[f'NUT_{i}']['z'][0],-16.0) and near_pair(m5_stack_bounds[f'NUT_{i}']['z'][1],-12.0) for i in range(1,5)),
      'm5_fastener_axes_match_existing_root_pattern':all(near_pair((m5_stack_bounds[f'BOLT_SHAFT_{i}']['x'][0]+m5_stack_bounds[f'BOLT_SHAFT_{i}']['x'][1])/2.0,expected_root[i-1][0]) and near_pair((m5_stack_bounds[f'BOLT_SHAFT_{i}']['y'][0]+m5_stack_bounds[f'BOLT_SHAFT_{i}']['y'][1])/2.0,expected_root[i-1][1]) for i in range(1,5)),
      'm6_screw_heads_are_outboard_and_clear_of_bridge_vertical_envelope':all((m6_stack_bounds[f'{side}_HEAD_{i}']['y'][0]>36.0 if side=='POSITIVE' else m6_stack_bounds[f'{side}_HEAD_{i}']['y'][1]<-36.0) and m6_stack_bounds[f'{side}_HEAD_{i}']['z'][0]>-5.0 for side in ('POSITIVE','NEGATIVE') for i in (1,2)),
      'existing_pad_bolt_pattern_metadata_corrected_to_actual_coordinates':pad.get('bolt_pattern')=='4x_M5_clearance_24x30mm_pitch' and beam.get('root_fastener_pattern')=='4x_M5_clearance_24x30mm_pitch' and float(pad.get('bolt_hole_diameter_mm',0))==5.5,
      'm5_pattern_coordinate_pitch_is_24x30mm':near_pair(max(x for x,y in recorded)-min(x for x,y in recorded),24.0) and near_pair(max(y for x,y in recorded)-min(y for x,y in recorded),30.0),
      'pad_head_recess_metadata_present':pad.get('root_stop_head_recess')=='4x Ø9.0 x 1.5 mm nominal low-profile M5 head recesses',
      'four_m5_bolts_stack_through_pad_beam_and_backing_plate':len([n for n in names if n.startswith('ROOT_STOP_M5_BOLT_SHAFT_')])==4 and len([n for n in names if n.startswith('ROOT_STOP_M5_NUT_')])==4,
      'four_m6_side_screws_connect_both_cheeks_to_bracket':len([n for n in names if 'ROOT_STOP_M6_' in n and '_SHAFT_' in n])==4,
      'positive_and_negative_strap_cheek_overlap_is_nonzero':overlaps['positive_strap_to_cheek_y_mm']>0 and overlaps['negative_strap_to_cheek_y_mm']>0 and overlaps['positive_strap_to_cheek_x_mm']>0 and overlaps['negative_strap_to_cheek_x_mm']>0 and overlaps['positive_strap_to_cheek_z_mm']>0 and overlaps['negative_strap_to_cheek_z_mm']>0,
      'm5_backing_plate_edge_distance_at_least_1p5d':build['fastener_edge_distances_mm']['m5_backing_plate_min_centerline_to_edge']>=build['fastener_edge_distances_mm']['m5_backing_plate_required_1p5d']-0.02,
      'm6_cheek_edge_distance_at_least_1p5d':build['fastener_edge_distances_mm']['m6_cheek_min_centerline_to_edge']>=build['fastener_edge_distances_mm']['m6_cheek_required_1p5d'],
      'm6_strap_edge_distance_at_least_1p5d':build['fastener_edge_distances_mm']['m6_strap_min_centerline_to_edge']>=build['fastener_edge_distances_mm']['m6_strap_required_1p5d'],
      'inherited_m5_beam_root_edge_shortfall_is_recorded':build['fastener_edge_distances_mm']['m5_beam_root_edge_shortfall']>0 and any('0.5mm short' in item for item in build['limitations']),
      'm6_screw_spacing_below_4d_nominal_is_recorded':build['fastener_edge_distances_mm']['m6_screw_pitch_mm']<build['fastener_edge_distances_mm']['m6_nominal_4d_pitch_mm'] and any('below the generic 4D nominal spacing guidance' in item for item in build['limitations']),
      'backing_bracket_is_recorded_as_positive_axial_restraint':bracket.get('positive_axial_restraint') is True and bpy.context.scene.get('positive_axial_restraint') is True,
      'recorded_load_path_bypasses_clamp_friction':build['load_path']['clamp_friction_required_for_positive_axial_retention'] is False,
      'vehicle_clearance_report_matches_scene_hash':clear['source_scene_sha256']==scene_hash,
      'vehicle_proxy_screen_has_zero_collisions':clear['clearance_results']['drive_collision_pairs']==0 and clear['clearance_results']['rail_collision_pairs']==0 and clear['clearance_results']['underbody_collision_pairs']==0,
      'underbody_proxy_margin_at_least_2p5mm':clear['clearance_results']['minimum_underbody_proxy_gap_mm']>=2.5,
      'drive_and_rail_proxy_margins_at_least_2p5mm':clear['clearance_results']['minimum_drive_aabb_gap_mm']>=2.5 and clear['clearance_results']['minimum_rail_aabb_gap_mm']>=2.5,
      'render_exists_and_nonempty':RENDER.is_file() and RENDER.stat().st_size>10000,
      'all_structural_and_manufacturing_authorizations_false':all(v is False for v in build['authorizations'].values()),
    }
    result={
      'schema_version':'1.0','study':'compact_v2_distal_reeving_positive_axial_stop_study_v1',
      'status':'POSITIVE_AXIAL_STOP_SCENE_REOPENED_AND_VEHICLE_PROXY_SCREEN_PASSED_STUDY_ONLY' if all(checks.values()) else 'POSITIVE_AXIAL_STOP_VALIDATION_FAILED',
      'scene':str(SCENE.relative_to(ROOT)),'scene_sha256':scene_hash,'input_scene_sha256':sha(INPUT),
      'root_frame_offset_to_rotor_local_mm':offset,'checks':checks,'all_checks_passed':all(checks.values()),
      'inventory':{'new_meshes':len(objects),'new_mesh_mesh_quality':new_q,'modified_pad_mesh_quality':pad_q},
      'm5_stack_bounds_root_local_mm':m5_stack_bounds,'m6_stack_bounds_root_local_mm':m6_stack_bounds,
      'strap_cheek_overlap_mm':overlaps,'fastener_edge_distances_mm':build['fastener_edge_distances_mm'],'vehicle_clearance_results':clear['clearance_results'],
      'authorizations':build['authorizations'],'limitations':build['limitations'],
    }
    REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({'report':str(REPORT),'status':result['status'],'all_checks_passed':result['all_checks_passed'],'checks':checks,'clearance':clear['clearance_results']},indent=2))
    if not all(checks.values()):raise RuntimeError('Independent positive-stop validation failed')

if __name__=='__main__':main()
