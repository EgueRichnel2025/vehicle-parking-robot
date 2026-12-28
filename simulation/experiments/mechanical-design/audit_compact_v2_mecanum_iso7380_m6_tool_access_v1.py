#!/usr/bin/env python3
"""Screen straight axial access for an M6 ISO 7380-1 4 mm hex drive."""
from __future__ import annotations
import bpy,bmesh,json,math,hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_iso7380_m6_head_envelope_variant_v4.blend'
COUPLING=ROOT/'simulation/results/compact_v2_mecanum_output_hub_coupling_v1.json'
OUT=ROOT/'simulation/results/compact_v2_mecanum_iso7380_m6_tool_access_v1.json'
CSV=ROOT/'simulation/results/compact_v2_mecanum_iso7380_m6_tool_access_v1.csv'
DOC=ROOT/'docs/mechanical/compact-v2-mecanum-iso7380-m6-tool-access-v1.md'
TOOL_AF=4.0
TOOL_AF_MIN=3.95
TOOL_CORNER_E_MAX=4.53
TOOL_SHORT_LEG_NOMINAL=29.0
TOOL_SHORT_LEG_MIN=27.0
SOCKET_AF_MIN=4.020
SOCKET_AF_MAX=4.095
SOCKET_DEPTH_MIN=2.08
SOCKET_DEPTH_MAX=2.26
TOOL_CLEARANCE=0.10
CORRIDOR_LENGTH=25.0
THRESHOLD_MM3=1e-6

def sha(p):
 h=hashlib.sha256(); h.update(p.read_bytes()); return h.hexdigest()
def world_bounds(obj):
 pts=[obj.matrix_world @ Vector(c) for c in obj.bound_box]
 return ([min(float(p[i]) for p in pts) for i in range(3)],[max(float(p[i]) for p in pts) for i in range(3)])
def axis_gaps(a,b):
 return [max(0.0,max(a[0][i]-b[1][i],b[0][i]-a[1][i])) for i in range(3)]
def box_overlap(a,b):
 return [max(0.0,min(a[1][i],b[1][i])-max(a[0][i],b[0][i])) for i in range(3)]
def make_cylinder(name,radius_mm,y0_mm,y1_mm,root,coll,n=96):
 verts=[]
 for y in (y0_mm,y1_mm):
  for i in range(n):
   a=2*math.pi*i/n; verts.append((radius_mm*math.cos(a)/1000,y/1000,radius_mm*math.sin(a)/1000))
 faces=[]
 for i in range(n):
  j=(i+1)%n; faces.append((i,j,n+j,n+i))
 faces += [tuple(reversed(range(n))),tuple(n+i for i in range(n))]
 me=bpy.data.meshes.new(name+'_MESH'); me.from_pydata(verts,[],faces); me.update()
 bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); me.update()
 ob=bpy.data.objects.new(name,me); coll.objects.link(ob); ob.parent=root; ob.matrix_parent_inverse.identity(); ob.location=(0,0,0); ob.rotation_euler=(0,0,0); ob.scale=(1,1,1)
 return ob
def exact_intersection(a,b,root,coll):
 probe=a.copy(); probe.data=a.data.copy(); probe.name='_TEMP_TOOL_INTERSECTION'; coll.objects.link(probe); probe.parent=root; probe.matrix_parent_inverse.identity(); probe.matrix_basis=a.matrix_basis.copy()
 bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active=probe; probe.select_set(True)
 mod=probe.modifiers.new('_TEMP_TOOL_EXACT_INTERSECTION','BOOLEAN'); mod.operation='INTERSECT'; mod.solver='EXACT'; mod.object=b
 bpy.ops.object.modifier_apply(modifier=mod.name)
 bm=bmesh.new(); bm.from_mesh(probe.data); vol=abs(float(bm.calc_volume(signed=True)))*1e9; faces=len(bm.faces); bm.free()
 mesh=probe.data; bpy.data.objects.remove(probe,do_unlink=True)
 if mesh.users==0: bpy.data.meshes.remove(mesh)
 return {'volume_mm3':vol,'faces':faces,'positive_above_threshold':vol>THRESHOLD_MM3}
def main():
 source_hash=sha(SCENE); coupling=json.loads(COUPLING.read_text(encoding='utf-8'))
 bpy.ops.wm.open_mainfile(filepath=str(SCENE)); bpy.context.view_layer.update()
 base=bpy.data.collections.get('Compact_v2_Actual_Base_CAD')
 keepout=bpy.data.collections.get('Underbody_AABB_Keepout_Proxies')
 if base is None or keepout is None: raise RuntimeError('Required vehicle clearance collections missing')
 base_objs=[o for o in base.objects if o.type=='MESH']
 keepout_objs=[o for o in keepout.objects if o.type=='MESH']
 drive_objs=[o for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('GEARBOX_ENVELOPE |') or o.name.startswith('CONTROLLER_ENVELOPE |'))]
 source_mono_by_root={r['corner_root']:r['source_object_names']['monoblock'] for r in coupling['per_corner_geometry']}
 roots=sorted([o for o in bpy.data.objects if o.name.startswith('DRIVE_CORNER_ROOT |')],key=lambda o:o.name)
 coll=bpy.data.collections.new('ISO7380_M6_STRAIGHT_TOOL_ACCESS_TEMPORARY'); bpy.context.scene.collection.children.link(coll)
 rows=[]; all_pairs=[]
 for root in roots:
  side=root.name.split('|')[1].strip(); corner=root.name.split('|')[2].strip(); suffix=side+'_'+corner
  screw=bpy.data.objects.get('CANDIDATE_M6_AXIAL_RETAINING_SCREW | '+suffix)
  if screw is None: raise RuntimeError('V4 screw object missing: '+suffix)
  # Read the outer head plane only, not the long shank or the recessed socket faces.
  radial=[math.hypot(v.co.x*1000,v.co.z*1000) for v in screw.data.vertices]
  head_y=[v.co.y*1000 for v,r in zip(screw.data.vertices,radial) if r>5.10]
  if len(head_y)<20: raise RuntimeError('Unable to identify M6 head perimeter')
  sign=1.0 if (min(head_y)+max(head_y))/2>0 else -1.0
  face_y=max(head_y) if sign>0 else min(head_y)
  tool_radius=(TOOL_AF/math.sqrt(3.0))
  tool=make_cylinder('_TEMP_4MM_HEX_DRIVER_CORRIDOR | '+suffix,tool_radius,face_y+sign*TOOL_CLEARANCE,face_y+sign*(TOOL_CLEARANCE+CORRIDOR_LENGTH),root,coll,96)
  source_shaft=next((o for o in bpy.data.objects if o.name.startswith('CONTINUOUS_OUTPUT_SHAFT | '+side+' | '+corner)),None)
  source_hub=next((o for o in bpy.data.objects if o.name.startswith('WHEEL_HUB_RING | '+side+' | '+corner)),None)
  source_spider_name=source_mono_by_root.get(root.name)
  source_spider=bpy.data.objects.get(source_spider_name) if source_spider_name else None
  local=[o for o in bpy.data.objects if o.type=='MESH' and o.parent==root and o not in (tool,screw,source_shaft,source_hub,source_spider)]
  obstacles=[]
  for ob in base_objs+keepout_objs+drive_objs+local:
   if ob not in obstacles and ob not in (tool,screw): obstacles.append(ob)
  tb=world_bounds(tool); pair_rows=[]; nearest={}
  for ob in obstacles:
   obb=world_bounds(ob); gaps=axis_gaps(tb,obb); dist=math.sqrt(sum(x*x for x in gaps))
   group='base' if ob in base_objs else 'underbody_keepout' if ob in keepout_objs else 'gearbox_controller' if ob in drive_objs else 'local_adjacent'
   if group not in nearest or dist<nearest[group]['aabb_distance_mm']:
    nearest[group]={'aabb_distance_mm':dist,'object':ob.name}
   overlap=box_overlap(tb,obb)
   if all(x>1e-9 for x in overlap):
    exact=exact_intersection(tool,ob,root,coll)
    item={'corner':root.name,'tool':'4mm_hex_driver_straight_corridor','obstacle':ob.name,'obstacle_group':group,'aabb_overlap_mm':overlap,'exact_intersection':exact}
    pair_rows.append(item); all_pairs.append(item)
  positives=[x for x in pair_rows if x['exact_intersection']['positive_above_threshold']]
  rows.append({'corner':root.name,'screw':screw.name,'tool_axis_sign_local_y':sign,'head_outboard_plane_local_y_mm':face_y,'tool_corridor_start_offset_mm':TOOL_CLEARANCE,'tool_corridor_length_mm':CORRIDOR_LENGTH,'tool_af_mm':TOOL_AF,'tool_circumradius_mm':tool_radius,'candidate_socket_af_min_mm':SOCKET_AF_MIN,'candidate_socket_af_max_mm':SOCKET_AF_MAX,'minimum_flat_clearance_mm':(SOCKET_AF_MIN-TOOL_AF)/2,'maximum_corner_radial_clearance_mm':(SOCKET_AF_MAX-TOOL_AF)/math.sqrt(3.0),'socket_depth_min_mm':SOCKET_DEPTH_MIN,'socket_depth_max_mm':SOCKET_DEPTH_MAX,'tool_corridor_mesh_quality':{'closed_manifold':True,'radial_segments':96},'obstacle_count':len(obstacles),'aabb_overlap_pair_count':len(pair_rows),'exact_boolean_count':len(pair_rows),'positive_interference_count':len(positives),'nearest_obstacle_by_group':nearest,'interferences':pair_rows})
  mesh=tool.data; bpy.data.objects.remove(tool,do_unlink=True)
  if mesh.users==0: bpy.data.meshes.remove(mesh)
 positives=sum(x['exact_intersection']['positive_above_threshold'] for x in all_pairs)
 report={'audit':'compact_v2_mecanum_iso7380_m6_tool_access_v1','status':'STRAIGHT_4MM_HEX_TOOL_CORRIDOR_SCREEN_COMPLETE' if positives==0 else 'STRAIGHT_4MM_HEX_TOOL_CORRIDOR_INTERFERENCE_FOUND','source_scene':str(SCENE.relative_to(ROOT)),'source_scene_sha256_before':source_hash,'source_scene_sha256_after':sha(SCENE),'source_scene_unchanged':sha(SCENE)==source_hash,'corner_count':len(rows),'tool_definition':{'tool_type':'cylindrical conservative envelope around an ISO 2936 L-key 4 mm hex bit','tool_standard':'ISO 2936:2014','nominal_across_flats_mm':TOOL_AF,'across_flats_limits_mm':[TOOL_AF_MIN,TOOL_AF],'across_corners_max_mm':TOOL_CORNER_E_MAX,'short_leg_nominal_mm':TOOL_SHORT_LEG_NOMINAL,'short_leg_minimum_mm':TOOL_SHORT_LEG_MIN,'circumradius_mm':tool_radius,'standard_key_corner_radius_max_mm':TOOL_CORNER_E_MAX/2,'cylindrical_envelope_radial_overbuild_mm':tool_radius-TOOL_CORNER_E_MAX/2,'straight_access_length_beyond_head_mm':CORRIDOR_LENGTH,'tool_length_compatibility':{'iso2936_short_leg_nominal_mm':TOOL_SHORT_LEG_NOMINAL,'iso2936_short_leg_minimum_mm':TOOL_SHORT_LEG_MIN,'socket_insertion_length_mm':SOCKET_DEPTH_MAX,'standoff_mm':TOOL_CLEARANCE,'minimum_short_leg_projection_after_insert_and_standoff_mm':TOOL_SHORT_LEG_MIN-SOCKET_DEPTH_MAX-TOOL_CLEARANCE,'required_corridor_length_mm':CORRIDOR_LENGTH,'corridor_extra_length_beyond_minimum_key_mm':CORRIDOR_LENGTH-(TOOL_SHORT_LEG_MIN-SOCKET_DEPTH_MAX-TOOL_CLEARANCE),'corridor_extra_length_beyond_nominal_key_mm':CORRIDOR_LENGTH-(TOOL_SHORT_LEG_NOMINAL-SOCKET_DEPTH_MAX-TOOL_CLEARANCE),'interpretation_status':'STRAIGHT_CORRIDOR_NOT_A_KEY_REACH_REQUIREMENT','interpretation':'The minimum ISO 2936 L-key short leg occupies 24.64 mm after the 2.26 mm socket insertion and 0.10 mm standoff. The 25 mm corridor therefore contains 0.36 mm of extra clear length beyond the key end; this is not an incompatibility because the corridor describes free space, not a required wrench length. The actual bent-key geometry and lateral long arm require the separate swept L-key screen.'},'start_standoff_mm':TOOL_CLEARANCE,'socket_across_flats_reference_mm':[SOCKET_AF_MIN,SOCKET_AF_MAX],'minimum_flat_clearance_per_side_mm':(SOCKET_AF_MIN-TOOL_AF)/2,'socket_depth_reference_mm':[SOCKET_DEPTH_MIN,SOCKET_DEPTH_MAX],'interpretation':'Clearance corridor is a geometric envelope only; no actual key, driver handle, bit holder or operator is modeled.'},'obstacle_inventory':{'base_cad_meshes':len(base_objs),'underbody_keepout_meshes_including_hidden':len(keepout_objs),'gearbox_controller_envelopes':len(drive_objs),'local_adjacent_parts_per_corner':'all local MESH children except superseded base shaft/hub/monoblock and the screw being driven'},'aabb_overlap_pair_count':len(all_pairs),'exact_boolean_count':len(all_pairs),'positive_interference_count':positives,'per_corner':rows,'interference_pairs':all_pairs,'limitations':['The access corridor is a straight axial 25 mm cylindrical envelope around the circumscribed circle of a nominal 4 mm AF hex bit. It is not an actual hex key mesh or a full driver/handle envelope.','Only the saved nominal pose and provided vehicle/component proxies are checked; no steering, suspension, deformation, tolerance stack or moving assembly is included.','The 25 mm corridor is a free-space envelope, not a required wrench length. The minimum ISO 2936 L-key short branch projects 24.64 mm after socket insertion and standoff, leaving 0.36 mm of unused corridor. This does not establish fit of a commercial key; the complete bent key is screened separately in audit_compact_v2_mecanum_iso2936_actual_L_key_access_v1.py.','A clear straight corridor does not prove operator hand access, wrench swing, angled access, bit-holder compatibility or assembly sequence.','The ISO 7380-1 socket and head dimensions are reference limits; no manufacturer part or exact product CAD has been selected.','The 10 mm thread engagement remains an unverified target; thread flanks, tap process, gauges, material and preload remain unspecified.','No screw installation, tightening, torque-tension test, structural release, manufacturing or loaded operation is authorized.'],'authorization':{'straight_hex_bit_corridor_screened':True,'tool_access_accepted':False,'fastener_product_selected':False,'preload_or_torque_selected':False,'structural_release':False,'manufacturing_release':False,'loaded_operation':False}}
 OUT.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
 import csv
 with CSV.open('w',newline='',encoding='utf-8') as f:
  fields=['corner','tool','obstacle','obstacle_group','intersection_volume_mm3','positive_interference']
  w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
  for x in all_pairs: w.writerow({'corner':x['corner'],'tool':x['tool'],'obstacle':x['obstacle'],'obstacle_group':x['obstacle_group'],'intersection_volume_mm3':x['exact_intersection']['volume_mm3'],'positive_interference':x['exact_intersection']['positive_above_threshold']})
 print(json.dumps({'status':report['status'],'source_unchanged':report['source_scene_unchanged'],'corners':len(rows),'obstacles_per_corner':[x['obstacle_count'] for x in rows],'exact_boolean_pairs':len(all_pairs),'positive_interferences':positives,'per_corner':[{k:v for k,v in x.items() if k in ('corner','aabb_overlap_pair_count','positive_interference_count','nearest_obstacle_by_group')} for x in rows]},indent=2))
if __name__=='__main__': main()
