#!/usr/bin/env python3
"""Build an R1607 below-mounted rail / reverse-face R1622 adapter packaging concept.

This is an independent derived scene. It does not alter the source or the prior
R1605 angle-adapter concept. All support sections remain unsized envelopes.
"""
from __future__ import annotations
import hashlib, json, math
from pathlib import Path
import bpy
from mathutils import Vector

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
DIR=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
SOURCE=DIR/'elantra_se_2025_robot_compact_v2_front_arm_v5_y100_bshp_angle_adapter_concept_v1.blend'
OUTPUT=DIR/'elantra_se_2025_robot_compact_v2_front_arm_v5_y100_r1607_reverse_face_adapter_v1.blend'
REPORT=ROOT/'cad/reports/robot/front_arm_v5_y100_r1607_reverse_face_adapter_v1_build.json'
MM=.001

RAIL_X=-1099.0
RAIL_H2=20.55
RAIL_A2=20.0
RAIL_LENGTH=116.0
HOLE_PITCH=60.0
END_OFFSET=28.0
RAIL_Z0=54.0
RAIL_Z1=RAIL_Z0+RAIL_LENGTH
HOLE_Z=[RAIL_Z0+END_OFFSET,RAIL_Z0+END_OFFSET+HOLE_PITCH]
Y_CENTRES=[-170.0,-70.0]
H=30.0
H1=25.35
BLOCK_A=44.0
BLOCK_B=75.0
BLOCK_Z0=94.0  # original stow datum 74 mm + 20 mm rail elevation
WEB_T=6.0
WEB_Y=43.0
WEB_Z=66.0
FOOT_L=50.0
FOOT_Y=43.0
FOOT_T=6.0
YOKE_T=8.0
M5_CLEAR=5.5
M6_CLEAR=6.6  # provisional clearance envelope for R1607 M6 threaded rail holes

# The R1607 rail base is on the -X side; the R1622 load-mount face is flipped
# to +X, keeping the moving bracket entirely on the opposite side of the rail.
MOUNT_OFFSET=H-RAIL_H2/2
BLOCK_FACE_X=RAIL_X+MOUNT_OFFSET
BLOCK_CENTRE_X=BLOCK_FACE_X-H1/2
RAIL_BASE_FACE_X=RAIL_X-RAIL_H2/2
RAIL_OPPOSITE_FACE_X=RAIL_X+RAIL_H2/2
WEB_X0=BLOCK_FACE_X
WEB_X1=BLOCK_FACE_X+WEB_T
FOOT_X0=WEB_X1-0.5  # 0.5 mm Boolean overlap with web
FOOT_X1=FOOT_X0+FOOT_L
FOOT_XC=(FOOT_X0+FOOT_X1)/2
FOOT_Z0=BLOCK_Z0+2.0
FOOT_Z1=FOOT_Z0+FOOT_T
YOKE_Z0=FOOT_Z1-0.5
YOKE_Z1=YOKE_Z0+YOKE_T
Y_MIN=min(y-WEB_Y/2 for y in Y_CENTRES)
Y_MAX=max(y+WEB_Y/2 for y in Y_CENTRES)

FRAME_X0=RAIL_BASE_FACE_X-8.0
FRAME_X1=RAIL_BASE_FACE_X
FRAME_Y0=-192.0
FRAME_Y1=148.0
FRAME_BEAM_Z0=54.0
FRAME_BEAM_Z1=66.0
POST_WIDTH_Y=28.0
POST_Z0=65.8
POST_Z1=170.0


def material(name, colour):
    mat=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color=(*colour,1)
    mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF')
    if bs:
        bs.inputs['Base Color'].default_value=(*colour,1)
        bs.inputs['Metallic'].default_value=.35
        bs.inputs['Roughness'].default_value=.4
    return mat


def add_box(name, centre, size, collection, mat, status):
    c=Vector(centre)*MM
    s=Vector(size)*(.5*MM)
    signs=[(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
    verts=[tuple(c+Vector(k)*s) for k in signs]
    faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh=bpy.data.meshes.new(name+'_Mesh')
    mesh.from_pydata(verts,[],faces)
    if mat: mesh.materials.append(mat)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    collection.objects.link(obj)
    obj['nominal_dimensions_mm']=list(size)
    obj['geometry_status']=status
    return obj


def remove_object(obj):
    data=obj.data if obj.type=='MESH' else None
    bpy.data.objects.remove(obj,do_unlink=True)
    if data and data.users==0 and data.bl_rna.identifier=='Mesh':
        bpy.data.meshes.remove(data)


def apply_boolean(target, cutter, operation, label):
    bpy.ops.object.select_all(action='DESELECT')
    target.select_set(True)
    bpy.context.view_layer.objects.active=target
    mod=target.modifiers.new(label,'BOOLEAN')
    mod.operation=operation
    mod.solver='EXACT'
    mod.object=cutter
    bpy.ops.object.modifier_apply(modifier=mod.name)
    target.select_set(False)


def cut_cylinder(target, centre, diameter, length, axis, label, collection):
    rotation=(0,math.pi/2,0) if axis=='X' else (0,0,0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=diameter*.5*MM,depth=length*MM,
        location=tuple(Vector(centre)*MM),rotation=rotation)
    cutter=bpy.context.object
    cutter.name='_CUT_'+label
    for coll in list(cutter.users_collection):
        coll.objects.unlink(cutter)
    collection.objects.link(cutter)
    apply_boolean(target,cutter,'DIFFERENCE',label+'_DIFFERENCE')
    remove_object(cutter)


def parent_preserve_world(obj,parent):
    world=obj.matrix_world.copy()
    obj.parent=parent
    obj.matrix_parent_inverse=parent.matrix_world.inverted()
    obj.matrix_world=world
    obj['motion_parent']=parent.name


def bounds_mm(obj):
    pts=[obj.matrix_world@Vector(c) for c in obj.bound_box]
    return [[round(min(p[i] for p in pts)*1000,5),round(max(p[i] for p in pts)*1000,5)] for i in range(3)]


def build_adapter(label, yc, collection, mat, lift):
    # R1622 mounting face is on +X after the 180-degree cross-section reversal.
    web=add_box(f'V5_R1607_ReverseFace_Adapter_{label}_WEB_TEMP',
        (BLOCK_FACE_X+WEB_T/2,yc,BLOCK_Z0),(WEB_T,WEB_Y,WEB_Z),
        collection,mat,'packaging_solid_union_member_not_strength_sized')
    foot=add_box(f'V5_R1607_ReverseFace_Adapter_{label}',
        ((FOOT_X0+FOOT_X1)/2,yc,(FOOT_Z0+FOOT_Z1)/2),(FOOT_L,FOOT_Y,FOOT_T),
        collection,mat,'packaging_angle_union_not_strength_sized')
    apply_boolean(foot,web,'UNION','WEB_FOOT_EXACT_UNION')
    remove_object(web)
    foot.name=f'V5_R1607_ReverseFace_Adapter_{label}'
    foot.data.name=foot.name+'_Mesh'
    foot['block_mount_face_world_x_mm']=round(BLOCK_FACE_X,5)
    foot['block_mount_face_normal_world']='+X'
    foot['web_dimensions_mm']=[WEB_T,WEB_Y,WEB_Z]
    foot['foot_dimensions_mm']=[FOOT_L,FOOT_Y,FOOT_T]
    foot['M5_block_clearance_holes_diameter_mm']=M5_CLEAR
    foot['M5_block_hole_pitch_mm']=[32.0,36.0]
    foot['foot_yoke_fastener_axes_world_mm']=[[round(FOOT_XC,5),round(yc+dy,5)] for dy in (-16,16)]
    foot['material_selected']=False
    foot['structural_sizing_completed']=False
    # Four M5 block attachment holes through the vertical web.
    for dy in (-16,16):
        for dz in (-18,18):
            cut_cylinder(foot,(BLOCK_FACE_X+WEB_T/2,yc+dy,BLOCK_Z0+dz),
                M5_CLEAR,WEB_T+2,'X',f'{label}_BLOCK_M5_{dy:+g}_{dz:+g}',collection)
    # Two M5 clearance holes in the foot, aligned with the moving yoke.
    for dy in (-16,16):
        cut_cylinder(foot,(FOOT_XC,yc+dy,(FOOT_Z0+FOOT_Z1)/2),
            M5_CLEAR,FOOT_T+2,'Z',f'{label}_YOKE_M5_{dy:+g}',collection)
    parent_preserve_world(foot,lift)
    return foot


def main():
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)
    source_sha=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene=bpy.context.scene
    scene.frame_set(1)
    bpy.context.view_layer.update()

    lift=bpy.data.objects['Front_Left_Lift_Control_V5']
    lift.location=(-1.15217,-.120,.082)  # +20 mm from the original V1 stow datum
    bpy.context.view_layer.update()

    fixed=bpy.data.collections['Front_Left_V5_Y100_BSHP20_Rail_Envelope_NOT_SELECTED']
    mobile=bpy.data.collections['Front_Left_V5_Y100_BSHP20_Angle_Adapter_Concept']
    datums=bpy.data.collections.get('Front_Left_V5_Y100_BSHP20_Interface_Datums')
    fixed.name='Front_Left_V5_Y100_R1607_UnderMount_Rail_And_Support'
    mobile.name='Front_Left_V5_Y100_R1607_ReverseFace_Moving_Adapter'
    if datums:
        for ob in list(datums.objects):
            remove_object(ob)
        datums.name='Front_Left_V5_Y100_R1607_ReverseFace_Interface_Datums'

    # Delete V1 angle feet and yoke; keep the block proxy boxes and shift them
    # to the opposite side of the rail centreline.
    removed=[]
    for ob in list(mobile.objects):
        if ob.name.startswith('V5_BSHP20_L_Angle_Adapter_') or ob.name=='V5_BSHP20_Moving_Transverse_Yoke_V2':
            removed.append(ob.name)
            remove_object(ob)
        elif ob.name.startswith('V5_BSHP20_R1622_Block_Envelope_'):
            removed.append(ob.name)
            remove_object(ob)

    # Rebuild block envelopes from absolute world coordinates. The original proxy
    # mesh vertices are already expressed in world coordinates, so mutating only
    # its object matrix would apply the transform twice after parenting.
    block_mat=material('R1607 reverse-face R1622 block envelope',(.76,.52,.24))
    for label,yc in zip(('A','B'),Y_CENTRES):
        block=add_box(f'V5_R1607_ReverseFace_R1622_Block_Envelope_{label}',
            (BLOCK_CENTRE_X,yc,BLOCK_Z0),(H1,BLOCK_A,BLOCK_B),mobile,block_mat,
            'wire_packaging_envelope_only_not_supplier_BRep')
        block.display_type='WIRE'; block.hide_render=True
        block['mount_face_world_x_mm']=round(BLOCK_FACE_X,5)
        block['mount_face_normal_world']='+X'
        block['orientation_change']='180 degree reversal about the rail travel axis (Z); packaging study only'
        block['manufacturer_orientation_approval_verified']=False
        parent_preserve_world(block,lift)

    # Shift each fixed rail envelope up by 20 mm and relabel for the R1607
    # below-mounted candidate. The envelope dimensions remain catalogue-based.
    for label in ('A','B'):
        rail=bpy.data.objects[f'V5_BSHP20_R1605_Rail_Envelope_{label}']
        rail.location.z += 20*MM
        rail.name=f'V5_R1607_UnderMount_Rail_Envelope_{label}'
        rail['catalogue_family']='R1607 .0 SNS size20 candidate; exact order code not selected'
        rail['mounting_method']='bolting from below; rail M6 threaded holes candidate'
        rail['rail_base_mount_face_world_x_mm']=round(RAIL_BASE_FACE_X,5)
        rail['catalogue_H2_without_cover_mm']=RAIL_H2
        rail['catalogue_hole_pitch_mm']=HOLE_PITCH
        rail['catalogue_length_mm']=RAIL_LENGTH
        rail['supplier_BRep_imported']=False

    support=bpy.data.collections.new('Front_Left_V5_Y100_R1607_Fixed_Support_Frame_Concept_NOT_SIZED')
    scene.collection.children.link(support)
    frame_mat=material('R1607 support frame | provisional blue-grey',(.22,.38,.52))
    adapter_mat=material('R1607 reverse-face adapter | provisional amber',(.83,.43,.16))
    yoke_mat=material('R1607 reverse-face transverse yoke | provisional steel',(.35,.58,.72))

    # Fixed crossbeam sits nominally on the two robot-base side rails.
    beam=add_box('V5_R1607_Fixed_Support_Crossbeam_Envelope',
        ((FRAME_X0+FRAME_X1)/2,(FRAME_Y0+FRAME_Y1)/2,(FRAME_BEAM_Z0+FRAME_BEAM_Z1)/2),
        (FRAME_X1-FRAME_X0,FRAME_Y1-FRAME_Y0,FRAME_BEAM_Z1-FRAME_BEAM_Z0),
        support,frame_mat,'packaging_support_envelope_only_not_a_fabricated_section')
    beam['nominal_host_contact']='top faces of base side rails 00 and 03 at Z=54 mm'
    beam['material_or_joint_selected']=False

    posts=[]
    for idx,(label,yc) in enumerate(zip(('A','B'),Y_CENTRES)):
        post=add_box(f'V5_R1607_Fixed_Rail_Support_Pedestal_{label}',
            ((FRAME_X0+FRAME_X1)/2,yc,(POST_Z0+POST_Z1)/2),
            (FRAME_X1-FRAME_X0,POST_WIDTH_Y,POST_Z1-POST_Z0),
            support,frame_mat,'packaging_support_envelope_only_not_a_fabricated_section')
        post['rail_mount_face_world_x_mm']=round(RAIL_BASE_FACE_X,5)
        post['rail_mount_fastener']='M6 rail thread candidate; support-hole clearance Ø6.6 is provisional'
        post['rail_hole_positions_world_z_mm']=HOLE_Z
        post['mounting_method']='R1607 from below; exact mounting instructions/order code pending'
        for z in HOLE_Z:
            cut_cylinder(post,(RAIL_BASE_FACE_X-4.0,yc,z),M6_CLEAR,
                (FRAME_X1-FRAME_X0)+2,'X',f'{label}_R1607_M6_CLEAR_{z:.0f}',support)
        posts.append(post)

    # Reverse-face adapter pair: four M5 block holes each, with outboard feet.
    adapters=[]
    for label,yc in zip(('A','B'),Y_CENTRES):
        adapters.append(build_adapter(label,yc,mobile,adapter_mat,lift))

    # Moving yoke connects both feet on their +X/outboard side. Its 0.5 mm
    # overlap with the foot tops is intentional packaging contact.
    yoke=add_box('V5_R1607_ReverseFace_Moving_Transverse_Yoke',
        (FOOT_XC,(Y_MIN+Y_MAX)/2,(YOKE_Z0+YOKE_Z1)/2),
        (FOOT_L,Y_MAX-Y_MIN,YOKE_T),mobile,yoke_mat,
        'moving_yoke_packaging_envelope_only_not_strength_sized')
    yoke['nominal_overlap_with_adapter_feet_mm']=0.5
    yoke['M5_connection_axes_world_mm']=[[round(FOOT_XC,5),round(yc+dy,5)] for yc in Y_CENTRES for dy in (-16,16)]
    yoke['rail_passage_window_required']=False
    yoke['reason_no_passage']='rail underside and fixed support are on -X side; moving yoke stays on +X side'
    for yc in Y_CENTRES:
        for dy in (-16,16):
            cut_cylinder(yoke,(FOOT_XC,yc+dy,(YOKE_Z0+YOKE_Z1)/2),
                M5_CLEAR,YOKE_T+2,'Z',f'YOKE_M5_{yc}_{dy:+g}',mobile)
    parent_preserve_world(yoke,lift)

    # Datums identify block and rail mounting axes without inventing hardware.
    if datums is None:
        datums=bpy.data.collections.new('Front_Left_V5_Y100_R1607_ReverseFace_Interface_Datums')
        scene.collection.children.link(datums)
    for label,yc in zip(('A','B'),Y_CENTRES):
        for dy in (-16,16):
            for dz in (-18,18):
                empty=bpy.data.objects.new(f'V5_R1607_R1622_M5_Axis_{label}_{dy:+g}_{dz:+g}',None)
                datums.objects.link(empty)
                empty.empty_display_type='PLAIN_AXES'
                empty.empty_display_size=.006
                empty.location=(BLOCK_FACE_X*MM,(yc+dy)*MM,(BLOCK_Z0+dz)*MM)
                empty['datum_status']='nominal M5 axis only; no fastener represented'

    fixed['rail_family']='R1607 .0 SNS size20 below-mounted candidate'
    fixed['rail_z_bounds_mm']=[RAIL_Z0,RAIL_Z1]
    fixed['rail_pair_y_centres_mm']=Y_CENTRES
    fixed['selected_exact_order_code']=False
    support['frame_bounds_mm']=[[FRAME_X0,FRAME_X1],[FRAME_Y0,FRAME_Y1],[FRAME_BEAM_Z0,POST_Z1]]
    support['support_plate_holes_z_mm']=HOLE_Z
    support['fastener_or_joint_sized']=False
    mobile['block_orientation']='reverse face, mounting face normal +X'
    mobile['rail_support_side']='-X, opposite the moving R1622 mounting face'
    mobile['material_or_fastener_selected']=False

    scene['mechanical_study']='Y100 R1607 below-mounted rail with reverse-face R1622 adapter V1'
    scene['engineering_status']='PACKAGING_CONCEPT_ONLY_MANUFACTURER_ORIENTATION_AND_STRUCTURE_NOT_APPROVED'
    scene['source_scene_sha256']=source_sha
    scene['rail_family_candidate']='Bosch Rexroth R1607 .0 SNS size20, mounting from below'
    scene['runner_block_candidate']='Bosch Rexroth R1622 SNS size20 family, mounting face reversed 180 degrees around rail axis'
    scene['vehicle_lifting_authorized']=False

    scene.frame_set(1)
    bpy.context.view_layer.update()
    OUT_SCENE=OUTPUT
    OUT_SCENE.parent.mkdir(parents=True,exist_ok=True)
    REPORT.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_SCENE))

    report={
      'schema_version':'1.0','study':'front_arm_v5_y100_r1607_reverse_face_adapter_v1_build',
      'status':'R1607_REVERSE_FACE_PACKAGING_CONCEPT_BUILT_NOT_APPROVED',
      'source_scene':str(SOURCE.relative_to(ROOT)),'source_scene_sha256':source_sha,
      'output_scene':str(OUTPUT.relative_to(ROOT)),
      'rail_candidate':{
        'family':'R1607 .0 SNS size20 — mounting from below',
        'exact_order_code_selected':False,'supplier_BRep_imported':False,
        'A2_width_mm':RAIL_A2,'H2_without_cover_mm':RAIL_H2,'threaded_mounting_hole':'M6',
        'hole_pitch_T_mm':HOLE_PITCH,'T1S_preferred_mm':END_OFFSET,
        'two_hole_length_mm':RAIL_LENGTH,'hole_positions_from_start_mm':[END_OFFSET,END_OFFSET+HOLE_PITCH],
        'nominal_world_rail_z_mm':[RAIL_Z0,RAIL_Z1],'nominal_world_mount_hole_z_mm':HOLE_Z,
        'mounting_face_world_x_mm':round(RAIL_BASE_FACE_X,5),
        'mounting_direction':'from -X side, into the rail threaded holes',
        'catalogue_reference':'Bosch Rexroth R999000485/2025-11, general overview and R1607 below-mount dimensions'
      },
      'runner_block_candidate':{
        'family':'R1622 SNS size20 generic STEP family',
        'exact_order_code_selected':False,'supplier_BRep_imported':False,
        'body_H1_mm':H1,'mounting_face_world_x_mm':round(BLOCK_FACE_X,5),
        'mounting_face_normal_world':'+X','orientation_change_degrees_about_rail_axis':180,
        'rail_base_face_to_block_mount_face_separation_mm':round(BLOCK_FACE_X-RAIL_BASE_FACE_X,5),
        'manufacturer_approval_for_this_orientation_verified':False,
        'vertical_installation_fall_protection_designed':False
      },
      'fixed_support_packaging':{
        'crossbeam_bounds_mm':[[FRAME_X0,FRAME_X1],[FRAME_Y0,FRAME_Y1],[FRAME_BEAM_Z0,FRAME_BEAM_Z1]],
        'pedestal_bounds_mm':[
          [[FRAME_X0,FRAME_X1],[Y_CENTRES[0]-POST_WIDTH_Y/2,Y_CENTRES[0]+POST_WIDTH_Y/2],[POST_Z0,POST_Z1]],
          [[FRAME_X0,FRAME_X1],[Y_CENTRES[1]-POST_WIDTH_Y/2,Y_CENTRES[1]+POST_WIDTH_Y/2],[POST_Z0,POST_Z1]]
        ],
        'pedestal_thickness_x_mm':FRAME_X1-FRAME_X0,
        'pedestal_width_y_mm':POST_WIDTH_Y,
        'rail_base_face_contact_gap_mm':0.0,
        'support_clearance_hole_diameter_mm':M6_CLEAR,
        'support_clearance_hole_count_per_rail':2,
        'support_hole_z_mm':HOLE_Z,
        'host_side_rails':['Front_Compact_v2_deployed_03','Front_Compact_v2_deployed_00'],
        'nominal_host_contact_area_mm2_each':round((FRAME_X1-FRAME_X0)*40.0,3),
        'support_section_material_joint_strength_sized':False
      },
      'moving_interface':{
        'adapter_type':'reverse-face L-angle pair, faces on +X side of R1622 blocks',
        'web_dimensions_mm':[WEB_T,WEB_Y,WEB_Z],
        'foot_dimensions_mm':[FOOT_L,FOOT_Y,FOOT_T],
        'yoke_dimensions_mm':[FOOT_L,Y_MAX-Y_MIN,YOKE_T],
        'web_block_holes':'4 x M5 clearance per adapter, pitch 32 x 36 mm',
        'yoke_foot_fasteners':'4 x M5 clearance positions, no fastener selected',
        'rail_passage_window_required':False,
        'adapter_web_x_bounds_mm':[WEB_X0,WEB_X1],
        'foot_x_bounds_mm':[FOOT_X0,FOOT_X1],
        'yoke_bounds_mm':[[FOOT_X0,FOOT_X1],[Y_MIN,Y_MAX],[YOKE_Z0,YOKE_Z1]],
        'rail_outer_face_to_adapter_web_clearance_mm':round(BLOCK_FACE_X-RAIL_OPPOSITE_FACE_X,5),
        'support_post_to_adapter_web_clearance_mm':round(BLOCK_FACE_X-FRAME_X1,5),
        'moving_stroke_mm':36.0
      },
      'gates':{
        'R1607_below_mount_family_identified':True,'size20_M6_and_60mm_pitch_catalogue_checked':True,
        'two_hole_116mm_configuration_catalogue_checked':True,
        'exact_rail_order_code_selected':False,'exact_R1622_order_code_selected':False,
        'reverse_block_orientation_manufacturer_approval':False,
        'physical_robot_chassis_verified':False,'support_fasteners_selected':False,
        'support_material_selected':False,'structural_calculation_completed':False,
        'FEA_completed':False,'vertical_fall_protection_designed':False,
        'vehicle_lifting_authorized':False
      },
      'limitations':[
        'Rail and block are proxy envelopes; supplier B-Rep geometry is not imported.',
        'The reverse runner-block mounting-face orientation is a packaging hypothesis, not a manufacturer-approved orientation.',
        'The crossbeam and pedestals are unsized presentation envelopes, not fabricated sections.',
        'M6 rail screws, M5 block/yoke screws, material, welds, preload and torque are not selected.',
        'No chassis metrology, load path, deflection, buckling, fatigue, FEA or safety-device verification is included.',
        'Vertical ball-runner-block installations require manufacturer-compliant fall protection; none is designed here.'
      ]
    }
    REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print('BUILD_STATUS',report['status'])
    print('RAIL',json.dumps(report['rail_candidate'],ensure_ascii=False))
    print('BLOCK',json.dumps(report['runner_block_candidate'],ensure_ascii=False))
    print('MOBILE',json.dumps(report['moving_interface'],ensure_ascii=False))
    print('SCENE',OUTPUT)
    print('REPORT',REPORT)


if __name__=='__main__':
    main()
