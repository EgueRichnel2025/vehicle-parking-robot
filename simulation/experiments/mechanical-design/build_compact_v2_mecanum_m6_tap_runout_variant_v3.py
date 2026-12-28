#!/usr/bin/env python3
"""Create an independent deeper M6 tap-drill/runout candidate for all eight wheel shafts."""
from __future__ import annotations
import bpy, bmesh, json, math, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_keyed_hub_axial_retention_variant_v2.blend'
OUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_keyed_hub_axial_retention_variant_v3.blend'
REPORT=ROOT/'simulation/results/compact_v2_mecanum_m6_tap_runout_variant_v3.json'
V2_REPORT=ROOT/'simulation/results/compact_v2_mecanum_keyed_hub_axial_retention_variant_v2.json'


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def mesh_object(name, verts, faces, parent, collection):
    mesh=bpy.data.meshes.new(name+'_MESH'); mesh.from_pydata(verts,[],faces); mesh.update()
    bm=bmesh.new(); bm.from_mesh(mesh); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(mesh); bm.free(); mesh.update()
    obj=bpy.data.objects.new(name,mesh); collection.objects.link(obj)
    obj.parent=parent; obj.matrix_parent_inverse.identity(); obj.location=(0,0,0); obj.rotation_euler=(0,0,0); obj.scale=(1,1,1)
    return obj

def cylinder_y(name, radius, y_a, y_b, parent, collection, n=96):
    verts=[]
    for y in (y_a,y_b):
        for i in range(n):
            a=2*math.pi*i/n; verts.append((radius*math.cos(a)/1000,y/1000,radius*math.sin(a)/1000))
    faces=[]
    for i in range(n):
        j=(i+1)%n; faces.append((i,j,n+j,n+i))
    faces.append(tuple(reversed(range(n)))); faces.append(tuple(n+i for i in range(n)))
    return mesh_object(name,verts,faces,parent,collection)

def cone_y(name, radius, base_y, tip_y, parent, collection, n=96):
    verts=[]
    for i in range(n):
        a=2*math.pi*i/n; verts.append((radius*math.cos(a)/1000,base_y/1000,radius*math.sin(a)/1000))
    tip_index=len(verts); verts.append((0,tip_y/1000,0))
    faces=[]
    for i in range(n):
        j=(i+1)%n; faces.append((i,j,tip_index))
    faces.append(tuple(reversed(range(n))))
    return mesh_object(name,verts,faces,parent,collection)

def apply_bool(target,cutter,name):
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active=target; target.select_set(True)
    mod=target.modifiers.new(name,'BOOLEAN'); mod.operation='DIFFERENCE'; mod.solver='EXACT'; mod.object=cutter
    result=bpy.ops.object.modifier_apply(modifier=mod.name)
    if 'FINISHED' not in result: raise RuntimeError(f'Boolean failed: {target.name}')

def mesh_quality(obj):
    bm=bmesh.new(); bm.from_mesh(obj.data); bad=sum(1 for e in bm.edges if not e.is_manifold)
    out={'vertices':len(bm.verts),'faces':len(bm.faces),'non_manifold_edges':bad,'closed_manifold':bad==0}; bm.free(); return out

source_hash=sha(SOURCE)
v2=json.loads(V2_REPORT.read_text(encoding='utf-8'))
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene
coll=bpy.data.collections.new('M6_TAP_DRILL_RUNOUT_VARIANT_V3_NONDESTRUCTIVE'); scene.collection.children.link(coll)
rows=[]
straight_depth=13.2
full_thread_target=10.0
runout_allowance=straight_depth-full_thread_target
point_angle=118.0
point_depth=(2.5/math.tan(math.radians(point_angle/2)))
for data in v2['per_corner']:
    root_name=data['corner']; root=bpy.data.objects[root_name]
    prefix=root_name.split('|')[1].strip()+'_'+root_name.split('|')[2].strip()
    shaft=bpy.data.objects['CANDIDATE_KEYED_OUTPUT_SHAFT | '+prefix]
    base=float(data['base_face_y_mm']); sign=1 if base>0 else -1
    # Existing V2 hole is Ø5 x 10.2 straight. Extend it with 0.2 mm overlap to
    # avoid a coplanar Boolean seam, then add a 118-degree drill-point cone.
    old_depth=float(shaft.get('tap_drill_depth_mm',10.2))
    if straight_depth <= old_depth: raise RuntimeError('New drill depth must exceed V2 depth')
    cyl_start=base-sign*(old_depth-0.2)
    cyl_end=base-sign*straight_depth
    cyl=cylinder_y('TEMP_M6_TAP_DRILL_EXTENSION | '+prefix,2.5,cyl_start,cyl_end,root,coll)
    apply_bool(shaft,cyl,'EXTEND_M6_TAP_DRILL_TO_13P2'); bpy.data.objects.remove(cyl,do_unlink=True)
    cone_base=base-sign*straight_depth; cone_tip=base-sign*(straight_depth+point_depth)
    cone=cone_y('TEMP_M6_DRILL_POINT | '+prefix,2.5,cone_base,cone_tip,root,coll)
    apply_bool(shaft,cone,'ADD_118_DEG_DRILL_POINT'); bpy.data.objects.remove(cone,do_unlink=True)
    shaft['tap_drill_diameter_mm']=5.0
    shaft['tap_drill_straight_depth_mm']=straight_depth
    shaft['tap_drill_depth_mm']=straight_depth
    shaft['tap_drill_point_angle_deg']=point_angle
    shaft['tap_drill_point_depth_mm']=point_depth
    shaft['tap_drill_total_depth_mm']=straight_depth+point_depth
    shaft['target_full_form_thread_engagement_mm']=full_thread_target
    shaft['drill_runout_allowance_beyond_target_engagement_mm']=runout_allowance
    shaft['thread_flanks_modeled']=False
    shaft['status']='GEOMETRY_CANDIDATE_NOT_SELECTED'
    quality=mesh_quality(shaft)
    if not quality['closed_manifold']: raise RuntimeError(f'Non-manifold shaft after drill extension: {root_name}')
    rows.append({'corner':root_name,'shaft_object':shaft.name,'old_straight_drill_depth_mm':old_depth,'new_straight_drill_depth_mm':straight_depth,'tap_drill_diameter_mm':5.0,'target_full_form_engagement_mm':full_thread_target,'straight_depth_runout_allowance_mm':runout_allowance,'drill_point_angle_deg':point_angle,'drill_point_depth_mm':point_depth,'total_drilled_depth_mm':straight_depth+point_depth,'thread_flanks_modeled':False,'shaft_mesh_quality':quality})

bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
report={'audit':'compact_v2_mecanum_m6_tap_runout_variant_v3','status':'NONDESTRUCTIVE_DRILL_DEPTH_CANDIDATE_BUILT','source_scene':str(SOURCE.relative_to(ROOT)),'source_scene_sha256_before':source_hash,'source_scene_sha256_after':sha(SOURCE),'source_scene_unchanged':sha(SOURCE)==source_hash,'v2_scene':str(SOURCE.relative_to(ROOT)),'variant_scene':str(OUT.relative_to(ROOT)),'corner_count':len(rows),'design_parameters':{'tap_drill_diameter_mm':5.0,'tap_drill_straight_depth_mm':straight_depth,'target_full_form_thread_engagement_mm':full_thread_target,'straight_depth_runout_allowance_mm':runout_allowance,'drill_point_angle_deg':point_angle,'drill_point_depth_mm':point_depth,'total_drilled_depth_mm':straight_depth+point_depth,'screw_nominal':'M6x1','screw_thread_length_target_mm':10.0},'per_corner':rows,'limitations':['Shaft remains a packaging proxy; no steel grade, yield strength, hardness or fatigue data are present.','The model adds a 3.2 mm straight-drill reserve plus a 118-degree drill point; this is a geometric tap-lead allowance candidate, not proof that a specific tap reaches 10 mm full-form engagement.','ISO 965 tolerance limits must be selected and the 10 mm engagement is beyond the common 3–9 mm normal engagement range listed for M6x1 6H in ISO 965-2:2024; verify with the applicable long-engagement tolerance group and calibrated GO/NO-GO gauges.','Helical thread flanks, tap chamfer/runout, screw thread runout and bottom clearance are not fully modeled.','No material-specific thread-strip capacity or fastener preload is approved by this build.','Original Blender scene and previous v2 candidate remain unchanged.'],'authorization':'Separate V3 candidate only; no design selection, manufacturing release, tightening torque or loaded operation.'}
REPORT.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'variant':str(OUT),'report':str(REPORT),'source_unchanged':report['source_scene_unchanged'],'corners':len(rows),'all_shaft_meshes_manifold':all(r['shaft_mesh_quality']['closed_manifold'] for r in rows),'drill_straight_depth_mm':straight_depth,'target_engagement_mm':full_thread_target,'runout_mm':runout_allowance,'drill_point_mm':point_depth,'total_depth_mm':straight_depth+point_depth},indent=2))
