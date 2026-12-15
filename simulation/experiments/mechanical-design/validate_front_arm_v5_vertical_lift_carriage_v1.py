#!/usr/bin/env python3
"""Independently re-open and verify the V5 36 mm lift-carriage concept.

Run with Blender in background mode. Mesh-shell contact is checked with BVH/SAT;
closed-solid Boolean volumes are used only where both parts are closed solids.
"""
from __future__ import annotations
import hashlib, json
from pathlib import Path
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
DIR=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
SCENE=DIR/'elantra_se_2025_robot_compact_v2_front_arm_v5_vertical_lift_carriage_v1.blend'
SOURCE=DIR/'elantra_se_2025_robot_compact_v2_front_arm_deployment_sequence_v5.blend'
BUILD_REPORT=ROOT/'cad/reports/robot/front_arm_v5_vertical_lift_carriage_v1.json'
FULL_REPORT=ROOT/'cad/reports/robot/front_arm_v5_vertical_lift_carriage_v1_full_validation.json'
OUT=ROOT/'cad/reports/robot/front_arm_v5_vertical_lift_carriage_v1_validation.json'
MM=.001


def bounds_world_mm(obj):
    pts=[obj.matrix_world@v.co for v in obj.data.vertices]
    return [[min(p[i] for p in pts)*1000,max(p[i] for p in pts)*1000] for i in range(3)]


def topology(obj):
    bm=bmesh.new();bm.from_mesh(obj.data)
    boundary=sum(1 for e in bm.edges if len(e.link_faces)==1)
    nonman=sum(1 for e in bm.edges if not e.is_manifold)
    loose=sum(1 for e in bm.edges if not e.link_faces)
    seen=set();components=0
    for v in bm.verts:
        if v.index in seen:continue
        components+=1;seen.add(v.index);stack=[v]
        while stack:
            q=stack.pop()
            for e in q.link_edges:
                w=e.other_vert(q)
                if w.index not in seen:seen.add(w.index);stack.append(w)
    world_scale=abs(obj.matrix_world.to_3x3().determinant())
    volume=abs(bm.calc_volume(signed=True))*world_scale*1e9
    result={'vertices':len(bm.verts),'faces':len(bm.faces),'boundary_edges':boundary,
      'non_manifold_edges':nonman,'loose_edges':loose,'components':components,
      'world_volume_mm3':volume,'closed_manifold':boundary==0 and nonman==0 and loose==0,
      'positive_volume':volume>1e-6}
    bm.free();return result


def world_copy(obj,name):
    mesh=obj.data.copy();mesh.transform(obj.matrix_world)
    copy=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(copy)
    return copy


def exact_intersection_volume_mm3(a,b):
    left=world_copy(a,'_INDEPENDENT_BOOL_LEFT');right=world_copy(b,'_INDEPENDENT_BOOL_RIGHT')
    mod=left.modifiers.new('_INDEPENDENT_EXACT_INTERSECTION','BOOLEAN')
    mod.operation='INTERSECT';mod.solver='EXACT';mod.object=right
    bpy.ops.object.select_all(action='DESELECT');left.select_set(True);bpy.context.view_layer.objects.active=left
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bm=bmesh.new();bm.from_mesh(left.data);volume=abs(bm.calc_volume(signed=True))*1e9;bm.free()
    bpy.data.objects.remove(left,do_unlink=True);bpy.data.objects.remove(right,do_unlink=True)
    return float(volume)


def triangle_data(obj):
    obj.data.calc_loop_triangles()
    points=[obj.matrix_world@v.co for v in obj.data.vertices]
    triangles=[]
    for tri in obj.data.loop_triangles:
        ids=tri.vertices;triangles.append((points[ids[0]],points[ids[1]],points[ids[2]]))
    flat=[v for t in triangles for v in t]
    faces=[(3*i,3*i+1,3*i+2) for i in range(len(triangles))]
    tree=BVHTree.FromPolygons(flat,faces,all_triangles=True,epsilon=1e-8)
    return triangles,tree


def triangles_intersect(a,b):
    ea=[a[1]-a[0],a[2]-a[1],a[0]-a[2]]
    eb=[b[1]-b[0],b[2]-b[1],b[0]-b[2]]
    na=ea[0].cross(ea[1]);nb=eb[0].cross(eb[1])
    axes=[na,nb]+[x.cross(na) for x in ea]+[x.cross(nb) for x in eb]+[x.cross(y) for x in ea for y in eb]
    for axis in axes:
        if axis.length_squared<1e-18:continue
        axis.normalize();pa=[p.dot(axis) for p in a];pb=[p.dot(axis) for p in b]
        if max(pa)<min(pb)-1e-8 or max(pb)<min(pa)-1e-8:return False
    return True


def surface_intersection(a,b):
    ta,ba=triangle_data(a);tb,bb=triangle_data(b)
    pairs=ba.overlap(bb);hits=[];candidates=0
    for i,j in pairs:
        candidates+=1
        if triangles_intersect(ta[i],tb[j]):
            if len(hits)<20:hits.append({'a_triangle':i,'b_triangle':j})
    return {'bvh_candidate_pairs':candidates,'exact_triangle_intersections':len(hits),'examples':hits}


def aabb_candidates(a,b):
    ba=bounds_world_mm(a);bb=bounds_world_mm(b)
    return all(min(ba[i][1],bb[i][1])-max(ba[i][0],bb[i][0])>1e-6 for i in range(3))


def is_descendant(obj,parent):
    q=obj.parent
    while q:
        if q==parent:return True
        q=q.parent
    return False


def main():
    for p in (SCENE,SOURCE,BUILD_REPORT,FULL_REPORT):
        if not p.exists():raise FileNotFoundError(p)
    source_sha=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene
    lift=bpy.data.objects['Front_Left_Lift_Control_V5'];yaw=bpy.data.objects['Front_Left_Yaw_Control_V5']
    boss=bpy.data.objects['Front_Compact_v2_deployed_35'];carrier=bpy.data.objects['Front_Compact_v2_deployed_34']
    root_bottom=bpy.data.objects['Front_Left_Telescopic_Base_Bottom']
    lower=bpy.data.objects['V5_Lift_Fixed_Lower_Anchor_Plate'];upper=bpy.data.objects['V5_Lift_Fixed_Upper_Crossbar']
    rods=[bpy.data.objects[f'V5_Lift_Guide_Rod_{s}_D8'] for s in ('A','B')]
    screw=bpy.data.objects['V5_Lift_Lead_Screw_M6_Proxy']
    bridge=bpy.data.objects['V5_Lift_Moving_Carriage_Bridge'];web=bpy.data.objects['V5_Lift_Moving_Pivot_Riser_Web']
    sliders=[bpy.data.objects[f'V5_Lift_Sliding_Bearing_Block_{s}_Proxy'] for s in ('A','B')]
    nut=bpy.data.objects['V5_Lift_Lead_Screw_Nut_Block_Proxy']

    frame_positions=[]
    for frame in (1,16,34):
        scene.frame_set(frame);bpy.context.view_layer.update()
        frame_positions.append({'frame':frame,'lift_origin_world_mm':[round(v*1000,6) for v in lift.matrix_world.translation],
          'lift_mm':round((lift.matrix_world.translation.z-0.062)*1000,6),
          'yaw_deg':round(yaw.matrix_world.to_euler().z*180/3.141592653589793,6),
          'boss_world_bounds_mm':[[round(v,6) for v in axis] for axis in bounds_world_mm(boss)],
          'carrier_world_bounds_mm':[[round(v,6) for v in axis] for axis in bounds_world_mm(carrier)]})

    local_surface_checks=[]
    for frame in (1,16,34):
        scene.frame_set(frame);bpy.context.view_layer.update()
        check=surface_intersection(root_bottom,boss)
        local_surface_checks.append({'frame':frame,**check})

    scene.frame_set(1);bpy.context.view_layer.update()
    slider_rod_checks=[]
    for block,rod in zip(sliders,rods):
        slider_rod_checks.append({'slider':block.name,'rod':rod.name,
          'exact_intersection_volume_mm3':round(exact_intersection_volume_mm3(block,rod),9)})
    nut_screw_check={'nut':nut.name,'screw':screw.name,
      'exact_intersection_volume_mm3':round(exact_intersection_volume_mm3(nut,screw),9)}
    carrier_obstacle_checks=[]
    for name in ('Front_Compact_v2_deployed_03','Front_Compact_v2_deployed_15',
                 'Front_Compact_v2_deployed_16','Front_Compact_v2_deployed_17'):
        obstacle=bpy.data.objects[name]
        carrier_obstacle_checks.append({'obstacle':name,'exact_triangle_intersection':surface_intersection(carrier,obstacle)})

    solid_objects=[carrier,root_bottom,lower,upper,*rods,screw,bridge,web,*sliders,nut]
    topologies={o.name:topology(o) for o in solid_objects}
    boss_topology=topology(boss)
    boss_topology.pop('world_volume_mm3',None)
    boss_topology.pop('positive_volume',None)
    boss_topology['surface_only']=True
    boss_topology['closed_solid']=False
    fixed_objects=[lower,upper,*rods,screw]
    # Recheck the fixed members against static vehicle objects with AABB broadphase + exact Boolean volume.
    mesh_objects=[o for o in bpy.data.objects if o.type=='MESH']
    moving=[o for o in mesh_objects if is_descendant(o,lift)]
    fixedset=set(fixed_objects)
    vehicle_static=[o for o in mesh_objects if o not in moving and o not in fixedset]
    fixed_collisions=[];fixed_candidates=0
    for part in fixed_objects:
        for obstacle in vehicle_static:
            if not aabb_candidates(part,obstacle):continue
            fixed_candidates+=1
            try:
                volume=exact_intersection_volume_mm3(part,obstacle)
                if volume>1e-5:fixed_collisions.append({'part':part.name,'obstacle':obstacle.name,'volume_mm3':round(volume,6)})
            except Exception as exc:
                fixed_collisions.append({'part':part.name,'obstacle':obstacle.name,'boolean_error':str(exc)[:160]})

    build=json.loads(BUILD_REPORT.read_text(encoding='utf-8'))
    full=json.loads(FULL_REPORT.read_text(encoding='utf-8'))
    phases={k:{'states':v.get('states'),'exact_intersections':v.get('total_exact_intersections'),
               'colliding_state_count':v.get('colliding_state_count'),'collision_free_all_samples':v.get('collision_free_all_samples')}
            for k,v in full.items() if isinstance(v,dict) and 'collision_free_all_samples' in v}
    motion_phase_states=sum(int(v['states']) for k,v in phases.items() if k!='interstage_clearance_validation')
    interstage=full['interstage_clearance_validation'];pins=full['lock_pin_fit_validation']
    total_screened_states=motion_phase_states+int(interstage['states'])

    result={
      'schema_version':'1.0','study':'front_arm_v5_vertical_lift_carriage_v1',
      'status':'passed_independent_geometry_and_full_cycle_recheck' if (
          all(x['closed_manifold'] and x['positive_volume'] and x['components']==1 for x in topologies.values()) and
          all(x['exact_triangle_intersections']==0 for x in local_surface_checks) and
          all(x['exact_intersection_volume_mm3']<=1e-5 for x in slider_rod_checks) and
          nut_screw_check['exact_intersection_volume_mm3']<=1e-5 and
          all(x['exact_triangle_intersection']['exact_triangle_intersections']==0 for x in carrier_obstacle_checks) and
          not fixed_collisions and all(v['collision_free_all_samples'] for v in phases.values()) and
          interstage['collision_free_all_samples'] and pins['all_shaft_bore_paths_clear'] and full['within_nominal_compact_envelope'])
          else 'validation_has_issues',
      'source_scene_sha256':source_sha,
      'kinematics':{'nominal_stroke_mm':36.0,'separate_lift_and_yaw_controls':True,'sampled_positions':frame_positions},
      'pivot_boss':{'object':boss.name,'world_bounds_mm':bounds_world_mm(boss),
        'surface_topology':boss_topology,'closed_solid':boss_topology['closed_manifold'],
        'root_relief_diameter_mm':float(root_bottom.get('root_boss_relief_diameter_mm',0)),
        'root_boss_surface_sat_checks':local_surface_checks,
        'boolean_root_boss_volume_not_used_as_clearance_evidence':True},
      'carrier_plate':{'object':carrier.name,'topology':topologies[carrier.name],
        'relief_clearance_scenario_mm':float(carrier.get('obstacle_aabb_relief_clearance_mm',0)),
        'obstacle_surface_rechecks':carrier_obstacle_checks},
      'slider_rod_checks':slider_rod_checks,'nut_screw_check':nut_screw_check,
      'component_topology':topologies,
      'fixed_hardware_recheck':{'aabb_candidate_pairs':fixed_candidates,'positive_volume_collisions_or_errors':fixed_collisions},
      'full_cycle_validation':{'motion_phase_state_count':motion_phase_states,'interstage_state_count':int(interstage['states']),
        'total_screened_state_count':total_screened_states,'phases':phases,
        'within_nominal_stored_envelope':full['within_nominal_compact_envelope'],
        'stored_envelope_mm':full['stored_envelope_mm'],
        'interstage':{'states':interstage['states'],'interface_checks':interstage['total_interface_checks'],
          'exact_triangle_intersections':interstage['total_exact_triangle_intersections'],
          'collision_free_all_samples':interstage['collision_free_all_samples']},
        'lock_pins':{'shafts_checked':pins['shafts_checked'],'all_paths_clear':pins['all_shaft_bore_paths_clear'],
          'max_alignment_error_mm':pins['max_alignment_error_mm']}},
      'authorization':build['authorization'],
      'limitations':['The source pivot boss is an open faceted surface mesh, not a closed solid; Boolean intersection volume against it is not treated as proof of clearance.',
        'The root relief and carrier plate reliefs are geometry-only proxies with nominal 1.0 mm radial and 0.5 mm AABB scenario clearances.',
        'The fixed lower plate has no measured fastener pattern or approved connection to the chassis.',
        'The guide blocks and M6 nut are geometric proxies; supplier bearing, thread engagement, lubrication and anti-backdrive details are undefined.',
        'The 6 mm lead screw is unthreaded and has no motor, gearbox, thrust bearing, torque or locking model.',
        'Discrete SAT/BVH samples do not establish continuous motion, stiffness, strength, fatigue, vehicle support or lifting safety.'],
    }
    OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print('STATUS',result['status'])
    print('BOSS_OPEN_SURFACE',not boss_topology['closed_manifold'],'ROOT_SURFACE_HITS',[x['exact_triangle_intersections'] for x in local_surface_checks])
    print('CARRIER_TOPOLOGY',topologies[carrier.name])
    print('SOLID_COMPONENTS',len(topologies),'ALL_CLOSED',all(x['closed_manifold'] and x['components']==1 for x in topologies.values()))
    print('FIXED_COLLISIONS',len(fixed_collisions),'FIXED_CANDIDATES',fixed_candidates)
    print('FULL_PHASE_STATES',motion_phase_states,'INTERSTAGE_STATES',interstage['states'],'ALL_PHASES_CLEAR',all(v['collision_free_all_samples'] for v in phases.values()))
    print('INTERSTAGE',interstage['total_interface_checks'],interstage['total_exact_triangle_intersections'],'LOCKS',pins['shafts_checked'],pins['max_alignment_error_mm'])
    print('REPORT',OUT)
    if result['status']!='passed_independent_geometry_and_full_cycle_recheck':
        raise RuntimeError('Independent V5 lift carriage recheck did not pass')

if __name__=='__main__':main()
