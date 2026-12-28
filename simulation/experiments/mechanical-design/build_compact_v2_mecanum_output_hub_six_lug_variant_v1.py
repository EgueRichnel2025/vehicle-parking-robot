#!/usr/bin/env python3
"""Build a non-destructive eight-corner Mecanum output-hub coupling geometry candidate."""
from __future__ import annotations
import bpy, bmesh, json, math, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend'
OUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_hub_six_lug_variant_v1.blend'
REPORT=ROOT/'simulation/results/compact_v2_mecanum_output_hub_six_lug_variant_v1.json'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def mesh_obj(name, verts, faces, root, coll):
    me=bpy.data.meshes.new(name+'_MESH'); me.from_pydata(verts,[],faces); me.update()
    ob=bpy.data.objects.new(name,me); coll.objects.link(ob); ob.parent=root; ob.matrix_parent_inverse.identity(); ob.location=(0,0,0); ob.rotation_euler=(0,0,0); ob.scale=(1,1,1)
    return ob
def ring_mesh(name, r_out, r_in, y0, y1, root, coll, n=96):
    verts=[]
    for y in (y0,y1):
        for r in (r_out,r_in):
            for i in range(n):
                a=2*math.pi*i/n; verts.append((r*math.cos(a)/1000,y/1000,r*math.sin(a)/1000))
    faces=[]
    # indices: y0 outer 0, y0 inner 1, y1 outer 2, y1 inner 3
    for i in range(n):
        j=(i+1)%n
        faces += [(i,j,n+j,n+i), (2*n+i,3*n+i,3*n+j,2*n+j),
                  (i,2*n+i,2*n+j,j), (n+i,n+j,3*n+j,3*n+i)]
    return mesh_obj(name,verts,faces,root,coll)
def box_mesh(name, center, dims, angle, root, coll):
    # local box: X radial, Y axial, Z tangential before rotation about Y
    cx,cy,cz=center; dx,dy,dz=(v/2000 for v in dims)
    pts=[]
    for x in (-dx,dx):
      for y in (-dy,dy):
       for z in (-dz,dz):
        xx=x*math.cos(angle)+z*math.sin(angle); zz=-x*math.sin(angle)+z*math.cos(angle)
        pts.append(((cx+xx)/1000,(cy+y)/1000,(cz+zz)/1000))
    # vertex order generated x,y,z
    faces=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    return mesh_obj(name,pts,faces,root,coll)
def apply_bool(target, cutter, operation, name):
    bpy.context.view_layer.objects.active=target; target.select_set(True); cutter.select_set(False)
    mod=target.modifiers.new(name,'BOOLEAN'); mod.operation=operation; mod.solver='EXACT'; mod.object=cutter
    bpy.ops.object.modifier_apply(modifier=mod.name)
def closed_manifold(obj):
    bm=bmesh.new(); bm.from_mesh(obj.data)
    bad=sum(1 for e in bm.edges if not e.is_manifold)
    faces=len(bm.faces); verts=len(bm.verts); bm.free()
    return {'vertices':verts,'faces':faces,'non_manifold_edges':bad,'closed_manifold':bad==0}
def intersection_volume_mm3(a,b,root,coll):
    probe=a.copy(); probe.data=a.data.copy(); probe.name='TEMP_INTERSECTION_PROBE'; coll.objects.link(probe); probe.parent=root; probe.matrix_parent_inverse.identity(); probe.matrix_basis=a.matrix_basis.copy()
    apply_bool(probe,b,'INTERSECT','EXACT_INTERSECTION_SCREEN')
    bm=bmesh.new(); bm.from_mesh(probe.data); vol=abs(bm.calc_volume(signed=True))*1e9; faces=len(bm.faces); bm.free(); bpy.data.objects.remove(probe,do_unlink=True)
    return {'volume_mm3':vol,'faces':faces,'positive_volume':vol>1e-7}

source_hash=sha(SOURCE)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene
coll=bpy.data.collections.new('OUTPUT_HUB_SIX_LUG_VARIANT_V1_NONDESTRUCTIVE'); scene.collection.children.link(coll)
roots=sorted([o for o in scene.objects if o.name.startswith('DRIVE_CORNER_ROOT |')],key=lambda o:o.name)
rows=[]
for root in roots:
    meshes=[o for o in scene.objects if o.type=='MESH' and o.parent==root]
    hubs=[o for o in meshes if o.name.startswith('WHEEL_HUB_RING |')]
    monos=[o for o in meshes if o.name.startswith('MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |')]
    plates=[o for o in meshes if o.name.startswith('MECANUM_SIDE_PLATE |')]
    if len(hubs)!=1 or len(monos)!=2 or len(plates)!=2: raise RuntimeError(f'Unexpected assembly in {root.name}')
    hub=hubs[0]; hb=[root.matrix_world.inverted() @ (hub.matrix_world @ v.co) for v in hub.data.vertices]
    hy0=min(p.y for p in hb)*1000; hy1=max(p.y for p in hb)*1000; s=1 if (hy0+hy1)>0 else -1
    def bounds_y(o):
        pts=[root.matrix_world.inverted() @ (o.matrix_world @ v.co) for v in o.data.vertices]
        return min(p.y for p in pts)*1000,max(p.y for p in pts)*1000
    driven=max(monos,key=lambda o:s*sum(bounds_y(o))/2)
    # Base is the planar monoblock face nearest the hub's outboard end.
    local=[root.matrix_world.inverted() @ (driven.matrix_world @ v.co) for v in driven.data.vertices]
    planar=[]
    for poly in driven.data.polygons:
        ys=[local[i].y*1000 for i in poly.vertices]
        if max(ys)-min(ys)<=1e-4: planar.append(sum(ys)/len(ys))
    hub_out=s*(hy1 if s>0 else -hy0)
    base=min(planar,key=lambda y:abs(y-hub_out))
    outer=max(planar,key=lambda y:abs(y))
    # The hub's outboard end is extended to the spider base; the keyed body reaches 14 mm inward.
    out_face=base; pilot_outer=outer
    inboard_end=out_face-s*14.0
    prefix=root.name.split('|')[1].strip()+'_'+root.name.split('|')[2].strip()
    sleeve=ring_mesh('CANDIDATE_HUB_SLEEVE | '+prefix,19.0,11.1,min(inboard_end,out_face),max(inboard_end,out_face),root,coll)
    pilot=ring_mesh('CANDIDATE_HUB_PILOT | '+prefix,19.6,11.1,min(out_face,pilot_outer),max(out_face,pilot_outer),root,coll)
    apply_bool(sleeve,pilot,'UNION','UNION_PILOT'); bpy.data.objects.remove(pilot,do_unlink=True)
    lugs=[]
    cy=(out_face+pilot_outer)/2
    for i in range(6):
        a=2*math.pi*i/6
        lug=box_mesh('TEMP_LUG_'+str(i), (20.1*math.cos(a),cy,20.1*math.sin(a)), (1.0,abs(pilot_outer-out_face),2.5),a,root,coll)
        apply_bool(sleeve,lug,'UNION','UNION_LUG_'+str(i)); bpy.data.objects.remove(lug,do_unlink=True)
    sleeve.name='CANDIDATE_MONOBLOCKED_HUB_6LUG | '+prefix
    sleeve['physical_component']=False; sleeve['status']='GEOMETRY_CANDIDATE_NOT_SELECTED'; sleeve['nominal_keyway_length_mm']=14.0; sleeve['pilot_diameter_mm']=39.2; sleeve['lug_count']=6
    # Duplicate the source spider and cut six matching pockets; original remains untouched.
    spider=driven.copy(); spider.data=driven.data.copy(); spider.name='CANDIDATE_SPIDER_6MORTISE | '+prefix; coll.objects.link(spider); spider.parent=root; spider.matrix_parent_inverse.identity(); spider.matrix_basis=driven.matrix_basis.copy()
    cutter_verts=[]; cutter_faces=[]
    for i in range(6):
        a=2*math.pi*i/6; cx=20.1*math.cos(a); cz=20.1*math.sin(a); dx=1.2/2; dy=(abs(pilot_outer-out_face)+0.2)/2; dz=2.7/2
        base_idx=len(cutter_verts)
        for x in (-dx,dx):
          for y in (-dy,dy):
           for z in (-dz,dz):
            xx=x*math.cos(a)+z*math.sin(a); zz=-x*math.sin(a)+z*math.cos(a)
            cutter_verts.append(((cx+xx)/1000,(cy+y)/1000,(cz+zz)/1000))
        cutter_faces += [tuple(base_idx+j for j in f) for f in [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]]
    cutter=mesh_obj('TEMP_MORTISE_CUTTER | '+prefix,cutter_verts,cutter_faces,root,coll)
    apply_bool(spider,cutter,'DIFFERENCE','CUT_SIX_MORTISES'); bpy.data.objects.remove(cutter,do_unlink=True)
    spider['physical_component']=False; spider['status']='GEOMETRY_CANDIDATE_NOT_SELECTED'; spider['mortise_count']=6
    # Hide copied references for clean presentation; retain candidate objects visible.
    sleeve.hide_set(False); spider.hide_set(False)
    rows.append({'corner':root.name,'base_face_y_mm':base,'outer_face_y_mm':outer,'keyed_sleeve_length_mm':14.0,'pilot_diameter_mm':39.2,'pilot_engagement_mm':abs(outer-base),'lug_count':6,'lug_radial_depth_mm':1.0,'lug_tangential_width_mm':2.5,'mortise_tangential_width_mm':2.7,'hub_mesh':closed_manifold(sleeve),'spider_mesh':closed_manifold(spider),'hub_spider_intersection':intersection_volume_mm3(sleeve,spider,root,coll),'candidate_objects':[sleeve.name,spider.name]})
# Save separate file and JSON evidence.
bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
report={'audit':'compact_v2_mecanum_output_hub_six_lug_variant_v1','status':'NONDESTRUCTIVE_GEOMETRY_CANDIDATE_BUILT','source_scene':str(SOURCE.relative_to(ROOT)),'source_scene_sha256_before':source_hash,'source_scene_sha256_after':sha(SOURCE),'source_scene_unchanged':sha(SOURCE)==source_hash,'variant_scene':str(OUT.relative_to(ROOT)),'corner_count':len(rows),'per_corner':rows,'limitations':['The source objects are packaging proxies, not released parts.','The 14 mm keyway is represented only by a cylindrical sleeve envelope; no keyway slot is cut yet.','The six lug/mortise geometry is nominal only; no tolerance, material, load sharing, contact stress or fatigue validation.','No axial retention, bearing, gearbox output shaft or motor coupling is defined.','Boolean manifold status is a mesh-topology check, not structural validation.'],'authorization':'Separate candidate scene only; original source scene unchanged; no fabrication, structural release or loaded operation.'}
REPORT.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'variant':str(OUT),'report':str(REPORT),'source_unchanged':report['source_scene_unchanged'],'corners':len(rows),'hub_manifold':sum(r['hub_mesh']['closed_manifold'] for r in rows),'spider_manifold':sum(r['spider_mesh']['closed_manifold'] for r in rows),'bad_hub':sum(r['hub_mesh']['non_manifold_edges']>0 for r in rows),'bad_spider':sum(r['spider_mesh']['non_manifold_edges']>0 for r in rows),'positive_intersections':sum(r['hub_spider_intersection']['positive_volume'] for r in rows),'max_intersection_mm3':max(r['hub_spider_intersection']['volume_mm3'] for r in rows)},indent=2))
