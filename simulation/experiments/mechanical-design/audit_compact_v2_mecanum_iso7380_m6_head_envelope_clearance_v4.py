#!/usr/bin/env python3
"""Audit Mecanum axial-retainer packaging and parameterized axial demand."""
from __future__ import annotations
import bpy, bmesh, csv, json, math, hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_iso7380_m6_head_envelope_variant_v4.blend'
ORIGINAL_BASE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend'
OUT=ROOT/'simulation/results/compact_v2_mecanum_iso7380_m6_head_envelope_clearance_v4.json'
CSV=ROOT/'simulation/results/compact_v2_mecanum_iso7380_m6_head_envelope_clearance_v4.csv'
HEAD_SCREEN=ROOT/'simulation/results/compact_v2_mecanum_iso7380_m6_head_screen_v1.json'
DOC=ROOT/'docs/mechanical/compact-v2-mecanum-axial-retainer-clearance-and-load-screen-v1.md'
THRESHOLD_MM3=1e-6

def sha(p):
 h=hashlib.sha256(); h.update(p.read_bytes()); return h.hexdigest()
def world_bounds(obj):
 pts=[obj.matrix_world @ Vector(c) for c in obj.bound_box]
 return ([min(float(p[i]) for p in pts) for i in range(3)],[max(float(p[i]) for p in pts) for i in range(3)])
def gaps(a,b):
 return [max(0.0,max(a[0][i]-b[1][i],b[0][i]-a[1][i])) for i in range(3)]
def aabb_intersection(a,b):
 return [max(0.0,min(a[1][i],b[1][i])-max(a[0][i],b[0][i])) for i in range(3)]
def exact_intersection(a,b):
 temp=bpy.data.objects.new('_TEMP_RETENTION_INTERSECTION',a.data.copy())
 bpy.context.scene.collection.objects.link(temp); temp.matrix_world=a.matrix_world.copy()
 mod=temp.modifiers.new('_TEMP_EXACT_INTERSECTION','BOOLEAN'); mod.operation='INTERSECT'; mod.solver='EXACT'; mod.object=b
 bpy.context.view_layer.objects.active=temp
 result=bpy.ops.object.modifier_apply(modifier=mod.name)
 if 'FINISHED' not in result: raise RuntimeError(f'Boolean failed {a.name} / {b.name}')
 bm=bmesh.new(); bm.from_mesh(temp.data)
 det=abs(float(temp.matrix_world.to_3x3().determinant()))
 vol=abs(float(bm.calc_volume(signed=True)))*det*1e9
 faces=len(bm.faces); bm.free(); mesh=temp.data; bpy.data.objects.remove(temp,do_unlink=True)
 if mesh.users==0: bpy.data.meshes.remove(mesh)
 return {'volume_mm3':vol,'faces':faces,'positive_above_threshold':vol>THRESHOLD_MM3}

def role(obj): return str(obj.get('topology_role',obj.get('candidate_family','REFERENCE_OR_BASE_COMPONENT')))
def world_bvh(obj):
 verts=[obj.matrix_world @ v.co for v in obj.data.vertices]
 polys=[list(p.vertices) for p in obj.data.polygons]
 return BVHTree.FromPolygons(verts,polys,all_triangles=False,epsilon=0.0),verts
def vertex_surface_distance(verts, tree):
 best=float('inf')
 for point in verts:
  hit=tree.find_nearest(point)
  if hit is not None and hit[3] is not None: best=min(best,float(hit[3]))
 return best
def main():
 original_scene_hash=sha(SCENE)
 original_base_hash=sha(ORIGINAL_BASE)
 head_screen=json.loads(HEAD_SCREEN.read_text(encoding='utf-8'))
 bpy.ops.wm.open_mainfile(filepath=str(SCENE)); bpy.context.view_layer.update()
 base=bpy.data.collections.get('Compact_v2_Actual_Base_CAD')
 keepout=bpy.data.collections.get('Underbody_AABB_Keepout_Proxies')
 if base is None or keepout is None: raise RuntimeError('Required base/underbody obstruction collections missing')
 base_objs=[o for o in base.objects if o.type=='MESH']
 keepout_objs=[o for o in keepout.objects if o.type=='MESH'] # intentionally include hidden keep-out envelopes
 drive_objs=[o for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('GEARBOX_ENVELOPE |') or o.name.startswith('CONTROLLER_ENVELOPE |'))]
 coupling=json.loads((ROOT/'simulation/results/compact_v2_mecanum_output_hub_coupling_v1.json').read_text(encoding='utf-8'))
 source_mono_by_root={r['corner_root']:r['source_object_names']['monoblock'] for r in coupling['per_corner_geometry']}
 roots=sorted([o for o in bpy.data.objects if o.name.startswith('DRIVE_CORNER_ROOT |')],key=lambda o:o.name)
 rows=[]; pairs=[]
 for root in roots:
  prefix=root.name.split('|')[1].strip()+'_'+root.name.split('|')[2].strip()
  cap=next(o for o in bpy.data.objects if o.name=='CANDIDATE_AXIAL_RETAINER_CAP | '+prefix)
  screw=next(o for o in bpy.data.objects if o.name=='CANDIDATE_M6_AXIAL_RETAINING_SCREW | '+prefix)
  shaft=next(o for o in bpy.data.objects if o.name=='CANDIDATE_KEYED_OUTPUT_SHAFT | '+prefix)
  hub=next(o for o in bpy.data.objects if o.name=='CANDIDATE_KEYED_HUB_6LUG | '+prefix)
  spider=next(o for o in bpy.data.objects if o.name=='CANDIDATE_SPIDER_6MORTISE | '+prefix)
  key=next(o for o in bpy.data.objects if o.name=='CANDIDATE_PARALLEL_KEY_6X6X14 | '+prefix)
  # Include all original parts at the same corner except the intended shaft/hub/spider interfaces.
  # Source shaft/hub/spider are superseded by their candidate copies; do not
  # treat the original shaft as a collision obstacle for its own replacement.
  source_shaft=next(o for o in bpy.data.objects if o.name.startswith('CONTINUOUS_OUTPUT_SHAFT | '+root.name.split('|')[1].strip()+' | '+root.name.split('|')[2].strip()))
  source_hub=next(o for o in bpy.data.objects if o.name.startswith('WHEEL_HUB_RING | '+root.name.split('|')[1].strip()+' | '+root.name.split('|')[2].strip()))
  source_spider=bpy.data.objects[source_mono_by_root[root.name]]
  local_parts=[o for o in bpy.data.objects if o.type=='MESH' and o.parent==root and o not in (cap,screw,shaft,hub,key,source_shaft,source_hub,source_spider)]
  # The candidate spider remains in the obstacle set to assess surrounding geometry.
  local_parts.append(spider)
  clearance_groups={'robot_base':base_objs,'vehicle_underbody_keepouts':keepout_objs,'gearbox_controller_envelopes':drive_objs,'adjacent_wheel_parts':local_parts}
  obstacles=[]
  for o in base_objs+keepout_objs+drive_objs+local_parts:
   if o not in obstacles and o not in (cap,screw,shaft,hub): obstacles.append(o)
  bounds_cache={o.name:world_bounds(o) for o in [cap,screw]+obstacles}
  bvh_cache={o.name:world_bvh(o) for o in [cap,screw]+obstacles}
  local_results=[]
  for candidate in (cap,screw):
   cb=bounds_cache[candidate.name]
   min_distance=None; nearest=None; min_surface_distance=None; nearest_surface=None
   for obstacle in obstacles:
    ob=bounds_cache[obstacle.name]
    gap=gaps(cb,ob); dist=math.sqrt(sum(x*x for x in gap))
    if min_distance is None or dist<min_distance:
     min_distance=dist; nearest=obstacle
    cand_tree,cand_verts=bvh_cache[candidate.name]; obs_tree,obs_verts=bvh_cache[obstacle.name]
    surface_gap=min(vertex_surface_distance(cand_verts,obs_tree),vertex_surface_distance(obs_verts,cand_tree))
    if min_surface_distance is None or surface_gap<min_surface_distance:
     min_surface_distance=surface_gap; nearest_surface=obstacle
    overlap=aabb_intersection(cb,ob)
    if all(x>1e-9 for x in overlap):
     exact=exact_intersection(candidate,obstacle)
     item={'corner':root.name,'candidate':candidate.name,'candidate_role':role(candidate),'obstacle':obstacle.name,'obstacle_role':role(obstacle),'obstacle_hidden_viewport':bool(obstacle.hide_get()),'aabb_overlap_mm':overlap,'exact_intersection':exact}
     pairs.append(item)
   group_clearance={}
   for group_name,group_objects in clearance_groups.items():
    group_best=float('inf'); group_nearest=None
    for obstacle in group_objects:
     if obstacle not in obstacles: continue
     obs_tree,obs_verts=bvh_cache[obstacle.name]
     value=min(vertex_surface_distance(cand_verts,obs_tree),vertex_surface_distance(obs_verts,cand_tree))
     if value<group_best: group_best=value; group_nearest=obstacle
    group_clearance[group_name]={'minimum_vertex_to_surface_distance_mm':group_best*1000 if math.isfinite(group_best) else None,'nearest_obstacle':group_nearest.name if group_nearest else None}
   local_results.append({'candidate':candidate.name,'role':role(candidate),'bounds_world_m':cb,'nearest_obstacle':nearest.name if nearest else None,'nearest_obstacle_role':role(nearest) if nearest else None,'minimum_AABB_distance_mm':min_distance*1000 if min_distance is not None else None,'minimum_vertex_to_surface_distance_mm':min_surface_distance*1000 if min_surface_distance is not None and math.isfinite(min_surface_distance) else None,'nearest_surface_obstacle':nearest_surface.name if nearest_surface else None,'nearest_surface_obstacle_role':role(nearest_surface) if nearest_surface else None,'surface_clearance_by_group':group_clearance})
  # Retainer and screw local geometry dimensions and fit checks.
  cap_dims=[x*1000 for x in cap.dimensions]
  screw_dims=[x*1000 for x in screw.dimensions]
  rows.append({'corner':root.name,'retainer_cap_dimensions_mm':cap_dims,'retaining_screw_envelope_dimensions_mm':screw_dims,'shaft_extension_mm':float(shaft.get('end_extension_mm',0.0)),'candidate_clearance':local_results})
 # Load sensitivity: one M6 screw carries all axial thrust, with no sharing credited.
 # ISO metric tensile stress area formula for M6x1: As = pi/4 * (d - 0.9382P)^2.
 d=6.0; pitch=1.0; tensile_area=math.pi/4*(d-0.9382*pitch)**2
 bearing_face_diameter=float(head_screen['iso7380_minimum_bearing_face_annulus_mm2'] and head_screen['iso7380_1_m6_reference']['bearing_face_diameter_min_mm'])
 cap_bore_diameter=float(head_screen['cap_central_clearance_diameter_mm'])
 head_bearing_area=math.pi/4*(bearing_face_diameter**2-cap_bore_diameter**2)
 hub_face_bearing_area=math.pi*(13.0**2-11.1**2)
 core_cyl_area=math.pi*5.0*10.0
 loads=[50,100,250,500,1000,2000,3000,5000]
 sweep=[]
 for f in loads:
  sweep.append({'assumed_axial_load_n':f,'m6x1_tensile_stress_area_mm2':tensile_area,'nominal_screw_tensile_stress_mpa':f/tensile_area,'screw_head_to_cap_projected_bearing_area_mm2':head_bearing_area,'screw_head_to_cap_average_bearing_pressure_mpa':f/head_bearing_area,'cap_to_hub_projected_contact_area_mm2':hub_face_bearing_area,'cap_to_hub_average_bearing_pressure_mpa':f/hub_face_bearing_area,'tap_core_cylindrical_reference_area_mm2':core_cyl_area,'tap_core_surface_demand_index_mpa':f/core_cyl_area,'interpretation':'Sensitivity only. The core cylindrical area is a geometric reference index, not ISO thread stripping area or capacity.'})
 total_overlaps=sum(1 for p in pairs if p['exact_intersection']['positive_above_threshold'])
 report={'audit':'compact_v2_mecanum_iso7380_m6_head_envelope_clearance_v4','status':'ISO7380_V4_HEAD_ENVELOPE_CLEARANCE_SCREEN_COMPLETE' if total_overlaps==0 else 'ISO7380_V4_HEAD_ENVELOPE_CLEARANCE_INTERFERENCES_FOUND','source_scene':str(SCENE.relative_to(ROOT)),'variant_basis':'ISO 7380-1:2022 M6 maximum head envelope; cylindrical maximum-OD head proxy; V3 source scene remains separate','source_scene_sha256_before':original_scene_hash,'source_scene_sha256_after':sha(SCENE),'source_scene_unchanged':sha(SCENE)==original_scene_hash,'original_base_scene':str(ORIGINAL_BASE.relative_to(ROOT)),'original_base_scene_sha256_before':original_base_hash,'original_base_scene_sha256_after':sha(ORIGINAL_BASE),'original_base_scene_unchanged':sha(ORIGINAL_BASE)==original_base_hash,'corner_count':len(rows),'obstruction_inventory':{'base_cad_meshes':len(base_objs),'underbody_keepout_meshes_including_hidden':len(keepout_objs),'gearbox_controller_envelopes':len(drive_objs),'local_adjacent_parts_checked_per_corner':'all MESH children at the corner except superseded source shaft/hub/monoblock; candidate spider included; candidate shaft/hub treated as intended coupling interfaces'},'candidate_pair_checks':{'AABB_candidate_pairs':len(pairs),'exact_boolean_pairs':len(pairs),'positive_intersections_above_1e_6_mm3':total_overlaps,'max_intersection_mm3':max((p['exact_intersection']['volume_mm3'] for p in pairs),default=0.0)},'per_corner':rows,'clearance_pairs':pairs,'axial_load_sensitivity':{'assumption':'One M6x1 central screw carries the entire assumed axial thrust. No load sharing is credited. No service axial load has been defined or sourced.','tensile_stress_area_formula_mm2':'pi/4*(6 - 0.9382*1)^2','m6x1_tensile_stress_area_mm2':tensile_area,'screw_head_to_cap_bearing_area_mm2':head_bearing_area,'screw_head_bearing_area_basis':{'standard':'ISO 7380-1:2022','minimum_bearing_face_diameter_mm':bearing_face_diameter,'cap_central_clearance_diameter_mm':cap_bore_diameter,'projected_annulus_area_mm2':head_bearing_area,'source_report':str(HEAD_SCREEN.relative_to(ROOT))},'cap_to_hub_projected_contact_area_mm2':hub_face_bearing_area,'tap_core_cylindrical_reference_area_mm2':core_cyl_area,'cases':sweep},'limitations':['Base, gearbox, controller, wheel and underbody components are proxies; the keep-out envelopes are conservative bounding shapes, several hidden in viewport but included in this audit.','AABB and vertex-to-triangle BVH surface-distance checks plus exact mesh Boolean cover the saved nominal pose only; no suspension travel, steering, deflection, tire contact, service tool access or tolerance stack. Vertex-to-surface distance is a mesh proximity screen, not continuous analytical clearance.','The six-millimetre outer projection is not checked against a full production vehicle CAD envelope beyond the available proxy keep-outs.','No service axial load case is available; the 50–5000 N sweep is an assumed sensitivity range, not a design requirement.' ,'The revised screw head is a conservative cylindrical maximum-OD envelope, not the curved ISO 7380-1 product profile.','The revised head bearing area uses ISO 7380-1 dw,min; pressure remains an idealised full-annulus uniform average and is not a material capacity.','M6 thread flanks are absent; tap drill and screw root envelope do not establish thread engagement strength or stripping capacity.','Screw grade, shaft material, retainer material, preload, friction, locking, temperature, corrosion, fatigue and safety factors are unspecified.','No structural FEA, physical testing, manufacturing or operation release.'],'authorizations':{'axial_retainer_geometry_selected':False,'ISO7380_V4_head_clearance_screened':True,'axial_load_capacity_approved':False,'vehicle_clearance_accepted':False,'fastener_grade_or_preload_selected':False,'structural_release':False,'manufacturing_release':False,'loaded_operation':False}}
 OUT.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
 with CSV.open('w',newline='',encoding='utf-8') as f:
  fields=list(sweep[0]); w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(sweep)
 print(json.dumps({'status':report['status'],'source_unchanged':report['source_scene_unchanged'],'original_base_unchanged':report['original_base_scene_unchanged'],'corners':len(rows),'obstacles':report['obstruction_inventory'],'pairs':len(pairs),'positive_interferences':total_overlaps,'max_exact_intersection_mm3':report['candidate_pair_checks']['max_intersection_mm3'],'min_cap_vertex_surface_gap_mm':min(x['minimum_vertex_to_surface_distance_mm'] for r in rows for x in r['candidate_clearance'] if 'CAP' in x['candidate']),'min_screw_vertex_surface_gap_mm':min(x['minimum_vertex_to_surface_distance_mm'] for r in rows for x in r['candidate_clearance'] if 'SCREW' in x['candidate']),'min_underbody_keepout_gap_mm':min(x['surface_clearance_by_group']['vehicle_underbody_keepouts']['minimum_vertex_to_surface_distance_mm'] for r in rows for x in r['candidate_clearance']),'min_base_gap_mm':min(x['surface_clearance_by_group']['robot_base']['minimum_vertex_to_surface_distance_mm'] for r in rows for x in r['candidate_clearance']),'min_drive_envelope_gap_mm':min(x['surface_clearance_by_group']['gearbox_controller_envelopes']['minimum_vertex_to_surface_distance_mm'] for r in rows for x in r['candidate_clearance']),'m6_tensile_area_mm2':tensile_area,'load_2000N':sweep[5]},indent=2))
if __name__=='__main__': main()
