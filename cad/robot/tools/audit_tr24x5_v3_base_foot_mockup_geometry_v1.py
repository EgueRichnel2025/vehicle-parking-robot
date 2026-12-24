import bpy, json, hashlib
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[3]
mp=root/'cad/assemblies/test-benches/tr24x5_v3_base_foot_architecture_mockups_v1/tr24x5_v3_base_foot_architecture_mockups_v1.json'
manifest=json.loads(mp.read_text())
expected={'CONTINUOUS_UNDERFRAME_SHOE':1,'THREE_LOCAL_SEATS_AND_NODE_CASSETTE':3,'DEMOUNTABLE_CLAMPING_SHOE':7}
rows=[]; summaries=[]
for item in manifest['architectures']:
 p=root/item['files']['blend']; bpy.ops.wm.open_mainfile(filepath=str(p)); bpy.context.view_layer.update()
 objs=list(bpy.data.objects); meshes=[o for o in objs if o.type=='MESH']
 surfaces=[o for o in objs if isinstance(o.get('surface_thickness_mm'),(int,float)) and abs(float(o['surface_thickness_mm']))<1e-9]
 graphical=[o for o in objs if o.get('line_radius_is_graphical_only') is True]
 physical=[o for o in objs if o.get('physical_component') is True]
 fab=[o for o in objs if o.get('dimensioned_for_fabrication') is True]
 untagged=[o for o in meshes if o.get('physical_component') is not False or o.get('dimensioned_for_fabrication') is not False or o.get('structural_release') is not False]
 pts=[]
 for o in meshes:
  for c in o.bound_box: pts.append(o.matrix_world @ Vector(c))
 lo=[min(float(q[i]) for q in pts) for i in range(3)] if pts else None
 hi=[max(float(q[i]) for q in pts) for i in range(3)] if pts else None
 checks={'manifest_object_count_matches':len(objs)==item['object_count'],'zero_thickness_marker_count_matches':len(surfaces)==expected[item['id']],'no_physical_component_objects':len(physical)==0,'no_fabrication_dimensioned_objects':len(fab)==0,'all_meshes_explicitly_nonphysical':len(untagged)==0,'graphical_edges_explicitly_tagged':bool(graphical),'scene_nonphysical_status':bpy.context.scene.get('physical_component_geometry_present') is False,'scene_no_structural_release':bpy.context.scene.get('structural_release') is False}
 counts={t:sum(o.type==t for o in objs) for t in sorted({o.type for o in objs})}
 digest=hashlib.sha256(p.read_bytes()).hexdigest()
 s={'architecture_id':item['id'],'code':item['code'],'blend_path':item['files']['blend'],'sha256':digest,'manifest_object_count':item['object_count'],'actual_object_count':len(objs),'object_type_counts':counts,'mesh_count':len(meshes),'zero_thickness_surface_count':len(surfaces),'graphical_edge_count':len(graphical),'physical_component_count':len(physical),'fabrication_dimensioned_count':len(fab),'unclassified_or_authorized_mesh_count':len(untagged),'bounds_min_xyz_mm':lo,'bounds_max_xyz_mm':hi,'checks':checks,'all_checks_passed':all(checks.values())}
 summaries.append(s)
 for o in objs:
  b=None
  if o.type=='MESH':
   pp=[o.matrix_world@Vector(c) for c in o.bound_box]
   b=([round(min(float(x[i]) for x in pp),6) for i in range(3)],[round(max(float(x[i]) for x in pp),6) for i in range(3)])
  rows.append({'architecture_code':item['code'],'architecture_id':item['id'],'object_name':o.name,'object_type':o.type,'vertices':len(o.data.vertices) if o.type=='MESH' else 0,'edges':len(o.data.edges) if o.type=='MESH' else 0,'polygons':len(o.data.polygons) if o.type=='MESH' else 0,'topology_role':o.get('topology_role'),'physical_component':o.get('physical_component'),'dimensioned_for_fabrication':o.get('dimensioned_for_fabrication'),'structural_release':o.get('structural_release'),'surface_thickness_mm':o.get('surface_thickness_mm'),'graphical_edge_radius_mm':o.get('line_radius_mm'),'graphical_edge_only':o.get('line_radius_is_graphical_only'),'bounds_min_xyz_mm':json.dumps(b[0]) if b else '', 'bounds_max_xyz_mm':json.dumps(b[1]) if b else ''})
out=root/'simulation/results/tr24x5_v3_base_foot_mockup_geometry_audit_v1';out.mkdir(parents=True,exist_ok=True)
report={'case':'tr24x5_v3_base_foot_mockup_geometry_audit_v1','status':'PASS_MOCKUP_METADATA_AND_OBJECT_INVENTORY_ONLY' if all(x['all_checks_passed'] for x in summaries) else 'FAIL_OR_INCOMPLETE_MOCKUP_AUDIT','source_manifest':'cad/assemblies/test-benches/tr24x5_v3_base_foot_architecture_mockups_v1/tr24x5_v3_base_foot_architecture_mockups_v1.json','units':'mm','interpretation':'Read-only inventory of native Blender scenes. PASS means the mockup scenes match their non-physical metadata; it does not validate real access geometry, member sections, connections, loads, fabrication or foundations.','architectures':summaries,'all_checks_passed':all(x['all_checks_passed'] for x in summaries)}
(out/'tr24x5_v3_base_foot_mockup_geometry_audit_v1.json').write_text(json.dumps(report,indent=2)+'\n')
import csv
with (out/'tr24x5_v3_base_foot_mockup_geometry_audit_v1.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print(json.dumps({'status':report['status'],'architectures':summaries,'object_rows':len(rows),'json':str(out/'tr24x5_v3_base_foot_mockup_geometry_audit_v1.json'),'csv':str(out/'tr24x5_v3_base_foot_mockup_geometry_audit_v1.csv')},indent=2))
