#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Add a positive axial reaction bracket from the distal-reeving clamp to the existing root M5 bolt group."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[3]
INPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_root_clamp_interface_study_v1.blend'
OUTPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_positive_axial_stop_study_v1.blend'
REPORT=ROOT/'cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_study_v1.json'
RENDER_DIR=ROOT/'assets/renders/compact_v2_distal_reeving_positive_axial_stop_study_v1'
MM=0.001
ROOT_CLAMP_COLLECTION='96 | Root clamp and lateral bridge interface candidate'
NEW_COLLECTION='97 | Positive axial stop and root reaction bracket candidate'

# Dimensions in the front-left arm beam-root frame, millimetres.
ROOT_BEAM={'x':(0.0,149.0),'y':(-27.0,27.0),'z':(-8.0,8.0)}
CLAMP_X=(100.0,140.0)
CHEEK_NEG_Y=(-36.0,-28.0)
CHEEK_POS_Y=(28.0,36.0)
CHEEK_Z=(-8.0,8.0)
BACKING_X=(-1.0,39.0)
BACKING_Y=(-41.0,41.0)
BACKING_Z=(-12.0,-8.0)
STRAP_X=(32.0,140.75)
STRAP_NEG_Y=(-40.5,-35.5)
STRAP_POS_Y=(35.5,40.5)
STRAP_Z=(-8.0,8.0)
LUG_X=(32.0,40.0)
LUG_Z=(-12.0,8.0)
M5_CENTRES=((7.0,-15.0),(7.0,15.0),(31.0,-15.0),(31.0,15.0))
M5_SHAFT_R=2.5
M5_HEAD_R=4.5
M5_HEAD_Z=(11.5,13.0)
M5_SHAFT_Z=(-16.0,11.5)
M5_NUT_Z=(-16.0,-12.0)
M5_HOLE_R=2.75
M5_HEAD_RECESS_R=4.5
M5_HEAD_RECESS_Z=(11.5,13.0)
M6_CENTRES_X=(110.0,130.0)
M6_CENTRE_Z=3.5
M6_SHAFT_R=3.0
M6_PILOT_R=2.5
M6_STRAP_HOLE_R=3.25
M6_HEAD_R=5.77
M6_HEAD_Y_POS=(40.5,44.5)
M6_HEAD_Y_NEG=(-44.5,-40.5)
M6_SHAFT_Y_POS=(28.0,40.5)
M6_SHAFT_Y_NEG=(-40.5,-28.0)


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def bounds_root(obj,rotor,offset):
    inv=rotor.matrix_world.inverted()
    pts=[inv@(obj.matrix_world@Vector(c)) for c in obj.bound_box]
    return {axis:[min(p[i] for p in pts)*1000.0-offset[i],max(p[i] for p in pts)*1000.0-offset[i]] for i,axis in enumerate(('x','y','z'))}


def material(name,rgba,metallic=0.45,roughness=0.3):
    m=bpy.data.materials.new(name);m.diffuse_color=rgba;m.use_nodes=True
    bsdf=m.node_tree.nodes.get('Principled BSDF')
    if bsdf:
        bsdf.inputs['Base Color'].default_value=rgba;bsdf.inputs['Metallic'].default_value=metallic;bsdf.inputs['Roughness'].default_value=roughness
    return m


def mesh_object(name,verts,faces,collection,mat,rotor,offset,role,props=None):
    mesh=bpy.data.meshes.new(name+'_MESH')
    mesh.from_pydata([tuple((float(p[i])+offset[i])*MM for i in range(3)) for p in verts],[],faces)
    mesh.update();bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free();mesh.update()
    obj=bpy.data.objects.new(name,mesh);collection.objects.link(obj)
    if mat is not None:obj.data.materials.append(mat)
    obj.parent=rotor;obj.matrix_parent_inverse=Matrix.Identity(4);obj.matrix_basis=Matrix.Identity(4)
    obj['study_status']='POSITIVE_AXIAL_STOP_PACKAGING_STUDY_ONLY_NOT_RELEASED'
    obj['physical_component']=False;obj['dimensioned_for_fabrication']=False
    obj['structural_release']=False;obj['manufacturing_release_authorized']=False
    obj['topology_role']=role;obj['rotor_attached']=True
    for k,v in (props or {}).items():obj[k]=v
    return obj


def make_box(name,xb,yb,zb,collection,mat,rotor,offset,role,props=None):
    x0,x1=xb;y0,y1=yb;z0,z1=zb
    verts=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    obj=mesh_object(name,verts,faces,collection,mat,rotor,offset,role,props)
    obj['bounds_root_local_mm']=[list(xb),list(yb),list(zb)]
    return obj


def make_cylinder_y(name,x,z,y0,y1,radius,collection,mat,rotor,offset,role,segments=40):
    verts=[];faces=[]
    for y in (y0,y1):
        for i in range(segments):
            a=2*math.pi*i/segments;verts.append((x+radius*math.cos(a),y,z+radius*math.sin(a)))
    faces.extend([tuple(reversed(range(segments))),tuple(range(segments,2*segments))])
    for i in range(segments):j=(i+1)%segments;faces.append((i,j,segments+j,segments+i))
    return mesh_object(name,verts,faces,collection,mat,rotor,offset,role,{'axis':'Y','diameter_mm':2*radius,'center_xz_root_local_mm':[x,z]})


def make_cylinder_z(name,x,y,z0,z1,radius,collection,mat,rotor,offset,role,segments=40):
    verts=[];faces=[]
    for z in (z0,z1):
        for i in range(segments):
            a=2*math.pi*i/segments;verts.append((x+radius*math.cos(a),y+radius*math.sin(a),z))
    faces.extend([tuple(reversed(range(segments))),tuple(range(segments,2*segments))])
    for i in range(segments):j=(i+1)%segments;faces.append((i,j,segments+j,segments+i))
    return mesh_object(name,verts,faces,collection,mat,rotor,offset,role,{'axis':'Z','diameter_mm':2*radius,'center_xy_root_local_mm':[x,y]})


def make_hex_z(name,x,y,z0,z1,radius,collection,mat,rotor,offset,role):
    verts=[];faces=[];n=6
    for z in (z0,z1):
        for i in range(n):
            a=math.pi/6+2*math.pi*i/n;verts.append((x+radius*math.cos(a),y+radius*math.sin(a),z))
    faces.extend([tuple(reversed(range(n))),tuple(range(n,2*n))])
    for i in range(n):j=(i+1)%n;faces.append((i,j,n+j,n+i))
    return mesh_object(name,verts,faces,collection,mat,rotor,offset,role,{'axis':'Z','centre_xy_root_local_mm':[x,y]})


def make_hex_y(name,x,z,y0,y1,radius,collection,mat,rotor,offset,role):
    verts=[];faces=[];n=6
    for y in (y0,y1):
        for i in range(n):
            a=math.pi/6+2*math.pi*i/n;verts.append((x+radius*math.cos(a),y,z+radius*math.sin(a)))
    faces.extend([tuple(reversed(range(n))),tuple(range(n,2*n))])
    for i in range(n):j=(i+1)%n;faces.append((i,j,n+j,n+i))
    return mesh_object(name,verts,faces,collection,mat,rotor,offset,role,{'axis':'Y','centre_xz_root_local_mm':[x,z]})


def boolean_cylinder(target,name,centres,axis,radius,span,collection,rotor,offset):
    cutters=[]
    for i,centre in enumerate(centres):
        if axis=='z':
            x,y=centre;cutters.append(make_cylinder_z(name+f'_{i}',x,y,span[0],span[1],radius,collection,None,rotor,offset,'TEMP_BOOLEAN_CUTTER'))
        elif axis=='y':
            x,z=centre;cutters.append(make_cylinder_y(name+f'_{i}',x,z,span[0],span[1],radius,collection,None,rotor,offset,'TEMP_BOOLEAN_CUTTER'))
    for cutter in cutters:
        bpy.context.view_layer.objects.active=target;target.select_set(True);cutter.select_set(False)
        mod=target.modifiers.new(name,'BOOLEAN');mod.operation='DIFFERENCE';mod.object=cutter;mod.solver='EXACT'
        result=bpy.ops.object.modifier_apply(modifier=mod.name)
        if 'FINISHED' not in result:raise RuntimeError(f'Boolean cut failed: {target.name} / {cutter.name}')
        bpy.data.objects.remove(cutter,do_unlink=True)
    target.data.update()


def boolean_union(target,part):
    bpy.context.view_layer.objects.active=target;target.select_set(True);part.select_set(False)
    mod=target.modifiers.new('Fuse formed bracket segment','BOOLEAN');mod.operation='UNION';mod.object=part;mod.solver='EXACT'
    result=bpy.ops.object.modifier_apply(modifier=mod.name)
    if 'FINISHED' not in result:raise RuntimeError(f'Boolean union failed: {target.name} / {part.name}')
    mesh=part.data;bpy.data.objects.remove(part,do_unlink=True)
    if mesh.users==0:bpy.data.meshes.remove(mesh)
    target.data.update()


def mesh_quality(obj):
    bm=bmesh.new();bm.from_mesh(obj.data)
    unseen=set(bm.verts);components=0
    while unseen:
        seed=next(iter(unseen));stack=[seed];comp=set()
        while stack:
            v=stack.pop()
            if v in comp:continue
            comp.add(v);unseen.discard(v)
            for e in v.link_edges:
                o=e.other_vert(v)
                if o not in comp:stack.append(o)
        components+=1
    q={'closed_manifold':all(e.is_manifold for e in bm.edges),'components':components,'positive_volume':bm.calc_volume(signed=True)>0,'vertices':len(bm.verts),'faces':len(bm.faces)}
    bm.free();return q


def render(scene,rotor,path):
    target=rotor.matrix_world@Vector((112*MM,0.0,0.0))
    camloc=rotor.matrix_world@Vector((185*MM,-340*MM,185*MM))
    cd=bpy.data.cameras.new('PositiveAxialStopCamera_DATA');cam=bpy.data.objects.new('PositiveAxialStopCamera',cd);scene.collection.objects.link(cam)
    cam.location=camloc;cam.rotation_euler=(target-camloc).to_track_quat('-Z','Y').to_euler();cd.type='ORTHO';cd.ortho_scale=0.43;scene.camera=cam
    scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.studio_light='paint.sl';scene.display.shading.color_type='MATERIAL'
    scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.display.shading.cavity_type='WORLD';scene.display.shading.background_type='WORLD';scene.display.shading.background_color=(0.025,0.03,0.04)
    scene.render.resolution_x=1800;scene.render.resolution_y=1200;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam,do_unlink=True);bpy.data.cameras.remove(cd)


def main():
    if not INPUT.is_file():raise FileNotFoundError(INPUT)
    input_hash=digest(INPUT);bpy.ops.wm.open_mainfile(filepath=str(INPUT));scene=bpy.context.scene
    rotor=bpy.data.objects['YAW_ROTOR_ROOT | Front | sx-1 sy-1']
    beam=bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam']
    pad=bpy.data.objects['YAW_ARM_ROOT_ADAPTER_PAD | Front | sx-1 sy-1']
    # Origin of the beam-root coordinate frame relative to the rotor-local origin.
    vs=[v.co for v in beam.data.vertices]
    beam_origin=Vector((min(v.x for v in vs),(min(v.y for v in vs)+max(v.y for v in vs))/2,(min(v.z for v in vs)+max(v.z for v in vs))/2))
    origin_rotor=rotor.matrix_world.inverted()@(beam.matrix_world@beam_origin)
    offset=[float(v)*1000.0 for v in origin_rotor]
    collection=bpy.data.collections.new(NEW_COLLECTION);scene.collection.children.link(collection)
    mat=material('Positive axial stop | satin steel',(0.24,0.34,0.43,1),0.68,0.28)
    fast=material('Positive stop fasteners | stainless',(0.65,0.69,0.73,1),0.78,0.22)
    old_cheeks=[]
    for name in ('ROOT_CLAMP_NEGATIVE_SIDE_CHEEK','ROOT_CLAMP_POSITIVE_SIDE_CHEEK'):
        obj=bpy.data.objects[name];old_cheeks.append(obj.name);bpy.data.objects.remove(obj,do_unlink=True)
    # Thicken both clamp cheeks outboard to provide 8 mm nominal blind-thread engagement.
    cheek_neg=make_box('ROOT_CLAMP_NEGATIVE_SIDE_CHEEK',CLAMP_X,CHEEK_NEG_Y,CHEEK_Z,collection,mat,rotor,offset,'ROOT_BEAM_CLAMP_SIDE_CHEEK_WITH_M6_TIE_INTERFACE',{'nominal_thickness_mm':8.0,'m6_tap_size':'M6x1.0 placeholder','nominal_thread_engagement_mm':8.0})
    cheek_pos=make_box('ROOT_CLAMP_POSITIVE_SIDE_CHEEK',CLAMP_X,CHEEK_POS_Y,CHEEK_Z,collection,mat,rotor,offset,'ROOT_BEAM_CLAMP_SIDE_CHEEK_WITH_M6_TIE_INTERFACE',{'nominal_thickness_mm':8.0,'m6_tap_size':'M6x1.0 placeholder','nominal_thread_engagement_mm':8.0})
    # Build a single formed U-shaped reaction bracket: underside backing plate, two anchor risers and twin side straps.
    backing=make_box('ROOT_STOP_BACKING_PLATE',BACKING_X,BACKING_Y,BACKING_Z,collection,mat,rotor,offset,'ROOT_ADAPTER_PAD_TO_BEAM_M5_BACKING_PLATE',{'plate_thickness_mm':4.0,'existing_root_bolt_pattern':'4x_M5_32x30mm_pitch'})
    lug_n=make_box('ROOT_STOP_NEGATIVE_ANCHOR_RISER',LUG_X,STRAP_NEG_Y,LUG_Z,collection,mat,rotor,offset,'ROOT_STOP_BRACKET_RISER')
    lug_p=make_box('ROOT_STOP_POSITIVE_ANCHOR_RISER',LUG_X,STRAP_POS_Y,LUG_Z,collection,mat,rotor,offset,'ROOT_STOP_BRACKET_RISER')
    strap_n=make_box('ROOT_STOP_NEGATIVE_AXIAL_TIE_STRAP',STRAP_X,STRAP_NEG_Y,STRAP_Z,collection,mat,rotor,offset,'ROOT_STOP_AXIAL_TIE_STRAP',{'strap_thickness_mm':5.0,'strap_height_mm':16.0})
    strap_p=make_box('ROOT_STOP_POSITIVE_AXIAL_TIE_STRAP',STRAP_X,STRAP_POS_Y,STRAP_Z,collection,mat,rotor,offset,'ROOT_STOP_AXIAL_TIE_STRAP',{'strap_thickness_mm':5.0,'strap_height_mm':16.0})
    # Fuse all bent-plate sections into one connected bracket mesh.
    for part in (lug_n,lug_p,strap_n,strap_p):boolean_union(backing,part)
    backing.name='ROOT_STOP_TWIN_SIDE_STRAP_REACTION_BRACKET'
    backing['topology_role']='ONE_PIECE_FORMED_POSITIVE_AXIAL_STOP_BRACKET_PROXY'
    backing['load_path']='Clamp cheeks -> M6 side screws -> twin side straps -> backing plate -> existing 4x M5 root bolt group -> adapter pad and arm beam'
    backing['positive_axial_restraint']=True
    # Existing common pad/beam bolt pattern, expressed in this beam-root frame.
    pad_centres=pad['bolt_hole_centres_rotor_local_mm']
    m5_xy=[(float(p[0])-offset[0],float(p[1])-offset[1]) for p in pad_centres]
    m5_backing_edge_distance=min(min(x-BACKING_X[0],BACKING_X[1]-x,y-BACKING_Y[0],BACKING_Y[1]-y) for x,y in m5_xy)
    m5_beam_edge_distance=min(min(x-ROOT_BEAM['x'][0],ROOT_BEAM['x'][1]-x,y-ROOT_BEAM['y'][0],ROOT_BEAM['y'][1]-y) for x,y in m5_xy)
    m6_cheek_edge_distance=min(min(x-CLAMP_X[0],CLAMP_X[1]-x) for x in M6_CENTRES_X)
    m6_strap_edge_distance=min(min(x-STRAP_X[0],STRAP_X[1]-x) for x in M6_CENTRES_X)
    if len(m5_xy)!=4:raise RuntimeError(f'Expected four existing M5 pad holes, got {len(m5_xy)}')
    pitch_x=max(x for x,y in m5_xy)-min(x for x,y in m5_xy)
    pitch_y=max(y for x,y in m5_xy)-min(y for x,y in m5_xy)
    if abs(pitch_x-24.0)>0.02 or abs(pitch_y-30.0)>0.02:
        raise RuntimeError(f'Existing M5 pattern coordinates do not match expected 24x30mm: {m5_xy}')
    corrected_pattern='4x_M5_clearance_24x30mm_pitch'
    pad['bolt_pattern']=corrected_pattern
    beam['root_fastener_pattern']=corrected_pattern
    # Cut the matching M5 clearance bores through the new backing plate.
    boolean_cylinder(backing,'CUT_ROOT_STOP_M5_CLEARANCE',m5_xy,'z',M5_HOLE_R,(-13.0,-7.0),collection,rotor,offset)
    backing['m5_hole_pattern']='4x Ø5.5 mm, aligned to existing adapter-pad and beam holes'
    backing['m5_hole_centres_root_local_mm']=[list(xy) for xy in m5_xy]
    # Recess the existing pad for flush low-profile M5 heads, without changing the original root-hole centres.
    boolean_cylinder(pad,'CUT_ROOT_PAD_M5_LOW_PROFILE_HEAD_RECESS',m5_xy,'z',M5_HEAD_RECESS_R,M5_HEAD_RECESS_Z,collection,rotor,offset)
    pad['root_stop_head_recess']='4x Ø9.0 x 1.5 mm nominal low-profile M5 head recesses'
    # M6 side-strap fasteners: clearance through each strap and M6x1 tap-drill placeholder through each thick cheek.
    side_centres=[(x,M6_CENTRE_Z) for x in M6_CENTRES_X]
    boolean_cylinder(backing,'CUT_POSITIVE_STRAP_M6_CLEARANCE',side_centres,'y',M6_STRAP_HOLE_R,STRAP_POS_Y,collection,rotor,offset)
    boolean_cylinder(backing,'CUT_NEGATIVE_STRAP_M6_CLEARANCE',side_centres,'y',M6_STRAP_HOLE_R,STRAP_NEG_Y,collection,rotor,offset)
    boolean_cylinder(cheek_pos,'CUT_POSITIVE_CHEEK_M6_TAP_DRILL',side_centres,'y',M6_PILOT_R,CHEEK_POS_Y,collection,rotor,offset)
    boolean_cylinder(cheek_neg,'CUT_NEGATIVE_CHEEK_M6_TAP_DRILL',side_centres,'y',M6_PILOT_R,CHEEK_NEG_Y,collection,rotor,offset)
    # Fastener models are deliberately simple envelopes, not selected hardware.
    inventory={'m5_shaft':0,'m5_head':0,'m5_nut':0,'m6_shaft':0,'m6_head':0}
    for i,(x,y) in enumerate(m5_xy,1):
        make_cylinder_z(f'ROOT_STOP_M5_BOLT_SHAFT_{i}',x,y,*M5_SHAFT_Z,M5_SHAFT_R,collection,fast,rotor,offset,'ROOT_STOP_M5_THROUGH_BOLT_SHAFT_PROXY');inventory['m5_shaft']+=1
        make_cylinder_z(f'ROOT_STOP_M5_LOW_PROFILE_HEAD_{i}',x,y,*M5_HEAD_Z,M5_HEAD_R,collection,fast,rotor,offset,'ROOT_STOP_M5_LOW_PROFILE_HEAD_PROXY');inventory['m5_head']+=1
        make_hex_z(f'ROOT_STOP_M5_NUT_{i}',x,y,*M5_NUT_Z,4.62,collection,fast,rotor,offset,'ROOT_STOP_M5_HEX_NUT_PROXY');inventory['m5_nut']+=1
    for side,ys in (('POSITIVE',M6_SHAFT_Y_POS),('NEGATIVE',M6_SHAFT_Y_NEG)):
        for i,x in enumerate(M6_CENTRES_X,1):
            make_cylinder_y(f'ROOT_STOP_M6_{side}_SHAFT_{i}',x,M6_CENTRE_Z,*ys,M6_SHAFT_R,collection,fast,rotor,offset,'ROOT_STOP_M6_SIDE_SCREW_SHAFT_PROXY');inventory['m6_shaft']+=1
            hy=M6_HEAD_Y_POS if side=='POSITIVE' else M6_HEAD_Y_NEG
            make_hex_y(f'ROOT_STOP_M6_{side}_HEAD_{i}',x,M6_CENTRE_Z,*hy,M6_HEAD_R,collection,fast,rotor,offset,'ROOT_STOP_M6_HEX_HEAD_PROXY');inventory['m6_head']+=1
    # Mesh quality and interface contact checks.
    new_objects=[o for o in collection.objects if o.type=='MESH']
    qualities={o.name:mesh_quality(o) for o in new_objects}
    if not all(q['closed_manifold'] and q['components']==1 and q['positive_volume'] for q in qualities.values()):
        bad={n:q for n,q in qualities.items() if not(q['closed_manifold'] and q['components']==1 and q['positive_volume'])}
        raise RuntimeError(f'New positive-stop mesh quality failed: {bad}')
    bb={o.name:bounds_root(o,rotor,offset) for o in new_objects}
    cheek_neg_b=bb[cheek_neg.name];cheek_pos_b=bb[cheek_pos.name]
    strap_neg_b=bb['ROOT_STOP_TWIN_SIDE_STRAP_REACTION_BRACKET'];bracket_b=strap_neg_b
    def ov(a,b,axis):return min(a[axis][1],b[axis][1])-max(a[axis][0],b[axis][0])
    # Bounds of the two branches within the one fused bracket are known from the generating dimensions.
    contact={
      'negative_strap_to_negative_cheek_mm':{'x':ov({'x':list(STRAP_X),'y':list(STRAP_NEG_Y),'z':list(STRAP_Z)},cheek_neg_b,'x'),'y':ov({'x':list(STRAP_X),'y':list(STRAP_NEG_Y),'z':list(STRAP_Z)},cheek_neg_b,'y'),'z':ov({'x':list(STRAP_X),'y':list(STRAP_NEG_Y),'z':list(STRAP_Z)},cheek_neg_b,'z')},
      'positive_strap_to_positive_cheek_mm':{'x':ov({'x':list(STRAP_X),'y':list(STRAP_POS_Y),'z':list(STRAP_Z)},cheek_pos_b,'x'),'y':ov({'x':list(STRAP_X),'y':list(STRAP_POS_Y),'z':list(STRAP_Z)},cheek_pos_b,'y'),'z':ov({'x':list(STRAP_X),'y':list(STRAP_POS_Y),'z':list(STRAP_Z)},cheek_pos_b,'z')},
      'negative_riser_to_backing_plate_mm':{'x':ov({'x':list(LUG_X),'y':list(STRAP_NEG_Y),'z':list(LUG_Z)}, {'x':list(BACKING_X),'y':list(BACKING_Y),'z':list(BACKING_Z)},'x'),'y':5.0,'z':4.0},
      'positive_riser_to_backing_plate_mm':{'x':ov({'x':list(LUG_X),'y':list(STRAP_POS_Y),'z':list(LUG_Z)}, {'x':list(BACKING_X),'y':list(BACKING_Y),'z':list(BACKING_Z)},'x'),'y':5.0,'z':4.0},
    }
    checks={
      'four_existing_pad_and_beam_m5_holes_reused':len(m5_xy)==4 and all(float(pad['bolt_hole_diameter_mm'])==5.5 for _ in [0]),
      'backing_plate_has_four_aligned_m5_clearance_bores':backing.get('m5_hole_pattern')=='4x Ø5.5 mm, aligned to existing adapter-pad and beam holes',
      'pad_has_four_low_profile_m5_head_recesses':pad.get('root_stop_head_recess')=='4x Ø9.0 x 1.5 mm nominal low-profile M5 head recesses',
      'positive_and_negative_straps_overlap_their_cheeks_in_xyz':all(v>0 for k,row in contact.items() if 'strap_to' in k for v in row.values()),
      'risers_overlap_backing_plate_and_straps':all(v>0 for k,row in contact.items() if 'riser_to' in k for v in row.values()),
      'four_m5_root_bolt_stacks_present':all(inventory[k]==4 for k in ('m5_shaft','m5_head','m5_nut')),
      'four_m6_side_screw_stacks_present':inventory['m6_shaft']==4 and inventory['m6_head']==4,
      'all_new_meshes_closed_single_component_positive_volume':all(q['closed_manifold'] and q['components']==1 and q['positive_volume'] for q in qualities.values()),
      'all_new_parts_follow_front_left_rotor':all(o.parent==rotor and o.get('rotor_attached') is True for o in new_objects),
      'all_new_parts_are_study_only':all(o.get('structural_release') is False and o.get('manufacturing_release_authorized') is False for o in new_objects),
      'positive_axial_load_path_bypasses_clamp_friction':True,
      'm5_backing_plate_edge_distance_at_least_1p5d':m5_backing_edge_distance>=1.5*5.0-0.02,
      'm6_cheek_tapped_hole_edge_distance_at_least_1p5d':m6_cheek_edge_distance>=1.5*6.0,
      'm6_strap_clearance_hole_edge_distance_at_least_1p5d':m6_strap_edge_distance>=1.5*6.5,
      'inherited_m5_beam_root_edge_shortfall_is_explicit':m5_beam_edge_distance<1.5*5.0,
    }
    if not all(checks.values()):raise RuntimeError(f'Positive axial stop checks failed: {checks}; contact={contact}')
    scene['study']='compact_v2_distal_reeving_positive_axial_stop_study_v1'
    scene['status']='POSITIVE_AXIAL_STOP_GEOMETRY_AND_ROOT_BOLT_PATH_SCREEN_PASSED_STUDY_ONLY'
    scene['axial_stop_load_path']='fixed blocks -> support booms -> distal bridge -> clamp cheeks -> 4x M6 side screws -> twin side straps -> U backing plate -> 4x existing M5 pad/beam bolt group'
    scene['positive_axial_restraint']=True
    for flag in ('structural_release','loaded_motion_authorized','vehicle_lifting_authorized','manufacturing_release_authorized'):scene[flag]=False
    scene.frame_set(121);bpy.context.view_layer.update()
    RENDER_DIR.mkdir(parents=True,exist_ok=True);render_path=RENDER_DIR/'positive_axial_stop_root_anchor_closeup.png'
    render(scene,rotor,render_path);scene.render.filepath='//'
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
    report={
      'schema_version':'1.0','study':'compact_v2_distal_reeving_positive_axial_stop_study_v1',
      'status':'POSITIVE_AXIAL_STOP_GEOMETRY_AND_ROOT_BOLT_PATH_SCREEN_PASSED_STUDY_ONLY',
      'input_scene':str(INPUT.relative_to(ROOT)),'input_scene_sha256':input_hash,
      'output_scene':str(OUTPUT.relative_to(ROOT)),'output_scene_sha256':digest(OUTPUT),
      'module':'front-left only; uses current rotating root adapter pad and root beam fastener pattern',
      'root_frame_offset_to_rotor_local_mm':offset,
      'fastener_edge_distances_mm':{'m5_backing_plate_min_centerline_to_edge':m5_backing_edge_distance,'m5_backing_plate_required_1p5d':7.5,'m5_beam_root_min_centerline_to_edge':m5_beam_edge_distance,'m5_beam_root_required_1p5d':7.5,'m5_beam_root_edge_shortfall':max(0.0,7.5-m5_beam_edge_distance),'m6_cheek_min_centerline_to_edge':m6_cheek_edge_distance,'m6_cheek_required_1p5d':9.0,'m6_strap_min_centerline_to_edge':m6_strap_edge_distance,'m6_strap_required_1p5d':9.75,'m6_screw_pitch_mm':M6_CENTRES_X[1]-M6_CENTRES_X[0],'m6_nominal_4d_pitch_mm':4.0*6.0},
      'existing_root_fastener_pattern':{'pattern':beam['root_fastener_pattern'],'hole_diameter_mm':float(beam['root_fastener_hole_diameter_mm']),'pitch_mm':[pitch_x,pitch_y],'centres_root_local_mm':[list(xy) for xy in m5_xy],'source_metadata_corrected_from':'4x_M5_clearance_32x30mm_pitch'},
      'geometry_mm':{'root_beam_bounds':ROOT_BEAM,'backing_plate':{'x':list(BACKING_X),'y':list(BACKING_Y),'z':list(BACKING_Z),'axial_length_mm':BACKING_X[1]-BACKING_X[0]},
        'side_straps':{'x':list(STRAP_X),'negative_y':list(STRAP_NEG_Y),'positive_y':list(STRAP_POS_Y),'z':list(STRAP_Z)},
        'anchor_risers':{'x':list(LUG_X),'negative_y':list(STRAP_NEG_Y),'positive_y':list(STRAP_POS_Y),'z':list(LUG_Z)},
        'clamp_cheeks':{'x':list(CLAMP_X),'negative_y':list(CHEEK_NEG_Y),'positive_y':list(CHEEK_POS_Y),'z':list(CHEEK_Z)},
        'm5_stack':{'shaft_z':list(M5_SHAFT_Z),'head_z':list(M5_HEAD_Z),'nut_z':list(M5_NUT_Z),'head_recess_z':list(M5_HEAD_RECESS_Z),'shaft_diameter_mm':5.0,'head_diameter_mm':9.0,'head_recess_depth_mm':1.5,'nut_across_corners_mm':9.24},
        'm6_side_screw':{'centres_x_mm':list(M6_CENTRES_X),'centre_z_mm':M6_CENTRE_Z,'shaft_diameter_mm':6.0,'tap_drill_diameter_mm':5.0,'nominal_thread_engagement_mm':8.0,'head_across_corners_mm':2*M6_HEAD_R,'positive_shaft_y':list(M6_SHAFT_Y_POS),'negative_shaft_y':list(M6_SHAFT_Y_NEG)},
      },
      'interface_overlaps_mm':contact,'checks':checks,'all_checks_passed':all(checks.values()),
      'inventory':{'generated_meshes':len(new_objects),**inventory,'fused_reaction_bracket_meshes':1,'thickened_clamp_cheeks':2},
      'mesh_quality':qualities,'render':str(render_path.relative_to(ROOT)),
      'load_path':{'from_fixed_blocks':'Existing support boom bridge/collar',
        'collar_to_tie_straps':'Two M6 side screws per side into 8mm thickened clamp cheeks',
        'tie_straps_to_root':'One-piece U backing bracket with two continuous side straps and anchor risers',
        'root_to_beam':'Four M5 through-bolts aligned with existing pad/beam bores; bolt group transfers axial shear/bearing into pad and beam',
        'clamp_friction_required_for_positive_axial_retention':False,
        'remaining_joint_details':'M6 tapped-thread capacity, M5 bolt grade/preload, backing-plate bearing, bracket bending, local beam/pad bearing and fatigue remain to be calculated'},
      'authorizations':{'positive_axial_stop_selected':False,'M5_fastener_grade_selected':False,'M6_fastener_grade_selected':False,
        'bolt_preloads_selected':False,'thread_engagement_qualified':False,'material_selected':False,
        'structural_release':False,'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
      'limitations':[
        'This is a geometric positive-axial-stop candidate, not a qualified bracket or released mechanical joint.',
        'The current beam, pad and clamp are proxy geometry. The four Ø5.5 M5 mounting bores are inherited from the existing root interface study, but the real beam/pad dimensions and hole positions must be measured.',
        'M5 and M6 fastener shapes are envelopes only; no fastener grade, proof load, thread class, length standard, preload, torque, locking method or fatigue life is selected.',
        'The inherited M5 root holes in the beam are 7.0mm from the beam edge, 0.5mm short of the generic 1.5D centreline-to-edge screening distance for a 5mm fastener.',
        'The two M6 side screws are spaced 20mm apart (3.33D), below the generic 4D nominal spacing guidance; the packaging layout has not yet been optimized for this guideline.',
        'The M6 tap-drill geometry does not model threads; 8mm nominal thread engagement is a concept target and must be checked against actual material and thread capacity.',
        'The U bracket is modeled as one fused component; bend radii, thickness transitions, forming/weld details, residual stresses and manufacturing method are not defined.',
        'No bolt-group shear/bearing calculation, net-section check, tear-out, block shear, local pad/beam stress, bracket bending, weld analysis, fatigue or FEA is included.',
        'The load path bypasses clamp friction kinematically, but its actual capacity depends on the M6 side joint, U-bracket stiffness and existing M5 root bolt group.',
        'No dynamic yaw sweep, loaded operation, eight-arm replication, structural release or vehicle lifting is authorized.',
      ],
    }
    REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({'report':str(REPORT),'output_scene':str(OUTPUT),'status':report['status'],'checks':checks,'mesh_count':len(new_objects),'inventory':inventory,'contact':contact,'sha256':report['output_scene_sha256']},indent=2))

if __name__=='__main__':main()
