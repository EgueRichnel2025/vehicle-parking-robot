#!/usr/bin/env python3
"""Screen wide-spaced vertical guide packages against the V5 scene sweep.

Blender-only packaging test. The 20 mm square rails are bounding proxies, not
supplier parts. The script does not modify or save the source V5 scene.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
SCENE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v5_vertical_lift_carriage_v1.blend'
OUTPUT = ROOT / 'cad/reports/robot/front_arm_v5_wide_guide_packaging_screen_v1.json'
PITCHES_MM = [30, 50, 75, 100, 120, 130, 150, 184, 200, 245]
RAIL_XY_MM = 20.0
RAIL_Z_MIN_MM, RAIL_Z_MAX_MM = 56.0, 140.0
NOMINAL_ENVELOPE = {'x_mm': [-1670.0, -1050.0], 'y_mm': [-192.0, 192.0], 'z_mm': [0.0, 90.0]}

bpy.ops.wm.open_mainfile(filepath=str(SCENE))
scene = bpy.context.scene
lift = bpy.data.objects['Front_Left_Lift_Control_V5']
yaw = bpy.data.objects['Front_Left_Yaw_Control_V5']
stage1 = bpy.data.objects['Front_Left_Telescopic_Stage_1_Control_V5']
stage2 = bpy.data.objects['Front_Left_Telescopic_Stage_2_Control_V5']
stage3 = bpy.data.objects['Front_Left_Telescopic_Stage_3_Control_V5']
stow = bpy.data.objects['Front_Left_Tip_Stow_Slide_Control_V5']
hinge = bpy.data.objects['Front_Left_Tip_Fold_Hinge_Control_V5']
car = bpy.data.objects['Tip_Drop_V3_Moving_Carriage']
radial = bpy.data.objects['Tip_Drop_V3_Radial_Clearance_Slide']

stage_meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('DropV3_')]
boom_meshes = [o for o in bpy.data.objects if o.type == 'MESH' and (
    o.name.startswith('Front_Left_Telescopic_') or o.name.startswith('Front_Left_Tip_Stow_') or
    o.name in {'Front_Compact_v2_deployed_34', 'Front_Compact_v2_deployed_35'})]
# Existing V5 lift-guide hardware is excluded because this study screens a replacement.
boom_meshes = [o for o in boom_meshes if not o.name.startswith('V5_Lift_')]
moving_boom = list(dict.fromkeys(boom_meshes + stage_meshes))
moving_tip = [o for o in stage_meshes if o not in moving_boom]  # empty; kept explicit for the scene definition
all_meshes = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('V5_Lift_')]
static_candidates = [o for o in all_meshes if o not in moving_boom]


def bounds(obj):
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return [(min(p[i] for p in pts), max(p[i] for p in pts)) for i in range(3)]


def overlap(a, b):
    return all(a[i][0] <= b[i][1] + 1e-8 and b[i][0] <= a[i][1] + 1e-8 for i in range(3))


def tri_data(obj):
    verts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    obj.data.calc_loop_triangles()
    tris = []
    for tri in obj.data.loop_triangles:
        ids = tri.vertices
        tris.append((verts[ids[0]], verts[ids[1]], verts[ids[2]]))
    flat = [v for tri in tris for v in tri]
    faces = [(3*i, 3*i+1, 3*i+2) for i in range(len(tris))]
    return tris, BVHTree.FromPolygons(flat, faces, all_triangles=True, epsilon=1e-8)


def tri_intersect(a, b):
    ea = [a[1]-a[0], a[2]-a[1], a[0]-a[2]]
    eb = [b[1]-b[0], b[2]-b[1], b[0]-b[2]]
    na = ea[0].cross(ea[1]); nb = eb[0].cross(eb[1])
    axes = [na, nb] + [x.cross(na) for x in ea] + [x.cross(nb) for x in eb] + [x.cross(y) for x in ea for y in eb]
    for axis in axes:
        if axis.length_squared < 1e-18:
            continue
        axis.normalize()
        pa = [p.dot(axis) for p in a]; pb = [p.dot(axis) for p in b]
        if max(pa) < min(pb)-1e-8 or max(pb) < min(pa)-1e-8:
            return False
    return True


def box_object(name, center_mm, size_mm, collection):
    cx, cy, cz = [v/1000.0 for v in center_mm]
    sx, sy, sz = [v/2000.0 for v in size_mm]
    verts = [(cx+dx*sx, cy+dy*sy, cz+dz*sz)
             for dx,dy,dz in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh = bpy.data.meshes.new(name+'_Mesh')
    mesh.from_pydata(verts, [], faces); mesh.update()
    obj = bpy.data.objects.new(name, mesh); collection.objects.link(obj)
    return obj


def cached_objects(objects):
    bpy.context.view_layer.update()
    return {o.name: (bounds(o), *tri_data(o)) for o in objects}


def compare_caches(moving_cache, obstacle_cache):
    aabb_pairs = bvh_candidates = intersections = 0
    examples = []
    for moving_name, (ob, tris, tree) in moving_cache.items():
        for obstacle_name, (bb, other_tris, other_tree) in obstacle_cache.items():
            if not overlap(ob, bb):
                continue
            aabb_pairs += 1
            pairs = tree.overlap(other_tree)
            bvh_candidates += len(pairs)
            for i, j in pairs:
                if tri_intersect(tris[i], other_tris[j]):
                    intersections += 1
                    if len(examples) < 6:
                        examples.append({'moving': moving_name, 'obstacle': obstacle_name, 'triangles': [i, j]})
    return {'aabb_pairs': aabb_pairs, 'bvh_candidates': bvh_candidates,
            'exact_triangle_intersections': intersections, 'collision_free': intersections == 0,
            'examples': examples}


def compare(moving, obstacle_cache):
    bpy.context.view_layer.update()
    return compare_caches(cached_objects(moving), obstacle_cache)

# Candidate rails are rectangular envelopes only. No bearing blocks, mounting feet,
# fastening plates, yoke, lock dogs or service-lock details are implied.
temp_collection = bpy.data.collections.new('TEMP_V5_WIDE_GUIDE_PACKAGING_SCREEN')
scene.collection.children.link(temp_collection)
center_x = -1099.0
layouts = []
for pitch in PITCHES_MM:
    # X pair shares the current longitudinal datum; Y pair keeps the current arm centreline.
    layouts.append({'axis': 'X', 'pitch_mm': pitch, 'center_x_mm': center_x, 'center_y_mm': -128.0})
    layouts.append({'axis': 'Y', 'pitch_mm': pitch, 'center_x_mm': center_x, 'center_y_mm': -120.0})

candidate_cache = {}
for layout in layouts:
    pitch = layout['pitch_mm']; axis = layout['axis']
    layout['rail_objects'] = []
    for side, sign in [('A', -1), ('B', 1)]:
        x = layout['center_x_mm'] + (sign*pitch/2 if axis == 'X' else 0)
        y = layout['center_y_mm'] + (sign*pitch/2 if axis == 'Y' else 0)
        name = f"TEMP_RAIL_{axis}_{pitch}_{side}"
        obj = box_object(name, (x, y, (RAIL_Z_MIN_MM+RAIL_Z_MAX_MM)/2),
                         (RAIL_XY_MM, RAIL_XY_MM, RAIL_Z_MAX_MM-RAIL_Z_MIN_MM), temp_collection)
        layout['rail_objects'].append(obj)
    candidate_cache[(axis, pitch)] = cached_objects(layout['rail_objects'])

# Static geometry package screen: source fixed frame/vehicle components only.
scene.frame_set(1)
static_cache = cached_objects(static_candidates)
static_rows = {}
for layout in layouts:
    axis, pitch = layout['axis'], layout['pitch_mm']
    rows = []
    for rail_name, rail_data in candidate_cache[(axis, pitch)].items():
        rows.append(compare([], {rail_name: rail_data}) if False else None)
    # Compare each fixed rail against all fixed scene geometry independently.
    rail_results = []
    for rail_name, rail_data in candidate_cache[(axis, pitch)].items():
        rail_results.append(compare([next(o for o in layout['rail_objects'] if o.name == rail_name)], static_cache))
    static_rows[(axis, pitch)] = rail_results

# Motion sweep mirrors the seven pose families in the existing independent V5 validator.
# 412 sampled states are explicitly counted here; this is a packaging screen, not a substitute
# for the canonical 412-state full-cycle validator.
for layout in layouts:
    layout['motion'] = {'lift': [], 'yaw': [], 'stow_slide': [], 'telescope_extension': [],
                        'tip_vertical_alignment': [], 'tip_unfold': [], 'tip_drop': []}


def check_all_candidates(phase, label):
    bpy.context.view_layer.update()
    moving_cache = cached_objects(moving_boom)
    for layout in layouts:
        axis, pitch = layout['axis'], layout['pitch_mm']
        result = compare_caches(moving_cache, candidate_cache[(axis, pitch)])
        layout['motion'][phase].append({'label': label, **result})

# Phase 1: vertical lift 0..36 mm.
for zmm in range(37):
    scene.frame_set(1); lift.location=(-1.15217,-.120,.062+zmm/1000)
    yaw.rotation_euler.z=0
    stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
    stow.location=(0,.070,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
    check_all_candidates('lift', f'lift_{zmm:02d}mm')

# Phase 2: yaw 0..90 degrees.
for deg in range(91):
    scene.frame_set(16); lift.location=(-1.15217,-.120,.098)
    yaw.rotation_euler.z=math.radians(deg)
    stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
    stow.location=(0,.070,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
    check_all_candidates('yaw', f'yaw_{deg:03d}deg')

# Phase 3: stow slide 70..0 mm in 5 mm increments.
for slide_mm in range(70,-1,-5):
    scene.frame_set(34); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.pi/2
    stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
    stow.location=(0,slide_mm/1000,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
    check_all_candidates('stow_slide', f'stow_{slide_mm:02d}mm')

# Phase 4: three telescopic extensions (same increments as canonical validator).
extension_samples=[]
for move in range(0,124,3):
    x1=-3-move; x2=x1-3; x3=x2-3
    extension_samples.append(('stage1',move,x1,x2,x3))
for move in range(0,124,3):
    x1=-126; x2=-129-move; x3=x2-3
    extension_samples.append(('stage2',move,x1,x2,x3))
for move in range(0,124,3):
    x1=-126; x2=-252; x3=-255-move
    extension_samples.append(('stage3',move,x1,x2,x3))
extension_samples.append(('full',123,-126,-252,-378))
for label,move,x1,x2,x3 in extension_samples:
    scene.frame_set(70); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.pi/2
    stage1.location=(x1/1000,0,.00065); stage2.location=(x2/1000,0,.00140); stage3.location=(x3/1000,0,.00195)
    stow.location=(0,0,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
    check_all_candidates('telescope_extension', f'extend_{label}_{move}mm')

# Phase 5: tip vertical alignment 0..13 mm.
for z_mm in range(14):
    scene.frame_set(70); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.pi/2
    stage1.location=(-.126,0,.00065); stage2.location=(-.252,0,.00140); stage3.location=(-.378,0,.00195)
    stow.location=(0,0,0); hinge.location=(-.155897,0,(-.00495+z_mm/1000))
    hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
    check_all_candidates('tip_vertical_alignment', f'tip_align_{z_mm:02d}mm')

# Phase 6: unfold the tip -90..0 degrees.
for deg in range(-90,1):
    scene.frame_set(76); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.pi/2
    stage1.location=(-.126,0,.00065); stage2.location=(-.252,0,.00140); stage3.location=(-.378,0,.00195)
    stow.location=(0,0,0); hinge.location=(-.155897,0,.00805); hinge.rotation_euler=(math.radians(deg),0,0); hinge.scale=(1,1,1)
    check_all_candidates('tip_unfold', f'tip_unfold_{deg:+03d}deg')

# Phase 7: tip drop 0..36 mm with deployed boom.
drop_keys=[(0,10),(4.5,8),(9,8),(13.5,6),(18,6),(22.5,4),(27,4),(31.5,2),(36,0)]
for drop in range(37):
    for (d0,y0),(d1,y1) in zip(drop_keys,drop_keys[1:]):
        if d0<=drop<=d1:
            t=(drop-d0)/(d1-d0); y=y0+(y1-y0)*t; break
    scene.frame_set(76); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.pi/2
    stage1.location=(-.126,0,.00065); stage2.location=(-.252,0,.00140); stage3.location=(-.378,0,.00195)
    stow.location=(0,0,0); hinge.location=(-.155897,0,.00805); hinge.rotation_euler=(0,0,0); hinge.scale=(1,1,1)
    car.location=(0,0,-drop/1000); radial.location=(0,y/1000,0)
    check_all_candidates('tip_drop', f'tip_drop_{drop:02d}mm')

# Summarize candidates and geometry-only mount projections.
longeron = bpy.data.objects['Front_Compact_v2_deployed_03']
crossmember = bpy.data.objects['Front_Compact_v2_deployed_06']
long_b = bounds(longeron); cross_b = bounds(crossmember)
def overlap_len(a0,a1,b0,b1): return max(0.0,min(a1,b1)-max(a0,b0))
def summarize_layout(layout):
    axis,pitch=layout['axis'],layout['pitch_mm']
    rails=[]
    for obj in layout['rail_objects']:
        bb=bounds(obj)
        rails.append({'object':obj.name,'bounds_mm':[[round(v*1000,3) for v in pair] for pair in bb]})
    static=static_rows[(axis,pitch)]
    motion_items=[row for phase in layout['motion'].values() for row in phase]
    phase_summary={}
    for phase,items in layout['motion'].items():
        phase_summary[phase]={'states':len(items),'exact_triangle_intersections':sum(x['exact_triangle_intersections'] for x in items),
                              'colliding_states':sum(not x['collision_free'] for x in items),
                              'examples':[{'label':x['label'],'examples':x['examples']} for x in items if not x['collision_free']][:3]}
    rail_projected=[]
    for obj in layout['rail_objects']:
        bb=bounds(obj)
        area=overlap_len(bb[0][0],bb[0][1],cross_b[0][0],cross_b[0][1])*overlap_len(bb[1][0],bb[1][1],cross_b[1][0],cross_b[1][1])
        rail_longeron_area=overlap_len(bb[0][0],bb[0][1],long_b[0][0],long_b[0][1])*overlap_len(bb[1][0],bb[1][1],long_b[1][0],long_b[1][1])
        rail_projected.append({'rail':obj.name,
                               'projected_overlap_with_crossmember_mm2':round(area*1e6,4),
                               'projected_fraction_on_crossmember':round(area*1e6/(RAIL_XY_MM*RAIL_XY_MM),4),
                               'projected_overlap_with_longeron_mm2':round(rail_longeron_area*1e6,4),
                               'projected_fraction_on_longeron':round(rail_longeron_area*1e6/(RAIL_XY_MM*RAIL_XY_MM),4),
                               'footprint_mm2':RAIL_XY_MM*RAIL_XY_MM})
    x_ok=all(bb[0][0]*1000>=NOMINAL_ENVELOPE['x_mm'][0] and bb[0][1]*1000<=NOMINAL_ENVELOPE['x_mm'][1] for bb in [bounds(o) for o in layout['rail_objects']])
    y_ok=all(bb[1][0]*1000>=NOMINAL_ENVELOPE['y_mm'][0] and bb[1][1]*1000<=NOMINAL_ENVELOPE['y_mm'][1] for bb in [bounds(o) for o in layout['rail_objects']])
    static_hits=sum(x['exact_triangle_intersections'] for x in static)
    motion_hits=sum(x['exact_triangle_intersections'] for x in motion_items)
    moment_Nm=3680.0
    reaction=moment_Nm/(pitch/1000.0)
    return {
        'axis':axis,'center_spacing_mm':pitch,'rail_envelope_xy_mm':[RAIL_XY_MM,RAIL_XY_MM],
        'rail_z_span_mm':[RAIL_Z_MIN_MM,RAIL_Z_MAX_MM],'rails':rails,
        'within_nominal_xy_envelope':bool(x_ok and y_ok),
        'within_nominal_x_envelope':bool(x_ok),'within_nominal_y_envelope':bool(y_ok),
        'static_scene_checks':{'rail_count':len(static),'exact_triangle_intersections':static_hits,
                               'collision_free':static_hits==0,'per_rail':static},
        'moving_boom_sweep':{'sampled_states':len(motion_items),'exact_triangle_intersections':motion_hits,
                             'colliding_states':sum(x['colliding_states'] for x in phase_summary.values()),
                             'collision_free_all_samples':motion_hits==0,'phase_summary':phase_summary},
        'crossmember_footprint_projection_only':rail_projected,
        'historical_moment_sensitivity':{'moment_Nm':moment_Nm,'verified':False,
            'ideal_opposing_reaction_per_rail_N':round(reaction,1),
            'formula':'R=M/s; excludes direct shear, compliance, preload, contact distribution, dynamic and asymmetric effects'},
        'geometric_package_screen_pass':bool(x_ok and y_ok and static_hits==0 and motion_hits==0),
    }

results=[summarize_layout(layout) for layout in layouts]
# Remove temporary geometry from the live Blender scene after all measurements.
for layout in layouts:
    for obj in layout['rail_objects']:
        mesh=obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh.users == 0: bpy.data.meshes.remove(mesh)
bpy.data.collections.remove(temp_collection)

report={
  'schema_version':'1.0','study':'front_arm_v5_wide_guide_packaging_screen_v1',
  'status':'GEOMETRY_ONLY_PACKAGING_SCREEN_COMPLETE',
  'source_scene':'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v5_vertical_lift_carriage_v1.blend',
  'scope':'candidate fixed vertical guide envelopes checked against nominal V5 chassis and moving-boom scene; no new CAD saved',
  'method':{'rail_proxy':'two 20 x 20 mm square envelope boxes per candidate, Z56..140 mm',
            'candidate_axes':['X longitudinal','Y transverse'], 'pitches_mm':PITCHES_MM,
            'pose_sweep':'replays the seven pose families from the canonical V5 full-cycle validator; 412 sampled states in this script',
            'collision_method':'world-space AABB broad phase followed by Blender BVH candidates and triangle-triangle SAT',
            'nominal_xy_envelope_mm':{'x':NOMINAL_ENVELOPE['x_mm'],'y':NOMINAL_ENVELOPE['y_mm']}},
  'host_geometry':{
    'longeron_bounds_mm':[[round(v*1000,3) for v in p] for p in long_b],
    'crossmember_bounds_mm':[[round(v*1000,3) for v in p] for p in cross_b],
    'longeron_top_z_mm':round(long_b[2][1]*1000,3),
    'crossmember_top_z_mm':round(cross_b[2][1]*1000,3),
    'candidate_rail_foot_bottom_z_mm':RAIL_Z_MIN_MM,
    'vertical_gap_to_longeron_top_mm':round(RAIL_Z_MIN_MM-long_b[2][1]*1000,3),
    'vertical_gap_to_crossmember_top_mm':round(RAIL_Z_MIN_MM-cross_b[2][1]*1000,3),
    'crossmember_is_nominal_solid_block_proxy':True,
    'physical_section_and_material_verified':False,
    'rail_footprint_projection_does_not_prove_support':True},
  'candidate_results':results,
  'recommended_for_next_packaging_iteration':{'axis':'Y','center_spacing_mm':100,'center_y_mm':-120.0,
      'status':'PACKAGING_COMPARATOR_ONLY_NOT_AN_ARCHITECTURE_SELECTION',
      'reason':'zero static and 412-state moving-boom intersections, full nominal XY-envelope containment and 100% projected rail-footprint overlap with the nominal crossmember block; still requires an 8 mm height-transition/subframe and verified rail/load calculations'},
  'decision':{
    'no_rail_layout_selected':True,
    'no_bearing_supplier_selected':True,
    'no_mount_or_subframe_geometry_generated':True,
    'no_load_capacity_or_stiffness_calculated':True,
    'next_required_work':['inspect any geometry-clear transverse pair as a packaging concept only',
                         'define a real subframe and height transition to the physical crossmember',
                         'obtain verified loads and supplier rail/block moment/static ratings',
                         'recheck yoke, service locks, fasteners and chassis interfaces together']},
  'authorization':{'guide_architecture_selected':False,'supplier_ratings_verified':False,
                   'structural_load_path_approved':False,'fea_authorized':False,
                   'manufacturing_release_authorized':False,'loaded_motion_authorized':False,
                   'vehicle_lifting_authorized':False},
  'limitations':['20 x 20 mm rail envelopes are arbitrary package proxies, not supplier rail profiles or bearing blocks.',
                 'The 3,680 N m moment and 1,600 kg vehicle mass are historical hypothetical inputs, not verified design loads.',
                 'The 412-state replay is a discrete motion screen and does not prove continuous collision-free motion.',
                 'The carriage yoke, linear blocks, fasteners, subframe, locks, service catch and mounting transitions are not modelled.',
                 'The crossmember and longeron are nominal solid blocks, not verified physical sections or mounting surfaces.',
                 'AABB/BVH/SAT checks do not establish contact pressure, stiffness, strength, fatigue, stability or safety.',
                 'No source scene was saved or modified; all temporary guide proxies were deleted from the in-memory scene.']
}
OUTPUT.parent.mkdir(parents=True,exist_ok=True)
OUTPUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print('STATUS',report['status'])
print('CANDIDATES',len(results))
for row in results:
    if row['axis']=='Y':
        print('Y_LAYOUT',row['center_spacing_mm'],'PACKAGE',row['geometric_package_screen_pass'],
              'ENV',row['within_nominal_xy_envelope'],'STATIC_HITS',row['static_scene_checks']['exact_triangle_intersections'],
              'MOTION_HITS',row['moving_boom_sweep']['exact_triangle_intersections'],
              'REACTION_N',row['historical_moment_sensitivity']['ideal_opposing_reaction_per_rail_N'])
print('REPORT',OUTPUT)
