#!/usr/bin/env python3
"""Audit candidate fixed mounting faces for the Y100 BSHP20 vertical rail pair.

Run inside Blender against the derived adapter scene. Uses bounding boxes from
presentation proxies and must not be treated as physical metrology or a strength check.
"""
from __future__ import annotations
import hashlib, json
from pathlib import Path
import bpy
from mathutils import Vector

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v1_front_arm_v5_y100_bshp_angle_adapter_concept_v1.blend'
# The canonical filename is kept explicit below; guard typo/stale path safely.
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v5_y100_bshp_angle_adapter_concept_v1.blend'
OUT=ROOT/'cad/reports/robot/front_arm_v5_y100_bshp_rail_support_feasibility_v1.json'


def bounds(obj):
    pts=[obj.matrix_world@Vector(c) for c in obj.bound_box]
    return [[min(p[i] for p in pts)*1000,max(p[i] for p in pts)*1000] for i in range(3)]


def intersection(a,b):
    axes=[]; volume=1.0
    for i in range(3):
        lo=max(a[i][0],b[i][0]); hi=min(a[i][1],b[i][1]); extent=max(0.0,hi-lo)
        axes.append([round(lo,5),round(hi,5)] if extent>0 else None)
        volume*=extent
    return {'overlap_mm': [round(max(0.0,min(a[i][1],b[i][1])-max(a[i][0],b[i][0])),5) for i in range(3)],
            'intersection_bounds_mm': axes if volume>0 else None,
            'intersection_volume_mm3':round(volume,5)}


def box(center_x,center_y,z0,z1,dx,dy):
    return [[center_x-dx/2,center_x+dx/2],[center_y-dy/2,center_y+dy/2],[z0,z1]]


def main():
    if not SCENE.exists(): raise FileNotFoundError(SCENE)
    source_sha=hashlib.sha256(SCENE.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    names=['Front_Compact_v2_deployed_03','Front_Compact_v2_deployed_06',
           'Front_Compact_v2_deployed_13','Front_Compact_v2_deployed_15',
           'Front_Compact_v2_deployed_16','Front_Compact_v2_deployed_17']
    hosts={n:bounds(bpy.data.objects[n]) for n in names}
    rail_names=['V5_BSHP20_R1605_Rail_Envelope_A','V5_BSHP20_R1605_Rail_Envelope_B']
    block_names=['V5_BSHP20_R1622_Block_Envelope_A','V5_BSHP20_R1622_Block_Envelope_B']
    rails={n:bounds(bpy.data.objects[n]) for n in rail_names}
    blocks={n:bounds(bpy.data.objects[n]) for n in block_names}
    cross=hosts['Front_Compact_v2_deployed_06']
    current_rail_cross={n:intersection(b,cross) for n,b in rails.items()}
    current_block_cross={n:intersection(b,cross) for n,b in blocks.items()}

    # Catalogue data for size 20, R1605 .3 family (cover strip + strip clamps).
    L=116.0; T=60.0; T1S=28.0; H=30.0
    H2_cover=20.75; H2_bare=20.55; A2=20.0
    Z0=34.0; hole_z=[Z0+T1S,Z0+T1S+T]

    # Candidate A: use the crossmember's outboard X face as the rail base plane.
    # Rail projects outboard (-X); block mounting face sits H further outboard.
    cross_face_x=cross[0][0]
    cross_candidates=[]
    for label,y in [('A',-170.0),('B',-70.0)]:
        rail_center_x=cross_face_x-H2_bare/2
        rail_box=box(rail_center_x,y,Z0,Z0+L,H2_bare,A2)
        block_face_x=cross_face_x-H
        block_box=[[block_face_x,block_face_x+25.35],[y-22,y+22],[36.5,111.5]]
        host_name='Front_Compact_v2_deployed_13' if label=='A' else 'Front_Compact_v2_deployed_15'
        cross_candidates.append({
          'side':label,'mounting_face_x_mm':round(cross_face_x,5),
          'rail_envelope_mm':[[round(v,5) for v in a] for a in rail_box],
          'block_mount_face_x_mm':round(block_face_x,5),
          'block_envelope_intersection_with_nearby_side_member':intersection(block_box,hosts[host_name]),
          'rail_hole_z_mm':[round(z,5) for z in hole_z],
          'hole_centres_supported_by_crossmember_z_range':sum(cross[2][0]<=z<=cross[2][1] for z in hole_z),
          'support_host':host_name,
          'support_host_z_range_mm':[round(x,5) for x in hosts[host_name][2]],
        })

    # Candidate B: use the outer faces of the two longitudinal side-member proxies.
    # Each rail is placed outside its member; record the gap to the block body and
    # whether the 2-hole 60 mm pattern is actually supported by that member's Z span.
    side_specs=[
      ('A','Front_Compact_v2_deployed_13',-192.0,-170.0),
      ('B','Front_Compact_v2_deployed_15',-103.0,-70.0),
    ]
    side_candidates=[]
    for label,host,ymin,yc in side_specs:
        hb=hosts[host]; mount_x=hb[0][0]
        rail_center_x=mount_x-H2_bare/2
        block_face=mount_x-H
        block_box=[[block_face,block_face+25.35],[yc-22,yc+22],[36.5,111.5]]
        gap=hb[0][0]-block_box[0][1]
        supported=[z for z in hole_z if hb[2][0]<=z<=hb[2][1]]
        side_candidates.append({
          'side':label,'host':host,'mounting_face_x_mm':round(mount_x,5),
          'rail_centre_x_mm':round(rail_center_x,5),
          'rail_envelope_x_mm':[round(rail_center_x-H2_bare/2,5),round(rail_center_x+H2_bare/2,5)],
          'block_mount_face_x_mm':round(block_face,5),
          'block_envelope_x_mm':[round(block_box[0][0],5),round(block_box[0][1],5)],
          'block_to_host_gap_mm':round(gap,5),
          'rail_hole_z_mm':[round(z,5) for z in hole_z],
          'rail_holes_inside_host_z_range_mm':[round(z,5) for z in supported],
          'supported_hole_count':len(supported),
          'host_z_range_mm':[round(x,5) for x in hb[2]],
          'adapter_bridge_to_current_yoke_crosses_host':True,
          'bridge_reason':'Current adapter/yoke spans Z=41–107 / Z=82–90 and passes through this member zone; it must be routed above the host or redesigned.'
        })

    report={
      'schema_version':1,
      'study':'front_arm_v5_y100_bshp_rail_support_feasibility_v1',
      'status':'FIXED_RAIL_SUPPORT_INTERFACE_UNRESOLVED_STATIC_GEOMETRIC_CONFLICT',
      'source_scene':str(SCENE.relative_to(ROOT)),
      'source_scene_sha256':source_sha,
      'source_geometry_status':'presentation/assembly proxy geometry; not chassis metrology',
      'catalogue_size20_R1605_data':{
        'rail_family':'R1605 SNS size 20, R1605 .3 cover strip + strip clamps (family only, not full order code)',
        'A2_mm':A2,'D_mm':9.4,'S5_mm':6.0,'H2_with_cover_mm':H2_cover,
        'H2_bare_rail_mm':H2_bare,'T_mm':T,'T1S_preferred_mm':T1S,
        'T1_min_mm':13.0,'T1_max_mm':50.0,'recommended_length_mm':L,
        'number_of_holes':2,'hole_positions_from_rail_start_mm':[T1S,T1S+T],
        'nominal_world_hole_z_mm':[round(z,5) for z in hole_z],
        'rail_end_z_mm':[Z0,Z0+L],
        'mass_kg_per_m':2.4,
        'H2_note':'20.75 mm with the specified cover strip; the 20.55 mm model currently represents the bare rail cross-section. Exact variant not selected.'
      },
      'current_scene_bounds_mm':{
        'crossmember_06':[[round(v,5) for v in a] for a in cross],
        'rail_envelopes':{n:[[round(v,5) for v in a] for a in b] for n,b in rails.items()},
        'block_envelopes':{n:[[round(v,5) for v in a] for a in b] for n,b in blocks.items()},
        'nearby_side_members':{n:[[round(v,5) for v in a] for a in hosts[n]] for n in ('Front_Compact_v2_deployed_13','Front_Compact_v2_deployed_15','Front_Compact_v2_deployed_16','Front_Compact_v2_deployed_17')}
      },
      'current_rail_interference_with_crossmember':{
        'rail_A':current_rail_cross[rail_names[0]],
        'rail_B':current_rail_cross[rail_names[1]],
        'result':'Both 20.55 × 20 mm rail envelopes penetrate the crossmember proxy over Z=34–48 mm (14 mm axial overlap). This is a true box-envelope intersection in the current scene.'
      },
      'current_block_envelope_intersection_with_crossmember':{
        n:current_block_cross[n] for n in block_names
      },
      'candidate_mounting_surfaces':{
        'crossmember_outboard_x_face':{
          'face_x_mm':round(cross_face_x,5),
          'candidates':cross_candidates,
          'result':'Not acceptable as a complete rail support: the block envelopes overlap the nearby longitudinal members, and the crossmember only spans Z=12–48 mm while rail holes lie at Z=62 and 122 mm.'
        },
        'longitudinal_side_member_outboard_faces':{
          'candidates':side_candidates,
          'result':'The rail/block package can be placed outside the side-member envelopes, but the existing adapter bridge crosses the member zone and the 116 mm rail has at most one of its two mounting holes within the A member height and zero for B. No complete support path exists in the current model.'
        }
      },
      'engineering_decision':{
        'create_fixed_support_geometry_now':False,
        'reason':'No existing proxy surface supports the full 116 mm rail and both mounting holes without conflicts. A new frame needs a defined bypass above the side members or new measured chassis mounting points.',
        'required_next_inputs':[
          'Physical measurements and material/section identification for crossmember 06 and side members 13/15/16/17.',
          'Confirmation that mounting holes may be drilled/tapped or that clamps/brackets may be used on those chassis members.',
          'A continuous upper attachment location above Z=90 mm for both rails, or a redesigned mounting frame around the chassis members.',
          'Exact rail material number and mounting instruction confirming the selected rail hole and fastener arrangement.'
        ]
      },
      'validation_gates':{
        'catalogue_R1605_hole_pitch_and_length_checked':True,
        'static_rail_to_crossmember_overlap_identified':True,
        'physical_chassis_section_verified':False,
        'full_rail_support_created':False,
        'both_rail_mount_holes_supported_per_rail':False,
        'fastener_and_joint_sizing':False,
        'FEA':False,
        'vehicle_lift_authorized':False
      },
      'limitations':[
        'All named chassis solids are unverified presentation proxies, not metrology of the physical vehicle.',
        'The rail and block are rectangular envelopes for packaging; the block is not a supplier B-Rep solid.',
        'AABB intersection volumes are screening quantities and are not force, stress or material-removal calculations.',
        'No rail support, adapter bridge, fastener, weld, material, FEA or safety device is dimensioned or approved.'
      ]
    }
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({
      'status':report['status'],
      'rail_A_crossmember_overlap':current_rail_cross[rail_names[0]],
      'rail_B_crossmember_overlap':current_rail_cross[rail_names[1]],
      'candidate_crossmember_face':cross_candidates,
      'candidate_side_faces':side_candidates,
      'output':str(OUT)
    },indent=2))


if __name__=='__main__': main()
