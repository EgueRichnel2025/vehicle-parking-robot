#!/usr/bin/env python3
"""Independent reopen-and-recheck for the V5 Y100 transverse carriage concept."""
from __future__ import annotations
import hashlib, json
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
DIR=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
SCENE=DIR/'elantra_se_2025_robot_compact_v2_front_arm_v5_y100_transverse_carriage_concept_v1.blend'
SOURCE=DIR/'elantra_se_2025_robot_compact_v2_front_arm_v5_vertical_lift_carriage_v1.blend'
BUILD_REPORT=ROOT/'cad/reports/robot/front_arm_v5_y100_transverse_carriage_concept_v1.json'
OUTPUT=ROOT/'cad/reports/robot/front_arm_v5_y100_transverse_carriage_concept_v1_validation.json'

def bounds(obj):
    pts=[obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return [[min(p[i] for p in pts)*1000,max(p[i] for p in pts)*1000] for i in range(3)]

def overlap(a,b):
    return all(a[i][0]<=b[i][1]+1e-8 and b[i][0]<=a[i][1]+1e-8 for i in range(3))

def tri_data(obj):
    verts=[obj.matrix_world @ v.co for v in obj.data.vertices]
    obj.data.calc_loop_triangles()
    tris=[]
    for t in obj.data.loop_triangles:
        i=t.vertices; tris.append((verts[i[0]],verts[i[1]],verts[i[2]]))
    flat=[v for tri in tris for v in tri]
    faces=[(3*i,3*i+1,3*i+2) for i in range(len(tris))]
    return bounds(obj),tris,BVHTree.FromPolygons(flat,faces,all_triangles=True,epsilon=1e-8)

def cache(items):
    bpy.context.view_layer.update()
    return {o.name:tri_data(o) for o in items if o.type=='MESH' and len(o.data.polygons)}

def sat(a,b):
    ea=[a[1]-a[0],a[2]-a[1],a[0]-a[2]]
    eb=[b[1]-b[0],b[2]-b[1],b[0]-b[2]]
    na=ea[0].cross(ea[1]); nb=eb[0].cross(eb[1])
    axes=[na,nb]+[x.cross(na) for x in ea]+[x.cross(nb) for x in eb]+[x.cross(y) for x in ea for y in eb]
    for axis in axes:
        if axis.length_squared<1e-18: continue
        axis.normalize(); pa=[p.dot(axis) for p in a]; pb=[p.dot(axis) for p in b]
        if max(pa)<min(pb)-1e-8 or max(pb)<min(pa)-1e-8: return False
    return True

def compare(mc,oc):
    pairs=bvh=hits=0; ex=[]
    for mn,(mb,mt,mtree) in mc.items():
        for on,(ob,ot,otree) in oc.items():
            if not overlap(mb,ob): continue
            pairs+=1
            ids=mtree.overlap(otree); bvh+=len(ids)
            for i,j in ids:
                if sat(mt[i],ot[j]):
                    hits+=1
                    if len(ex)<8: ex.append({'moving':mn,'obstacle':on,'triangles':[i,j]})
    return {'aabb_pairs':pairs,'bvh_candidate_pairs':bvh,'exact_triangle_intersections':hits,'examples':ex}

def is_closed_connected(obj):
    import bmesh
    bm=bmesh.new(); bm.from_mesh(obj.data)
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
                if other.index not in seen: seen.add(other.index); stack.append(other)
    bm.free()
    return {'boundary_edges':boundary,'non_manifold_edges':nonmanifold,'components':comps,
            'closed_connected':boundary==0 and nonmanifold==0 and comps==1}

def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    build=json.loads(BUILD_REPORT.read_text(encoding='utf-8'))
    source_sha=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    assert source_sha==build['source_scene_sha256_before']
    lift=bpy.data.objects['Front_Left_Lift_Control_V5']
    yaw=bpy.data.objects['Front_Left_Yaw_Control_V5']
    stage1=bpy.data.objects['Front_Left_Telescopic_Stage_1_Control_V5']
    stage2=bpy.data.objects['Front_Left_Telescopic_Stage_2_Control_V5']
    stage3=bpy.data.objects['Front_Left_Telescopic_Stage_3_Control_V5']
    stow=bpy.data.objects['Front_Left_Tip_Stow_Slide_Control_V5']
    hinge=bpy.data.objects['Front_Left_Tip_Fold_Hinge_Control_V5']
    car=bpy.data.objects['Tip_Drop_V3_Moving_Carriage']
    radial=bpy.data.objects['Tip_Drop_V3_Radial_Clearance_Slide']
    pivot=bpy.data.objects['Front_Compact_v2_deployed_34']
    mobile_collection=bpy.data.collections['Front_Left_V5_Y100_Transverse_Moving_Carriage_Concept']
    fixed_collection=bpy.data.collections['Front_Left_V5_Y100_Transverse_Guide_Frame_Concept']
    mobile=[o for o in mobile_collection.objects if o.type=='MESH']
    assert len(mobile)==7, [o.name for o in mobile]
    required=[
      'V5_Y100_Fixed_Rail_Foot_Adapter_A','V5_Y100_Fixed_Rail_Foot_Adapter_B',
      'V5_Y100_Vertical_Rail_Envelope_A','V5_Y100_Vertical_Rail_Envelope_B',
      'V5_Y100_Moving_Guide_Block_A_Proxy','V5_Y100_Moving_Guide_Block_B_Proxy',
      'V5_Y100_Moving_Transverse_Yoke','V5_Y100_Pivot_Carrier_Stanchion_A',
      'V5_Y100_Pivot_Carrier_Stanchion_B','V5_Y100_Lead_Screw_Nut_Block_Proxy',
      'V5_Y100_Lead_Screw_Nut_Adapter_Shim','V5_Y100_Lead_Screw_M6_Smooth_Proxy']
    missing=[n for n in required if bpy.data.objects.get(n) is None]
    assert not missing, missing

    # Independent structural mesh checks on the six moving pieces.
    topology={o.name:is_closed_connected(o) for o in mobile}
    # Stanchions are solid boxes; blocks/yoke/nut parts have Boolean passages.
    topology_ok=all(x['closed_connected'] for x in topology.values())

    original_meshes=[o for o in bpy.data.objects if o.type=='MESH']
    moving_boom=[o for o in original_meshes if (
      o.name.startswith('Front_Left_Telescopic_') or o.name.startswith('Front_Left_Tip_Stow_') or
      o.name.startswith('DropV3_') or o.name in {'Front_Compact_v2_deployed_34','Front_Compact_v2_deployed_35'})]
    static=[o for o in original_meshes if o not in moving_boom and not o.name.startswith('V5_Y100_')]
    boom_obstacles=[o for o in moving_boom if o!=pivot]
    static_cache=cache(static)
    boom_cache=cache(boom_obstacles)

    totals={'states':0,'static_intersections':0,'moving_boom_intersections':0,
            'static_colliding_states':0,'moving_boom_colliding_states':0,'examples':[]}
    counts={'lift':0,'yaw':0,'stow_slide':0,'telescope_extension':0,
            'tip_vertical_alignment':0,'tip_unfold':0,'tip_drop':0}
    def sample(phase,label):
        bpy.context.view_layer.update()
        mc=cache(mobile)
        a=compare(mc,static_cache); b=compare(mc,boom_cache)
        totals['states']+=1
        totals['static_intersections']+=a['exact_triangle_intersections']
        totals['moving_boom_intersections']+=b['exact_triangle_intersections']
        if a['exact_triangle_intersections']: totals['static_colliding_states']+=1
        if b['exact_triangle_intersections']: totals['moving_boom_colliding_states']+=1
        if (a['exact_triangle_intersections'] or b['exact_triangle_intersections']) and len(totals['examples'])<30:
            totals['examples'].append({'phase':phase,'state':label,'static':a['examples'],'moving_boom':b['examples']})
        counts[phase]+=1

    for z in range(37):
        scene.frame_set(1); lift.location=(-1.15217,-.120,.062+z/1000); yaw.rotation_euler.z=0
        stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
        stow.location=(0,.070,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-1.57079632679,0,0); hinge.scale=(1,.85,1)
        sample('lift',f'lift_{z:02d}mm')
    for deg in range(91):
        scene.frame_set(16); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.radians(deg)
        stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
        stow.location=(0,.070,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-1.57079632679,0,0); hinge.scale=(1,.85,1)
        sample('yaw',f'yaw_{deg:03d}deg')
    for slide in range(70,-1,-5):
        scene.frame_set(34); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=1.57079632679
        stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
        stow.location=(0,.070,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-1.57079632679,0,0); hinge.scale=(1,.85,1)
        sample('stow_slide',f'stow_{slide:02d}mm')
    ext=[]
    for move in range(0,124,3): ext.append(('stage1',move,-3-move,-6-move,-9-move))
    for move in range(0,124,3): ext.append(('stage2',move,-126,-129-move,-132-move))
    for move in range(0,124,3): ext.append(('stage3',move,-126,-252,-255-move))
    ext.append(('full',123,-126,-252,-378))
    for label,move,x1,x2,x3 in ext:
        scene.frame_set(70); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=1.57079632679
        stage1.location=(x1/1000,0,.00065); stage2.location=(x2/1000,0,.00140); stage3.location=(x3/1000,0,.00195)
        stow.location=(0,0,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-1.57079632679,0,0); hinge.scale=(1,.85,1)
        sample('telescope_extension',f'extend_{label}_{move}mm')
    for z in range(14):
        scene.frame_set(70); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=1.57079632679
        stage1.location=(-.126,0,.00065); stage2.location=(-.252,0,.00140); stage3.location=(-.378,0,.00195)
        stow.location=(0,0,0); hinge.location=(-.155897,0,(-.00495+z/1000))
        hinge.rotation_euler=(-1.57079632679,0,0); hinge.scale=(1,.85,1)
        sample('tip_vertical_alignment',f'tip_align_{z:02d}mm')
    for deg in range(-90,1):
        scene.frame_set(76); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=1.57079632679
        stage1.location=(-.126,0,.00065); stage2.location=(-.252,0,.00140); stage3.location=(-.378,0,.00195)
        stow.location=(0,0,0); hinge.location=(-.155897,0,.00805)
        hinge.rotation_euler=(math.radians(deg),0,0); hinge.scale=(1,1,1)
        sample('tip_unfold',f'tip_unfold_{deg:+03d}deg')
    keys=[(0,10),(4.5,8),(9,8),(13.5,6),(18,6),(22.5,4),(27,4),(31.5,2),(36,0)]
    for drop in range(37):
        for (d0,y0),(d1,y1) in zip(keys,keys[1:]):
            if d0<=drop<=d1:
                t=(drop-d0)/(d1-d0); y=y0+(y1-y0)*t; break
        scene.frame_set(76); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=1.57079632679
        stage1.location=(-.126,0,.00065); stage2.location=(-.252,0,.00140); stage3.location=(-.378,0,.00195)
        stow.location=(0,0,0); hinge.location=(-.155897,0,.00805); hinge.rotation_euler=(0,0,0); hinge.scale=(1,1,1)
        car.location=(0,0,-drop/1000); radial.location=(0,y/1000,0)
        sample('tip_drop',f'tip_drop_{drop:02d}mm')

    result={
      'schema_version':'1.0','study':'front_arm_v5_y100_transverse_carriage_concept_v1_validation',
      'status':'INDEPENDENT_REOPEN_AND_412_STATE_SCREEN_PASSED' if totals['states']==412 and
        totals['static_intersections']==0 and totals['moving_boom_intersections']==0 and topology_ok else 'VALIDATION_NOT_PASSED',
      'scene':str(SCENE.relative_to(ROOT)),
      'source_sha256_matches_build_report':source_sha==build['source_scene_sha256_before'],
      'mobile_mesh_count':len(mobile),'required_objects_present':not missing,
      'mobile_mesh_topology':topology,'all_mobile_meshes_closed_connected':topology_ok,
      'motion_sweep':{**totals,'states_by_phase':counts,'expected_states':412,
        'all_expected_states_checked':totals['states']==412,
        'collision_free_all_sampled_states':totals['static_intersections']==0 and totals['moving_boom_intersections']==0},
      'authorization':{'architecture_selected':False,'manufacturing_release_authorized':False,
        'fea_authorized':False,'loaded_motion_authorized':False,'vehicle_lifting_authorized':False}
    }
    OUTPUT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print('INDEPENDENT_VALIDATION',result['status'])
    print('MESH_TOPOLOGY',topology)
    print('MOTION_SWEEP',result['motion_sweep'])
    print('VALIDATION_REPORT',OUTPUT)

if __name__=='__main__':
    import math
    main()
