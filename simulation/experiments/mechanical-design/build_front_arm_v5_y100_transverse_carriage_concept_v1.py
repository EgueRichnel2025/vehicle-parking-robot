#!/usr/bin/env python3
"""Build a separate Y100 transverse carriage packaging concept for V5.

Nominal geometry in millimetres. This file opens the existing V5 carriage scene,
removes only the old 30 mm carriage hardware, adds a Y100 envelope concept and
saves to a new .blend. It never overwrites the source scene.
"""
from __future__ import annotations
import hashlib, json, math
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
DIR = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
SOURCE = DIR / 'elantra_se_2025_robot_compact_v2_front_arm_v5_vertical_lift_carriage_v1.blend'
OUTPUT = DIR / 'elantra_se_2025_robot_compact_v2_front_arm_v5_y100_transverse_carriage_concept_v1.blend'
REPORT = ROOT / 'cad/reports/robot/front_arm_v5_y100_transverse_carriage_concept_v1.json'
RENDER = ROOT / 'assets/renders/front_arm_v5_y100_transverse_carriage_concept_v1/y100_transverse_carriage.png'
MM = 0.001
PITCH = 100.0
RAIL_X = -1099.0
RAIL_YS = [-170.0, -70.0]
RAIL_Z = [56.0, 140.0]
NOMINAL_ENVELOPE = {'x_mm': [-1670.0, -1050.0], 'y_mm': [-192.0, 192.0], 'z_mm': [0.0, 90.0]}

def mat(name, color, metallic=0.45):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1.0)
    m.use_nodes = True
    bs = m.node_tree.nodes.get('Principled BSDF')
    if bs:
        bs.inputs['Base Color'].default_value = (*color, 1.0)
        bs.inputs['Metallic'].default_value = metallic
        bs.inputs['Roughness'].default_value = 0.38
    return m

def mesh_box(name, center, size, material, collection):
    c = Vector(center) * MM
    s = Vector(size) * (0.5 * MM)
    signs = [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
    verts = [tuple(c + Vector(k) * s) for k in signs]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    me = bpy.data.meshes.new(name + '_Mesh')
    me.from_pydata(verts, [], faces)
    me.materials.append(material)
    me.update()
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    ob['nominal_dimensions_mm'] = list(size)
    ob['geometry_status'] = 'nominal_concept_proxy_not_manufacturing_definition'
    return ob

def mesh_cylinder(name, center, diameter, length, material, collection, vertices=96):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=diameter*0.5*MM,
        depth=length*MM, location=tuple(Vector(center)*MM))
    ob = bpy.context.object
    ob.name = name
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    collection.objects.link(ob)
    if material:
        ob.data.materials.append(material)
    ob['nominal_diameter_mm'] = diameter
    ob['nominal_length_mm'] = length
    ob['geometry_status'] = 'smooth_unthreaded_actuator_envelope_proxy'
    return ob

def apply_difference(target, cutter, label):
    bpy.ops.object.select_all(action='DESELECT')
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    mod = target.modifiers.new(label, 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.solver = 'EXACT'
    mod.object = cutter
    bpy.ops.object.modifier_apply(modifier=mod.name)
    target.select_set(False)
    bpy.data.objects.remove(cutter, do_unlink=True)

def cut_round_bore(target, x, y, z, diameter, depth, label, collection):
    cutter = mesh_cylinder('_CUT_' + label, (x,y,z), diameter, depth, None, collection, vertices=96)
    apply_difference(target, cutter, label + '_EXACT')

def cut_square_bore(target, x, y, z, sx, sy, depth, label, collection):
    cutter = mesh_box('_CUT_' + label, (x,y,z), (sx,sy,depth), None, collection)
    apply_difference(target, cutter, label + '_EXACT')

def preserve_parent(obj, parent):
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_parent_inverse = parent.matrix_world.inverted()
    obj.matrix_world = world
    obj['motion_group'] = 'V5_Y100_vertical_carriage_mobile'

def bounds_mm(obj):
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return [[round(min(p[i] for p in pts)*1000, 6), round(max(p[i] for p in pts)*1000, 6)] for i in range(3)]

def tri_data(obj):
    verts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    obj.data.calc_loop_triangles()
    tris = []
    for tri in obj.data.loop_triangles:
        ids = tri.vertices
        tris.append((verts[ids[0]], verts[ids[1]], verts[ids[2]]))
    flat = [v for tri in tris for v in tri]
    faces = [(3*i,3*i+1,3*i+2) for i in range(len(tris))]
    return bounds_mm(obj), tris, BVHTree.FromPolygons(flat, faces, all_triangles=True, epsilon=1e-8)

def overlap(a,b):
    return all(a[i][0] <= b[i][1]+1e-8 and b[i][0] <= a[i][1]+1e-8 for i in range(3))

def tri_intersect(a,b):
    ea=[a[1]-a[0],a[2]-a[1],a[0]-a[2]]
    eb=[b[1]-b[0],b[2]-b[1],b[0]-b[2]]
    na=ea[0].cross(ea[1]); nb=eb[0].cross(eb[1])
    axes=[na,nb]+[x.cross(na) for x in ea]+[x.cross(nb) for x in eb]+[x.cross(y) for x in ea for y in eb]
    for axis in axes:
        if axis.length_squared < 1e-18: continue
        axis.normalize()
        pa=[p.dot(axis) for p in a]; pb=[p.dot(axis) for p in b]
        if max(pa) < min(pb)-1e-8 or max(pb) < min(pa)-1e-8:
            return False
    return True

def cache_objects(objects):
    bpy.context.view_layer.update()
    return {o.name: tri_data(o) for o in objects if o.type=='MESH' and len(o.data.polygons)>0}

def compare_caches(moving_cache, obstacle_cache, example_cap=12):
    aabb_pairs=bvh_candidates=intersections=0
    examples=[]
    for mn,(mb,mt,mtree) in moving_cache.items():
        for on,(ob,ot,otree) in obstacle_cache.items():
            if not overlap(mb,ob): continue
            aabb_pairs += 1
            pairs=mtree.overlap(otree)
            bvh_candidates += len(pairs)
            for i,j in pairs:
                if tri_intersect(mt[i],ot[j]):
                    intersections += 1
                    if len(examples)<example_cap:
                        examples.append({'moving':mn,'obstacle':on,'triangles':[i,j]})
    return {'aabb_pairs':aabb_pairs,'bvh_candidate_pairs':bvh_candidates,
            'exact_triangle_intersections':intersections,'collision_free':intersections==0,'examples':examples}

def is_descendant(obj, parent):
    current=obj.parent
    while current:
        if current==parent: return True
        current=current.parent
    return False

def empty_marker(name, loc_mm, collection, purpose):
    ob=bpy.data.objects.new(name,None)
    collection.objects.link(ob)
    ob.empty_display_type='CIRCLE'
    ob.empty_display_size=0.012
    ob.location=tuple(Vector(loc_mm)*MM)
    ob['purpose']=purpose
    ob['geometry_status']='datum_marker_only_no_hardware_or_capacity_implied'
    return ob

def main():
    if not SOURCE.exists(): raise FileNotFoundError(SOURCE)
    source_sha=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    REPORT.parent.mkdir(parents=True,exist_ok=True)
    RENDER.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene=bpy.context.scene
    scene.frame_set(1)
    bpy.context.view_layer.update()

    lift=bpy.data.objects['Front_Left_Lift_Control_V5']
    yaw=bpy.data.objects['Front_Left_Yaw_Control_V5']
    stage1=bpy.data.objects['Front_Left_Telescopic_Stage_1_Control_V5']
    stage2=bpy.data.objects['Front_Left_Telescopic_Stage_2_Control_V5']
    stage3=bpy.data.objects['Front_Left_Telescopic_Stage_3_Control_V5']
    stow=bpy.data.objects['Front_Left_Tip_Stow_Slide_Control_V5']
    hinge=bpy.data.objects['Front_Left_Tip_Fold_Hinge_Control_V5']
    car=bpy.data.objects['Tip_Drop_V3_Moving_Carriage']
    radial=bpy.data.objects['Tip_Drop_V3_Radial_Clearance_Slide']
    pivot_plate=bpy.data.objects['Front_Compact_v2_deployed_34']
    boss=bpy.data.objects['Front_Compact_v2_deployed_35']
    crossmember=bpy.data.objects['Front_Compact_v2_deployed_06']

    # Preserve only original vehicle/boom geometry for independent obstacle caches.
    old_coll=bpy.data.collections.get('Front_Left_V5_Vertical_Lift_Carriage_V1')
    removed_old=[]
    if old_coll:
        for ob in list(old_coll.objects):
            removed_old.append(ob.name)
            mesh=ob.data if ob.type=='MESH' else None
            bpy.data.objects.remove(ob,do_unlink=True)
            if mesh and mesh.users==0: bpy.data.meshes.remove(mesh)
        bpy.data.collections.remove(old_coll)

    # Capture motion objects before creating any new concept geometry.
    stage_meshes=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('DropV3_')]
    boom_meshes=[o for o in bpy.data.objects if o.type=='MESH' and (
        o.name.startswith('Front_Left_Telescopic_') or o.name.startswith('Front_Left_Tip_Stow_') or
        o.name in {'Front_Compact_v2_deployed_34','Front_Compact_v2_deployed_35'})]
    moving_boom=list(dict.fromkeys(boom_meshes+stage_meshes))
    all_original_meshes=[o for o in bpy.data.objects if o.type=='MESH']
    moving_set=set(moving_boom)
    static_candidates=[o for o in all_original_meshes if o not in moving_set]
    static_cache=cache_objects(static_candidates)
    # The source plate is the sole intentional mating contact with the new twin stanchions.
    boom_obstacles=[o for o in moving_boom if o!=pivot_plate]
    boom_cache_names=[o.name for o in boom_obstacles]

    fixed=bpy.data.collections.new('Front_Left_V5_Y100_Transverse_Guide_Frame_Concept')
    mobile=bpy.data.collections.new('Front_Left_V5_Y100_Transverse_Moving_Carriage_Concept')
    markers=bpy.data.collections.new('Front_Left_V5_Y100_Lock_Zone_Datums_NOT_HARDWARE')
    scene.collection.children.link(fixed)
    scene.collection.children.link(mobile)
    scene.collection.children.link(markers)
    steel=mat('V5 Y100 | fixed support concept',(0.19,0.34,0.48),0.68)
    moving_mat=mat('V5 Y100 | moving yoke concept',(0.47,0.63,0.73),0.55)
    block_mat=mat('V5 Y100 | guide block envelope',(0.90,0.48,0.16),0.32)
    rail_mat=mat('V5 Y100 | rail package envelope',(0.72,0.76,0.79),0.7)
    screw_mat=mat('V5 Y100 | drive proxy',(0.25,0.25,0.27),0.72)

    # Static mounting transition: bottom Z48 contacts the nominal crossmember top;
    # each 22x24 pad contains the 20x20 rail footprint in plan.
    pads=[]
    rails=[]
    for label,y in [('A',-170.0),('B',-70.0)]:
        pad=mesh_box(f'V5_Y100_Fixed_Rail_Foot_Adapter_{label}',(RAIL_X,y,52.0),(22.0,24.0,8.0),steel,fixed)
        pad['bottom_contact_reference']='Front_Compact_v2_deployed_06 nominal top plane Z48 mm'
        pad['physical_section_verified']=False
        pads.append(pad)
        rail=mesh_box(f'V5_Y100_Vertical_Rail_Envelope_{label}',(RAIL_X,y,98.0),(20.0,20.0,84.0),rail_mat,fixed)
        rail['rail_status']='20x20 envelope only; no supplier profile or rating selected'
        rail['guide_axis']='Z'
        rails.append(rail)

    # Two guide-block outer envelopes with square through-openings around the rail envelopes.
    blocks=[]
    for label,y in [('A',-170.0),('B',-70.0)]:
        block=mesh_box(f'V5_Y100_Moving_Guide_Block_{label}_Proxy',(RAIL_X,y,74.0),(34.0,34.0,16.0),block_mat,mobile)
        cut_square_bore(block,RAIL_X,y,74.0,21.0,21.0,18.0,f'GUIDE_BLOCK_{label}_RAIL_WINDOW',mobile)
        block['supplier_part_selected']=False
        block['nominal_rail_clearance_each_side_mm']=0.5
        block['package_role']='moving_block_envelope_around_stationary_rail'
        blocks.append(block)

    # Wide transverse yoke: through-windows for both rails and a centre drive-screw passage.
    yoke=mesh_box('V5_Y100_Moving_Transverse_Yoke',(-1114.0,-120.0,86.0),(52.0,128.0,8.0),moving_mat,mobile)
    for idx,y in enumerate(RAIL_YS):
        cut_square_bore(yoke,RAIL_X,y,86.0,21.5,21.5,10.0,f'YOKE_RAIL_WINDOW_{idx}',mobile)
    cut_round_bore(yoke,-1099.0,-128.0,86.0,6.6,10.0,'YOKE_DRIVE_SCREW_PASSAGE',mobile)
    yoke['rail_center_spacing_mm']=PITCH
    yoke['rail_centres_world_mm']=[[RAIL_X,y] for y in RAIL_YS]
    yoke['status']='concept_cross_yoke_no_plate_thickness_or_strength_design'

    # Two end stanchions land on the existing carrier plate top edges and miss the pivot boss.
    stanchions=[]
    for label,y in [('A',-142.0),('B',-98.0)]:
        web=mesh_box(f'V5_Y100_Pivot_Carrier_Stanchion_{label}',(-1128.0,y,71.0),(12.0,6.0,22.0),moving_mat,mobile)
        web['lower_mating_object']=pivot_plate.name
        web['lower_contact_plane_z_mm']=60.0
        web['upper_mating_object']=yoke.name
        stanchions.append(web)

    # Lead-screw nut and a thin adapter shoe between the nut block and yoke underside.
    nut=mesh_box('V5_Y100_Lead_Screw_Nut_Block_Proxy',(-1099.0,-128.0,76.0),(10.0,10.0,8.0),block_mat,mobile)
    cut_round_bore(nut,-1099.0,-128.0,76.0,6.6,12.0,'NUT_BLOCK_SCREW_BORE',mobile)
    shim=mesh_box('V5_Y100_Lead_Screw_Nut_Adapter_Shim',(-1099.0,-128.0,81.0),(12.0,12.0,2.0),moving_mat,mobile)
    cut_round_bore(shim,-1099.0,-128.0,81.0,6.6,4.0,'NUT_SHIM_SCREW_BORE',mobile)
    screw=mesh_cylinder('V5_Y100_Lead_Screw_M6_Smooth_Proxy',(-1099.0,-128.0,98.0),6.0,84.0,screw_mat,fixed)
    screw['thread_modelled']=False
    screw['drive_train_or_thrust_support_defined']=False

    # Lock and fall-protection locations are empty datums only, not physical mechanisms.
    for label,y in [('A',-170.0),('B',-70.0)]:
        lock=empty_marker(f'V5_Y100_Service_Lock_Zone_{label}_DATUM_ONLY',(-1075.0,y,74.0),markers,
                          'Concept zone for an independent positive static service lock; hardware not designed.')
        preserve_parent(lock,lift)
        fall=empty_marker(f'V5_Y100_Full_Stroke_Fall_Catch_Zone_{label}_DATUM_ONLY',(-1075.0,y,98.0),markers,
                          'Concept datum for an independent full-stroke fall-protection path; continuous mechanism not designed.')

    # Every component which follows the elevator uses the existing lift transform only.
    mobile_objects=[*blocks,yoke,*stanchions,nut,shim]
    for ob in mobile_objects:
        preserve_parent(ob,lift)
    fixed['rail_center_spacing_mm']=PITCH
    fixed['rail_axis']='Y transverse pair, rails vertical along Z'
    fixed['rail_z_span_mm']=RAIL_Z
    fixed['authorization']='packaging concept only'
    mobile['lift_stroke_mm']=36.0
    mobile['status']='geometry-only; no ratings, positive locks, fasteners or load path approval'

    # Expected contact/engagement relationships are recorded explicitly.
    mating=[
      {'a':'V5_Y100_Fixed_Rail_Foot_Adapter_A','b':'Front_Compact_v2_deployed_06','mode':'coplanar underside/top contact at Z48','status':'nominal contact only; host is an unverified solid block proxy'},
      {'a':'V5_Y100_Fixed_Rail_Foot_Adapter_B','b':'Front_Compact_v2_deployed_06','mode':'coplanar underside/top contact at Z48','status':'nominal contact only; host is an unverified solid block proxy'},
      {'a':'V5_Y100_Vertical_Rail_Envelope_A','b':'V5_Y100_Fixed_Rail_Foot_Adapter_A','mode':'coplanar contact at Z56','status':'packaging interface only'},
      {'a':'V5_Y100_Vertical_Rail_Envelope_B','b':'V5_Y100_Fixed_Rail_Foot_Adapter_B','mode':'coplanar contact at Z56','status':'packaging interface only'},
      {'a':stanchions[0].name,'b':pivot_plate.name,'mode':'coplanar contact at Z60','status':'intended face contact; no bolt/weld/joint defined'},
      {'a':stanchions[1].name,'b':pivot_plate.name,'mode':'coplanar contact at Z60','status':'intended face contact; no bolt/weld/joint defined'},
      {'a':stanchions[0].name,'b':yoke.name,'mode':'coplanar contact at Z82','status':'intended face contact; no joint defined'},
      {'a':stanchions[1].name,'b':yoke.name,'mode':'coplanar contact at Z82','status':'intended face contact; no joint defined'},
      {'a':blocks[0].name,'b':yoke.name,'mode':'coplanar contact at Z82 around square rail window','status':'conceptual attachment face only'},
      {'a':blocks[1].name,'b':yoke.name,'mode':'coplanar contact at Z82 around square rail window','status':'conceptual attachment face only'},
      {'a':nut.name,'b':shim.name,'mode':'coplanar contact at Z80','status':'conceptual drive interface only'},
      {'a':shim.name,'b':yoke.name,'mode':'coplanar contact at Z82','status':'conceptual drive interface only'},
    ]

    # Geometric checks at the stowed state: world bounds, boss clearances and pad support projections.
    scene.frame_set(1)
    bpy.context.view_layer.update()
    boss_b=bounds_mm(boss)
    web_b=[bounds_mm(x) for x in stanchions]
    clearances={
      'stanchion_A_to_boss_x_mm':round(web_b[0][0][0]-boss_b[0][1],6),
      'stanchion_A_to_boss_y_mm':round(boss_b[1][0]-web_b[0][1][1],6),
      'stanchion_B_to_boss_x_mm':round(web_b[1][0][0]-boss_b[0][1],6),
      'stanchion_B_to_boss_y_mm':round(web_b[1][1][0]-boss_b[1][1],6),
      'stanchions_do_not_overlap_boss_aabb':all(not overlap(w,boss_b) for w in web_b)
    }
    pad_support=[]
    cross_b=bounds_mm(crossmember)
    for pad,rail,y in zip(pads,rails,RAIL_YS):
        pb=bounds_mm(pad); rb=bounds_mm(rail)
        area_pad=(pb[0][1]-pb[0][0])*(pb[1][1]-pb[1][0])
        overlap_x=max(0,min(pb[0][1],cross_b[0][1])-max(pb[0][0],cross_b[0][0]))
        overlap_y=max(0,min(pb[1][1],cross_b[1][1])-max(pb[1][0],cross_b[1][0]))
        area=overlap_x*overlap_y
        pad_support.append({'pad':pad.name,'pad_bounds_mm':pb,'rail_bounds_mm':rb,
            'crossmember_projected_overlap_fraction':round(area/area_pad,6),
            'pad_bottom_z_mm':pb[2][0],'pad_top_z_mm':pb[2][1],
            'crossmember_top_z_mm':cross_b[2][1],
            'nominal_bottom_contact_gap_mm':round(pb[2][0]-cross_b[2][1],6),
            'rail_footprint_contained_in_pad_xy':all(pb[i][0]<=rb[i][0] and rb[i][1]<=pb[i][1] for i in (0,1))})

    # Static carriage-to-scene screen at frame 1. Rail/block and pad/crossmember mating
    # relationships are excluded and separately reported as nominal contacts.
    fixed_obstacles=[o for o in static_candidates if o!=crossmember]
    fixed_obstacle_cache=cache_objects(fixed_obstacles)
    mobile_names=[o.name for o in mobile_objects]
    stowed_mobile_cache=cache_objects(mobile_objects)
    stowed_static_screen=compare_caches(stowed_mobile_cache,fixed_obstacle_cache)
    pad_static_cache=cache_objects(pads)
    pad_static_screen=compare_caches(pad_static_cache,fixed_obstacle_cache)
    moving_obstacle_cache=cache_objects(boom_obstacles)
    stowed_moving_screen=compare_caches(stowed_mobile_cache,moving_obstacle_cache)
    # Stanchions intentionally meet pivot plate, so the plate was excluded from boom obstacles.
    # Boss remains included as a collision obstacle.

    # Replay 412 states from the same seven V5 kinematic families used in the packaging screen.
    phase_counts={'lift':0,'yaw':0,'stow_slide':0,'telescope_extension':0,
                  'tip_vertical_alignment':0,'tip_unfold':0,'tip_drop':0}
    sweep={'static_intersections':0,'moving_boom_intersections':0,'static_colliding_states':0,
           'moving_boom_colliding_states':0,'checked_states':0,'examples':[]}
    def check_state(phase,label):
        bpy.context.view_layer.update()
        mcache=cache_objects(mobile_objects)
        s=compare_caches(mcache,fixed_obstacle_cache)
        b=compare_caches(mcache,moving_obstacle_cache)
        sweep['checked_states']+=1
        sweep['static_intersections']+=s['exact_triangle_intersections']
        sweep['moving_boom_intersections']+=b['exact_triangle_intersections']
        if not s['collision_free']: sweep['static_colliding_states']+=1
        if not b['collision_free']: sweep['moving_boom_colliding_states']+=1
        if (not s['collision_free'] or not b['collision_free']) and len(sweep['examples'])<30:
            sweep['examples'].append({'phase':phase,'state':label,'static':s['examples'][:4],'moving_boom':b['examples'][:4]})
        phase_counts[phase]+=1

    for zmm in range(37):
        scene.frame_set(1); lift.location=(-1.15217,-.120,.062+zmm/1000)
        yaw.rotation_euler.z=0
        stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
        stow.location=(0,.070,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
        check_state('lift',f'lift_{zmm:02d}mm')
    for deg in range(91):
        scene.frame_set(16); lift.location=(-1.15217,-.120,.098)
        yaw.rotation_euler.z=math.radians(deg)
        stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
        stow.location=(0,.070,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
        check_state('yaw',f'yaw_{deg:03d}deg')
    for slide_mm in range(70,-1,-5):
        scene.frame_set(34); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.pi/2
        stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
        stow.location=(0,.070,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
        check_state('stow_slide',f'stow_{slide_mm:02d}mm')
    extension=[]
    for move in range(0,124,3):
        extension.append(('stage1',move,-3-move,-6-move,-9-move))
    for move in range(0,124,3):
        extension.append(('stage2',move,-126,-129-move,-132-move))
    for move in range(0,124,3):
        extension.append(('stage3',move,-126,-252,-255-move))
    extension.append(('full',123,-126,-252,-378))
    for label,move,x1,x2,x3 in extension:
        scene.frame_set(70); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.pi/2
        stage1.location=(x1/1000,0,.00065); stage2.location=(x2/1000,0,.00140); stage3.location=(x3/1000,0,.00195)
        stow.location=(0,0,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
        check_state('telescope_extension',f'extend_{label}_{move}mm')
    for zmm in range(14):
        scene.frame_set(70); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.pi/2
        stage1.location=(-.126,0,.00065); stage2.location=(-.252,0,.00140); stage3.location=(-.378,0,.00195)
        stow.location=(0,0,0); hinge.location=(-.155897,0,(-.00495+zmm/1000))
        hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
        check_state('tip_vertical_alignment',f'tip_align_{zmm:02d}mm')
    for deg in range(-90,1):
        scene.frame_set(76); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.pi/2
        stage1.location=(-.126,0,.00065); stage2.location=(-.252,0,.00140); stage3.location=(-.378,0,.00195)
        stow.location=(0,0,0); hinge.location=(-.155897,0,.00805)
        hinge.rotation_euler=(math.radians(deg),0,0); hinge.scale=(1,1,1)
        check_state('tip_unfold',f'tip_unfold_{deg:+03d}deg')
    drop_keys=[(0,10),(4.5,8),(9,8),(13.5,6),(18,6),(22.5,4),(27,4),(31.5,2),(36,0)]
    for drop in range(37):
        for (d0,y0),(d1,y1) in zip(drop_keys,drop_keys[1:]):
            if d0<=drop<=d1:
                t=(drop-d0)/(d1-d0); y=y0+(y1-y0)*t; break
        scene.frame_set(76); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.pi/2
        stage1.location=(-.126,0,.00065); stage2.location=(-.252,0,.00140); stage3.location=(-.378,0,.00195)
        stow.location=(0,0,0); hinge.location=(-.155897,0,.00805); hinge.rotation_euler=(0,0,0); hinge.scale=(1,1,1)
        car.location=(0,0,-drop/1000); radial.location=(0,y/1000,0)
        check_state('tip_drop',f'tip_drop_{drop:02d}mm')

    # Return to stowed pose and create a clear close-up camera.
    scene.frame_set(1)
    lift.location=(-1.15217,-.120,.062)
    yaw.rotation_euler.z=0
    stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
    stow.location=(0,.070,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
    bpy.context.view_layer.update()

    camera_data=bpy.data.cameras.new('V5_Y100_Concept_Camera_Data')
    camera=bpy.data.objects.new('V5_Y100_Concept_Camera',camera_data)
    scene.collection.objects.link(camera)
    camera.location=(-1.03,-0.28,0.205)
    target=Vector((-1.116,-0.12,0.084))
    camera.rotation_euler=(target-Vector(camera.location)).to_track_quat('-Z','Y').to_euler()
    camera_data.type='ORTHO'
    camera_data.ortho_scale=0.28
    scene.camera=camera
    scene.render.engine='BLENDER_EEVEE'
    scene.render.resolution_x=1440
    scene.render.resolution_y=1080
    scene.render.resolution_percentage=85
    scene.render.image_settings.file_format='PNG'
    scene.render.filepath=str(RENDER)
    scene.view_settings.view_transform='AgX'
    scene['study']='front_arm_v5_y100_transverse_carriage_concept_v1'
    scene['status']='packaging_geometry_concept_only_not_a_mechanical_design_release'
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
    bpy.ops.render.render(write_still=True)

    pads_json=[{'name':o.name,'bounds_mm':bounds_mm(o)} for o in pads]
    rails_json=[{'name':o.name,'bounds_mm':bounds_mm(o)} for o in rails]
    mobile_json=[{'name':o.name,'bounds_mm':bounds_mm(o)} for o in mobile_objects]
    report={
      'schema_version':'1.0','study':'front_arm_v5_y100_transverse_carriage_concept_v1',
      'status':'CONCEPT_BUILT_WITH_412_STATE_GEOMETRY_SCREEN',
      'source_scene':str(SOURCE.relative_to(ROOT)),
      'source_scene_sha256_before':source_sha,
      'output_scene':str(OUTPUT.relative_to(ROOT)),
      'method':{
        'coordinates':'nominal world millimetres; converted once to Blender metres',
        'rail_envelope':'20x20 mm cross-section, Z56..140 mm; packaging proxy only',
        'guide_block_envelope':'34x34x16 mm with 21x21 mm square pass-through; generic proxy only',
        'collision_method':'world-space AABB broad phase, Blender BVH candidate pairs, triangle-triangle SAT',
        'motion_replay':'same seven V5 pose families and increments as wide-guide package screen',
        'intentional_contact_pairs_excluded_from_collision_screen':['stanchion A / pivot carrier plate','stanchion B / pivot carrier plate'],
        'nominal_body_envelope_mm':NOMINAL_ENVELOPE,
      },
      'layout':{
        'axis':'transverse Y','rail_center_spacing_mm':PITCH,'rail_centers_xy_mm':[[RAIL_X,y] for y in RAIL_YS],
        'rail_z_span_mm':RAIL_Z,'rail_objects':rails_json,'foot_adapters':pads_json,
        'guide_blocks':{'objects':[x for x in mobile_json if 'Guide_Block' in x['name']],
            'outer_dimensions_mm':[34.0,34.0,16.0],'inner_square_window_mm':[21.0,21.0],
            'rail_envelope_mm':[20.0,20.0],'nominal_radial_side_clearance_mm':0.5},
        'moving_yoke':{'object':yoke.name,'dimensions_mm':[52.0,128.0,8.0],
            'bounds_mm':bounds_mm(yoke),'rail_windows_mm':[21.5,21.5],
            'central_screw_bore_diameter_mm':6.6,'status':'not sized for stiffness, strength or fatigue'},
        'pivot_connection':{'stanchions':[{'name':o.name,'bounds_mm':bounds_mm(o)} for o in stanchions],
            'contact_surface_each_mm2':72.0,'boss_bounds_mm':boss_b,
            'clearance_screen':clearances,
            'connection_type':'mated nominal faces only; welds/bolts/retention not defined'},
        'drive_nut':{'nut_block':nut.name,'adapter_shim':shim.name,
            'screw_proxy':screw.name,'thread_modelled':False,'thrust_bearing_or_motor_defined':False},
        'host_geometry':{'crossmember_bounds_mm':cross_b,'crossmember_top_z_mm':cross_b[2][1],
            'rail_foot_bottom_z_mm':RAIL_Z[0],'foot_transition_height_mm':8.0,
            'physical_crossmember_section_verified':False,'mounting_permissions_verified':False},
        'pad_support_projection':pad_support,
        'lock_zones':{'service_lock_markers':[f'V5_Y100_Service_Lock_Zone_{x}_DATUM_ONLY' for x in ('A','B')],
            'full_stroke_fall_catch_markers':[f'V5_Y100_Full_Stroke_Fall_Catch_Zone_{x}_DATUM_ONLY' for x in ('A','B')],
            'hardware_selected':False,'continuous_full_stroke_mechanism_defined':False,
            'markers_are_geometry_only':True},
      },
      'mating_interfaces':mating,
      'stowed_geometry_screen':{'mobile_to_static_scene':stowed_static_screen,
          'fixed_pad_to_static_scene_excluding_crossmember':pad_static_screen,
          'mobile_to_moving_boom_excluding_intended_plate_contacts':stowed_moving_screen,
          'screen_excludes_fixed_rail_envelopes_because_they_run_inside_guide_block_windows':True},
      'motion_sweep':{**sweep,'states_by_phase':phase_counts,
          'expected_states':412,'all_expected_states_checked':sweep['checked_states']==412,
          'collision_free_all_sampled_states':sweep['static_intersections']==0 and sweep['moving_boom_intersections']==0},
      'authorization':{'architecture_selected':False,'rail_or_block_supplier_selected':False,
          'fasteners_or_welds_selected':False,'load_path_approved':False,'service_lock_selected':False,
          'fall_protection_selected':False,'actuator_sized':False,'fea_authorized':False,
          'manufacturing_release_authorized':False,'loaded_motion_authorized':False,'vehicle_lifting_authorized':False},
      'limitations':[
        '20x20 mm rails and 34x34x16 mm blocks are generic packaging envelopes, not supplier components or rated guides.',
        'Foot adapters contact a nominal solid crossmember block at Z48; the real chassis section, material, wall thickness and attachment permissions are unknown.',
        'The 8 mm transition is geometry only and does not establish a support subframe or load path.',
        'Stanchions are coplanar contacts to an existing pivot plate; no bolts, welds, section sizing, bearing, contact pressure or fatigue design is defined.',
        'The yoke, stanchions and blocks have no verified stiffness, strength, buckling, fatigue, weld/bolt design or manufacturing geometry.',
        'The screw remains a smooth Ø6 proxy; no thread, nut specification, thrust bearing, motor, gearbox or anti-backdrive device is designed.',
        'Service-lock and fall-catch positions are empty datums only; no lock mechanism or continuous independent protection is modelled.',
        'The 412 states are discrete pose samples and do not prove continuous collision-free movement, deformation clearance or motion under load.',
        'This concept cannot authorize a vehicle lift, loading, fabrication or FEA release.',
      ],
      'outputs':{'builder':str(Path(__file__).relative_to(ROOT)),'report':str(REPORT.relative_to(ROOT)),
          'render':str(RENDER.relative_to(ROOT))},
      'source_scene_modified':False,
      'removed_old_carriage_objects':removed_old,
    }
    REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print('Y100_PADS',pad_support)
    print('BOSS_CLEARANCE',clearances)
    print('STOWED_STATIC',stowed_static_screen)
    print('STOWED_PAD_STATIC',pad_static_screen)
    print('STOWED_MOVING_BOOM',stowed_moving_screen)
    print('MOTION_COUNTS',phase_counts)
    print('MOTION_SWEEP',sweep)
    print('OUTPUT_SCENE',OUTPUT)
    print('REPORT',REPORT)
    print('RENDER',RENDER)

if __name__=='__main__':
    main()
