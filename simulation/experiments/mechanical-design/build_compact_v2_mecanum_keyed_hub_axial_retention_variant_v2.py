#!/usr/bin/env python3
"""Build a separate keyed-hub and compact axial-retainer CAD candidate for all Mecanum corners."""
from __future__ import annotations
import bpy, bmesh, json, math, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend'
OUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_keyed_hub_axial_retention_variant_v2.blend'
REPORT=ROOT/'simulation/results/compact_v2_mecanum_keyed_hub_axial_retention_variant_v2.json'


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def mesh_obj(name, verts, faces, root, coll):
    me=bpy.data.meshes.new(name+'_MESH'); me.from_pydata(verts,[],faces); me.update()
    # Recalculate outward normals for every generated closed solid before Boolean use.
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); me.update()
    ob=bpy.data.objects.new(name,me); coll.objects.link(ob); ob.parent=root; ob.matrix_parent_inverse.identity(); ob.location=(0,0,0); ob.rotation_euler=(0,0,0); ob.scale=(1,1,1)
    return ob

def ring_mesh(name, r_out, r_in, y0, y1, root, coll, n=96):
    verts=[]
    for y in (y0,y1):
        for r in (r_out,r_in):
            for i in range(n):
                a=2*math.pi*i/n; verts.append((r*math.cos(a)/1000,y/1000,r*math.sin(a)/1000))
    faces=[]
    for i in range(n):
        j=(i+1)%n
        faces += [(i,j,n+j,n+i), (2*n+i,3*n+i,3*n+j,2*n+j),
                  (i,2*n+i,2*n+j,j), (n+i,n+j,3*n+j,3*n+i)]
    return mesh_obj(name,verts,faces,root,coll)

def solid_cylinder_y(name, radius_mm, y0_mm, y1_mm, root, coll, n=64):
    verts=[]
    for y in (y0_mm,y1_mm):
        for i in range(n):
            a=2*math.pi*i/n; verts.append((radius_mm*math.cos(a)/1000,y/1000,radius_mm*math.sin(a)/1000))
    faces=[]
    for i in range(n):
        j=(i+1)%n; faces.append((i,j,n+j,n+i))
    faces.append(tuple(reversed(range(n))))
    faces.append(tuple(n+i for i in range(n)))
    return mesh_obj(name,verts,faces,root,coll)

def box_mesh(name, center, dims, angle, root, coll):
    cx,cy,cz=center; dx,dy,dz=(v/2000 for v in dims); pts=[]
    for x in (-dx,dx):
      for y in (-dy,dy):
       for z in (-dz,dz):
        xx=x*math.cos(angle)+z*math.sin(angle); zz=-x*math.sin(angle)+z*math.cos(angle)
        pts.append(((cx+xx)/1000,(cy+y)/1000,(cz+zz)/1000))
    faces=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    return mesh_obj(name,pts,faces,root,coll)

def apply_bool(target, cutter, operation, name):
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active=target; target.select_set(True)
    mod=target.modifiers.new(name,'BOOLEAN'); mod.operation=operation; mod.solver='EXACT'; mod.object=cutter
    bpy.ops.object.modifier_apply(modifier=mod.name)

def closed_manifold(obj):
    bm=bmesh.new(); bm.from_mesh(obj.data); bad=sum(1 for e in bm.edges if not e.is_manifold)
    result={'vertices':len(bm.verts),'faces':len(bm.faces),'non_manifold_edges':bad,'closed_manifold':bad==0}; bm.free(); return result

def intersection_volume_mm3(a,b,root,coll):
    probe=a.copy(); probe.data=a.data.copy(); probe.name='TEMP_INTERSECTION_PROBE'; coll.objects.link(probe); probe.parent=root; probe.matrix_parent_inverse.identity(); probe.matrix_basis=a.matrix_basis.copy()
    apply_bool(probe,b,'INTERSECT','EXACT_INTERSECTION_SCREEN')
    bm=bmesh.new(); bm.from_mesh(probe.data); vol=abs(bm.calc_volume(signed=True))*1e9; faces=len(bm.faces); bm.free(); bpy.data.objects.remove(probe,do_unlink=True)
    return {'volume_mm3':vol,'faces':faces,'positive_volume':vol>1e-5,'classification_threshold_mm3':1e-5}

def object_bounds_y(obj, root):
    pts=[root.matrix_world.inverted() @ (obj.matrix_world @ v.co) for v in obj.data.vertices]
    return min(p.y for p in pts)*1000,max(p.y for p in pts)*1000

def mark(obj, family):
    obj['physical_component']=False; obj['candidate_family']=family; obj['status']='GEOMETRY_CANDIDATE_NOT_SELECTED'

source_hash=sha(SOURCE)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene
coll=bpy.data.collections.new('KEYED_HUB_AXIAL_RETENTION_VARIANT_V2_NONDESTRUCTIVE'); scene.collection.children.link(coll)
roots=sorted([o for o in scene.objects if o.name.startswith('DRIVE_CORNER_ROOT |')],key=lambda o:o.name)
rows=[]
for root in roots:
    meshes=[o for o in scene.objects if o.type=='MESH' and o.parent==root]
    hubs=[o for o in meshes if o.name.startswith('WHEEL_HUB_RING |')]
    shafts=[o for o in meshes if o.name.startswith('CONTINUOUS_OUTPUT_SHAFT |')]
    monos=[o for o in meshes if o.name.startswith('MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |')]
    if len(hubs)!=1 or len(shafts)!=1 or len(monos)!=2: raise RuntimeError(f'Unexpected assembly in {root.name}')
    hub,shaft=hubs[0],shafts[0]
    hy0,hy1=object_bounds_y(hub,root); sign=1 if (hy0+hy1)>0 else -1
    def center_y(o):
        a,b=object_bounds_y(o,root); return (a+b)/2
    driven=max(monos,key=lambda o:sign*center_y(o))
    local=[root.matrix_world.inverted() @ (driven.matrix_world @ v.co) for v in driven.data.vertices]
    planar=[]
    for poly in driven.data.polygons:
        ys=[local[i].y*1000 for i in poly.vertices]
        if max(ys)-min(ys)<=1e-4: planar.append(sum(ys)/len(ys))
    hub_out=hy1 if sign>0 else hy0
    base=min(planar,key=lambda y:abs(y-hub_out))
    outer=max(planar,key=lambda y:abs(y))
    inboard=base-sign*14.0
    prefix=root.name.split('|')[1].strip()+'_'+root.name.split('|')[2].strip()

    # Build six-lug sleeve/pilot and cut the actual 6 x 2.8 mm hub keyway.
    sleeve=ring_mesh('CANDIDATE_KEYED_HUB_BODY | '+prefix,19.0,11.1,min(inboard,base),max(inboard,base),root,coll)
    pilot=ring_mesh('TEMP_PILOT | '+prefix,19.6,11.1,min(base,outer),max(base,outer),root,coll)
    apply_bool(sleeve,pilot,'UNION','UNION_STEPPED_PILOT'); bpy.data.objects.remove(pilot,do_unlink=True)
    lug_center_y=(base+outer)/2
    for i in range(6):
        a=2*math.pi*i/6
        lug=box_mesh('TEMP_LUG_'+str(i), (20.1*math.cos(a),lug_center_y,20.1*math.sin(a)), (1.0,abs(outer-base),2.5),a,root,coll)
        apply_bool(sleeve,lug,'UNION','UNION_LUG_'+str(i)); bpy.data.objects.remove(lug,do_unlink=True)
    hub_slot=box_mesh('TEMP_HUB_KEYWAY | '+prefix,(0,(base+inboard)/2,12.5),(6.10,14.04,2.90),0,root,coll)
    apply_bool(sleeve,hub_slot,'DIFFERENCE','CUT_HUB_KEYWAY_6X2_8'); bpy.data.objects.remove(hub_slot,do_unlink=True)
    sleeve.name='CANDIDATE_KEYED_HUB_6LUG | '+prefix; mark(sleeve,'KEYED_HUB_6LUG')
    sleeve['hub_keyway_width_mm']=6.10; sleeve['hub_keyway_depth_mm']=2.8; sleeve['keyway_length_mm']=14.0; sleeve['pilot_diameter_mm']=39.2; sleeve['lug_count']=6

    # Duplicate the original spider and machine six corresponding nominal mortises.
    spider=driven.copy(); spider.data=driven.data.copy(); spider.name='CANDIDATE_SPIDER_6MORTISE | '+prefix; coll.objects.link(spider); spider.parent=root; spider.matrix_parent_inverse.identity(); spider.matrix_basis=driven.matrix_basis.copy()
    cutter_verts=[]; cutter_faces=[]
    for i in range(6):
        a=2*math.pi*i/6; cx=20.1*math.cos(a); cz=20.1*math.sin(a); dx=1.2/2; dy=(abs(outer-base)+0.2)/2; dz=2.7/2; idx=len(cutter_verts)
        for x in (-dx,dx):
          for y in (-dy,dy):
           for z in (-dz,dz):
            xx=x*math.cos(a)+z*math.sin(a); zz=-x*math.sin(a)+z*math.cos(a)
            cutter_verts.append(((cx+xx)/1000,(lug_center_y+y)/1000,(cz+zz)/1000))
        cutter_faces += [tuple(idx+j for j in f) for f in [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]]
    mortise_cutter=mesh_obj('TEMP_MORTISES | '+prefix,cutter_verts,cutter_faces,root,coll)
    apply_bool(spider,mortise_cutter,'DIFFERENCE','CUT_SIX_MORTISES'); bpy.data.objects.remove(mortise_cutter,do_unlink=True); mark(spider,'SIX_MORTISE_SPIDER')

    # Create a candidate shaft copy; extend its end by the measured 0.371 mm package gap.
    shaft_candidate=shaft.copy(); shaft_candidate.data=shaft.data.copy(); shaft_candidate.name='CANDIDATE_KEYED_OUTPUT_SHAFT | '+prefix; coll.objects.link(shaft_candidate); shaft_candidate.parent=root; shaft_candidate.matrix_parent_inverse.identity(); shaft_candidate.matrix_basis=shaft.matrix_basis.copy()
    sy0,sy1=object_bounds_y(shaft,root); shaft_end=sy1 if sign>0 else sy0
    extension=max(0.0,sign*(base-shaft_end))
    if extension>1e-5:
        ext=solid_cylinder_y('TEMP_SHAFT_END_EXTENSION | '+prefix,11.0,min(shaft_end,base),max(shaft_end,base),root,coll)
        apply_bool(shaft_candidate,ext,'UNION','EXTEND_SHAFT_TO_HUB_DATUM'); bpy.data.objects.remove(ext,do_unlink=True)
    shaft_slot=box_mesh('TEMP_SHAFT_KEYSEAT | '+prefix,(0,(base+inboard)/2,11.0-3.5/2+0.025),(6.10,14.04,3.55),0,root,coll)
    apply_bool(shaft_candidate,shaft_slot,'DIFFERENCE','CUT_SHAFT_KEYSEAT_6X3_5'); bpy.data.objects.remove(shaft_slot,do_unlink=True)
    # M6 tapped-core envelope: 5.0 mm drill diameter, 10 mm engagement into shaft.
    thread_hole=solid_cylinder_y('TEMP_M6_CORE_DRILL | '+prefix,2.5,min(base-sign*10.2,base+sign*0.02),max(base-sign*10.2,base+sign*0.02),root,coll)
    apply_bool(shaft_candidate,thread_hole,'DIFFERENCE','DRILL_M6_TAP_CORE_5X10_2'); bpy.data.objects.remove(thread_hole,do_unlink=True)
    mark(shaft_candidate,'SHAFT_KEYSEAT_AND_M6_TAP_CORE'); shaft_candidate['keyseat_width_mm']=6.10; shaft_candidate['keyseat_depth_mm']=3.5; shaft_candidate['keyseat_length_mm']=14.0; shaft_candidate['thread_nominal']='M6x1'; shaft_candidate['tap_drill_diameter_mm']=5.0; shaft_candidate['tap_drill_depth_mm']=10.2; shaft_candidate['thread_engagement_mm']=10.0; shaft_candidate['end_extension_mm']=extension

    # Model a DIN-size key envelope: 6 x 6 x 14 mm.
    key=box_mesh('CANDIDATE_PARALLEL_KEY_6X6X14 | '+prefix,(0,(base+inboard)/2,10.52),(6.0,14.0,6.0),0,root,coll)
    mark(key,'PARALLEL_KEY_6X6X14'); key['nominal_dimensions_mm']='6 x 6 x 14'; key['material']='UNSPECIFIED'

    # Compact axial retainer: stepped washer with pilot spigot plus M6 screw envelope.
    flange=ring_mesh('CANDIDATE_RETAINER_FLANGE | '+prefix,13.0,3.25,outer,outer+sign*2.0,root,coll)
    spigot=ring_mesh('TEMP_RETAINER_SPIGOT | '+prefix,10.9,3.25,base,outer+sign*0.01,root,coll)
    apply_bool(flange,spigot,'UNION','UNION_RETAINER_SPIGOT'); bpy.data.objects.remove(spigot,do_unlink=True)
    flange.name='CANDIDATE_AXIAL_RETAINER_CAP | '+prefix; mark(flange,'AXIAL_RETAINER_CAP')
    flange['flange_od_mm']=26.0; flange['flange_thickness_mm']=2.0; flange['spigot_od_mm']=21.8; flange['spigot_length_mm']=2.0; flange['central_clearance_diameter_mm']=6.5
    screw_head=solid_cylinder_y('TEMP_M6_HEAD | '+prefix,5.0,min(outer+sign*2.0,outer+sign*6.0),max(outer+sign*2.0,outer+sign*6.0),root,coll,48)
    screw_shank=solid_cylinder_y('TEMP_M6_SHANK | '+prefix,2.4,min(base-sign*10.0,outer+sign*2.0),max(base-sign*10.0,outer+sign*2.0),root,coll,48)
    apply_bool(screw_head,screw_shank,'UNION','UNION_M6_SHANK'); bpy.data.objects.remove(screw_shank,do_unlink=True)
    # Hex socket recess in the external face of the screw head.
    socket_depth=2.5; socket_radius=2.35
    socket=solid_cylinder_y('TEMP_HEX_SOCKET | '+prefix,socket_radius,min(outer+sign*(6.0-socket_depth),outer+sign*6.02),max(outer+sign*(6.0-socket_depth),outer+sign*6.02),root,coll,6)
    apply_bool(screw_head,socket,'DIFFERENCE','CUT_HEX_SOCKET'); bpy.data.objects.remove(socket,do_unlink=True)
    screw_head.name='CANDIDATE_M6_AXIAL_RETAINING_SCREW | '+prefix; mark(screw_head,'M6_AXIAL_RETAINING_SCREW')
    screw_head['thread_nominal']='M6x1'; screw_head['thread_engagement_mm']=10.0; screw_head['threaded_shank_root_diameter_mm']=4.8; screw_head['head_diameter_mm']=10.0; screw_head['head_height_mm']=4.0; screw_head['hex_socket_across_corners_mm']=4.7; screw_head['thread_flanks_modeled']=False

    parts={'hub':sleeve,'spider':spider,'shaft':shaft_candidate,'key':key,'retainer':flange,'screw':screw_head}
    # Mesh-level verification and Boolean intersection volumes for the critical fitted interfaces.
    mesh_quality={k:closed_manifold(v) for k,v in parts.items()}
    intersections={
      'key_to_shaft':intersection_volume_mm3(key,shaft_candidate,root,coll),
      'key_to_hub':intersection_volume_mm3(key,sleeve,root,coll),
      'hub_to_shaft':intersection_volume_mm3(sleeve,shaft_candidate,root,coll),
      'retainer_to_hub':intersection_volume_mm3(flange,sleeve,root,coll),
      'retainer_to_shaft':intersection_volume_mm3(flange,shaft_candidate,root,coll),
      'screw_to_retainer':intersection_volume_mm3(screw_head,flange,root,coll),
      'screw_to_shaft':intersection_volume_mm3(screw_head,shaft_candidate,root,coll),
      'hub_to_spider':intersection_volume_mm3(sleeve,spider,root,coll),
    }
    rows.append({'corner':root.name,'base_face_y_mm':base,'monoblock_outer_face_y_mm':outer,'shaft_end_original_y_mm':shaft_end,'shaft_extension_mm':extension,'keyway':{'width_mm':6.10,'shaft_depth_mm':3.5,'hub_depth_mm':2.8,'length_mm':14.0,'key_dimensions_mm':[6.0,6.0,14.0]},'axial_retention':{'type':'shouldered_pilot_cap_plus_M6_screw','pilot_diameter_mm':21.8,'pilot_length_mm':2.0,'flange_od_mm':26.0,'flange_thickness_mm':2.0,'screw_nominal':'M6x1','thread_engagement_mm':10.0,'head_od_mm':10.0,'head_height_mm':4.0,'total_outboard_projection_from_monoblock_face_mm':6.0},'mesh_quality':mesh_quality,'intersections':intersections,'candidate_objects':[o.name for o in parts.values()]})

bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
report={'audit':'compact_v2_mecanum_keyed_hub_axial_retention_variant_v2','status':'NONDESTRUCTIVE_KEY_AND_AXIAL_RETENTION_GEOMETRY_CANDIDATE_BUILT','date':'2026-12-28','source_scene':str(SOURCE.relative_to(ROOT)),'source_scene_sha256_before':source_hash,'source_scene_sha256_after':sha(SOURCE),'source_scene_unchanged':sha(SOURCE)==source_hash,'variant_scene':str(OUT.relative_to(ROOT)),'corner_count':len(rows),'per_corner':rows,'nominal_design_basis':{'shaft_diameter_mm':22.0,'standard_key_envelope_mm':[6.0,6.0,14.0],'shaft_keyseat_depth_mm':3.5,'hub_keyway_depth_mm':2.8,'shaft_keyseat_length_mm':14.0,'hub_keyway_length_mm':14.0,'axial_retainer':'pilot cap with M6 axial screw','retainer_pilot_diameter_mm':21.8,'retainer_pilot_length_mm':2.0,'retainer_flange_od_mm':26.0,'retainer_flange_thickness_mm':2.0,'screw_thread_nominal':'M6x1','screw_thread_engagement_mm':10.0,'shaft_thread_tap_drill_mm':5.0,'shaft_tap_drill_depth_mm':10.2,'outboard_projection_mm':6.0,'tap_drill_depth_mm':10.2,'retainer_projected_bearing_area_mm2':math.pi*(13.0**2-11.1**2)},'limitations':['All source components remain proxy geometry; nominal 22 mm shaft and gearbox manufacturer interface are unverified.','Key and keyways are nominal envelopes only; fit classes, tolerances, corner radii, key material and torque allowables are not specified.','The M6 thread flanks are not modeled; only a 5 mm tap-drill core at 10.2 mm depth and 4.8 mm screw root envelope are represented.','Retainer cap bearing area, screw preload, thread stripping, fatigue, loosening, axial thrust and outboard clearance are not validated.','Six-lug load sharing, local contact pressure, material strength, stress concentration, FEA and physical testing remain open.','Boolean intersection and manifold results are mesh geometry checks, not structural validation.'],'authorization':'Separate candidate scene only; original source scene unchanged; no design selection, manufacturing release or loaded operation.'}
REPORT.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'variant':str(OUT),'report':str(REPORT),'source_unchanged':report['source_scene_unchanged'],'corners':len(rows),'all_parts_manifold':all(v['closed_manifold'] for r in rows for v in r['mesh_quality'].values()),'positive_critical_intersections':sum(x['positive_volume'] for r in rows for x in r['intersections'].values()),'max_intersection_mm3':max(x['volume_mm3'] for r in rows for x in r['intersections'].values())},indent=2))
