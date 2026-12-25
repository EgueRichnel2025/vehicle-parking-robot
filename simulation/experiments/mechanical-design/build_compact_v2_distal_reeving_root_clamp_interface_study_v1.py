#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a packaging-only root clamp/interface candidate for distal reeving supports."""
from __future__ import annotations
import hashlib, json, math
from pathlib import Path
import bpy, bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE_IN = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.blend'
SCENE_OUT = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_root_clamp_interface_study_v1.blend'
REPORT = ROOT / 'cad/reports/robot/compact_v2_distal_reeving_root_clamp_interface_study_v1.json'
RENDER_DIR = ROOT / 'assets/renders/compact_v2_distal_reeving_root_clamp_interface_study_v1'
MM = 0.001

# Coordinates are in the front-left yaw-rotor/root-beam local frame (millimetres).
BEAM = {'x': (0.0, 149.0), 'y': (-27.0, 27.0), 'z': (-8.0, 8.0)}
CLAMP_X = (104.0, 138.0)
CAP_Y = (-44.0, 44.0)
TOP_Z = (8.0, 11.0)
BOTTOM_Z = (-13.0, -8.0)
SIDE_NEG_Y = (-33.0, -28.0)
SIDE_POS_Y = (28.0, 33.0)
SUPPORT_Y = {'negative': (-60.0, -42.0), 'positive': (42.0, 60.0)}
SUPPORT_Z = (-19.0, -5.0)
SUPPORT_X = (128.0, 162.0)
BOLT_X = (112.0, 130.0)
BOLT_Y = (-36.0, 36.0)
BOLT_RADIUS = 3.0
HOLE_RADIUS = 3.25
LOW_PROFILE_HEAD_RADIUS = 5.5
HEAD_RECESS_RADIUS = 5.75
HEAD_RECESS_Z = (9.5, 13.0)
HEAD_BODY_Z = (9.5, 11.0)
BOLT_SHAFT_Z = (-17.5, 9.5)
NUT_BODY_Z = (-17.5, -13.0)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def box_vertices(bounds):
    x0,x1 = bounds['x']; y0,y1 = bounds['y']; z0,z1 = bounds['z']
    verts = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
             (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    return verts, faces


def make_mesh(name, verts_mm, faces, collection, material, role, metadata=None):
    mesh = bpy.data.meshes.new(name + '_MESH')
    offset = ROOT_FRAME_OFFSET_MM
    mesh.from_pydata([tuple((float(p[i]) + offset[i]) * MM for i in range(3)) for p in verts_mm], [], faces)
    mesh.update()
    bm = bmesh.new(); bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh); collection.objects.link(obj)
    if material is not None: obj.data.materials.append(material)
    obj['study_status'] = 'ROOT_CLAMP_INTERFACE_PACKAGING_STUDY_ONLY_NOT_RELEASED'
    obj['physical_component'] = False
    obj['dimensioned_for_fabrication'] = False
    obj['structural_release'] = False
    obj['manufacturing_release_authorized'] = False
    obj['topology_role'] = role
    for key, value in (metadata or {}).items(): obj[key] = value
    return obj


def parent_in_rotor_frame(obj, rotor):
    obj.parent = rotor
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_basis = Matrix.Identity(4)
    obj['rotor_attached'] = True


def make_box(name, bounds, collection, material, role, rotor, metadata=None):
    verts, faces = box_vertices(bounds)
    obj = make_mesh(name, verts, faces, collection, material, role, metadata)
    parent_in_rotor_frame(obj, rotor)
    obj['bounds_root_local_mm'] = [list(bounds[k]) for k in ('x','y','z')]
    return obj


def cylinder_mesh(name, x, y, z0, z1, radius, collection, material, role, rotor, segments=32):
    verts=[]; faces=[]
    for z in (z0,z1):
        for i in range(segments):
            a=2.0*math.pi*i/segments
            verts.append((x+radius*math.cos(a), y+radius*math.sin(a), z))
    faces.append(tuple(reversed(range(segments))))
    faces.append(tuple(range(segments,2*segments)))
    for i in range(segments):
        j=(i+1)%segments
        faces.append((i,j,segments+j,segments+i))
    obj=make_mesh(name,verts,faces,collection,material,role,
                  {'axis':'Z','diameter_mm':2*radius,'center_xy_root_local_mm':[x,y]})
    parent_in_rotor_frame(obj,rotor)
    return obj


def counterbore_cap(cap, centers, zrange, radius, collection, rotor):
    zmin,zmax=zrange
    cutter=cylinder_cutter_mesh(cap.name+'_COUNTERBORE_CUTTERS',centers,zmin,zmax,radius,collection,rotor)
    bpy.context.view_layer.objects.active=cap
    cap.select_set(True);cutter.select_set(False)
    mod=cap.modifiers.new('Low-profile M6 head recess | Ø11.5','BOOLEAN')
    mod.operation='DIFFERENCE';mod.object=cutter;mod.solver='EXACT'
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter,do_unlink=True)
    cap['counterbore_pattern']='4x Ø11.5 x 3.2 mm nominal low-profile head recesses'

def hex_prism(name, x, y, z0, z1, circumradius, collection, material, rotor, role):
    verts=[];faces=[];n=6
    for z in (z0,z1):
        for i in range(n):
            a=math.pi/6.0 + 2.0*math.pi*i/n
            verts.append((x+circumradius*math.cos(a),y+circumradius*math.sin(a),z))
    faces.extend([tuple(reversed(range(n))),tuple(range(n,2*n))])
    for i in range(n):
        j=(i+1)%n;faces.append((i,j,n+j,n+i))
    obj=make_mesh(name,verts,faces,collection,material,role,
                  {'center_xy_root_local_mm':[x,y],'across_corners_mm':2*circumradius})
    parent_in_rotor_frame(obj,rotor)
    return obj


def cylinder_cutter_mesh(name, centers, z0, z1, radius, collection, rotor, segments=32):
    verts=[];faces=[]
    for x,y in centers:
        base=len(verts)
        for z in (z0,z1):
            for i in range(segments):
                a=2.0*math.pi*i/segments
                verts.append((x+radius*math.cos(a),y+radius*math.sin(a),z))
        faces.append(tuple(reversed(range(base,base+segments))))
        faces.append(tuple(range(base+segments,base+2*segments)))
        for i in range(segments):
            j=(i+1)%segments
            faces.append((base+i,base+j,base+segments+j,base+segments+i))
    obj=make_mesh(name,verts,faces,collection,None,'TEMPORARY_BOOLEAN_CUTTER')
    parent_in_rotor_frame(obj,rotor)
    return obj


def drill_cap(cap, centers, zrange, collection, rotor):
    zmin,zmax=zrange
    cutter=cylinder_cutter_mesh(cap.name+'_BORE_CUTTERS',centers,zmin-2.0,zmax+2.0,HOLE_RADIUS,collection,rotor)
    bpy.context.view_layer.objects.active=cap
    cap.select_set(True); cutter.select_set(False)
    mod=cap.modifiers.new('Four M6 clearance bores | Ø6.5','BOOLEAN')
    mod.operation='DIFFERENCE'; mod.object=cutter; mod.solver='EXACT'
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter,do_unlink=True)
    cap['bore_pattern']='4x Ø6.5 through holes'
    cap['bore_centres_root_local_mm']=[list(p) for p in centers]


def material(name, rgba, metallic=0.45, roughness=0.32):
    m=bpy.data.materials.new(name);m.diffuse_color=rgba;m.use_nodes=True
    bsdf=m.node_tree.nodes.get('Principled BSDF')
    if bsdf:
        bsdf.inputs['Base Color'].default_value=rgba
        bsdf.inputs['Metallic'].default_value=metallic
        bsdf.inputs['Roughness'].default_value=roughness
    return m


def world_bounds(obj, rotor):
    inv=rotor.matrix_world.inverted()
    points=[inv @ (obj.matrix_world @ Vector(corner)) for corner in obj.bound_box]
    return {axis:[min(p[i] for p in points)*1000.0-ROOT_FRAME_OFFSET_MM[i],max(p[i] for p in points)*1000.0-ROOT_FRAME_OFFSET_MM[i]]
            for i,axis in enumerate(('x','y','z'))}


def mesh_quality(obj):
    bm=bmesh.new();bm.from_mesh(obj.data)
    result={'closed_manifold': all(e.is_manifold for e in bm.edges),
            'components':0,'positive_volume':False,'vertices':len(bm.verts),'faces':len(bm.faces)}
    unseen=set(bm.verts)
    while unseen:
        seed=next(iter(unseen)); stack=[seed]; component=set()
        while stack:
            v=stack.pop()
            if v in component: continue
            component.add(v);unseen.discard(v)
            for e in v.link_edges:
                other=e.other_vert(v)
                if other not in component: stack.append(other)
        result['components']+=1
    result['positive_volume']=bm.calc_volume(signed=True)>0.0
    bm.free();return result


def render_closeup(scene, rotor, output):
    target=rotor.matrix_world @ Vector((145*MM, -4*MM, 17*MM))
    cam_local=Vector((185*MM,-330*MM,205*MM))
    camera_data=bpy.data.cameras.new('RootClampCloseupCamera_DATA')
    camera=bpy.data.objects.new('RootClampCloseupCamera',camera_data);scene.collection.objects.link(camera)
    camera.location=rotor.matrix_world @ cam_local
    direction=target-camera.location
    camera.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
    camera_data.type='ORTHO';camera_data.ortho_scale=0.29
    scene.camera=camera
    scene.render.resolution_x=1600;scene.render.resolution_y=1100;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.filepath=str(output)
    scene.render.engine='BLENDER_WORKBENCH'
    scene.display.shading.light='STUDIO'
    scene.display.shading.studio_light='paint.sl'
    scene.display.shading.color_type='MATERIAL'
    scene.display.shading.background_type='WORLD'
    scene.display.shading.show_shadows=True
    scene.display.shading.show_cavity=True
    scene.display.shading.cavity_type='WORLD'
    scene.display.shading.curvature_ridge_factor=1.2
    scene.display.shading.curvature_valley_factor=1.0
    scene.display.shading.background_color=(0.025,0.03,0.04)
    scene.render.film_transparent=False
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(camera,do_unlink=True);bpy.data.cameras.remove(camera_data)


def main():
    if not SCENE_IN.is_file(): raise FileNotFoundError(SCENE_IN)
    bpy.ops.wm.open_mainfile(filepath=str(SCENE_IN))
    scene=bpy.context.scene
    beam=bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam']
    rotor=beam.parent
    verts=[v.co for v in beam.data.vertices]
    origin_local=Vector((min(v.x for v in verts),(min(v.y for v in verts)+max(v.y for v in verts))/2.0,(min(v.z for v in verts)+max(v.z for v in verts))/2.0))
    origin_rotor=rotor.matrix_world.inverted() @ (beam.matrix_world @ origin_local)
    global ROOT_FRAME_OFFSET_MM
    ROOT_FRAME_OFFSET_MM=[float(v)*1000.0 for v in origin_rotor]
    # Replace the two unfastened saddle-tie placeholders, retaining the existing boom roots/plates.
    replaced=[]
    for name in ('EXTENSION_ROOT_SADDLE_TIE','RETRACTION_ROOT_SADDLE_TIE'):
        obj=bpy.data.objects.get(name)
        if obj:
            replaced.append(name);bpy.data.objects.remove(obj,do_unlink=True)
    collection=bpy.data.collections.new('96 | Root clamp and lateral bridge interface candidate')
    scene.collection.children.link(collection)
    steel=material('Root clamp | satin steel',(0.24,0.30,0.37,1),0.65,0.28)
    bridge_mat=material('Root bridge links | graphite',(0.12,0.16,0.20,1),0.6,0.3)
    fastener_mat=material('Clamp fastener placeholders | stainless',(0.62,0.66,0.70,1),0.75,0.22)
    # Four-sided clamp envelopes wrap the 54 x 16 mm raised-path root beam at x=104..138 mm.
    top=make_box('ROOT_CLAMP_TOP_CAP',{'x':CLAMP_X,'y':CAP_Y,'z':TOP_Z},collection,steel,'ROOT_BEAM_CLAMP_TOP_CAP_PROXY',rotor,
                 {'nominal_thickness_mm':5.0,'contact_face_z_mm':25.5})
    bottom=make_box('ROOT_CLAMP_BOTTOM_CAP',{'x':CLAMP_X,'y':CAP_Y,'z':BOTTOM_Z},collection,steel,'ROOT_BEAM_CLAMP_BOTTOM_CAP_PROXY',rotor,
                    {'nominal_thickness_mm':5.0,'contact_face_z_mm':9.5})
    cheek_n=make_box('ROOT_CLAMP_NEGATIVE_SIDE_CHEEK',{'x':CLAMP_X,'y':SIDE_NEG_Y,'z':BEAM['z']},collection,steel,'ROOT_BEAM_CLAMP_SIDE_CHEEK_PROXY',rotor)
    cheek_p=make_box('ROOT_CLAMP_POSITIVE_SIDE_CHEEK',{'x':CLAMP_X,'y':SIDE_POS_Y,'z':BEAM['z']},collection,steel,'ROOT_BEAM_CLAMP_SIDE_CHEEK_PROXY',rotor)
    bolt_centres=[(x,y) for x in BOLT_X for y in BOLT_Y]
    drill_cap(top,bolt_centres,TOP_Z,collection,rotor);drill_cap(bottom,bolt_centres,BOTTOM_Z,collection,rotor)
    counterbore_cap(top,bolt_centres,HEAD_RECESS_Z,HEAD_RECESS_RADIUS,collection,rotor)
    # Lateral bridge rails sit just outboard of the two root-return block housings.
    tie_n=make_box('ROOT_CLAMP_LATERAL_BRIDGE_NEGATIVE',{'x':SUPPORT_X,'y':SUPPORT_Y['negative'],'z':SUPPORT_Z},collection,bridge_mat,'ROOT_CLAMP_TO_REEVING_BOOM_BRIDGE_PROXY',rotor)
    tie_p=make_box('ROOT_CLAMP_LATERAL_BRIDGE_POSITIVE',{'x':SUPPORT_X,'y':SUPPORT_Y['positive'],'z':SUPPORT_Z},collection,bridge_mat,'ROOT_CLAMP_TO_REEVING_BOOM_BRIDGE_PROXY',rotor)
    link_n=make_box('ROOT_CLAMP_NEGATIVE_BRIDGE_LINK',{'x':(128.0,138.0),'y':(-49.0,-36.0),'z':(-13.0,13.0)},collection,bridge_mat,'ROOT_CLAMP_BRIDGE_LINK_PROXY',rotor)
    link_p=make_box('ROOT_CLAMP_POSITIVE_BRIDGE_LINK',{'x':(128.0,138.0),'y':(36.0,49.0),'z':(-13.0,13.0)},collection,bridge_mat,'ROOT_CLAMP_BRIDGE_LINK_PROXY',rotor)
    # Four M6 fastener envelopes run outside the tube section; they do not pierce the guide channel.
    bolts=[]
    for ix,x in enumerate(BOLT_X):
        for iy,y in enumerate(BOLT_Y):
            tag=f'{ix+1}{"N" if iy==0 else "P"}'
            bolts.append(cylinder_mesh(f'ROOT_CLAMP_M6_BOLT_SHAFT_{tag}',x,y,*BOLT_SHAFT_Z,BOLT_RADIUS,collection,fastener_mat,'ROOT_CLAMP_M6_FASTENER_SHAFT_PROXY',rotor))
            cylinder_mesh(f'ROOT_CLAMP_M6_HEAD_{tag}',x,y,*HEAD_BODY_Z,LOW_PROFILE_HEAD_RADIUS,collection,fastener_mat,'ROOT_CLAMP_M6_LOW_PROFILE_HEAD_PROXY',rotor)
            hex_prism(f'ROOT_CLAMP_M6_NUT_{tag}',x,y,*NUT_BODY_Z,5.5,collection,fastener_mat,rotor,'ROOT_CLAMP_M6_FASTENER_NUT_PROXY')
    all_new=[o for o in collection.objects]
    # Set the presentation to the fully extended pose, matching the source study.
    scene.frame_set(121)
    bpy.context.view_layer.update()
    quality={o.name:mesh_quality(o) for o in all_new if o.type=='MESH'}
    if not all(q['closed_manifold'] and q['components']==1 and q['positive_volume'] for q in quality.values()):
        bad={k:v for k,v in quality.items() if not(v['closed_manifold'] and v['components']==1 and v['positive_volume'])}
        raise RuntimeError(f'Generated clamp mesh quality failed: {bad}')
    bounds={o.name:world_bounds(o,rotor) for o in all_new if o.type=='MESH'}
    # Contact/clearance checks are intentionally local and explicit; no structural loads are inferred.
    ext_root=bpy.data.objects['EXTENSION_ROOT_RETURN_BLOCK_HOUSING']
    ret_root=bpy.data.objects['RETRACTION_ROOT_RETURN_BLOCK_HOUSING']
    ext_b=world_bounds(ext_root,rotor);ret_b=world_bounds(ret_root,rotor)
    def gap(a,b,axis,sign=1):
        # Positive gap means separated intervals; negative means overlap.
        aa=a[axis];bb=b[axis]
        return max(bb[0]-aa[1],aa[0]-bb[1])
    tie_p_b=bounds[tie_p.name];tie_n_b=bounds[tie_n.name]
    ext_boom=world_bounds(bpy.data.objects['EXTENSION_FIXED_SUPPORT_BOOM'],rotor)
    ret_boom=world_bounds(bpy.data.objects['RETRACTION_FIXED_SUPPORT_BOOM'],rotor)
    root_clearances={
        'positive_bridge_to_extension_return_housing_y_mm':tie_p_b['y'][0]-ext_b['y'][1],
        'negative_bridge_to_retraction_return_housing_y_mm':ret_b['y'][0]-tie_n_b['y'][1],
        'clamp_to_extension_return_housing_x_mm':ext_b['x'][0]-CLAMP_X[1],
        'clamp_to_retraction_return_housing_x_mm':ret_b['x'][0]-CLAMP_X[1],
        'clamp_negative_cheek_to_beam_y_mm':BEAM['y'][0]-SIDE_NEG_Y[1],
        'clamp_positive_cheek_to_beam_y_mm':SIDE_POS_Y[0]-BEAM['y'][1],
        'top_cap_to_beam_z_mm':TOP_Z[0]-BEAM['z'][1],
        'bottom_cap_to_beam_z_mm':BEAM['z'][0]-BOTTOM_Z[1],
    }
    def overlap(a,b,axis): return min(a[axis][1],b[axis][1])-max(a[axis][0],b[axis][0])
    bridge_boom_overlaps={
        'extension':{axis:overlap(tie_p_b,ext_boom,axis) for axis in ('x','y','z')},
        'retraction':{axis:overlap(tie_n_b,ret_boom,axis) for axis in ('x','y','z')},
    }
    bridge_link_overlaps={
        'positive_link_bridge':{axis:overlap(bounds[link_p.name],tie_p_b,axis) for axis in ('x','y','z')},
        'negative_link_bridge':{axis:overlap(bounds[link_n.name],tie_n_b,axis) for axis in ('x','y','z')},
        'positive_link_top_cap':{axis:overlap(bounds[link_p.name],bounds[top.name],axis) for axis in ('x','y','z')},
        'negative_link_top_cap':{axis:overlap(bounds[link_n.name],bounds[top.name],axis) for axis in ('x','y','z')},
    }
    expected={
        'clamp_negative_cheek_to_beam_y_mm':1.0,
        'clamp_positive_cheek_to_beam_y_mm':1.0,
        'top_cap_to_beam_z_mm':0.0,
        'bottom_cap_to_beam_z_mm':0.0,
        'positive_bridge_to_extension_return_housing_y_mm':1.0,
        'negative_bridge_to_retraction_return_housing_y_mm':1.0,
    }
    checks={k:abs(root_clearances[k]-v)<1e-3 for k,v in expected.items()}
    min_hole_edge_margin=min(min(BOLT_X[0]-CLAMP_X[0],CLAMP_X[1]-BOLT_X[1]), min(CAP_Y[1]-BOLT_Y[1],BOLT_Y[0]-CAP_Y[0]))-HOLE_RADIUS
    checks['minimum_clearance_hole_edge_margin_at_least_4p5mm']=min_hole_edge_margin>=4.5
    checks['both_bridges_overlap_their_support_booms_in_x_y_z']=all(v>0.0 for row in bridge_boom_overlaps.values() for v in row.values())
    checks['bridge_links_overlap_the_bridge_and_cap_in_x_y_z']=all(v>0.0 for row in bridge_link_overlaps.values() for v in row.values())
    checks['clamp_does_not_overlap_root_return_block_housings']=root_clearances['clamp_to_extension_return_housing_x_mm']>0 and root_clearances['clamp_to_retraction_return_housing_x_mm']>0
    checks['all_generated_meshes_closed_single_component_positive_volume']=all(q['closed_manifold'] and q['components']==1 and q['positive_volume'] for q in quality.values())
    checks['all_generated_parts_follow_front_left_yaw_rotor']=all(o.parent==rotor and o.get('rotor_attached') is True for o in all_new)
    checks['four_bolt_axes_outside_root_beam_section']=all(min(abs(y-BEAM['y'][0]),abs(y-BEAM['y'][1]))-BOLT_RADIUS>0 for y in BOLT_Y)
    checks['clamp_caps_have_four_clearance_bores']=all(o.get('bore_pattern')=='4x Ø6.5 through holes' for o in (top,bottom))
    if not all(checks.values()): raise RuntimeError(f'Root clamp interface screen failed: {checks}; clearances={root_clearances}')
    RENDER_DIR.mkdir(parents=True,exist_ok=True)
    render_path=RENDER_DIR/'root_clamp_lateral_bridge_closeup.png'
    render_closeup(scene,rotor,render_path)
    scene.render.filepath='//'
    bpy.ops.wm.save_as_mainfile(filepath=str(SCENE_OUT))
    report={
        'study_id':'compact_v2_distal_reeving_root_clamp_interface_study_v1',
        'status':'ROOT_CLAMP_PACKAGING_INTERFACE_GEOMETRY_SCREEN_PASSED_STUDY_ONLY',
        'input_scene':str(SCENE_IN.relative_to(ROOT)),'input_scene_sha256':sha256(SCENE_IN),
        'output_scene':str(SCENE_OUT.relative_to(ROOT)),'output_scene_sha256':sha256(SCENE_OUT),
        'module':'front-left only; existing vehicle and distal reeving arrangement retained',
        'replaced_placeholders':replaced,
        'root_beam_section_bounds_mm':BEAM,
        'clamp_geometry_mm':{
            'axial_station_x_mm':list(CLAMP_X),'cap_y_bounds_mm':list(CAP_Y),
            'top_cap_z_bounds_mm':list(TOP_Z),'bottom_cap_z_bounds_mm':list(BOTTOM_Z),
            'root_frame_to_rotor_local_offset_mm':ROOT_FRAME_OFFSET_MM,
            'negative_side_cheek_y_bounds_mm':list(SIDE_NEG_Y),'positive_side_cheek_y_bounds_mm':list(SIDE_POS_Y),
            'nominal_axial_clamp_length_mm':CLAMP_X[1]-CLAMP_X[0],
            'top_cap_thickness_mm':TOP_Z[1]-TOP_Z[0],
            'nominal_side_cheek_clearance_mm':1.0,'top_bottom_contact_faces':True,
            'fastener_assumption':'4 x M6 through-bolts with Ø6.5 mm clearance bores; illustrative only',
            'fastener_centres_root_local_mm':[list(p) for p in bolt_centres],
            'fastener_stack_root_local_z_mm':{'bolt_shaft':list(BOLT_SHAFT_Z),'low_profile_head':list(HEAD_BODY_Z),'head_recess':list(HEAD_RECESS_Z),'nut':list(NUT_BODY_Z)},
            'low_profile_head_diameter_mm':2*LOW_PROFILE_HEAD_RADIUS,'head_recess_diameter_mm':2*HEAD_RECESS_RADIUS,
            'minimum_clearance_hole_edge_margin_mm':min_hole_edge_margin,
            'support_bridge_bounds_mm':{'negative':{'x':list(SUPPORT_X),'y':list(SUPPORT_Y['negative']),'z':list(SUPPORT_Z)},
                                        'positive':{'x':list(SUPPORT_X),'y':list(SUPPORT_Y['positive']),'z':list(SUPPORT_Z)}},
            'bridge_support_contact_overlap_mm':bridge_boom_overlaps,
            'bridge_link_contact_overlap_mm':bridge_link_overlaps,
        },
        'root_interface_clearances_mm':root_clearances,
        'axial_load_transfer_status':'FRICTION_ONLY_IN_CURRENT_CONCEPT_NO_POSITIVE_STOP_DESIGNED',
        'checks':checks,
        'all_checks_passed':all(checks.values()),
        'inventory':{'generated_meshes':len(quality),'clamp_caps':2,'side_cheeks':2,'lateral_bridge_rails':2,
                     'bridge_links':2,'m6_bolt_shafts':4,'m6_heads':4,'m6_nuts':4},
        'mesh_quality':quality,
        'render':str(render_path.relative_to(ROOT)),
        'authorizations':{'physical_component_selected':False,'dimensioned_for_fabrication':False,
                          'structural_release':False,'manufacturing_release_authorized':False,
                          'vehicle_lifting_authorized':False},
        'limitations':[
            'This is a geometric packaging/interface candidate, not a selected clamp design.',
            'No clamp preload, friction coefficient, bolt grade, bolt torque, local tube-wall stress, slip capacity or fatigue strength is calculated.',
            'The actual root-beam wall thickness, coating, weldability, dimensional tolerance and internal guide clearance require measurement.',
            'The 1 mm side-cheek and bridge-to-return-housing clearances and zero-clearance top/bottom contact faces are nominal CAD assumptions, not manufacturing tolerances.',
            'No positive axial stop exists between this smooth-beam clamp and the arm root; axial support reaction would depend on clamp friction unless a separate mechanical stop/key is designed.',
            'Bridge/boom AABB overlap demonstrates geometric contact only; no weld, bolt or machined joint is selected to transfer the support reaction.',
            'Lateral bridge rails pass 1 mm clear of the root-return block housings in the current envelope only; cable fleet-angle and service access remain open.',
            'No dynamic yaw sweep, loaded motion, full eight-arm replication, FEA or vehicle lifting validation is included.',
        ],
    }
    REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'report':str(REPORT),'output_scene':str(SCENE_OUT),'checks':checks,'clearances_mm':root_clearances,'mesh_count':len(quality),'scene_sha256':report['output_scene_sha256']},indent=2))

if __name__=='__main__': main()
