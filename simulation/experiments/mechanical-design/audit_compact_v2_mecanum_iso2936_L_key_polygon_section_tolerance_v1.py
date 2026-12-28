#!/usr/bin/env python3
"""Sweep polygon-section ISO 2936:2014 L-key envelopes on all V4 M6 heads."""
from __future__ import annotations
import bpy,bmesh,csv,json,math,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_iso7380_m6_head_envelope_variant_v4.blend'
COUPLING=ROOT/'simulation/results/compact_v2_mecanum_output_hub_coupling_v1.json'
OUT=ROOT/'simulation/results/compact_v2_mecanum_iso2936_L_key_polygon_section_tolerance_v1.json'
CSV=ROOT/'simulation/results/compact_v2_mecanum_iso2936_L_key_polygon_section_tolerance_v1.csv'
DOC=ROOT/'docs/mechanical/compact-v2-mecanum-iso2936-l-key-polygon-section-tolerance-v1.md'
# ISO 2936:2014 Table 1, s=4 mm, conservative lower length limits.
KEY_AF_NOM=4.0
KEY_AF_MIN=3.95
KEY_AF_MAX=4.0
KEY_ACROSS_CORNERS_MAX=4.53
KEY_L1_STANDARD_NOM=74.0
KEY_L1_MIN=70.0       # Table 1 standard l1 limits 0/-4 for s=4 mm.
KEY_L2_NOM=29.0
KEY_L2_MIN=27.0       # Table 1 l2 limits 0/-2.
KEY_INNER_BEND_RADIUS_MIN=4.0  # Figure 1 note: r >= s.
SOCKET_DEPTH_MAX=2.26
SOCKET_AF_MIN=4.020
SOCKET_AF_MAX=4.095
HEAD_STANDOFF=0.10
ORIENTATION_COUNT=6
ARC_SEGMENTS=16
RING_SEGMENTS=24
INTERSECTION_THRESHOLD_MM3=1e-6
BEND_ANGLE_DEVIATIONS_DEG=[-1.0,0.0,2.0]

def sha(p:Path)->str:
    h=hashlib.sha256(); h.update(p.read_bytes()); return h.hexdigest()

def bounds(obj):
    pts=[obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return ([min(float(p[i]) for p in pts) for i in range(3)],[max(float(p[i]) for p in pts) for i in range(3)])

def gap_distance(a,b):
    g=[max(0.0,max(a[0][i]-b[1][i],b[0][i]-a[1][i])) for i in range(3)]
    return math.sqrt(sum(x*x for x in g))*1000.0

def overlap(a,b):
    return [max(0.0,min(a[1][i],b[1][i])-max(a[0][i],b[0][i]))*1000.0 for i in range(3)]

def world_bvh(obj):
    verts=[obj.matrix_world @ v.co for v in obj.data.vertices]
    polys=[list(p.vertices) for p in obj.data.polygons]
    tree=BVHTree.FromPolygons(verts,polys,all_triangles=False,epsilon=0.0)
    return tree,verts

def sampled_vertex_surface_distance(points,tree):
    best=float('inf')
    for point in points:
        hit=tree.find_nearest(point)
        if hit is not None and hit[3] is not None:
            best=min(best,float(hit[3])*1000.0)
    return best

def key_profile_vertices():
    # Construct a 12-vertex clipped-hex section constrained by ISO AF and
    # maximum across-corners dimensions; corner shape remains a proxy.
    radius=KEY_ACROSS_CORNERS_MAX/2.0
    apothem=KEY_AF_MAX/2.0
    alpha=math.acos(apothem/radius)
    return [(radius*math.cos(math.radians(60.0*k)+sign*alpha),
             radius*math.sin(math.radians(60.0*k)+sign*alpha))
            for k in range(6) for sign in (-1.0,1.0)]

KEY_PROFILE_VERTICES=key_profile_vertices()
PROFILE_VERTEX_COUNT=len(KEY_PROFILE_VERTICES)

def make_key_mesh(name,root,collection,sign,face_y,orientation_deg,bend_angle_deg):
    # Transport the clipped-hex profile along the L-key centreline. The frame
    # follows the bend plane and keeps the short-arm flats indexed to the socket.
    bend_centreline_radius=KEY_INNER_BEND_RADIUS_MIN+KEY_ACROSS_CORNERS_MAX/2.0
    socket_entry=-SOCKET_DEPTH_MAX
    key_corner_radius=KEY_ACROSS_CORNERS_MAX/2.0
    long_arm_centre_t=KEY_L2_MIN-SOCKET_DEPTH_MAX-key_corner_radius
    bend_angle=math.radians(bend_angle_deg)
    bend_start_t=long_arm_centre_t-bend_centreline_radius*math.sin(bend_angle)
    long_arm_straight_length=KEY_L1_MIN-key_corner_radius-bend_centreline_radius
    angle=math.radians(orientation_deg)
    u=Vector((math.cos(angle),0.0,math.sin(angle)))
    v=Vector((0.0,sign,0.0))
    w=u.cross(v).normalized()
    centreline=[v*socket_entry,v*bend_start_t]
    for i in range(1,ARC_SEGMENTS+1):
        phi=bend_angle*i/ARC_SEGMENTS
        centreline.append(u*(bend_centreline_radius*(1-math.cos(phi))) + v*(bend_start_t+bend_centreline_radius*math.sin(phi)))
    bend_exit=centreline[-1]
    long_arm_direction=(u*math.sin(bend_angle)+v*math.cos(bend_angle)).normalized()
    centreline.append(bend_exit+long_arm_direction*long_arm_straight_length)
    verts=[]
    for point_index,point in enumerate(centreline):
        if point_index==0: tangent=(centreline[1]-centreline[0]).normalized()
        elif point_index==len(centreline)-1: tangent=(centreline[-1]-centreline[-2]).normalized()
        else: tangent=(centreline[point_index+1]-centreline[point_index-1]).normalized()
        e1=tangent.cross(w).normalized()
        for px,pw in KEY_PROFILE_VERTICES:
            q=point+px*e1+pw*w
            verts.append((q.x/1000.0,(face_y+q.y)/1000.0,q.z/1000.0))
    faces=[]
    n=len(centreline)
    for i in range(n-1):
        for j in range(PROFILE_VERTEX_COUNT):
            k=(j+1)%PROFILE_VERTEX_COUNT
            faces.append((i*PROFILE_VERTEX_COUNT+j,i*PROFILE_VERTEX_COUNT+k,(i+1)*PROFILE_VERTEX_COUNT+k,(i+1)*PROFILE_VERTEX_COUNT+j))
    faces.append(tuple(reversed(range(PROFILE_VERTEX_COUNT))))
    faces.append(tuple((n-1)*PROFILE_VERTEX_COUNT+j for j in range(PROFILE_VERTEX_COUNT)))
    me=bpy.data.meshes.new(name+'_MESH'); me.from_pydata(verts,[],faces); me.update()
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); me.update()
    ob=bpy.data.objects.new(name,me); collection.objects.link(ob)
    ob.parent=root; ob.matrix_parent_inverse.identity(); ob.location=(0,0,0); ob.rotation_euler=(0,0,0); ob.scale=(1,1,1)
    return ob

def mesh_quality(obj):
    bm=bmesh.new(); bm.from_mesh(obj.data)
    bad=sum(1 for e in bm.edges if not e.is_manifold)
    out={'vertices':len(bm.verts),'faces':len(bm.faces),'non_manifold_edges':bad,'closed_manifold':bad==0}
    bm.free(); return out

def exact_intersection(tool,obstacle,root,collection):
    probe=tool.copy(); probe.data=tool.data.copy(); probe.name='_TEMP_L_KEY_EXACT_INTERSECTION'; collection.objects.link(probe)
    probe.parent=root; probe.matrix_parent_inverse.identity(); probe.matrix_basis=tool.matrix_basis.copy()
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active=probe; probe.select_set(True)
    mod=probe.modifiers.new('_TEMP_L_KEY_INTERSECT','BOOLEAN'); mod.operation='INTERSECT'; mod.solver='EXACT'; mod.object=obstacle
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bm=bmesh.new(); bm.from_mesh(probe.data); volume=abs(float(bm.calc_volume(signed=True)))*1e9; face_count=len(bm.faces); bm.free()
    mesh=probe.data; bpy.data.objects.remove(probe,do_unlink=True)
    if mesh.users==0: bpy.data.meshes.remove(mesh)
    return {'volume_mm3':volume,'faces':face_count,'positive_above_threshold':volume>INTERSECTION_THRESHOLD_MM3}

def main():
    source_hash=sha(SCENE)
    coupling=json.loads(COUPLING.read_text(encoding='utf-8'))
    bpy.ops.wm.open_mainfile(filepath=str(SCENE)); bpy.context.view_layer.update()
    base=bpy.data.collections.get('Compact_v2_Actual_Base_CAD')
    keepout=bpy.data.collections.get('Underbody_AABB_Keepout_Proxies')
    if base is None or keepout is None: raise RuntimeError('Required vehicle obstacle collections missing')
    base_objs=[o for o in base.objects if o.type=='MESH']
    keepout_objs=[o for o in keepout.objects if o.type=='MESH']
    drive_objs=[o for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('GEARBOX_ENVELOPE |') or o.name.startswith('CONTROLLER_ENVELOPE |'))]
    source_mono={r['corner_root']:r['source_object_names']['monoblock'] for r in coupling['per_corner_geometry']}
    roots=sorted([o for o in bpy.data.objects if o.name.startswith('DRIVE_CORNER_ROOT |')],key=lambda o:o.name)
    temp=bpy.data.collections.new('ISO2936_4MM_L_KEY_TEMPORARY_SWEEP'); bpy.context.scene.collection.children.link(temp)
    results=[]; all_pairs=[]
    for root in roots:
        side=root.name.split('|')[1].strip(); corner=root.name.split('|')[2].strip(); suffix=side+'_'+corner
        screw=bpy.data.objects.get('CANDIDATE_M6_AXIAL_RETAINING_SCREW | '+suffix)
        if screw is None: raise RuntimeError('V4 M6 screw missing: '+suffix)
        radial=[math.hypot(v.co.x*1000.0,v.co.z*1000.0) for v in screw.data.vertices]
        head_y=[v.co.y*1000.0 for v,r in zip(screw.data.vertices,radial) if r>5.10]
        if len(head_y)<20: raise RuntimeError('Could not locate V4 head outer plane')
        sign=1.0 if (min(head_y)+max(head_y))/2.0>0 else -1.0
        face_y=max(head_y) if sign>0 else min(head_y)
        source_shaft=next((o for o in bpy.data.objects if o.name.startswith('CONTINUOUS_OUTPUT_SHAFT | '+side+' | '+corner)),None)
        source_hub=next((o for o in bpy.data.objects if o.name.startswith('WHEEL_HUB_RING | '+side+' | '+corner)),None)
        spider=bpy.data.objects.get(source_mono.get(root.name,''))
        local=[o for o in bpy.data.objects if o.type=='MESH' and o.parent==root and o not in (screw,source_shaft,source_hub,spider)]
        obstacles=[]
        for ob in base_objs+keepout_objs+drive_objs+local:
            if ob not in obstacles: obstacles.append(ob)
        obstacle_bounds={o.name:bounds(o) for o in obstacles}
        obstacle_bvhs={o.name:world_bvh(o) for o in obstacles}
        for bend_deviation_deg in BEND_ANGLE_DEVIATIONS_DEG:
          bend_angle_deg=90.0+bend_deviation_deg
          for orientation in range(ORIENTATION_COUNT):
            angle=orientation*360.0/ORIENTATION_COUNT
            tool=make_key_mesh('_TEMP_ISO2936_4MM_L_KEY_'+suffix+'_B'+str(bend_angle_deg)+'_'+str(orientation),root,temp,sign,face_y,angle,bend_angle_deg)
            quality=mesh_quality(tool)
            tool_bounds=bounds(tool)
            local_pairs=[]; nearest={}; sampled_nearest={}; overlaps=0; positives=0
            tool_tree,tool_world_verts=world_bvh(tool)
            for obstacle in obstacles:
                obb=obstacle_bounds[obstacle.name]
                distance=gap_distance(tool_bounds,obb)
                overlap_mm=overlap(tool_bounds,obb)
                group='base' if obstacle in base_objs else 'underbody_keepout' if obstacle in keepout_objs else 'gearbox_controller' if obstacle in drive_objs else 'local_adjacent'
                if group not in nearest or distance<nearest[group]['aabb_distance_mm']:
                    nearest[group]={'aabb_distance_mm':distance,'object':obstacle.name}
                if distance<=3.0:
                    obstacle_tree,obstacle_world_verts=obstacle_bvhs[obstacle.name]
                    d_tool=sampled_vertex_surface_distance(tool_world_verts,obstacle_tree)
                    d_obstacle=sampled_vertex_surface_distance(obstacle_world_verts,tool_tree)
                    sampled=min(d_tool,d_obstacle)
                    if group not in sampled_nearest or sampled<sampled_nearest[group]['vertex_to_surface_distance_mm']:
                        sampled_nearest[group]={'vertex_to_surface_distance_mm':sampled,'obstacle':obstacle.name,'aabb_distance_mm':distance}
                if all(x>1e-9 for x in overlap_mm):
                    overlaps+=1
                    exact=exact_intersection(tool,obstacle,root,temp)
                    item={'corner':root.name,'bend_angle_deg':bend_angle_deg,'bend_deviation_deg':bend_deviation_deg,'orientation_deg':angle,'tool':'ISO2936_4MM_L_KEY_CONSERVATIVE_CIRCUM_ENVELOPE','obstacle':obstacle.name,'obstacle_group':group,'aabb_overlap_mm':overlap_mm,'exact_intersection':exact}
                    local_pairs.append(item); all_pairs.append(item)
                    if exact['positive_above_threshold']: positives+=1
            results.append({'corner':root.name,'screw':screw.name,'bend_angle_deg':bend_angle_deg,'bend_deviation_deg':bend_deviation_deg,'orientation_deg':angle,'sign_axial_outboard':sign,'head_face_local_y_mm':face_y,'key_dimensions':{'standard':'ISO 2936:2014','AF_nominal_mm':KEY_AF_NOM,'AF_min_mm':KEY_AF_MIN,'AF_max_mm':KEY_AF_MAX,'across_corners_max_mm':KEY_ACROSS_CORNERS_MAX,'l1_standard_nominal_mm':KEY_L1_STANDARD_NOM,'l1_standard_min_mm':KEY_L1_MIN,'l2_nominal_mm':KEY_L2_NOM,'l2_min_mm':KEY_L2_MIN,'inner_bend_radius_min_mm':KEY_INNER_BEND_RADIUS_MIN},'modelled_envelope':{'circumradius_mm':KEY_ACROSS_CORNERS_MAX/2.0,'bend_centreline_radius_mm':KEY_INNER_BEND_RADIUS_MIN+KEY_ACROSS_CORNERS_MAX/2.0,'short_tip_insertion_mm':SOCKET_DEPTH_MAX,'long_arm_centreline_end_mm':KEY_L1_MIN-KEY_ACROSS_CORNERS_MAX/2.0,'long_arm_direction_deg_about_local_y':angle,'socket_AF_min_mm':SOCKET_AF_MIN,'flat_clearance_per_side_mm':(SOCKET_AF_MIN-KEY_AF_MAX)/2.0},'tool_mesh_quality':quality,'obstacle_count':len(obstacles),'aabb_overlap_pair_count':overlaps,'exact_boolean_count':overlaps,'positive_interference_count':positives,'nearest_obstacle_by_group':nearest,'sampled_vertex_surface_nearest_by_group':sampled_nearest,'interference_pairs':local_pairs})
            mesh=tool.data; bpy.data.objects.remove(tool,do_unlink=True)
            if mesh.users==0: bpy.data.meshes.remove(mesh)
    positive_total=sum(1 for x in all_pairs if x['exact_intersection']['positive_above_threshold'])
    report={'audit':'compact_v2_mecanum_iso2936_L_key_polygon_section_tolerance_v1','status':'ISO2936_L_KEY_ANGLE_TOLERANCE_SWEEP_COMPLETE_NO_INTERFERENCE' if positive_total==0 else 'ISO2936_L_KEY_ANGLE_TOLERANCE_SWEEP_COMPLETE_INTERFERENCES_FOUND','source_scene':str(SCENE.relative_to(ROOT)),'source_scene_sha256_before':source_hash,'source_scene_sha256_after':sha(SCENE),'source_scene_unchanged':sha(SCENE)==source_hash,'corner_count':len(roots),'orientation_count_per_corner':ORIENTATION_COUNT,'bend_deviation_values_deg':BEND_ANGLE_DEVIATIONS_DEG,'bend_angle_values_deg':[90.0+x for x in BEND_ANGLE_DEVIATIONS_DEG],'bend_angle_case_count':len(BEND_ANGLE_DEVIATIONS_DEG),'case_count':len(results),'cross_section_model':{'type':'12-vertex clipped regular-hex envelope','vertex_count':PROFILE_VERTEX_COUNT,'key_AF_max_mm':KEY_AF_MAX,'key_across_corners_max_mm':KEY_ACROSS_CORNERS_MAX,'apothem_mm':KEY_AF_MAX/2.0,'circumradius_mm':KEY_ACROSS_CORNERS_MAX/2.0,'corner_intersection_angle_deg':math.degrees(math.acos((KEY_AF_MAX/2.0)/(KEY_ACROSS_CORNERS_MAX/2.0))),'interpretation':'The polygon lies within the circumcircle used by the preceding cylindrical envelope and is constrained by AFmax and across-corners max. It approximates clipped/rounded key corners but does not define a supplier corner radius.'},'iso2936_key_reference':{'standard':'ISO 2936:2014 Table 1 and Figure 1','AF_nominal_mm':KEY_AF_NOM,'AF_limits_mm':[KEY_AF_MIN,KEY_AF_MAX],'across_corners_max_mm':KEY_ACROSS_CORNERS_MAX,'l1_standard_nominal_mm':KEY_L1_STANDARD_NOM,'l1_standard_min_mm':KEY_L1_MIN,'l2_nominal_mm':KEY_L2_NOM,'l2_min_mm':KEY_L2_MIN,'inner_bend_radius_min_mm':KEY_INNER_BEND_RADIUS_MIN,'bend_angle_nominal_deg':90.0,'bend_angle_limits_deg':[89.0,92.0],'bend_angle_basis':'ISO 2936:2014 Figure 1, 90 degrees +2/-1','socket_engagement_depth_max_mm':SOCKET_DEPTH_MAX,'socket_af_min_mm':SOCKET_AF_MIN,'minimum_flat_clearance_per_side_mm':(SOCKET_AF_MIN-KEY_AF_MAX)/2.0},'sweep_method':{'orientations_deg':[i*360.0/ORIENTATION_COUNT for i in range(ORIENTATION_COUNT)],'orientation_increment_deg':360.0/ORIENTATION_COUNT,'bend_angle_values_deg':[90.0+x for x in BEND_ANGLE_DEVIATIONS_DEG],'bend_angle_sweep_method':'The centreline bend arc and long-arm tangent are rotated together at each ISO tolerance limit; l2 minimum axial projection is preserved and l1 minimum centreline straight length is retained.','tool_mesh':'Swept 12-vertex clipped-hex profile around the ISO L-key centreline; profile is constrained by AFmax and across-corners max and lies within the preceding circular circum-envelope.','short_leg_geometry':'l2 minimum dimension includes bend envelope; centreline path calculated with minimum inner bend radius r=s and max across-corners radius.','long_leg_geometry':'standard l1 minimum used; shortest standard key branch is the conservative length for clearance.'},'obstacle_inventory':{'base_cad_meshes':len(base_objs),'underbody_keepout_meshes_including_hidden':len(keepout_objs),'gearbox_controller_envelopes':len(drive_objs),'local_meshes_per_corner':[next(r['obstacle_count'] for r in results if r['corner']==root.name) for root in roots],'obstacle_count_per_case':[r['obstacle_count'] for r in results]},'aabb_overlap_pair_count':len(all_pairs),'exact_boolean_count':len(all_pairs),'positive_interference_count':positive_total,'minimum_sampled_vertex_surface_clearance_mm':min((v['vertex_to_surface_distance_mm'] for row in results for v in row['sampled_vertex_surface_nearest_by_group'].values()),default=None),'interference_pairs':all_pairs,'per_case':results,'per_corner_summary':[], 'surface_distance_method':'For obstacles with AABB separation <=3 mm, minimum of tool-vertex-to-obstacle-triangle and obstacle-vertex-to-tool-triangle BVH distances is recorded. This is a sampled mesh proximity screen, not an analytical continuous minimum.', 'limitations':['The key section is a 12-vertex clipped-hex proxy constrained by AFmax and across-corners max, not an exact supplier section; corner radii/chamfers, tolerances and elastic key deflection are not modeled.','The bend is a constant-radius centreline at the selected ISO angle limit, with inner radius r=s; the actual manufacturer bend profile, local bar twist and supplier corner rounding are not modeled.','Only six 60-degree insertion orientations consistent with hex-socket symmetry are sampled; socket angular datum and any chamfered socket entry are not validated.','Only the stored nominal vehicle pose and proxy solids are checked; no wheel motion, suspension travel, steering, chassis deflection, tolerance stack or operator hand space is modeled.','No handle ergonomics, torque application, key strength under service torque, screw preload, fastener grade, material, thread stripping, FEA or physical fit test is performed.','The ISO dimensions are reference limits from ISO 2936:2014; no purchased manufacturer key drawing or exact product has been selected.'], 'authorization':{'standard_L_key_geometric_envelope_screened':True,'tool_access_accepted':False,'fastener_product_selected':False,'preload_or_torque_selected':False,'structural_release':False,'manufacturing_release':False,'loaded_operation':False}}
    for root in roots:
        subset=[x for x in results if x['corner']==root.name]
        report['per_corner_summary'].append({'corner':root.name,'collision_free_cases':[{'bend_angle_deg':x['bend_angle_deg'],'orientation_deg':x['orientation_deg']} for x in subset if x['positive_interference_count']==0],'interfering_cases':[{'bend_angle_deg':x['bend_angle_deg'],'orientation_deg':x['orientation_deg']} for x in subset if x['positive_interference_count']>0],'minimum_sampled_surface_clearance_mm':min((v['vertex_to_surface_distance_mm'] for x in subset for v in x['sampled_vertex_surface_nearest_by_group'].values()),default=None)})
    OUT.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    with CSV.open('w',newline='',encoding='utf-8') as f:
        fields=['corner','bend_angle_deg','bend_deviation_deg','orientation_deg','obstacle','obstacle_group','aabb_overlap_mm','intersection_volume_mm3','positive_interference']
        writer=csv.DictWriter(f,fieldnames=fields,lineterminator='\n'); writer.writeheader()
        for row in all_pairs:
            writer.writerow({'corner':row['corner'],'bend_angle_deg':row['bend_angle_deg'],'bend_deviation_deg':row['bend_deviation_deg'],'orientation_deg':row['orientation_deg'],'obstacle':row['obstacle'],'obstacle_group':row['obstacle_group'],'aabb_overlap_mm':row['aabb_overlap_mm'],'intersection_volume_mm3':row['exact_intersection']['volume_mm3'],'positive_interference':row['exact_intersection']['positive_above_threshold']})
    print(json.dumps({'status':report['status'],'source_unchanged':report['source_scene_unchanged'],'cases':len(results),'obstacles_per_case':sorted(set(report['obstacle_inventory']['obstacle_count_per_case'])),'AABB_overlaps':len(all_pairs),'exact_booleans':len(all_pairs),'positive_interferences':positive_total,'per_corner':report['per_corner_summary']},indent=2))
if __name__=='__main__': main()
