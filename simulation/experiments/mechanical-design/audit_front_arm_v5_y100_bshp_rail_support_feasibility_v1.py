#!/usr/bin/env python3
"""Corrected audit of Y100 BSHP20 mounting support and neighboring robot parts.

All host components are presentation proxies from the compact-v2 robot builder.
The numeric Blender object suffixes are mapped by source actor creation order and
checked against their bounds. This is packaging analysis, not physical metrology.
"""
from __future__ import annotations
import hashlib, json
from pathlib import Path
import bpy
from mathutils import Vector

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v5_y100_bshp_angle_adapter_concept_v1.blend'
BUILDER=ROOT/'cad/robot/builders/build_robot_compact_v2.py'
OUT=ROOT/'cad/reports/robot/front_arm_v5_y100_bshp_rail_support_feasibility_v1.json'


def bounds(obj):
    pts=[obj.matrix_world@Vector(c) for c in obj.bound_box]
    return [[min(p[i] for p in pts)*1000,max(p[i] for p in pts)*1000] for i in range(3)]


def intersection(a,b):
    ov=[]; vol=1.0; ib=[]
    for i in range(3):
        lo=max(a[i][0],b[i][0]); hi=min(a[i][1],b[i][1]); d=max(0.0,hi-lo)
        ov.append(round(d,5)); ib.append([round(lo,5),round(hi,5)] if d>0 else None); vol*=d
    return {'overlap_mm':ov,'intersection_bounds_mm':ib if vol>0 else None,'intersection_volume_mm3':round(vol,5)}


def main():
    if not SCENE.exists() or not BUILDER.exists(): raise FileNotFoundError('Scene or compact-v2 source builder missing')
    scene_sha=hashlib.sha256(SCENE.read_bytes()).hexdigest()
    builder_sha=hashlib.sha256(BUILDER.read_bytes()).hexdigest()
    src=BUILDER.read_text(encoding='utf-8')
    if 'add_box(renderer,f"{prefix}_side_rail_' not in src or 'add_cylinder_y(renderer,f"{prefix}_drive_wheel_' not in src:
        raise RuntimeError('Expected component creation order not found in source builder')
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    names=[f'Front_Compact_v2_deployed_{i:02d}' for i in (0,1,2,3,4,5,6,7,13,15)]
    parts={n:bounds(bpy.data.objects[n]) for n in names}
    # Source actor order in add_robot(): six base parts, two end ties, then
    # five traction-part actors per drive module. Indices 13 and 15 are not rails.
    mapping={
      'Front_Compact_v2_deployed_00':{'source_part':'side_rail_R','role':'longitudinal robot base rail','bounds':parts['Front_Compact_v2_deployed_00']},
      'Front_Compact_v2_deployed_01':{'source_part':'rail_top_cover_R','role':'cover on longitudinal robot base rail','bounds':parts['Front_Compact_v2_deployed_01']},
      'Front_Compact_v2_deployed_02':{'source_part':'power_module_R','role':'power module','bounds':parts['Front_Compact_v2_deployed_02']},
      'Front_Compact_v2_deployed_03':{'source_part':'side_rail_L','role':'longitudinal robot base rail','bounds':parts['Front_Compact_v2_deployed_03']},
      'Front_Compact_v2_deployed_04':{'source_part':'rail_top_cover_L','role':'cover on longitudinal robot base rail','bounds':parts['Front_Compact_v2_deployed_04']},
      'Front_Compact_v2_deployed_05':{'source_part':'power_module_L','role':'power module','bounds':parts['Front_Compact_v2_deployed_05']},
      'Front_Compact_v2_deployed_06':{'source_part':'end_cross_tie_-1','role':'front end cross tie of robot base','bounds':parts['Front_Compact_v2_deployed_06']},
      'Front_Compact_v2_deployed_07':{'source_part':'end_cross_tie_+1','role':'opposite end cross tie of robot base','bounds':parts['Front_Compact_v2_deployed_07']},
      'Front_Compact_v2_deployed_13':{'source_part':'drive_wheel_-1_+1','role':'drive wheel clearance obstacle on negative-Y side','bounds':parts['Front_Compact_v2_deployed_13']},
      'Front_Compact_v2_deployed_15':{'source_part':'motor_gearbox_-1_+1','role':'motor gearbox clearance obstacle on negative-Y side','bounds':parts['Front_Compact_v2_deployed_15']},
    }
    # Sanity-check the geometry against the expected primitive dimensions.
    assert [round(v,2) for v in bpy.data.objects['Front_Compact_v2_deployed_03'].dimensions*1000] == [560.0,42.0,40.0]
    assert [round(v,2) for v in bpy.data.objects['Front_Compact_v2_deployed_06'].dimensions*1000] == [60.0,36.0,370.0]
    assert [round(v,2) for v in bpy.data.objects['Front_Compact_v2_deployed_13'].dimensions*1000] == [90.0,90.0,44.0]
    assert [round(v,2) for v in bpy.data.objects['Front_Compact_v2_deployed_15'].dimensions*1000] == [85.0,38.0,42.0]

    rail_a=bounds(bpy.data.objects['V5_BSHP20_R1605_Rail_Envelope_A'])
    rail_b=bounds(bpy.data.objects['V5_BSHP20_R1605_Rail_Envelope_B'])
    block_a=bounds(bpy.data.objects['V5_BSHP20_R1622_Block_Envelope_A'])
    block_b=bounds(bpy.data.objects['V5_BSHP20_R1622_Block_Envelope_B'])
    tie=parts['Front_Compact_v2_deployed_06']
    current_intersections={'rail_A':intersection(rail_a,tie),'rail_B':intersection(rail_b,tie)}

    # Existing candidate on the outboard face of the end tie. The complete block
    # envelopes are compared to the correctly identified wheel and gearbox.
    H=30.0; H2=20.55; H1=25.35; A=44.0
    L=116.0; T=60.0; T1S=28.0; rail_z0=34.0
    hole_z=[rail_z0+T1S,rail_z0+T1S+T]
    face_x=tie[0][0]
    candidates=[]
    for label,y,obs_name in [('A',-170.0,'Front_Compact_v2_deployed_13'),('B',-70.0,'Front_Compact_v2_deployed_15')]:
        rail_cx=face_x-H2/2
        rail_box=[[rail_cx-H2/2,rail_cx+H2/2],[y-10,y+10],[rail_z0,rail_z0+L]]
        block_face=face_x-H
        block_box=[[block_face,block_face+H1],[y-22,y+22],[36.5,111.5]]
        obs=parts[obs_name]
        candidates.append({
          'side':label,'obstacle_object':obs_name,
          'obstacle_source_part':mapping[obs_name]['source_part'],
          'rail_envelope_mm':rail_box,'block_envelope_mm':block_box,
          'block_obstacle_intersection':intersection(block_box,obs),
          'mount_face_x_mm':round(face_x,5),
          'rail_hole_z_mm':hole_z,
          'holes_within_end_tie_vertical_range':sum(tie[2][0]<=z<=tie[2][1] for z in hole_z),
        })

    side_l=parts['Front_Compact_v2_deployed_03']; side_r=parts['Front_Compact_v2_deployed_00']
    side_holes={
      'side_rail_L_object_03':{'z_range_mm':[side_l[2][0],side_l[2][1]],'holes_in_z_range_mm':[z for z in hole_z if side_l[2][0]<=z<=side_l[2][1]],'hole_count':sum(side_l[2][0]<=z<=side_l[2][1] for z in hole_z)},
      'side_rail_R_object_00':{'z_range_mm':[side_r[2][0],side_r[2][1]],'holes_in_z_range_mm':[z for z in hole_z if side_r[2][0]<=z<=side_r[2][1]],'hole_count':sum(side_r[2][0]<=z<=side_r[2][1] for z in hole_z)},
      'front_end_tie_object_06':{'z_range_mm':[tie[2][0],tie[2][1]],'holes_in_z_range_mm':[z for z in hole_z if tie[2][0]<=z<=tie[2][1]],'hole_count':sum(tie[2][0]<=z<=tie[2][1] for z in hole_z)},
    }
    # Rail centers flank the negative-Y side rail; there is no direct face contact.
    rail_y=[[-180,-160],[-80,-60]]
    side_y=side_l[1]
    flank_gaps=[round(side_y[0]-rail_y[0][1],5),round(rail_y[1][0]-side_y[1],5)]
    report={
      'schema_version':2,'study':'front_arm_v5_y100_bshp_rail_support_feasibility_v1',
      'status':'FIXED_RAIL_SUPPORT_INTERFACE_UNRESOLVED_COMPONENT_MAPPING_CORRECTED',
      'correction_notice':'The previous report incorrectly treated objects 13 and 15 as side members. Source-builder actor order and scene dimensions prove object 13 is a drive wheel and object 15 is a motor gearbox. The old longitudinal-side-member-face candidate and its hole-support conclusions are invalid and removed.',
      'source_scene':str(SCENE.relative_to(ROOT)),'source_scene_sha256':scene_sha,
      'source_builder':'cad/robot/builders/build_robot_compact_v2.py','source_builder_sha256':builder_sha,
      'mapping_basis':'add_robot() creates six base actors in sy loop, two end-cross-tie actors in sx loop, then five traction actors per (sx,sy) pair. Object bounds and dimensions were reopened independently in Blender.',
      'robot_base_component_mapping':mapping,
      'catalogue_size20_R1605_data':{
        'rail_family':'R1605 SNS size20 family; exact order code/variant not selected',
        'A2_mm':20.0,'D_mm':9.4,'S5_mm':6.0,'H2_with_cover_mm':20.75,'H2_bare_rail_mm':H2,
        'T_mm':T,'T1S_preferred_mm':T1S,'T1_min_mm':13.0,'T1_max_mm':50.0,
        'recommended_length_mm':L,'number_of_holes':2,'hole_positions_from_rail_start_mm':[T1S,T1S+T],
        'nominal_world_hole_z_mm':hole_z,'current_rail_z_bounds_mm':[rail_z0,rail_z0+L],
        'mass_kg_per_m':2.4,'note':'Catalog family reference only; do not treat an exact rail order variant as selected.'
      },
      'current_rail_interference_with_crossmember':current_intersections,
      'current_rail_crossmember_interference_summary':'Both rail envelopes lie within the X/Y projection of end tie object 06 and overlap its Z range by14mm. This is a box-envelope intersection, not exact supplier-rail B-Rep contact analysis.',
      'outboard_end_tie_face_candidate':{
        'face_x_mm':face_x,'candidates':candidates,
        'result':'The outboard-face concept puts block A into the drive-wheel envelope (5mm X overlap) and block B into the motor-gearbox envelope (2.5mm X overlap). The end tie itself spans Z12–48mm, below the rail hole locations Z62 and Z122mm. A vertical support plate could be explored only as a separate packaging concept; no host capacity or attachment is known.'
      },
      'actual_robot_base_side_rail_screen':{
        'negative_y_side_rail':'Front_Compact_v2_deployed_03',
        'negative_y_side_rail_bounds_mm':side_l,
        'positive_y_side_rail':'Front_Compact_v2_deployed_00',
        'positive_y_side_rail_bounds_mm':side_r,
        'negative_y_side_rail_y_range_mm':side_y[0:2],
        'guide_rail_y_ranges_mm':rail_y,
        'nominal_clearances_from_negative_y_side_rail_mm':flank_gaps,
        'direct_two_hole_support_screen':side_holes,
        'result':'Objects00 and03 are the actual longitudinal base-rail proxies. The current Y100 rail pair flanks object03 in Y and neither mounting-hole height (Z62, Z122) lies within either side rail proxy height (Z12–54). A bridge/cross-frame interface would be required; the old object13/object15 side-face analysis is invalid.'
      },
      'removed_invalid_candidate':'longitudinal_side_member_outboard_faces on objects13/15',
      'engineering_decision':{
        'create_fixed_support_geometry_now':False,
        'reason':'The current guide rails penetrate the end-tie proxy; the outboard face alternative conflicts with the drive wheel and gearbox; the actual base side rails end at Z54 and do not directly support either rail fixing-hole height. No validated two-hole attachment path is present.',
        'next_candidate_to_study':'A separate inboard/outboard cross-tie bridge concept with a physical support plate, checking its connection back to the negative-Y side rail and the moving carriage interface. Do not treat this as approved support.',
        'required_inputs':['Physical robot-base member sections/materials and actual as-built dimensions.','Existing hole locations and written permission for any drilling, clamping or welding.','Exact rail order code and mounting instructions.','A continuous rigid support path for both holes at each rail, plus a separate structural verification.']
      },
      'validation_gates':{
        'component_mapping_reconciled_with_source_builder':True,
        'catalogue_R1605_hole_pitch_and_length_checked':True,
        'static_rail_to_end_tie_overlap_identified':True,
        'outboard_block_clearance_to_wheel_and_gearbox_checked':True,
        'physical_robot_base_section_verified':False,
        'full_rail_support_created':False,
        'both_rail_mount_holes_supported_per_rail':False,
        'fastener_and_joint_sizing':False,'FEA':False,'vehicle_lift_authorized':False
      },
      'limitations':['The robot base members are VTK cube presentation proxies, not a fabricated frame section.','Objects13 and15 are drive hardware, not structural rails.','Rail and block are packaging envelopes; exact supplier B-Rep geometry is not validated here.','AABB intersections are screening quantities, not stress, load path or material-removal calculations.','No support plate, fastener, weld, material, FEA or safety device is dimensioned or approved.']
    }
    OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'object_13':mapping['Front_Compact_v2_deployed_13']['source_part'],'object_15':mapping['Front_Compact_v2_deployed_15']['source_part'],'outboard_candidates':candidates,'side_rail_holes':side_holes,'output':str(OUT)},indent=2))

if __name__=='__main__': main()
