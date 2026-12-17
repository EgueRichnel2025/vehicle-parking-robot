#!/usr/bin/env python3
"""Independent reopen and 412-state collision screen for the R1607 reverse-face concept."""
from __future__ import annotations
import hashlib, importlib.util, json
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
DIR=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
SCENE=DIR/'elantra_se_2025_robot_compact_v2_front_arm_v5_y100_r1607_reverse_face_adapter_v1.blend'
BUILD=ROOT/'cad/reports/robot/front_arm_v5_y100_r1607_reverse_face_adapter_v1_build.json'
SOURCE=DIR/'elantra_se_2025_robot_compact_v2_front_arm_v5_y100_bshp_angle_adapter_concept_v1.blend'
OUT=ROOT/'cad/reports/robot/front_arm_v5_y100_r1607_reverse_face_adapter_v1_validation.json'
HELPER=ROOT/'simulation/experiments/mechanical-design/validate_front_arm_v5_y100_bshp_angle_adapter_concept_v1.py'


def topology(obj):
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    boundary=sum(1 for e in bm.edges if len(e.link_faces)==1)
    nonmanifold=sum(1 for e in bm.edges if not e.is_manifold)
    seen=set(); comps=0
    for v in bm.verts:
        if v.index in seen: continue
        comps+=1; seen.add(v.index); stack=[v]
        while stack:
            cur=stack.pop()
            for e in cur.link_edges:
                other=e.other_vert(cur)
                if other.index not in seen:
                    seen.add(other.index); stack.append(other)
    bm.free()
    return {'boundary_edges':boundary,'non_manifold_edges':nonmanifold,
            'components':comps,'closed_connected':boundary==0 and nonmanifold==0 and comps==1}


def main():
    spec=importlib.util.spec_from_file_location('y100_collision_helpers',HELPER)
    helper=importlib.util.module_from_spec(spec); spec.loader.exec_module(helper)
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene=bpy.context.scene
    scene.frame_set(1)
    bpy.context.view_layer.update()

    build=json.loads(BUILD.read_text(encoding='utf-8'))
    source_sha=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    assert source_sha==build['source_scene_sha256']

    mobile_collection=bpy.data.collections['Front_Left_V5_Y100_R1607_ReverseFace_Moving_Adapter']
    support_collection=bpy.data.collections['Front_Left_V5_Y100_R1607_Fixed_Support_Frame_Concept_NOT_SIZED']
    mobile=[o for o in mobile_collection.objects if o.type=='MESH' and (
        o.name.startswith('V5_R1607_ReverseFace_Adapter_') or
        o.name=='V5_R1607_ReverseFace_Moving_Transverse_Yoke')]
    assert len(mobile)==3,[o.name for o in mobile]
    support=[o for o in support_collection.objects if o.type=='MESH']
    assert len(support)==3,[o.name for o in support]
    rails=[bpy.data.objects[f'V5_R1607_UnderMount_Rail_Envelope_{x}'] for x in ('A','B')]
    blocks=[bpy.data.objects[f'V5_R1607_ReverseFace_R1622_Block_Envelope_{x}'] for x in ('A','B')]

    mobile_topology={o.name:topology(o) for o in mobile}
    support_topology={o.name:topology(o) for o in support}
    mobile_topology_ok=all(x['closed_connected'] for x in mobile_topology.values())
    support_topology_ok=all(x['closed_connected'] for x in support_topology.values())

    original_meshes=[o for o in bpy.data.objects if o.type=='MESH']
    moving_boom=[o for o in original_meshes if (
        o.name.startswith('Front_Left_Telescopic_') or
        o.name.startswith('Front_Left_Tip_Stow_') or
        o.name.startswith('DropV3_') or
        o.name in {'Front_Compact_v2_deployed_34','Front_Compact_v2_deployed_35'})]
    frame_names={o.name for o in support}
    host_names={'Front_Compact_v2_deployed_00','Front_Compact_v2_deployed_03'}
    rail_names={o.name for o in rails}
    block_names={o.name for o in blocks}
    mobile_names={o.name for o in mobile}
    boom_names={o.name for o in moving_boom}
    other_static=[o for o in original_meshes if o.name not in (
        frame_names|host_names|rail_names|block_names|mobile_names|boom_names)]

    frame_cache=helper.cache(support)
    other_static_cache=helper.cache(other_static)
    rail_cache=helper.cache(rails)
    # Mobile pieces must clear all fixed frame and static geometry, including rails.
    mobile_static_cache={**frame_cache,**other_static_cache,**rail_cache}

    # Static frame screening excludes only its intended zero-gap host-rail and
    # R1607 rail mounting contacts.
    frame_static=helper.compare(frame_cache,other_static_cache)
    frame_hosts={
      'left_longeron':'Front_Compact_v2_deployed_03',
      'right_longeron':'Front_Compact_v2_deployed_00',
      'nominal_top_contact_z_mm':54.0,
      'nominal_contact_area_each_mm2':build['fixed_support_packaging']['nominal_host_contact_area_mm2_each']
    }

    lift=bpy.data.objects['Front_Left_Lift_Control_V5']
    yaw=bpy.data.objects['Front_Left_Yaw_Control_V5']
    stage1=bpy.data.objects['Front_Left_Telescopic_Stage_1_Control_V5']
    stage2=bpy.data.objects['Front_Left_Telescopic_Stage_2_Control_V5']
    stage3=bpy.data.objects['Front_Left_Telescopic_Stage_3_Control_V5']
    stow=bpy.data.objects['Front_Left_Tip_Stow_Slide_Control_V5']
    hinge=bpy.data.objects['Front_Left_Tip_Fold_Hinge_Control_V5']
    car=bpy.data.objects['Tip_Drop_V3_Moving_Carriage']
    radial=bpy.data.objects['Tip_Drop_V3_Radial_Clearance_Slide']

    totals={
      'states':0,'mobile_vs_fixed_intersections':0,'mobile_vs_boom_intersections':0,
      'frame_vs_boom_intersections':0,'mobile_fixed_colliding_states':0,
      'mobile_boom_colliding_states':0,'frame_boom_colliding_states':0,'examples':[]
    }
    counts={'lift':0,'yaw':0,'stow_slide':0,'telescope_extension':0,
      'tip_vertical_alignment':0,'tip_unfold':0,'tip_drop':0}

    def sample(phase,label):
        bpy.context.view_layer.update()
        mc=helper.cache(mobile)
        bc=helper.cache(moving_boom)
        a=helper.compare(mc,mobile_static_cache)
        b=helper.compare(mc,bc)
        c=helper.compare(frame_cache,bc)
        totals['states']+=1
        totals['mobile_vs_fixed_intersections']+=a['exact_triangle_intersections']
        totals['mobile_vs_boom_intersections']+=b['exact_triangle_intersections']
        totals['frame_vs_boom_intersections']+=c['exact_triangle_intersections']
        if a['exact_triangle_intersections']: totals['mobile_fixed_colliding_states']+=1
        if b['exact_triangle_intersections']: totals['mobile_boom_colliding_states']+=1
        if c['exact_triangle_intersections']: totals['frame_boom_colliding_states']+=1
        if (a['exact_triangle_intersections'] or b['exact_triangle_intersections'] or c['exact_triangle_intersections']) and len(totals['examples'])<30:
            totals['examples'].append({'phase':phase,'state':label,
              'mobile_vs_fixed':a['examples'],'mobile_vs_boom':b['examples'],'frame_vs_boom':c['examples']})
        counts[phase]+=1

    # Identical 412-state sequence to the prior adapter validation, with +20 mm
    # lift datum matching the raised rails in this derived concept.
    import math
    for z in range(37):
        scene.frame_set(1); lift.location=(-1.15217,-.120,.082+z/1000); yaw.rotation_euler.z=0
        stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
        stow.location=(0,.070,0); hinge.location=(-.155897,0,-.00495)
        hinge.rotation_euler=(-1.57079632679,0,0); hinge.scale=(1,.85,1)
        sample('lift',f'lift_{z:02d}mm')
    for deg in range(91):
        scene.frame_set(16); lift.location=(-1.15217,-.120,.118); yaw.rotation_euler.z=math.radians(deg)
        stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
        stow.location=(0,.070,0); hinge.location=(-.155897,0,-.00495)
        hinge.rotation_euler=(-1.57079632679,0,0); hinge.scale=(1,.85,1)
        sample('yaw',f'yaw_{deg:03d}deg')
    for slide in range(70,-1,-5):
        scene.frame_set(34); lift.location=(-1.15217,-.120,.118); yaw.rotation_euler.z=1.57079632679
        stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
        stow.location=(0,.070,0); hinge.location=(-.155897,0,-.00495)
        hinge.rotation_euler=(-1.57079632679,0,0); hinge.scale=(1,.85,1)
        sample('stow_slide',f'stow_{slide:02d}mm')
    ext=[]
    for move in range(0,124,3): ext.append(('stage1',move,-3-move,-6-move,-9-move))
    for move in range(0,124,3): ext.append(('stage2',move,-126,-129-move,-132-move))
    for move in range(0,124,3): ext.append(('stage3',move,-126,-252,-255-move))
    ext.append(('full',123,-126,-252,-378))
    for label,move,x1,x2,x3 in ext:
        scene.frame_set(70); lift.location=(-1.15217,-.120,.118); yaw.rotation_euler.z=1.57079632679
        stage1.location=(x1/1000,0,.00065); stage2.location=(x2/1000,0,.00140); stage3.location=(x3/1000,0,.00195)
        stow.location=(0,0,0); hinge.location=(-.155897,0,-.00495)
        hinge.rotation_euler=(-1.57079632679,0,0); hinge.scale=(1,.85,1)
        sample('telescope_extension',f'extend_{label}_{move}mm')
    for z in range(14):
        scene.frame_set(70); lift.location=(-1.15217,-.120,.118); yaw.rotation_euler.z=1.57079632679
        stage1.location=(-.126,0,.00065); stage2.location=(-.252,0,.00140); stage3.location=(-.378,0,.00195)
        stow.location=(0,0,0); hinge.location=(-.155897,0,(-.00495+z/1000))
        hinge.rotation_euler=(-1.57079632679,0,0); hinge.scale=(1,.85,1)
        sample('tip_vertical_alignment',f'tip_align_{z:02d}mm')
    for deg in range(-90,1):
        scene.frame_set(76); lift.location=(-1.15217,-.120,.118); yaw.rotation_euler.z=1.57079632679
        stage1.location=(-.126,0,.00065); stage2.location=(-.252,0,.00140); stage3.location=(-.378,0,.00195)
        stow.location=(0,0,0); hinge.location=(-.155897,0,.00805)
        hinge.rotation_euler=(math.radians(deg),0,0); hinge.scale=(1,1,1)
        sample('tip_unfold',f'tip_unfold_{deg:+03d}deg')
    keys=[(0,10),(4.5,8),(9,8),(13.5,6),(18,6),(22.5,4),(27,4),(31.5,2),(36,0)]
    for drop in range(37):
        for (d0,y0),(d1,y1) in zip(keys,keys[1:]):
            if d0<=drop<=d1:
                t=(drop-d0)/(d1-d0); y=y0+(y1-y0)*t; break
        scene.frame_set(76); lift.location=(-1.15217,-.120,.118); yaw.rotation_euler.z=1.57079632679
        stage1.location=(-.126,0,.00065); stage2.location=(-.252,0,.00140); stage3.location=(-.378,0,.00195)
        stow.location=(0,0,0); hinge.location=(-.155897,0,.00805)
        hinge.rotation_euler=(0,0,0); hinge.scale=(1,1,1)
        car.location=(0,0,-drop/1000); radial.location=(0,y/1000,0)
        sample('tip_drop',f'tip_drop_{drop:02d}mm')

    # Return to the nominal stow pose before recording assembly datums.
    scene.frame_set(1); lift.location=(-1.15217,-.120,.082); yaw.rotation_euler.z=0
    stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
    stow.location=(0,.070,0); hinge.location=(-.155897,0,-.00495)
    hinge.rotation_euler=(-1.57079632679,0,0); hinge.scale=(1,.85,1)
    bpy.context.view_layer.update()
    rail_bounds={o.name:helper.bounds(o) for o in rails}
    block_bounds={o.name:helper.bounds(o) for o in blocks}
    frame_bounds={o.name:helper.bounds(o) for o in support}
    mobile_bounds={o.name:helper.bounds(o) for o in mobile}
    expected_rail_z=[[54.0,170.0],[54.0,170.0]]
    actual_rail_z=[rail_bounds[o.name][2] for o in rails]
    rail_z_ok=all(abs(a[0]-b[0])<.02 and abs(a[1]-b[1])<.02 for a,b in zip(actual_rail_z,expected_rail_z))
    block_face_x=[round(block_bounds[o.name][0][1],5) for o in blocks]
    block_face_ok=all(abs(x+1079.275)<.02 for x in block_face_x)

    clearance={
      'rail_to_mobile_adapter_face_mm':build['moving_interface']['rail_outer_face_to_adapter_web_clearance_mm'],
      'fixed_support_to_mobile_adapter_face_mm':build['moving_interface']['support_post_to_adapter_web_clearance_mm'],
      'rail_to_support_face_gap_mm':build['fixed_support_packaging']['rail_base_face_contact_gap_mm']
    }
    mobile_clear=(totals['mobile_vs_fixed_intersections']==0 and totals['mobile_vs_boom_intersections']==0)
    frame_clear=(frame_static['exact_triangle_intersections']==0 and totals['frame_vs_boom_intersections']==0)
    passed=(totals['states']==412 and mobile_clear and frame_clear and
        mobile_topology_ok and support_topology_ok and rail_z_ok and block_face_ok)

    result={
      'schema_version':'1.0','study':'front_arm_v5_y100_r1607_reverse_face_adapter_v1_validation',
      'status':'INDEPENDENT_REOPEN_412_STATE_PACKAGING_SCREEN_PASSED' if passed else 'PACKAGING_SCREEN_BLOCKED',
      'scene':str(SCENE.relative_to(ROOT)),
      'source_sha256_matches_build_report':source_sha==build['source_scene_sha256'],
      'rail_bounds_mm':rail_bounds,'rail_z_bounds_ok':rail_z_ok,
      'block_envelope_bounds_mm':block_bounds,'block_mount_face_x_mm':block_face_x,'block_mount_face_reversed_ok':block_face_ok,
      'fixed_support_bounds_mm':frame_bounds,'moving_adapter_bounds_at_stow_mm':mobile_bounds,
      'fixed_frame_vs_other_static':frame_static,
      'motion_sweep':{**totals,'states_by_phase':counts,'expected_states':412,
        'all_expected_states_checked':totals['states']==412,
        'mobile_clear_all_sampled_states':mobile_clear,
        'fixed_frame_clear_of_moving_boom_all_sampled_states':totals['frame_vs_boom_intersections']==0},
      'mobile_mesh_topology':mobile_topology,'all_mobile_meshes_closed_connected':mobile_topology_ok,
      'support_mesh_topology':support_topology,'all_support_meshes_closed_connected':support_topology_ok,
      'nominal_clearances_mm':clearance,'host_contact':frame_hosts,
      'engineering_gates':{
        'exact_R1607_order_code_selected':False,'exact_R1622_order_code_selected':False,
        'manufacturer_approval_for_reversed_block_orientation':False,
        'physical_chassis_verified':False,'support_joint_and_material_sized':False,
        'fasteners_selected_or_sized':False,'FEA_completed':False,
        'vertical_fall_protection_designed':False,'loaded_motion_authorized':False,
        'vehicle_lifting_authorized':False
      },
      'limitations':[
        'The 412 states are sampled poses, not a continuous swept-volume proof.',
        'R1607 and R1622 are represented by packaging envelopes; exact supplier B-Reps were not used.',
        'The reversed runner-block mounting face is not manufacturer-approved by this screening.',
        'The support frame is not checked for stress, deflection, buckling, fatigue or attachment strength.',
        'Vertical guide use requires manufacturer-compliant retention/fall protection; none is designed.',
        'No physical chassis measurement or vehicle-lifting authorization exists.'
      ]
    }
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print('VALIDATION_STATUS',result['status'])
    print('FRAME_STATIC_HITS',frame_static['exact_triangle_intersections'],frame_static['examples'][:6])
    print('MOTION',json.dumps(result['motion_sweep'],ensure_ascii=False)[:6000])
    print('MOBILE_TOPOLOGY',mobile_topology)
    print('SUPPORT_TOPOLOGY',support_topology)
    print('CLEARANCES',clearance)
    print('REPORT',OUT)


if __name__=='__main__':
    main()
