#!/usr/bin/env python3
"""Build a separate Bosch R1622/R1605 size-20 90-degree adapter packaging concept.

All dimensions are nominal catalogue/STEP geometry or explicitly provisional
packaging values. The source Y100 scene is never overwritten.
"""
from __future__ import annotations
import hashlib, json, math
from pathlib import Path
import bpy, bmesh
from mathutils import Vector

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
DIR=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
SOURCE=DIR/'elantra_se_2025_robot_compact_v2_front_arm_v5_y100_transverse_carriage_concept_v1.blend'
OUTPUT=DIR/'elantra_se_2025_robot_compact_v2_front_arm_v5_y100_bshp_angle_adapter_concept_v1.blend'
REPORT=ROOT/'cad/reports/robot/front_arm_v5_y100_bshp_angle_adapter_concept_v1.json'
MM=.001

# Verified catalogue / topology dimensions.
A=44.0; B=75.0; B_MAX=75.5; H=30.0; H1=25.35
RAIL_A2=20.0; RAIL_H2=20.55; RAIL_LEN=116.0; T=60.0; T1S=28.0
MOUNT_PITCH_Y=32.0; MOUNT_PITCH_Z=36.0
MOUNT_HOLE_DIA=5.5; RAIL_X=-1099.0
Y_CENTRES=[-170.0,-70.0]  # original 100 mm guide pitch
BLOCK_Z0=74.0; STROKE=36.0
WEB_THICK=6.0; WEB_WIDTH=43.0; WEB_HEIGHT=66.0
FLANGE_THICK=6.0; FLANGE_LENGTH=50.0
YOKE_THICK=8.0; Y_ENVELOPE=(-192.0,192.0)


def material(name, colour, metallic=.35, roughness=.4):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=(*colour,1)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    if bs:
        bs.inputs['Base Color'].default_value=(*colour,1)
        bs.inputs['Metallic'].default_value=metallic
        bs.inputs['Roughness'].default_value=roughness
    return m


def add_box(name, centre, size, mat, collection):
    c=Vector(centre)*MM; s=Vector(size)*(.5*MM)
    signs=[(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
    verts=[tuple(c+Vector(k)*s) for k in signs]
    faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    me=bpy.data.meshes.new(name+'_Mesh'); me.from_pydata(verts,[],faces); me.materials.append(mat); me.update()
    ob=bpy.data.objects.new(name,me); collection.objects.link(ob)
    ob['nominal_dimensions_mm']=list(size); ob['geometry_status']='packaging_envelope_only_not_supplier_solid'
    return ob


def add_l_angle(name, y_centre, face_x, block_z, mat, collection):
    web_outer=face_x-WEB_THICK
    # Flange extends INBOARD (+X), away from the outboard wheel/tyre envelope.
    outer_x=web_outer+FLANGE_LENGTH
    z_lo=block_z-WEB_HEIGHT/2; z_hi=block_z+WEB_HEIGHT/2
    flange_top=block_z+8.0; flange_bottom=flange_top-FLANGE_THICK

    # Build the L as the exact Boolean union of two convex prisms instead of a
    # concave ngon. This avoids ambiguous ngon triangulation across the open quadrant.
    web=add_box(name+'_WEB_TEMP',((web_outer+face_x)/2,y_centre,block_z),
                (WEB_THICK,WEB_WIDTH,WEB_HEIGHT),mat,collection)
    flange=add_box(name,((web_outer+outer_x)/2,y_centre,(flange_bottom+flange_top)/2),
                   (FLANGE_LENGTH,WEB_WIDTH,FLANGE_THICK),mat,collection)
    bpy.ops.object.select_all(action='DESELECT'); flange.select_set(True); bpy.context.view_layer.objects.active=flange
    union=flange.modifiers.new('WEB_FLANGE_EXACT_UNION','BOOLEAN'); union.operation='UNION'; union.solver='EXACT'; union.object=web
    bpy.ops.object.modifier_apply(modifier=union.name)
    web_mesh=web.data
    bpy.data.objects.remove(web,do_unlink=True)
    if web_mesh.users==0: bpy.data.meshes.remove(web_mesh)
    flange.name=name; flange.data.name=name+'_Mesh'
    flange['nominal_dimensions_mm']=[FLANGE_LENGTH,WEB_WIDTH,FLANGE_THICK]
    flange['geometry_status']='packaging_envelope_only_not_supplier_solid'
    flange['web_thickness_mm']=WEB_THICK; flange['web_outer_dimensions_mm']=[WEB_WIDTH,WEB_HEIGHT,WEB_THICK]
    flange['horizontal_flange_dimensions_mm']=[FLANGE_LENGTH,WEB_WIDTH,FLANGE_THICK]
    flange['m5_clearance_hole_diameter_mm']=MOUNT_HOLE_DIA
    flange['m5_hole_pitch_mm']=[MOUNT_PITCH_Y,MOUNT_PITCH_Z]
    flange['m5_yoke_clearance_diameter_mm']=5.5
    flange['material_and_structural_thickness_sized']=False
    flange['fillet_or_weld_detail_defined']=False
    flange['joint_status']='rectangular_prism_union_concept_only_no_manufacturing_process_defined'
    return flange, {'face_x':face_x,'web_outer_x':web_outer,'outer_x':outer_x,'z_lo':z_lo,'z_hi':z_hi,'flange_bottom':flange_bottom,'flange_top':flange_top}


def cut_cylinder(target, centre, diameter, length, axis, label, collection):
    rotation=(0,math.pi/2,0) if axis=='X' else (0,0,0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=diameter*.5*MM,depth=length*MM,
        location=tuple(Vector(centre)*MM),rotation=rotation)
    cutter=bpy.context.object; cutter.name='_CUT_'+label
    for c in list(cutter.users_collection): c.objects.unlink(cutter)
    collection.objects.link(cutter)
    bpy.ops.object.select_all(action='DESELECT'); target.select_set(True); bpy.context.view_layer.objects.active=target
    mod=target.modifiers.new(label+'_BOOLEAN','BOOLEAN'); mod.operation='DIFFERENCE'; mod.solver='EXACT'; mod.object=cutter
    bpy.ops.object.modifier_apply(modifier=mod.name); target.select_set(False)
    bpy.data.objects.remove(cutter,do_unlink=True)


def cut_box(target,centre,size,label,collection):
    cutter=add_box('_CUT_'+label,centre,size,None,collection)
    bpy.ops.object.select_all(action='DESELECT'); target.select_set(True); bpy.context.view_layer.objects.active=target
    mod=target.modifiers.new(label+'_BOOLEAN','BOOLEAN'); mod.operation='DIFFERENCE'; mod.solver='EXACT'; mod.object=cutter
    bpy.ops.object.modifier_apply(modifier=mod.name); target.select_set(False)
    bpy.data.objects.remove(cutter,do_unlink=True)


def parent_preserve_world(obj,parent):
    world=obj.matrix_world.copy(); obj.parent=parent; obj.matrix_parent_inverse=parent.matrix_world.inverted(); obj.matrix_world=world
    obj['motion_parent']=parent.name


def bounds_mm(obj):
    pts=[obj.matrix_world@Vector(c) for c in obj.bound_box]
    return [[round(min(p[i] for p in pts)*1000,5),round(max(p[i] for p in pts)*1000,5)] for i in range(3)]


def main():
    if not SOURCE.exists(): raise FileNotFoundError(SOURCE)
    source_sha=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene=bpy.context.scene; scene.frame_set(1); bpy.context.view_layer.update()
    lift=bpy.data.objects['Front_Left_Lift_Control_V5']
    # Remove the previous proxy-only Y100 subassembly in this derived copy.
    old_names=['Front_Left_V5_Y100_Transverse_Guide_Frame_Concept',
               'Front_Left_V5_Y100_Transverse_Moving_Carriage_Concept',
               'Front_Left_V5_Y100_Lock_Zone_Datums_NOT_HARDWARE']
    removed=[]
    for cname in old_names:
        coll=bpy.data.collections.get(cname)
        if not coll: continue
        for ob in list(coll.objects):
            removed.append(ob.name); data=ob.data if ob.type=='MESH' else None
            bpy.data.objects.remove(ob,do_unlink=True)
            if data and data.users==0:
                if data.bl_rna.identifier=='Mesh': bpy.data.meshes.remove(data)
        bpy.data.collections.remove(coll)

    fixed=bpy.data.collections.new('Front_Left_V5_Y100_BSHP20_Rail_Envelope_NOT_SELECTED')
    moving=bpy.data.collections.new('Front_Left_V5_Y100_BSHP20_Angle_Adapter_Concept')
    datums=bpy.data.collections.new('Front_Left_V5_Y100_BSHP20_Interface_Datums')
    scene.collection.children.link(fixed); scene.collection.children.link(moving); scene.collection.children.link(datums)
    rail_mat=material('BSHP20 | rail size envelope',(0.62,.66,.71),.65)
    block_mat=material('BSHP20 | block body envelope',(0.92,.55,.18),.25)
    angle_mat=material('BSHP20 | L angle concept',(0.18,.42,.62),.55)
    yoke_mat=material('BSHP20 | narrow transverse yoke',(0.35,.57,.71),.5)

    # H=30 overall, H2=20.55 rail height: rail centre is H-H2/2 from the top mounting face.
    face_to_rail_centre=H-RAIL_H2/2
    face_x=RAIL_X-face_to_rail_centre
    rail_z_centre=34.0+RAIL_LEN/2
    rail_objects=[]; block_objects=[]; adapters=[]; adapter_params=[]
    for idx,yc in enumerate(Y_CENTRES):
        label='A' if idx==0 else 'B'
        rail=add_box(f'V5_BSHP20_R1605_Rail_Envelope_{label}',(RAIL_X,yc,rail_z_centre),
                     (RAIL_H2,RAIL_A2,RAIL_LEN),rail_mat,fixed)
        rail['catalogue_family']='R1605 SNS size 20 candidate, exact variant not selected'
        rail['mounting_face_datum']='rail bottom plane'; rail['rail_top_to_bottom_height_mm']=RAIL_H2
        rail['hole_pitch_z_mm']=T; rail['recommended_length_for_2_holes_mm']=116.0
        rail_objects.append(rail)

        # Wire envelope only: the block surrounds the rail; this is not a collision solid.
        block=add_box(f'V5_BSHP20_R1622_Block_Envelope_{label}',(face_x+H1/2,yc,BLOCK_Z0),
                      (H1,A,B),block_mat,moving)
        block.display_type='WIRE'; block.hide_render=True
        block['supplier_geometry_source']='generic R1622 size20 family STEP topology; not exact order code'
        block['mount_face_world_x_mm']=face_x
        block['catalogue_H1_mm']=H1; block['catalogue_H_mm']=H
        block['intentional_overlap_with_rail_envelope']=True
        block['excluded_from_collision_as_bbox_only']=True
        block_objects.append(block)

        angle,par=add_l_angle(f'V5_BSHP20_L_Angle_Adapter_{label}',yc,face_x,BLOCK_Z0,angle_mat,moving)
        # Four M5 clearance holes through the 6 mm vertical web.
        for dy in (-MOUNT_PITCH_Y/2,MOUNT_PITCH_Y/2):
            for dz in (-MOUNT_PITCH_Z/2,MOUNT_PITCH_Z/2):
                cut_cylinder(angle,(face_x-WEB_THICK/2,yc+dy,BLOCK_Z0+dz),MOUNT_HOLE_DIA,WEB_THICK+2,'X',
                             f'{label}_M5_CLEARANCE_{dy:+g}_{dz:+g}',moving)
        # Two M6 clearance positions in the horizontal foot, matched by the yoke.
        foot_hole_x=RAIL_X
        flange_mid=(par['flange_bottom']+par['flange_top'])/2
        # Two M5-clearance fasteners sit outside the 21.5 mm vertical-rail passage.
        for dy in (-MOUNT_PITCH_Y/2,MOUNT_PITCH_Y/2):
            cut_cylinder(angle,(foot_hole_x,yc+dy,flange_mid),5.5,
                         FLANGE_THICK+2,'Z',f'{label}_YOKE_M5_CLEARANCE_{dy:+g}',moving)
        cut_box(angle,(RAIL_X,yc,flange_mid),(21.5,21.5,FLANGE_THICK+2),
                f'{label}_RAIL_PASSAGE_WINDOW',moving)
        angle['mount_face_world_x_mm']=face_x
        angle['m5_axes_world_mm']=[[round(face_x,5),round(yc+dy,5),round(BLOCK_Z0+dz,5)]
            for dy in (-16,16) for dz in (-18,18)]
        angle['yoke_m6_axes_world_mm']=[[round(foot_hole_x,5),round(yc+dy,5),round(par['flange_top'],5)] for dy in (-16,16)]
        adapters.append(angle); adapter_params.append(par)
        for dy in (-16,16):
            marker=bpy.data.objects.new(f'V5_BSHP20_M5_Axis_{label}_{dy:+g}',None); datums.objects.link(marker)
            marker.empty_display_type='PLAIN_AXES'; marker.empty_display_size=.008
            marker.location=(face_x*MM,(yc+dy)*MM,BLOCK_Z0*MM); marker['datum_status']='axis family only; screws not modeled'

    # One narrow cross-yoke sits entirely outboard of the two vertical adapter webs.
    outer_x=min(p['outer_x'] for p in adapter_params)
    web_outer=min(p['web_outer_x'] for p in adapter_params)
    y_min=min(y-WEB_WIDTH/2 for y in Y_CENTRES); y_max=max(y+WEB_WIDTH/2 for y in Y_CENTRES)
    z_bottom=BLOCK_Z0+8.0; z_centre=z_bottom+YOKE_THICK/2
    yoke=add_box('V5_BSHP20_Moving_Transverse_Yoke_V2',( (outer_x+web_outer)/2,(y_min+y_max)/2,z_centre),
                 (web_outer-outer_x,y_max-y_min,YOKE_THICK),yoke_mat,moving)
    yoke['status']='interface packaging concept only; material, stiffness and load path not sized'
    yoke['m6_through_holes']='four Ø6.6 mm aligned with adapter flange datums; no bolts/nuts/thread selected'
    for idx,yc in enumerate(Y_CENTRES):
        for dy in (-16,16):
            cut_cylinder(yoke,(RAIL_X,yc+dy,z_centre),5.5,YOKE_THICK+2,'Z',
                         f'YOKE_M5_{idx}_{dy:+g}',moving)
        cut_box(yoke,(RAIL_X,yc,z_centre),(21.5,21.5,YOKE_THICK+2),
                f'YOKE_RAIL_PASSAGE_{idx}',moving)

    # Preserve the source motion hierarchy. Rails remain fixed; blocks/adapters/yoke follow lift.
    for obj in block_objects+adapters+[yoke]: parent_preserve_world(obj,lift)
    fixed['selected_rail_variant']=False; fixed['support_beam_or_mounting_subframe_defined']=False
    fixed['rail_length_mm']=RAIL_LEN; fixed['rail_z_bounds_mm']=[34.0,150.0]
    moving['stroke_mm']=STROKE; moving['plate_material_selected']=False
    moving['structural_or_safety_authorization']=False
    datums['status']='positioning datums only; no hardware'

    scene['mechanical_study']='Y100 Bosch R1622/R1605 size20 angle adapter concept V1'
    scene['engineering_status']='PARAMETRIC_PACKAGING_CONCEPT_NOT_STRUCTURALLY_SIZED'
    scene['source_scene_sha256']=source_sha
    scene.frame_set(1); bpy.context.view_layer.update()
    OUTPUT.parent.mkdir(parents=True,exist_ok=True); REPORT.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))

    rail_center_offset=H-RAIL_H2/2
    block_x=[face_x,face_x+H1]
    rail_x=[RAIL_X-RAIL_H2/2,RAIL_X+RAIL_H2/2]
    block_z=[BLOCK_Z0-B_MAX/2,BLOCK_Z0+B_MAX/2]
    raised_z=[BLOCK_Z0+STROKE-B_MAX/2,BLOCK_Z0+STROKE+B_MAX/2]
    flange_bounds=[round(min(outer_x,web_outer),5),round(max(outer_x,web_outer),5)]
    report={
      'schema_version':1,'study':'front_arm_v5_y100_bshp_angle_adapter_concept_v1',
      'status':'PARAMETRIC_90_DEGREE_ADAPTER_PACKAGING_CONCEPT_BUILT_NOT_STRUCTURALLY_SIZED',
      'source_scene':str(SOURCE.relative_to(ROOT)),'source_scene_sha256':source_sha,
      'output_scene':str(OUTPUT.relative_to(ROOT)),'removed_previous_proxy_objects':removed,
      'catalogue_datums':{
        'block_family':'R1622 SNS size20 generic family STEP, no full order code selected',
        'rail_family':'R1605 SNS size20 candidate, no exact variant selected',
        'A_width_mm':A,'B_nominal_mm':B,'B_upper_tolerance_mm':B_MAX,
        'H_overall_mm':H,'H1_block_body_height_mm':H1,
        'rail_A2_width_mm':RAIL_A2,'rail_H2_without_cover_mm':RAIL_H2,
        'rail_length_mm':RAIL_LEN,'T_hole_pitch_mm':T,'T1S_preferred_mm':T1S,
        'block_mounting_thread':'4 × M5, S2 catalogue designation',
        'block_mounting_hole_pitch_mm':[MOUNT_PITCH_Y,MOUNT_PITCH_Z],
        'STEP_body_extent_matches_catalogue_H1':True,
        'H_datum_reconciliation':'STEP Y extent 25.35 mm equals catalogue H1. H=30 mm is the complete block+rail system height; rail H2=20.55 mm (without cover) or 20.75 mm (with cover).'
      },
      'coordinate_transform':{
        'native_to_robot':'(Xr,Yr,Zr)=(-Yn,Xn,Zn)',
        'block_mount_face_normal_robot':'-X',
        'block_mount_face_plane_robot':'YZ',
        'rail_axis_robot':'Z',
        'rail_centre_to_block_mount_face_mm':round(rail_center_offset,5),
        'block_mount_face_world_x_mm':round(face_x,5),
        'rail_centre_world_x_mm':RAIL_X,
        'block_body_world_x_bounds_mm':[round(x,5) for x in block_x],
        'rail_world_x_bounds_mm':[round(x,5) for x in rail_x],
        'block_body_z_bounds_at_stow_mm':[round(x,5) for x in block_z],
        'block_body_z_bounds_at_full_lift_mm':[round(x,5) for x in raised_z]
      },
      'adapter_geometry':{
        'type':'two separate 90-degree L-angle adapter concepts; flanges extend inboard (+X), one per runner block',
        'vertical_web_dimensions_mm':[WEB_THICK,WEB_WIDTH,WEB_HEIGHT],
        'vertical_web_hole_diameter_mm':MOUNT_HOLE_DIA,
        'M5_clearance_hole_pitch_mm':[MOUNT_PITCH_Y,MOUNT_PITCH_Z],
        'horizontal_flange_dimensions_mm':[FLANGE_LENGTH,WEB_WIDTH,FLANGE_THICK],
        'horizontal_flange_world_x_bounds_mm':flange_bounds,
        'flange_rail_passage_window_mm':[21.5,21.5],
        'flange_yoke_contact_plane_z_mm':z_bottom,
        'yoke_dimensions_mm':[round(outer_x-web_outer,5),round(y_max-y_min,5),YOKE_THICK],
        'yoke_world_bounds_mm':{'X':[round(outer_x,5),round(web_outer,5)],'Y':[round(y_min,5),round(y_max,5)],'Z':[round(z_bottom,5),round(z_bottom+YOKE_THICK,5)]},
        'yoke_M5_clearance_holes':'4 × Ø5.5 mm; axes aligned to two holes per adapter foot; no fasteners selected',
        'adapter_face_edge_margins_mm':{
          'Y':round((WEB_WIDTH-MOUNT_PITCH_Y)/2-MOUNT_HOLE_DIA/2,5),
          'Z':round((WEB_HEIGHT-MOUNT_PITCH_Z)/2-MOUNT_HOLE_DIA/2,5)
        },
        'rail_pair_spacing_mm':100.0,'rail_centres_world_y_mm':Y_CENTRES,
        'yoke_outer_y_envelope_within_nominal_bounds':y_min>=Y_ENVELOPE[0] and y_max<=Y_ENVELOPE[1],
        'Y_envelope_reserve_mm':round(y_min-Y_ENVELOPE[0],5),
        'adapter_to_crossmember_nominal_gap_mm':round((-148.0)-(Y_CENTRES[0]+WEB_WIDTH/2),5),
        'crossmember_relief_dimensions_mm':None
      },
      'motion_and_collision':{
        'block_adapter_and_yoke_follow_existing_lift_controller':True,
        'nominal_lift_stroke_mm':STROKE,
        'rail_block_relative_alignment_is_catalogue_datum_based':True,
        'full_412_state_collision_validation_completed':False,
        'continuous_swept_collision_validation_completed':False,
        'physical_chassis_support_for_116mm_rails_verified':False
      },
      'gates':{
        'family_step_topology_extracted':True,'catalogue_H1_H_H2_reconciled':True,
        'exact_block_order_code_selected':False,'exact_rail_order_code_selected':False,
        'BRep_kernel_validation':False,'adapter_fastener_specification':False,
        'adapter_material_and_thickness_sizing':False,'yoke_strength_and_joint_sizing':False,
        'rail_support_subframe_designed':False,'service_lock_and_fall_protection_designed':False,
        'vehicle_lift_authorized':False
      },
      'limitations':[
        'Generic block body is shown as a wire envelope; the family STEP is not imported as a validated B-Rep solid.',
        'The rail is a rectangular size envelope, not the exact raceway/rail STEP geometry.',
        'Six-millimetre adapter legs and eight-millimetre yoke thickness are provisional packaging values, not strength-sized.',
        'M5 and M6 fastener lengths, grades, engagement, torque, preload, washers and locking method are not selected.',
        'No full motion collision validation, FEA, mounting support design, physical metrology or safety validation was completed.'
      ]
    }
    REPORT.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'output_scene':str(OUTPUT),'report':str(REPORT),
      'face_x_mm':round(face_x,5),'rail_center_offset_mm':round(rail_center_offset,5),
      'adapter_web_mm':report['adapter_geometry']['vertical_web_dimensions_mm'],
      'yoke_bounds':report['adapter_geometry']['yoke_world_bounds_mm'],
      'yoke_y_envelope_ok':report['adapter_geometry']['yoke_outer_y_envelope_within_nominal_bounds']},indent=2))

if __name__=='__main__': main()
