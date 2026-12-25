#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the root-clamp packaging study scene."""
from __future__ import annotations
import hashlib, json
from pathlib import Path
import bpy, bmesh
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_root_clamp_interface_study_v1.blend'
INPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_distal_reeving_root_clamp_interface_study_v1.json'
REPORT=ROOT/'cad/reports/robot/compact_v2_distal_reeving_root_clamp_interface_study_v1_validation.json'
RENDER=ROOT/'assets/renders/compact_v2_distal_reeving_root_clamp_interface_study_v1/root_clamp_lateral_bridge_closeup.png'
COLLECTION='96 | Root clamp and lateral bridge interface candidate'


def sha256(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def mesh_quality(obj):
    bm=bmesh.new();bm.from_mesh(obj.data)
    unseen=set(bm.verts);components=0
    while unseen:
        seed=next(iter(unseen));stack=[seed];component=set()
        while stack:
            v=stack.pop()
            if v in component:continue
            component.add(v);unseen.discard(v)
            for edge in v.link_edges:
                other=edge.other_vert(v)
                if other not in component:stack.append(other)
        components+=1
    result={'closed_manifold':all(e.is_manifold for e in bm.edges),
            'single_component':components==1,
            'positive_volume':bm.calc_volume(signed=True)>0.0,
            'vertices':len(bm.verts),'faces':len(bm.faces)}
    bm.free();return result


def main():
    if not SCENE.is_file() or not BUILD.is_file():raise FileNotFoundError('Missing build scene/report')
    build=json.loads(BUILD.read_text())
    actual_hash=sha256(SCENE)
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    rotor=bpy.data.objects['YAW_ROTOR_ROOT | Front | sx-1 sy-1']
    beam=bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam']
    verts=[v.co for v in beam.data.vertices]
    origin=Vector((min(v.x for v in verts),(min(v.y for v in verts)+max(v.y for v in verts))/2,
                   (min(v.z for v in verts)+max(v.z for v in verts))/2))
    offset=rotor.matrix_world.inverted()@(beam.matrix_world@origin)
    offset=[float(v)*1000 for v in offset]
    inv=rotor.matrix_world.inverted()
    collection=bpy.data.collections.get(COLLECTION)
    if collection is None:raise RuntimeError('Root clamp collection missing')
    objects=[o for o in collection.objects if o.type=='MESH']
    qualities={o.name:mesh_quality(o) for o in objects}
    bounds={}
    for o in objects:
        pts=[inv@(o.matrix_world@Vector(c)) for c in o.bound_box]
        bounds[o.name]={axis:[min(p[i] for p in pts)*1000-offset[i],max(p[i] for p in pts)*1000-offset[i]]
                        for i,axis in enumerate(('x','y','z'))}
    ext=bpy.data.objects['EXTENSION_ROOT_RETURN_BLOCK_HOUSING']
    ret=bpy.data.objects['RETRACTION_ROOT_RETURN_BLOCK_HOUSING']
    def get_bounds(obj):
        pts=[inv@(obj.matrix_world@Vector(c)) for c in obj.bound_box]
        return {axis:[min(p[i] for p in pts)*1000-offset[i],max(p[i] for p in pts)*1000-offset[i]]
                for i,axis in enumerate(('x','y','z'))}
    ext_b=get_bounds(ext);ret_b=get_bounds(ret)
    top=bounds['ROOT_CLAMP_TOP_CAP'];bottom=bounds['ROOT_CLAMP_BOTTOM_CAP']
    neg=bounds['ROOT_CLAMP_NEGATIVE_SIDE_CHEEK'];pos=bounds['ROOT_CLAMP_POSITIVE_SIDE_CHEEK']
    tie_n=bounds['ROOT_CLAMP_LATERAL_BRIDGE_NEGATIVE'];tie_p=bounds['ROOT_CLAMP_LATERAL_BRIDGE_POSITIVE']
    clearances={
      'positive_bridge_to_extension_return_housing_y_mm':tie_p['y'][0]-ext_b['y'][1],
      'negative_bridge_to_retraction_return_housing_y_mm':ret_b['y'][0]-tie_n['y'][1],
      'clamp_to_extension_return_housing_x_mm':ext_b['x'][0]-top['x'][1],
      'clamp_to_retraction_return_housing_x_mm':ret_b['x'][0]-top['x'][1],
      'clamp_negative_cheek_to_beam_y_mm':-27.0-neg['y'][1],
      'clamp_positive_cheek_to_beam_y_mm':pos['y'][0]-27.0,
      'top_cap_to_beam_z_mm':top['z'][0]-8.0,
      'bottom_cap_to_beam_z_mm':-8.0-bottom['z'][1],
    }
    checks={
      'scene_hash_matches_build_report':actual_hash==build['output_scene_sha256'],
      'source_scene_unchanged':sha256(INPUT)==build['input_scene_sha256'],
      'root_clamp_collection_contains_twenty_meshes':len(objects)==20,
      'all_generated_meshes_closed_single_component_positive_volume':all(q['closed_manifold'] and q['single_component'] and q['positive_volume'] for q in qualities.values()),
      'all_generated_parts_parented_to_front_left_rotor':all(o.parent==rotor and o.get('rotor_attached') is True for o in objects),
      'scene_saved_at_full_extension_frame_121':bpy.context.scene.frame_current==121,
      'four_bolt_shafts_four_heads_four_nuts_present':sum(o.name.startswith('ROOT_CLAMP_M6_BOLT_SHAFT_') for o in objects)==4 and sum(o.name.startswith('ROOT_CLAMP_M6_HEAD_') for o in objects)==4 and sum(o.name.startswith('ROOT_CLAMP_M6_NUT_') for o in objects)==4,
      'two_caps_and_two_side_cheeks_present':all(name in bounds for name in ('ROOT_CLAMP_TOP_CAP','ROOT_CLAMP_BOTTOM_CAP','ROOT_CLAMP_NEGATIVE_SIDE_CHEEK','ROOT_CLAMP_POSITIVE_SIDE_CHEEK')),
      'two_lateral_bridges_and_two_links_present':all(name in bounds for name in ('ROOT_CLAMP_LATERAL_BRIDGE_NEGATIVE','ROOT_CLAMP_LATERAL_BRIDGE_POSITIVE','ROOT_CLAMP_NEGATIVE_BRIDGE_LINK','ROOT_CLAMP_POSITIVE_BRIDGE_LINK')),
      'four_clearance_bores_recorded_on_both_caps':all(bpy.data.objects[name].get('bore_pattern')=='4x Ø6.5 through holes' for name in ('ROOT_CLAMP_TOP_CAP','ROOT_CLAMP_BOTTOM_CAP')),
      'root_return_block_housings_remain_present':ext is not None and ret is not None,
      'bridge_and_root_block_nominal_clearances_at_least_4mm':min(clearances['positive_bridge_to_extension_return_housing_y_mm'],clearances['negative_bridge_to_retraction_return_housing_y_mm'],clearances['clamp_to_extension_return_housing_x_mm'],clearances['clamp_to_retraction_return_housing_x_mm'])>=3.99,
      'clearance_hole_edge_margin_at_least_4p5mm':build['clamp_geometry_mm']['minimum_clearance_hole_edge_margin_mm']>=4.5,
      'nominal_side_clearance_is_1mm':abs(clearances['clamp_negative_cheek_to_beam_y_mm']-1.0)<0.01 and abs(clearances['clamp_positive_cheek_to_beam_y_mm']-1.0)<0.01,
      'cap_contact_faces_align_to_beam_nominally':abs(clearances['top_cap_to_beam_z_mm'])<0.01 and abs(clearances['bottom_cap_to_beam_z_mm'])<0.01,
      'render_exists_and_is_nonempty':RENDER.is_file() and RENDER.stat().st_size>10000,
      'new_scene_does_not_claim_structural_or_manufacturing_release':all(v is False for v in build['authorizations'].values()),
    }
    validation={
      'study_id':'compact_v2_distal_reeving_root_clamp_interface_study_v1',
      'status':'ROOT_CLAMP_SCENE_REOPENED_GEOMETRY_AND_INTERFACE_SCREEN_PASSED_STUDY_ONLY' if all(checks.values()) else 'ROOT_CLAMP_SCENE_VALIDATION_FAILED',
      'scene':str(SCENE.relative_to(ROOT)),'scene_sha256':actual_hash,
      'source_scene_sha256':sha256(INPUT),'root_frame_offset_to_rotor_mm':offset,
      'checks':checks,'all_checks_passed':all(checks.values()),
      'inventory':{'generated_meshes':len(objects),'bolt_shafts':sum(o.name.startswith('ROOT_CLAMP_M6_BOLT_SHAFT_') for o in objects),
                   'bolt_heads':sum(o.name.startswith('ROOT_CLAMP_M6_HEAD_') for o in objects),
                   'nuts':sum(o.name.startswith('ROOT_CLAMP_M6_NUT_') for o in objects)},
      'root_interface_clearances_mm':clearances,'minimum_clearance_hole_edge_margin_mm':build['clamp_geometry_mm']['minimum_clearance_hole_edge_margin_mm'],'mesh_quality':qualities,
      'authorizations':build['authorizations'],
      'limitations':build['limitations'],
    }
    REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(validation,indent=2)+'\n')
    print(json.dumps({'report':str(REPORT),'status':validation['status'],'all_checks_passed':validation['all_checks_passed'],
                      'checks':checks,'root_interface_clearances_mm':clearances},indent=2))
    if not all(checks.values()):raise RuntimeError('Independent root clamp validation failed')

if __name__=='__main__':main()
