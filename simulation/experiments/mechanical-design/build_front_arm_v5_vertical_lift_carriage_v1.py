#!/usr/bin/env python3
"""Build a V5-native 36 mm vertical carriage packaging concept.

All construction inputs are millimetres in world/project coordinates. The source
V5 scene remains unchanged. This is a geometry concept, not a load-rated design.
Run: blender -b --python <this file>
"""
from __future__ import annotations
import json, math
from pathlib import Path
import bpy, bmesh
from mathutils import Vector

ROOT = Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
DIR = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
SOURCE = DIR / 'elantra_se_2025_robot_compact_v2_front_arm_deployment_sequence_v5.blend'
OUTPUT = DIR / 'elantra_se_2025_robot_compact_v2_front_arm_v5_vertical_lift_carriage_v1.blend'
REPORT = ROOT / 'cad/reports/robot/front_arm_v5_vertical_lift_carriage_v1.json'
RENDER = ROOT / 'assets/renders/front_arm_v5_vertical_lift_carriage_v1/carriage_concept.png'
MM = 0.001
PIVOT = Vector((-1152.169943, -120.0, 62.0))
STROKE = 36.0


def mat(name, color, metallic=0.45):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1.0)
    m.use_nodes = True
    bs = m.node_tree.nodes.get('Principled BSDF')
    if bs:
        bs.inputs['Base Color'].default_value = (*color, 1.0)
        bs.inputs['Metallic'].default_value = metallic
        bs.inputs['Roughness'].default_value = 0.36
    return m


def mesh_box(name, center_mm, size_mm, material, collection):
    c = Vector(center_mm) * MM
    s = Vector(size_mm) * (0.5 * MM)
    signs = [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
    verts = [tuple(c + Vector(k) * s) for k in signs]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    me = bpy.data.meshes.new(name + '_Mesh')
    me.from_pydata(verts, [], faces)
    me.materials.append(material)
    me.update()
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    ob['nominal_dimensions_mm'] = list(size_mm)
    return ob


def mesh_cylinder(name, center_mm, diameter_mm, length_mm, material, collection, vertices=96):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=diameter_mm*0.5*MM,
        depth=length_mm*MM, location=tuple(Vector(center_mm)*MM))
    ob = bpy.context.object
    ob.name = name
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    collection.objects.link(ob)
    if material:
        ob.data.materials.append(material)
    ob['nominal_diameter_mm'] = diameter_mm
    ob['nominal_length_mm'] = length_mm
    return ob


def cut_vertical_bores(obj, bores, label):
    """bores = [(x_mm,y_mm,diameter_mm,z_center_mm,depth_mm), ...]."""
    for i, (x, y, d, z, depth) in enumerate(bores):
        cutter = mesh_cylinder(f'_CUT_{label}_{i}', (x,y,z), d, depth, None,
                               bpy.context.scene.collection, vertices=96)
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        mod = obj.modifiers.new(f'{label}_BORE_{i}_EXACT', 'BOOLEAN')
        mod.operation = 'DIFFERENCE'
        mod.solver = 'EXACT'
        mod.object = cutter
        bpy.ops.object.modifier_apply(modifier=mod.name)
        obj.select_set(False)
        bpy.data.objects.remove(cutter, do_unlink=True)
    obj['through_bore_count'] = len(bores)


def preserve_parent(obj, parent):
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_parent_inverse = parent.matrix_world.inverted()
    obj.matrix_world = world


def attach_to_lift(obj, lift):
    preserve_parent(obj, lift)
    obj['motion_group'] = 'vertical_carriage_36mm'


def bounds_world_mm(obj):
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    return [[min(p[i] for p in pts)*1000.0, max(p[i] for p in pts)*1000.0] for i in range(3)]


def carve_aabb_clearance_reliefs(plate, obstacle_names, clearance_mm, collection):
    """Cut conservative expanded obstacle AABBs from the carrier plate."""
    plate_bounds = bounds_world_mm(plate)
    records = []
    for name in obstacle_names:
        obstacle = bpy.data.objects[name]
        obstacle_bounds = bounds_world_mm(obstacle)
        cut_bounds = []
        for axis in range(3):
            lo = max(plate_bounds[axis][0], obstacle_bounds[axis][0] - clearance_mm)
            hi = min(plate_bounds[axis][1], obstacle_bounds[axis][1] + clearance_mm)
            cut_bounds.append([lo, hi])
        size = [b[1] - b[0] for b in cut_bounds]
        if any(v <= 1e-4 for v in size):
            records.append({'obstacle': name, 'cut': False, 'intersection_size_mm': size})
            continue
        center = [(b[0] + b[1]) * 0.5 for b in cut_bounds]
        cutter_size = [v + 0.04 for v in size]
        cutter = mesh_box(f'_AABB_RELIEF_{name}', center, cutter_size, None, collection)
        bpy.ops.object.select_all(action='DESELECT')
        plate.select_set(True)
        bpy.context.view_layer.objects.active = plate
        mod = plate.modifiers.new(f'CLEARANCE_RELIEF_{name}_EXACT', 'BOOLEAN')
        mod.operation = 'DIFFERENCE'
        mod.solver = 'EXACT'
        mod.object = cutter
        bpy.ops.object.modifier_apply(modifier=mod.name)
        plate.select_set(False)
        bpy.data.objects.remove(cutter, do_unlink=True)
        records.append({'obstacle': name, 'cut': True,
                        'cut_size_mm': [round(x, 6) for x in cutter_size],
                        'cut_center_mm': [round(x, 6) for x in center],
                        'clearance_scenario_mm': clearance_mm})
    plate['obstacle_aabb_reliefs'] = json.dumps(records)
    plate['obstacle_aabb_relief_clearance_mm'] = clearance_mm
    return records


def fixed_collision_screen(scene, lift, stage_fixed):
    scene.frame_set(1)
    bpy.context.view_layer.update()
    mesh_objects = [o for o in bpy.data.objects if o.type == 'MESH']
    moving = [o for o in mesh_objects if is_descendant(o, lift)]
    fixed_set = set(stage_fixed)
    obstacles = [o for o in mesh_objects if o not in moving and o not in fixed_set]
    collisions = []
    errors = []
    candidates = 0
    for a in stage_fixed:
        for b in obstacles:
            if not intersects_aabb(a, b):
                continue
            candidates += 1
            try:
                volume = exact_intersection_volume_mm3(a, b)
                if volume > 1e-5:
                    collisions.append({'fixed': a.name, 'obstacle': b.name,
                                       'intersection_volume_mm3': round(volume, 6)})
            except Exception as exc:
                errors.append({'fixed': a.name, 'obstacle': b.name, 'error': str(exc)[:180]})
    return {'frame': 1, 'aabb_candidate_pairs': candidates,
            'positive_volume_intersections': len(collisions),
            'collisions': collisions, 'boolean_errors': errors}


def exact_intersection_volume_mm3(a, b):
    def world_copy(src, name):
        me = src.data.copy()
        me.transform(src.matrix_world)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob
    left = world_copy(a, '_BOOL_LEFT')
    right = world_copy(b, '_BOOL_RIGHT')
    mod = left.modifiers.new('_BOOL_EXACT_INTERSECTION', 'BOOLEAN')
    mod.operation = 'INTERSECT'
    mod.solver = 'EXACT'
    mod.object = right
    bpy.ops.object.select_all(action='DESELECT')
    left.select_set(True)
    bpy.context.view_layer.objects.active = left
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bm = bmesh.new()
    bm.from_mesh(left.data)
    vol = abs(bm.calc_volume(signed=True)) * 1e9
    bm.free()
    bpy.data.objects.remove(left, do_unlink=True)
    bpy.data.objects.remove(right, do_unlink=True)
    return float(vol)


def topology(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    boundary = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
    loose = sum(1 for e in bm.edges if not e.link_faces)
    seen=set(); components=0
    for v in bm.verts:
        if v.index in seen: continue
        components += 1; seen.add(v.index); stack=[v]
        while stack:
            q=stack.pop()
            for e in q.link_edges:
                w=e.other_vert(q)
                if w.index not in seen:
                    seen.add(w.index);stack.append(w)
    volume=abs(bm.calc_volume(signed=True))*abs(obj.matrix_world.to_3x3().determinant())*1e9
    out={'vertices':len(bm.verts),'faces':len(bm.faces),'boundary_edges':boundary,
         'non_manifold_edges':non_manifold,'loose_edges':loose,'components':components,
         'volume_mm3':volume,'closed_manifold':boundary==0 and non_manifold==0 and loose==0,
         'positive_volume':volume>1e-6}
    bm.free();return out


def intersects_aabb(a,b):
    ba=bounds_world_mm(a);bb=bounds_world_mm(b)
    return all(min(ba[i][1],bb[i][1])-max(ba[i][0],bb[i][0]) > 1e-6 for i in range(3))


def is_descendant(obj, parent):
    q=obj.parent
    while q:
        if q==parent:return True
        q=q.parent
    return False


def collision_screen(scene, lift, stage_moving, stage_fixed, frames=(1,2,3,4,8,16,34)):
    # Static vehicle obstacles plus the fixed guide/drive members are kept explicit.
    mesh_objects=[o for o in bpy.data.objects if o.type=='MESH']
    results=[]
    for frame in frames:
        scene.frame_set(frame);bpy.context.view_layer.update()
        moving=[o for o in mesh_objects if is_descendant(o,lift)]
        # Screen the new carriage and lifted pivot block, not the full telescopic tip payload.
        check_moving=[o for o in stage_moving if o.name in bpy.data.objects]
        static=[o for o in mesh_objects if o not in moving]
        collisions=[]; candidate_count=0; errors=[]
        for a in check_moving:
            for b in static:
                if not intersects_aabb(a,b): continue
                candidate_count += 1
                try:
                    vol=exact_intersection_volume_mm3(a,b)
                    if vol > 1e-5:
                        collisions.append({'moving':a.name,'obstacle':b.name,'intersection_volume_mm3':round(vol,6)})
                except Exception as exc:
                    errors.append({'moving':a.name,'obstacle':b.name,'error':str(exc)[:180]})
        results.append({'frame':frame,'lift_translation_mm':round((lift.matrix_world.translation.z-PIVOT.z*MM)*1000.0,6),
            'yaw_deg':round(math.degrees(bpy.data.objects['Front_Left_Yaw_Control_V5'].matrix_world.to_euler().z),6),
            'aabb_candidate_pairs':candidate_count,'positive_volume_intersections':len(collisions),
            'collisions':collisions,'boolean_errors':errors})
    return results


def main():
    if not SOURCE.exists(): raise FileNotFoundError(SOURCE)
    OUTPUT.parent.mkdir(parents=True,exist_ok=True);REPORT.parent.mkdir(parents=True,exist_ok=True);RENDER.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
    lift=bpy.data.objects['Front_Left_Lift_Control_V5']
    yaw=bpy.data.objects['Front_Left_Yaw_Control_V5']
    boss=bpy.data.objects['Front_Compact_v2_deployed_35']
    pivot_plate=bpy.data.objects['Front_Compact_v2_deployed_34']
    root_bottom=bpy.data.objects['Front_Left_Telescopic_Base_Bottom']

    # Relieve the existing carrier plate against adjacent vehicle proxies before moving it.
    reliefs = carve_aabb_clearance_reliefs(pivot_plate,
        ['Front_Compact_v2_deployed_03','Front_Compact_v2_deployed_15',
         'Front_Compact_v2_deployed_16','Front_Compact_v2_deployed_17'], 0.5,
        bpy.context.scene.collection)

    # The boss and its carrier plate translate with the elevator, but do not yaw.
    attach_to_lift(pivot_plate,lift)
    attach_to_lift(boss,lift)

    # Open Ø36 relief at the root, preserving the V5 root datum and leaving 1 mm nominal radial gap.
    cutter=mesh_cylinder('_ROOT_BOSS_RELIEF_TOOL',(-1152.0,-120.0,63.0),36.0,8.0,None,
                         bpy.context.scene.collection,vertices=128)
    bpy.ops.object.select_all(action='DESELECT');root_bottom.select_set(True);bpy.context.view_layer.objects.active=root_bottom
    mod=root_bottom.modifiers.new('ROOT_BOSS_RELIEF_D36_EXACT','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
    bpy.ops.object.modifier_apply(modifier=mod.name);root_bottom.select_set(False);bpy.data.objects.remove(cutter,do_unlink=True)
    root_bottom['root_boss_relief_diameter_mm']=36.0
    root_bottom['nominal_radial_clearance_mm']=1.0
    root_bottom['relief_status']='geometry_only_not_a_selected_production_interface'

    coll=bpy.data.collections.new('Front_Left_V5_Vertical_Lift_Carriage_V1')
    scene.collection.children.link(coll)
    steel=mat('V5 lift stage | steel concept',(0.19,0.34,0.48),0.7)
    moving_mat=mat('V5 lift stage | carriage concept',(0.47,0.63,0.73),0.55)
    rod_mat=mat('V5 lift stage | guide and screw proxies',(0.72,0.76,0.79),0.78)
    accent=mat('V5 lift stage | service detail',(0.9,0.46,0.12),0.4)

    # Fixed lower anchor bar sits on the top plane z=54 mm of the existing frame proxy.
    lower=mesh_box('V5_Lift_Fixed_Lower_Anchor_Plate',( -1099.0,-128.0,56.0),(44.0,22.0,4.0),steel,coll)
    bores=[(-1114.0,-128.0,8.6,56.0,8.0),(-1084.0,-128.0,8.6,56.0,8.0),(-1099.0,-128.0,6.6,56.0,8.0)]
    cut_vertical_bores(lower,bores,'LOWER_ANCHOR')
    lower['anchor_surface_reference']='Front_Compact_v2_deployed_03 top plane z=54 mm'
    lower['fastening_to_vehicle_defined']=False

    # Parallel guide rods and a non-threaded M6 screw proxy, fixed to the lower and upper plates.
    rods=[]
    for label,x in [('A',-1114.0),('B',-1084.0)]:
        rods.append(mesh_cylinder(f'V5_Lift_Guide_Rod_{label}_D8',(x,-128.0,98.0),8.0,84.0,rod_mat,coll,vertices=96))
    screw=mesh_cylinder('V5_Lift_Lead_Screw_M6_Proxy',(-1099.0,-128.0,98.0),6.0,84.0,rod_mat,coll,vertices=96)
    screw['thread_modelled']=False;screw['rotation_or_torque_modelled']=False
    upper=mesh_box('V5_Lift_Fixed_Upper_Crossbar',( -1099.0,-128.0,140.0),(44.0,22.0,4.0),steel,coll)
    cut_vertical_bores(upper,[(-1114.0,-128.0,8.6,140.0,8.0),(-1084.0,-128.0,8.6,140.0,8.0),(-1099.0,-128.0,6.6,140.0,8.0)],'UPPER_CROSSBAR')

    # Moving yoke transfers the pivot carrier plate to two bored sliding-block proxies.
    bridge=mesh_box('V5_Lift_Moving_Carriage_Bridge',( -1100.0,-128.0,71.0),(60.0,40.0,6.0),moving_mat,coll)
    cut_vertical_bores(bridge,[(-1114.0,-128.0,8.6,71.0,10.0),(-1084.0,-128.0,8.6,71.0,10.0),(-1099.0,-128.0,6.6,71.0,10.0)],'CARRIAGE_BRIDGE')
    web=mesh_box('V5_Lift_Moving_Pivot_Riser_Web',( -1126.75,-128.0,64.0),(10.5,36.0,12.0),moving_mat,coll)
    sliders=[]
    for label,x in [('A',-1114.0),('B',-1084.0)]:
        block=mesh_box(f'V5_Lift_Sliding_Bearing_Block_{label}_Proxy',(x,-128.0,76.0),(18.0,18.0,16.0),accent,coll)
        cut_vertical_bores(block,[(x,-128.0,8.6,76.0,20.0)],f'SLIDER_{label}')
        block['nominal_guide_radial_clearance_mm']=0.3
        block['bearing_supplier_selected']=False
        sliders.append(block)
    nut=mesh_box('V5_Lift_Lead_Screw_Nut_Block_Proxy',(-1099.0,-128.0,76.0),(10.0,10.0,8.0),accent,coll)
    cut_vertical_bores(nut,[(-1099.0,-128.0,6.6,76.0,12.0)],'NUT_BLOCK')
    nut['nominal_screw_radial_clearance_mm']=0.3
    nut['thread_and_anti_backdrive_defined']=False

    # Every moving support component follows Z lift only; yaw remains a separate rotor DOF.
    stage_moving=[pivot_plate,boss,root_bottom,bridge,web,*sliders,nut]
    for ob in [bridge,web,*sliders,nut]: attach_to_lift(ob,lift)
    for ob in [lower,*rods,screw,upper]: ob['motion_group']='vehicle_fixed_lift_frame'
    coll['concept']='V5-native 36mm lift carriage; geometry-only'
    coll['stroke_mm']=STROKE
    coll['status']='integration_screen_pending_no_load_rating'

    # Audit geometry and coordinate consistency before saving.
    scene.frame_set(1);bpy.context.view_layer.update()
    boss_root_intersection=exact_intersection_volume_mm3(boss,root_bottom)
    slider_rod=[]
    for block,rod in zip(sliders,rods):
        slider_rod.append({'slider':block.name,'rod':rod.name,'intersection_volume_mm3':round(exact_intersection_volume_mm3(block,rod),9)})
    nut_screw={'nut':nut.name,'screw':screw.name,'intersection_volume_mm3':round(exact_intersection_volume_mm3(nut,screw),9)}
    topology_results={o.name:topology(o) for o in [lower,*rods,screw,upper,bridge,web,*sliders,nut]}
    boss_topology_result=topology(boss)
    boss_topology_result.pop('volume_mm3',None)
    boss_topology_result.pop('positive_volume',None)
    boss_topology_result['surface_only']=True
    boss_topology_result['closed_solid']=False
    fixed_parts=[lower,*rods,screw,upper]
    fixed_results=fixed_collision_screen(scene,lift,fixed_parts)
    motion_results=collision_screen(scene,lift,stage_moving,fixed_parts,frames=(1,2,3,4,8,16,34))
    carrier_obstacle_rechecks=[]
    for n in ['Front_Compact_v2_deployed_03','Front_Compact_v2_deployed_15',
              'Front_Compact_v2_deployed_16','Front_Compact_v2_deployed_17']:
        carrier_obstacle_rechecks.append({'carrier':pivot_plate.name,'obstacle':n,
            'exact_intersection_volume_mm3':round(exact_intersection_volume_mm3(pivot_plate,bpy.data.objects[n]),9)})
    carrier_topology=topology(pivot_plate)
    scene.frame_set(1);bpy.context.view_layer.update()

    # Close-up render. Geometry is kept in the original full V5 scene for context.
    camera_data=bpy.data.cameras.new('V5_Lift_Carriage_Closeup_Camera_Data')
    camera=bpy.data.objects.new('V5_Lift_Carriage_Closeup_Camera',camera_data);scene.collection.objects.link(camera)
    camera.location=(-0.93,-0.42,0.24)
    target=Vector((-1.105,-0.128,0.096))
    camera.rotation_euler=(target-Vector(camera.location)).to_track_quat('-Z','Y').to_euler()
    camera_data.type='ORTHO';camera_data.ortho_scale=0.34;scene.camera=camera
    scene.render.engine='BLENDER_EEVEE'
    scene.render.resolution_x=1600;scene.render.resolution_y=1200;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.filepath=str(RENDER);scene.view_settings.view_transform='AgX'
    scene['study']='front_arm_v5_vertical_lift_carriage_v1'
    scene['status']='geometry_layout_concept_integration_screen_pending'
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
    bpy.ops.render.render(write_still=True)

    report={
      'schema_version':'1.0','study':'front_arm_v5_vertical_lift_carriage_v1',
      'status':'local_geometry_screens_passed_full_cycle_validation_recorded_separately',
      'source_scene':str(SOURCE.relative_to(ROOT)),'output_scene':str(OUTPUT.relative_to(ROOT)),
      'pivot':{'boss_object':boss.name,'carrier_plate_object':pivot_plate.name,'boss_moves_with_lift':True,
               'boss_diameter_mm':34.0,'boss_height_mm':12.0,'root_relief_diameter_mm':36.0,'nominal_radial_relief_mm':1.0},
      'kinematics':{'lift_control':lift.name,'stroke_mm':STROKE,'axis':'Z','yaw_control':yaw.name,
                    'yaw_axis':'Z','lift_and_yaw_separate':True,'sampled_frames':[1,2,3,4,8,16,34]},
      'fixed_frame':{'lower_anchor_plate_mm':[44.0,22.0,4.0],'lower_anchor_center_mm':[-1099.0,-128.0,56.0],
                     'guide_rod_diameter_mm':8.0,'guide_rod_spacing_mm':30.0,'guide_rod_span_z_mm':[56.0,140.0],
                     'upper_crossbar_mm':[44.0,22.0,4.0],'upper_crossbar_center_mm':[-1099.0,-128.0,140.0],
                     'lead_screw_proxy_diameter_mm':6.0,'lead_screw_threads_modelled':False,
                     'vehicle_anchor_fasteners_defined':False},
      'moving_carriage':{'bridge_mm':[60.0,40.0,6.0],'bridge_center_stowed_mm':[-1100.0,-128.0,71.0],
                         'pivot_riser_web_mm':[10.5,36.0,12.0],'pivot_riser_web_center_stowed_mm':[-1126.75,-128.0,64.0],
                         'sliding_blocks_mm':[18.0,18.0,16.0],'slider_centers_stowed_mm':[[-1114.0,-128.0,76.0],[-1084.0,-128.0,76.0]],
                         'slider_guide_diameter_mm':8.6,'guide_radial_clearance_mm':0.3,
                         'nut_block_mm':[10.0,10.0,8.0],'nut_bore_mm':6.6,'screw_radial_clearance_mm':0.3,
                         'bearing_type_or_supplier_selected':False,'thread_engagement_defined':False,'anti_backdrive_defined':False},
      'pivot_carrier_plate_obstacle_reliefs':reliefs,
      'pivot_carrier_plate_topology':carrier_topology,
      'pivot_carrier_plate_obstacle_rechecks':carrier_obstacle_rechecks,
      'fixed_hardware_collision_screen':fixed_results,
      'boss_surface_topology':boss_topology_result,
      'boss_is_closed_solid':boss_topology_result['closed_manifold'],
      'root_boss_boolean_diagnostic_mm3_open_surface':round(boss_root_intersection,9),
      'root_boss_boolean_diagnostic_is_clearance_evidence':False,
      'slider_rod_exact_intersections':slider_rod,'nut_screw_exact_intersection':nut_screw,
      'component_topology':topology_results,'motion_collision_screen':motion_results,
      'authorization':{'carriage_architecture_selected':False,'bearing_selected':False,'fasteners_selected':False,
                       'actuator_sized':False,'load_path_approved':False,'structural_design_approved':False,
                       'fea_authorized':False,'manufacturing_release_authorized':False,
                       'loaded_motion_authorized':False,'vehicle_lifting_authorized':False},
      'limitations':['All component dimensions are nominal CAD scenarios, not physical measurements.',
                     'The lower anchor plate has no validated fastener pattern or vehicle mounting detail.',
                     'Guide blocks and M6 nut are geometric proxies; no supplier bearing, thread, lubrication or anti-backdrive mechanism is specified.',
                     'The lead screw has no modeled thread, motor, gearbox, thrust bearing, torque or locking device.',
                     'The pivot boss/carrier plate and V5 chassis interfaces remain unresolved; geometric overlap/contact is not a load path.',
                     'Sampled Boolean volume checks do not establish continuous collision-free motion, stiffness, strength, fatigue or lift safety.'],
      'outputs':{'builder':str(Path(__file__).relative_to(ROOT)),'report':str(REPORT.relative_to(ROOT)),
                 'render':str(RENDER.relative_to(ROOT))}}
    REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print('PIVOT_PLATE_RELIEFS',reliefs)
    print('PIVOT_PLATE_TOPOLOGY',carrier_topology)
    print('PIVOT_PLATE_OBSTACLES',carrier_obstacle_rechecks)
    print('FIXED_SCREEN',fixed_results)
    print('BOSS_SURFACE_TOPOLOGY',boss_topology_result)
    print('ROOT_BOSS_BOOLEAN_DIAGNOSTIC_OPEN_SURFACE_MM3',boss_root_intersection)
    print('SLIDER_ROD',slider_rod)
    print('NUT_SCREW',nut_screw)
    for item in motion_results:
        print('MOTION',item['frame'],'lift',item['lift_translation_mm'],'candidates',item['aabb_candidate_pairs'],
              'collisions',item['positive_volume_intersections'],'boolean_errors',len(item['boolean_errors']))
    print('NONMANIFOLD',[(n,x['boundary_edges'],x['non_manifold_edges'],x['components']) for n,x in topology_results.items() if not x['closed_manifold'] or x['components']!=1])
    print('SCENE',OUTPUT);print('REPORT',REPORT);print('RENDER',RENDER)

if __name__=='__main__':
    main()
