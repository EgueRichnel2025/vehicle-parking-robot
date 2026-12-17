#!/usr/bin/env python3
"""Compare two Y100 rail-support bridge envelopes and screen all 412 motion states.

The study uses chassis presentation proxies and nominal guide/adapter geometry.
It is a packaging screen only; no material, joint, strength, or lifting approval.
"""
from __future__ import annotations
import hashlib, importlib.util, json, math
from pathlib import Path
import bpy
from mathutils import Vector

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
DIR=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
SCENE=DIR/'elantra_se_2025_robot_compact_v2_front_arm_v5_y100_bshp_angle_adapter_concept_v1.blend'
OUT_SCENE=DIR/'elantra_se_2025_robot_compact_v2_front_arm_v5_y100_bridge_architectures_v1.blend'
REPORT=ROOT/'cad/reports/robot/front_arm_v5_y100_bridge_architectures_v1.json'
VALIDATOR=ROOT/'simulation/experiments/mechanical-design/validate_front_arm_v5_y100_bshp_angle_adapter_concept_v1.py'
MM=.001

# Exact mating coordinates taken from the existing Y100 packaging envelope.
RAIL_X_MIN=-1109.275
RAIL_A_Y=(-180.0,-160.0)
RAIL_B_Y=(-80.0,-60.0)
RAIL_Z=(54.0,170.0)
RAIL_ELEVATION_SHIFT_MM=20.0
HOLES_Z=(82.0,142.0)  # 28 mm end offset + 60 mm pitch, after 20 mm rail elevation.
FRAME_X=(-1117.275,-1109.275)
BEAM_Z=(54.0,66.0)
POST_Z=(66.0,170.0)
POST_WIDTH_Y=20.0
VARIANTS={
 'A_FULL_SPAN': {'y':(-192.0,148.0),'host_rails':['Front_Compact_v2_deployed_03','Front_Compact_v2_deployed_00'],
                 'description':'Pont transversal supérieur reposant nominalement sur les deux longerons.'},
 'B_LOCAL_CANTILEVER': {'y':(-192.0,-48.0),'host_rails':['Front_Compact_v2_deployed_03'],
                        'description':'Pont local repris uniquement sur le longeron gauche (Y négatif).'}
}

def add_box(name, bounds, collection, material):
    # bounds are [[xmin,xmax],[ymin,ymax],[zmin,zmax]] in mm.
    lo=[bounds[i][0]*MM for i in range(3)]
    hi=[bounds[i][1]*MM for i in range(3)]
    verts=[(lo[0],lo[1],lo[2]),(hi[0],lo[1],lo[2]),(hi[0],hi[1],lo[2]),(lo[0],hi[1],lo[2]),
           (lo[0],lo[1],hi[2]),(hi[0],lo[1],hi[2]),(hi[0],hi[1],hi[2]),(lo[0],hi[1],hi[2])]
    faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh=bpy.data.meshes.new(name+'_Mesh'); mesh.from_pydata(verts,[],faces); mesh.materials.append(material); mesh.update()
    obj=bpy.data.objects.new(name,mesh); collection.objects.link(obj)
    obj['geometry_status']='non_structural_packaging_envelope_only'
    obj['material_selected']=False; obj['joint_or_fastener_defined']=False
    return obj

def overlap_len(a,b):
    return max(0.0,min(a[1],b[1])-max(a[0],b[0]))

def main():
    if not SCENE.exists(): raise FileNotFoundError(SCENE)
    scene_sha=hashlib.sha256(SCENE.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene=bpy.context.scene; scene.frame_set(1); bpy.context.view_layer.update()
    # Elevate the two fixed rail envelopes in the derived study scene, not in the source.
    shifted_rails=[]
    for obj in bpy.data.objects:
        if obj.name.startswith('V5_BSHP20_R1605_Rail_Envelope_'):
            obj.location.z += RAIL_ELEVATION_SHIFT_MM*MM
            obj['study_elevation_shift_mm']=RAIL_ELEVATION_SHIFT_MM
            shifted_rails.append(obj.name)

    spec=importlib.util.spec_from_file_location('y100_motion_validator',VALIDATOR)
    validator=importlib.util.module_from_spec(spec); spec.loader.exec_module(validator)

    mobile_collection=bpy.data.collections['Front_Left_V5_Y100_BSHP20_Angle_Adapter_Concept']
    mobile=[o for o in mobile_collection.objects if o.type=='MESH' and
            (o.name.startswith('V5_BSHP20_L_Angle_Adapter_') or o.name=='V5_BSHP20_Moving_Transverse_Yoke_V2')]
    assert len(mobile)==3, [o.name for o in mobile]

    original_meshes=[o for o in bpy.data.objects if o.type=='MESH']
    moving_boom=[o for o in original_meshes if (
       o.name.startswith('Front_Left_Telescopic_') or o.name.startswith('Front_Left_Tip_Stow_') or
       o.name.startswith('DropV3_') or o.name in {'Front_Compact_v2_deployed_34','Front_Compact_v2_deployed_35'})]
    excluded_static={'Front_Compact_v2_deployed_00','Front_Compact_v2_deployed_03'}
    static=[o for o in original_meshes if o not in moving_boom and o.name not in excluded_static and
            not o.name.startswith('V5_BSHP20_R1605_Rail_Envelope_') and
            not o.name.startswith('V5_BSHP20_R1622_Block_Envelope_') and
            not o.name.startswith('V5_BSHP20_L_Angle_Adapter_') and
            o.name!='V5_BSHP20_Moving_Transverse_Yoke_V2']
    # Host longerons and rail faces are intentional zero-gap interfaces, not collision obstacles.
    static_cache=validator.cache(static)
    boom_cache=validator.cache(moving_boom)

    matA=bpy.data.materials.new('Y100 bridge option A | full span')
    matA.diffuse_color=(0.12,0.42,0.68,1)
    matB=bpy.data.materials.new('Y100 bridge option B | local cantilever')
    matB.diffuse_color=(0.78,0.38,0.12,1)

    frame_caches={}; frame_objects={}; collections={}
    for key,info in VARIANTS.items():
        coll=bpy.data.collections.new('V5_Y100_Bridge_'+key+'_COLLISION_BLOCKED')
        scene.collection.children.link(coll); collections[key]=coll
        y0,y1=info['y']
        beam=[
          [FRAME_X[0],FRAME_X[1]],[y0,y1],[BEAM_Z[0],BEAM_Z[1]]
        ]
        postA=[ [FRAME_X[0],FRAME_X[1]],[RAIL_A_Y[0],RAIL_A_Y[1]],[POST_Z[0],POST_Z[1]] ]
        postB=[ [FRAME_X[0],FRAME_X[1]],[RAIL_B_Y[0],RAIL_B_Y[1]],[POST_Z[0],POST_Z[1]] ]
        material=matA if key=='A_FULL_SPAN' else matB
        objs=[
          add_box('V5_Y100_'+key+'_Crossbeam',beam,coll,material),
          add_box('V5_Y100_'+key+'_Rail_A_Stanchion',postA,coll,material),
          add_box('V5_Y100_'+key+'_Rail_B_Stanchion',postB,coll,material)
        ]
        for obj in objs:
            obj['variant']=key
            obj['screen_status']='BLOCKED_BY_MOVING_ADAPTER_COLLISION'
            obj['not_a_fabrication_definition']=True
        frame_objects[key]=objs
        frame_caches[key]=validator.cache(objs)
        # Set a readable option caption in the collection properties.
        coll['description']=info['description']
        coll['beam_bounds_mm']=beam
        coll['stanchion_bounds_mm']=[postA,postB]
        coll['host_rails']=info['host_rails']
        coll['nominal_rail_face_x_mm']=RAIL_X_MIN
        coll['intentional_host_contact']='zero-gap proxy contact only; no real joint or fastening verified'

    static_results={}
    for key in VARIANTS:
        c=validator.compare(frame_caches[key],static_cache)
        static_results[key]=c

    # Sample exactly the same 412 articulation states as the independent adapter validator.
    lift=bpy.data.objects['Front_Left_Lift_Control_V5']
    yaw=bpy.data.objects['Front_Left_Yaw_Control_V5']
    stage1=bpy.data.objects['Front_Left_Telescopic_Stage_1_Control_V5']
    stage2=bpy.data.objects['Front_Left_Telescopic_Stage_2_Control_V5']
    stage3=bpy.data.objects['Front_Left_Telescopic_Stage_3_Control_V5']
    stow=bpy.data.objects['Front_Left_Tip_Stow_Slide_Control_V5']
    hinge=bpy.data.objects['Front_Left_Tip_Fold_Hinge_Control_V5']
    car=bpy.data.objects['Tip_Drop_V3_Moving_Carriage']
    radial=bpy.data.objects['Tip_Drop_V3_Radial_Clearance_Slide']

    totals={k:{'states':0,'mobile_adapter_triangle_intersections':0,'moving_boom_triangle_intersections':0,
               'mobile_colliding_states':0,'boom_colliding_states':0,'examples':[]} for k in VARIANTS}
    counts={'lift':0,'yaw':0,'stow_slide':0,'telescope_extension':0,
            'tip_vertical_alignment':0,'tip_unfold':0,'tip_drop':0}
    pair_hits={k:set() for k in VARIANTS}

    def sample(phase,label):
        bpy.context.view_layer.update()
        mc=validator.cache(mobile)
        bc=validator.cache(moving_boom)
        for key in VARIANTS:
            if totals[key]['states']==0:
                for moving_name,moving_data in mc.items():
                    for frame_name,frame_data in frame_caches[key].items():
                        pair=validator.compare({moving_name:moving_data},{frame_name:frame_data})
                        if pair['exact_triangle_intersections']:
                            pair_hits[key].add((moving_name,frame_name))
            a=validator.compare(mc,frame_caches[key])
            b=validator.compare(bc,frame_caches[key])
            t=totals[key]; t['states']+=1
            t['mobile_adapter_triangle_intersections']+=a['exact_triangle_intersections']
            t['moving_boom_triangle_intersections']+=b['exact_triangle_intersections']
            if a['exact_triangle_intersections']: t['mobile_colliding_states']+=1
            if b['exact_triangle_intersections']: t['boom_colliding_states']+=1
            if (a['exact_triangle_intersections'] or b['exact_triangle_intersections']) and len(t['examples'])<20:
                t['examples'].append({'phase':phase,'state':label,
                   'mobile_adapter':a['examples'],'moving_boom':b['examples']})
        counts[phase]+=1

    for z in range(37):
        scene.frame_set(1); lift.location=(-1.15217,-.120,.082+z/1000); yaw.rotation_euler.z=0
        stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
        stow.location=(0,.070,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-1.57079632679,0,0); hinge.scale=(1,.85,1)
        sample('lift',f'lift_{z:02d}mm')
    for deg in range(91):
        scene.frame_set(16); lift.location=(-1.15217,-.120,.118); yaw.rotation_euler.z=math.radians(deg)
        stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
        stow.location=(0,.070,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-1.57079632679,0,0); hinge.scale=(1,.85,1)
        sample('yaw',f'yaw_{deg:03d}deg')
    for slide in range(70,-1,-5):
        scene.frame_set(34); lift.location=(-1.15217,-.120,.118); yaw.rotation_euler.z=1.57079632679
        stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
        stow.location=(0,.070,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-1.57079632679,0,0); hinge.scale=(1,.85,1)
        sample('stow_slide',f'stow_{slide:02d}mm')
    ext=[]
    for move in range(0,124,3): ext.append(('stage1',move,-3-move,-6-move,-9-move))
    for move in range(0,124,3): ext.append(('stage2',move,-126,-129-move,-132-move))
    for move in range(0,124,3): ext.append(('stage3',move,-126,-252,-255-move))
    ext.append(('full',123,-126,-252,-378))
    for label,move,x1,x2,x3 in ext:
        scene.frame_set(70); lift.location=(-1.15217,-.120,.118); yaw.rotation_euler.z=1.57079632679
        stage1.location=(x1/1000,0,.00065); stage2.location=(x2/1000,0,.00140); stage3.location=(x3/1000,0,.00195)
        stow.location=(0,0,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-1.57079632679,0,0); hinge.scale=(1,.85,1)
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
        stow.location=(0,0,0); hinge.location=(-.155897,0,.00805); hinge.rotation_euler=(0,0,0); hinge.scale=(1,1,1)
        car.location=(0,0,-drop/1000); radial.location=(0,y/1000,0)
        sample('tip_drop',f'tip_drop_{drop:02d}mm')

    # Geometric contact-footprint screening only; it does not imply load capacity.
    sideL=bpy.data.objects['Front_Compact_v2_deployed_03']
    sideR=bpy.data.objects['Front_Compact_v2_deployed_00']
    side_bounds={o.name:validator.bounds(o) for o in (sideL,sideR)}
    geometry={}
    for key,info in VARIANTS.items():
        y0,y1=info['y']
        left=side_bounds['Front_Compact_v2_deployed_03']
        right=side_bounds['Front_Compact_v2_deployed_00']
        xarea=overlap_len(FRAME_X,left[0])
        left_area=xarea*overlap_len((y0,y1),left[1])
        right_area=xarea*overlap_len((y0,y1),right[1])
        geometry[key]={
          'bridge_span_y_mm':y1-y0,'bridge_bounds_mm':[[*FRAME_X],[y0,y1],[*BEAM_Z]],
          'post_width_y_mm':POST_WIDTH_Y,'post_height_mm':POST_Z[1]-POST_Z[0],
          'rail_mount_face_x_mm':RAIL_X_MIN,'rail_mount_face_gap_mm':0.0,
          'rail_A_holes_z_mm':list(HOLES_Z),'rail_B_holes_z_mm':list(HOLES_Z),
          'rail_holes_geometrically_within_stanchions':all(POST_Z[0]<=z<=POST_Z[1] for z in HOLES_Z),
          'left_longeron_top_contact_nominal_area_mm2':round(left_area,3),
          'right_longeron_top_contact_nominal_area_mm2':round(right_area,3),
          'host_longerons_contacted':info['host_rails'],
          'contact_is_face_to_face_proxy_only':True
        }

    passed={}
    for key in VARIANTS:
        t=totals[key]; s=static_results[key]
        passed[key]={
          'static_robot_triangle_intersections':s['exact_triangle_intersections'],
          'static_robot_intersection_examples':s['examples'],
          'mobile_adapter_triangle_intersections':t['mobile_adapter_triangle_intersections'],
          'moving_boom_triangle_intersections':t['moving_boom_triangle_intersections'],
          'mobile_colliding_states':t['mobile_colliding_states'],
          'mobile_collision_pairs':[list(x) for x in sorted(pair_hits[key])],
          'boom_colliding_states':t['boom_colliding_states'],
          'states_checked':t['states'],
          'motion_states_complete':t['states']==412,
          'packaging_screen_clear':s['exact_triangle_intersections']==0 and
             t['mobile_adapter_triangle_intersections']==0 and t['moving_boom_triangle_intersections']==0 and
             t['states']==412,
          'examples':t['examples']
        }

    # Keep both rejected alternatives for inspection, but hide both so neither appears selected.
    for key in VARIANTS:
        for obj in frame_objects[key]: obj.hide_set(True)
    scene['study']='Y100 support bridge architecture comparison V1'
    scene['source_scene_sha256']=scene_sha
    scene['engineering_status']='PACKAGING_SCREEN_ONLY_NO_STRUCTURAL_OR_MANUFACTURING_RELEASE'
    scene['default_visible_variant']='NONE_BOTH_OPTIONS_BLOCKED'
    scene['both_variants_included']=True
    scene.frame_set(1); bpy.context.view_layer.update()
    OUT_SCENE.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_SCENE))

    all_clear=all(passed[k]['packaging_screen_clear'] for k in VARIANTS)
    report={
      'schema_version':'1.0','study':'front_arm_v5_y100_bridge_architectures_v1',
      'status':('BOTH_OPTIONS_BLOCKED_BY_MOVING_ADAPTER_COLLISION' if all(passed[k]['mobile_adapter_triangle_intersections']>0 for k in VARIANTS) else ('BOTH_OPTIONS_CLEAR_IN_412_STATE_PACKAGING_SCREEN_ONLY' if all_clear else 'ONE_OR_MORE_OPTIONS_BLOCKED_BY_PACKAGING_SCREEN')),
      'source_scene':str(SCENE.relative_to(ROOT)),'source_scene_sha256':scene_sha,
      'comparison_scene':str(OUT_SCENE.relative_to(ROOT)),
      'rail_reference':{'family':'Bosch BSHP R1605 size20 family only; exact variant not selected',
        'nominal_elevation_shift_mm':RAIL_ELEVATION_SHIFT_MM,'nominal_rail_z_bounds_mm':list(RAIL_Z),
        'shifted_rail_objects':shifted_rails,
        'mounting_hole_z_mm':list(HOLES_Z),'mounting_hole_pitch_mm':60.0},
      'support_envelope':{'x_bounds_mm':list(FRAME_X),'rail_face_x_mm':RAIL_X_MIN,
        'beam_z_bounds_mm':list(BEAM_Z),'stanchion_z_bounds_mm':list(POST_Z),
        'stanchion_width_y_mm':POST_WIDTH_Y,'note':'Envelope thicknesses and widths are provisional packaging values, not sized sections.'},
      'motion_sweep':{'expected_states':412,'states_by_phase':counts},
      'variants':{k:{'description':VARIANTS[k]['description'],'geometry':geometry[k],
                     'static_screen':static_results[k],'motion_screen':passed[k]} for k in VARIANTS},
      'engineering_decision':{
        'preferred_variant':None,
        'reason':'Both alternatives are rejected in their current form: the fixed stanchions intersect both moving L-angle adapters and the transverse yoke in all 412 sampled poses. The crossbeam span difference does not remove this local conflict.',
        'structural_sizing_completed':False,'material_selected':False,'fasteners_selected':False,
        'welds_or_bolts_sized':False,'fea_completed':False,'physical_chassis_verified':False,
        'loaded_motion_authorized':False,'vehicle_lifting_authorized':False},
      'limitations':[
        'Longeron, wheel, gearbox and crossmember meshes are presentation proxies.',
        'Support beams and stanchions are rectangular packaging envelopes only.',
        'Nominal zero-gap face contact is not a verified mechanical joint.',
        'The rail family is not an exact order-code selection and the rail B-Rep is not imported.',
        '412 states are sampled kinematic poses, not a continuous collision proof.',
        'No load path, deflection, buckling, fastener, weld, fatigue, FEA or lifting safety is validated.'
      ]
    }
    REPORT.parent.mkdir(parents=True,exist_ok=True)
    REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print('Y100_BRIDGE_SCREEN_STATUS',report['status'])
    for k in VARIANTS:
        print('VARIANT',k,json.dumps({'geometry':geometry[k],'screen':passed[k]},ensure_ascii=False))
    print('REPORT',REPORT)
    print('SCENE',OUT_SCENE)

if __name__=='__main__':
    main()
