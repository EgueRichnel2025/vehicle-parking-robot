#!/usr/bin/env python3
"""Build a non-destructive max-envelope ISO 7380-1 M6 head proxy in a V4 scene."""
from __future__ import annotations
import bpy,bmesh,json,math,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_keyed_hub_axial_retention_variant_v3.blend'
OUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_iso7380_m6_head_envelope_variant_v4.blend'
REPORT=ROOT/'simulation/results/compact_v2_mecanum_iso7380_m6_head_envelope_variant_v4.json'
HEAD_D=10.50; HEAD_H=3.30; BEARING_D_MIN=9.26; SOCKET_AF_MAX=4.095; SOCKET_DEPTH_MAX=2.26; SHANK_D=4.80; THREAD_LENGTH=10.0

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def mesh_obj(name,verts,faces,root,coll):
    me=bpy.data.meshes.new(name+'_MESH'); me.from_pydata(verts,[],faces); me.update()
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); me.update()
    ob=bpy.data.objects.new(name,me); coll.objects.link(ob); ob.parent=root; ob.matrix_parent_inverse.identity(); ob.location=(0,0,0); ob.rotation_euler=(0,0,0); ob.scale=(1,1,1)
    return ob
def cylinder_y(name,radius,y0,y1,root,coll,n=96):
    verts=[]
    for y in (y0,y1):
        for i in range(n):
            a=2*math.pi*i/n; verts.append((radius*math.cos(a)/1000,y/1000,radius*math.sin(a)/1000))
    faces=[]
    for i in range(n):
        j=(i+1)%n; faces.append((i,j,n+j,n+i))
    faces += [tuple(reversed(range(n))),tuple(n+i for i in range(n))]
    return mesh_obj(name,verts,faces,root,coll)
def apply_bool(target,cutter,operation,name):
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active=target; target.select_set(True)
    mod=target.modifiers.new(name,'BOOLEAN'); mod.operation=operation; mod.solver='EXACT'; mod.object=cutter
    bpy.ops.object.modifier_apply(modifier=mod.name)
def closed_manifold(obj):
    bm=bmesh.new(); bm.from_mesh(obj.data); bad=sum(not e.is_manifold for e in bm.edges)
    out={'vertices':len(bm.verts),'faces':len(bm.faces),'non_manifold_edges':bad,'closed_manifold':bad==0}; bm.free(); return out
def intersection_volume(a,b,root,coll):
    probe=a.copy(); probe.data=a.data.copy(); probe.name='_TEMP_ISO7380_INTERSECTION'; coll.objects.link(probe); probe.parent=root; probe.matrix_parent_inverse.identity(); probe.matrix_basis=a.matrix_basis.copy()
    apply_bool(probe,b,'INTERSECT','_TEMP_ISO7380_EXACT_INTERSECTION')
    bm=bmesh.new(); bm.from_mesh(probe.data); vol=abs(bm.calc_volume(signed=True))*1e9; faces=len(bm.faces); bm.free()
    mesh=probe.data; bpy.data.objects.remove(probe,do_unlink=True)
    if mesh.users==0: bpy.data.meshes.remove(mesh)
    return {'volume_mm3':vol,'faces':faces,'positive_above_1e-6_mm3':vol>1e-6}

def local_y_bounds(obj):
    return [min(v.co.y*1000 for v in obj.data.vertices),max(v.co.y*1000 for v in obj.data.vertices)]

source_hash=sha(SOURCE)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene
coll=bpy.data.collections.new('ISO7380_1_M6_MAX_HEAD_ENVELOPE_V4_NONDESTRUCTIVE'); scene.collection.children.link(coll)
roots=sorted([o for o in bpy.data.objects if o.name.startswith('DRIVE_CORNER_ROOT |')],key=lambda o:o.name)
rows=[]
for root in roots:
    suffix=root.name.split('|')[1].strip()+'_'+root.name.split('|')[2].strip()
    screw_name='CANDIDATE_M6_AXIAL_RETAINING_SCREW | '+suffix
    old=bpy.data.objects.get(screw_name)
    if old is None: raise RuntimeError(f'Missing original M6 envelope: {screw_name}')
    radial=[math.hypot(v.co.x*1000,v.co.z*1000) for v in old.data.vertices]
    head_y=[v.co.y*1000 for v,r in zip(old.data.vertices,radial) if r>4.8]
    old_min,old_max=local_y_bounds(old)
    old_mesh=old.data
    if len(head_y)<10: raise RuntimeError('Cannot isolate the existing head envelope')
    cap_min,cap_max=min(head_y),max(head_y)
    sign=1.0 if (cap_min+cap_max)/2>0 else -1.0
    cap_contact=cap_min if sign>0 else cap_max
    outboard=cap_contact+sign*HEAD_H
    inner_end=cap_contact-sign*14.0
    shank=cylinder_y('_TEMP_ISO7380_M6_SHANK | '+suffix,SHANK_D/2,min(inner_end,cap_contact+sign*0.01),max(inner_end,cap_contact+sign*0.01),root,coll,96)
    head=cylinder_y('_TEMP_ISO7380_M6_HEAD | '+suffix,HEAD_D/2,min(cap_contact,outboard),max(cap_contact,outboard),root,coll,96)
    apply_bool(head,shank,'UNION','_TEMP_UNION_ISO7380_SHANK_HEAD'); bpy.data.objects.remove(shank,do_unlink=True)
    # A cylindrical maximum-diameter envelope intentionally bounds the curved button profile.
    socket_radius=SOCKET_AF_MAX/math.sqrt(3.0)
    socket=cylinder_y('_TEMP_ISO7380_SOCKET | '+suffix,socket_radius,min(outboard-sign*0.02,outboard-sign*SOCKET_DEPTH_MAX),max(outboard-sign*0.02,outboard-sign*SOCKET_DEPTH_MAX),root,coll,6)
    apply_bool(head,socket,'DIFFERENCE','_TEMP_CUT_ISO7380_SOCKET'); bpy.data.objects.remove(socket,do_unlink=True)
    head.name=screw_name
    head['physical_component']=False; head['candidate_family']='ISO7380_1_M6_MAX_DIMENSION_ENVELOPE'; head['status']='GEOMETRY_ENVELOPE_ONLY_NOT_SELECTED'
    head['screw_standard_reference']='ISO 7380-1:2022'; head['thread_nominal']='M6x1'; head['thread_engagement_mm']=THREAD_LENGTH; head['thread_flanks_modeled']=False
    head['head_diameter_max_mm']=HEAD_D; head['head_height_max_mm']=HEAD_H; head['bearing_face_diameter_min_mm']=BEARING_D_MIN
    head['socket_across_flats_max_mm']=SOCKET_AF_MAX; head['socket_depth_max_mm']=SOCKET_DEPTH_MAX; head['head_loadability_fraction_of_thread_ultimate']=0.80
    quality=closed_manifold(head)
    dims=[float(x*1000) for x in head.dimensions]
    cap=next(o for o in bpy.data.objects if o.name=='CANDIDATE_AXIAL_RETAINER_CAP | '+suffix)
    shaft=next(o for o in bpy.data.objects if o.name=='CANDIDATE_KEYED_OUTPUT_SHAFT | '+suffix)
    head_cap=intersection_volume(head,cap,root,coll)
    head_shaft=intersection_volume(head,shaft,root,coll)
    bpy.data.objects.remove(old,do_unlink=True)
    if old_mesh.users==0: bpy.data.meshes.remove(old_mesh)
    head.name=screw_name
    rows.append({'corner':root.name,'object':head.name,'sign':sign,'head_contact_plane_local_y_mm':cap_contact,'head_outboard_plane_local_y_mm':outboard,'full_screw_dimensions_mm':dims,'head_geometry':{'diameter_max_mm':HEAD_D,'height_max_mm':HEAD_H,'bearing_face_diameter_min_mm':BEARING_D_MIN,'socket_across_flats_max_mm':SOCKET_AF_MAX,'socket_depth_max_mm':SOCKET_DEPTH_MAX,'socket_bottom_wall_min_mm':HEAD_H-SOCKET_DEPTH_MAX},'mesh_quality':quality,'exact_intersections':{'head_to_cap':head_cap,'screw_to_shaft':head_shaft},'geometry_representation':'Cylindrical maximum-diameter envelope; not the curved ISO button profile or a released fastener CAD.'})
bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
report={'audit':'compact_v2_mecanum_iso7380_m6_head_envelope_variant_v4','status':'NONDESTRUCTIVE_ISO7380_MAX_HEAD_ENVELOPES_BUILT','date':'2026-12-28','source_scene':str(SOURCE.relative_to(ROOT)),'source_scene_sha256_before':source_hash,'source_scene_sha256_after':sha(SOURCE),'source_scene_unchanged':sha(SOURCE)==source_hash,'variant_scene':str(OUT.relative_to(ROOT)),'corner_count':len(rows),'design_parameters':{'standard':'ISO 7380-1:2022','thread':'M6x1','head_diameter_max_mm':HEAD_D,'head_height_max_mm':HEAD_H,'bearing_face_diameter_min_mm':BEARING_D_MIN,'socket_across_flats_max_mm':SOCKET_AF_MAX,'socket_depth_max_mm':SOCKET_DEPTH_MAX,'minimum_socket_bottom_wall_mm':HEAD_H-SOCKET_DEPTH_MAX,'thread_engagement_target_mm':THREAD_LENGTH,'thread_flanks_modeled':False},'per_corner':rows,'all_screws_closed_manifold':all(r['mesh_quality']['closed_manifold'] for r in rows),'max_head_to_cap_intersection_mm3':max(r['exact_intersections']['head_to_cap']['volume_mm3'] for r in rows),'max_screw_to_shaft_intersection_mm3':max(r['exact_intersections']['screw_to_shaft']['volume_mm3'] for r in rows),'limitations':['The ISO 7380-1 curved button profile is represented by a conservative cylindrical maximum-diameter envelope; it is not a product CAD model.','The M6 thread flanks, incomplete thread, point/end form, product markings and manufacturing tolerances are not modeled.','The 10 mm engagement remains a target only and is outside the standard normal-engagement table; no thread gauges or process are selected.','The ISO 7380-1 head loadability relation (80% of thread ultimate load) is not a proof-load or preload rating.','No fastener part number, property class marking, coating, lubrication, torque, material or service axial load is selected.','Nominal mesh contact/intersection checks do not establish contact pressure, strength, fatigue, loosening, manufacturing fit or loaded operation.'],'authorization':{'fastener_product_selected':False,'preload_or_torque_selected':False,'thread_gauging_validated':False,'cap_bearing_capacity_approved':False,'structural_release':False,'manufacturing_release':False,'loaded_operation':False}}
REPORT.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'status':report['status'],'source_scene_unchanged':report['source_scene_unchanged'],'corners':len(rows),'all_closed_manifold':report['all_screws_closed_manifold'],'max_head_cap_intersection_mm3':report['max_head_to_cap_intersection_mm3'],'max_screw_shaft_intersection_mm3':report['max_screw_to_shaft_intersection_mm3'],'max_dims_mm':report['design_parameters']},indent=2))
