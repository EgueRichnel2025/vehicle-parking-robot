#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Straight vertical access-corridor screen for an assumed 5 mm AF M6 hex key."""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json'
REPORT=ROOT/'cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_m6_tool_access_v1.json'
ROTOR='YAW_ROTOR_ROOT | Front | sx-1 sy-1'
CAP='ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH'
CHECK_SOLIDS=(CAP,'ROOT_CLAMP_NEGATIVE_SIDE_CHEEK','ROOT_CLAMP_POSITIVE_SIDE_CHEEK','ROOT_CLAMP_BOTTOM_CAP')
FASTENERS=((1,'N'),(1,'P'),(2,'N'),(2,'P'))
HEX_KEY_AF_MM=5.0
TOOL_CIRCUMRADIUS_MM=HEX_KEY_AF_MM/math.sqrt(3.0)
CORRIDOR_RADIUS_MM=TOOL_CIRCUMRADIUS_MM+0.10
TOOL_CLEARANCE_MM=0.10
VERTEX_COUNT=48


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def bounds_local(obj,rotor):
 inv=rotor.matrix_world.inverted();pts=[inv@(obj.matrix_world@Vector(c)) for c in obj.bound_box]
 return [[min(p[i] for p in pts)*1000,max(p[i] for p in pts)*1000] for i in range(3)]


def make_cylinder(name,rotor,x_mm,y_mm,z_low_mm,z_high_mm,radius_mm):
 verts=[];faces=[]
 for z in (z_low_mm/1000,z_high_mm/1000):
  for i in range(VERTEX_COUNT):
   a=2*math.pi*i/VERTEX_COUNT
   verts.append((x_mm/1000+radius_mm/1000*math.cos(a),y_mm/1000+radius_mm/1000*math.sin(a),z))
 faces.append(tuple(range(VERTEX_COUNT-1,-1,-1)))
 faces.append(tuple(range(VERTEX_COUNT,2*VERTEX_COUNT)))
 for i in range(VERTEX_COUNT):
  j=(i+1)%VERTEX_COUNT;faces.append((i,j,VERTEX_COUNT+j,VERTEX_COUNT+i))
 mesh=bpy.data.meshes.new(name+'_MESH');mesh.from_pydata(verts,[],faces);mesh.update()
 obj=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(obj);obj.matrix_world=rotor.matrix_world.copy();return obj


def exact_volume(a,b):
 temp=bpy.data.objects.new('_TEMP_M6_TOOL_ACCESS_INTERSECTION',a.data.copy());bpy.context.scene.collection.objects.link(temp);temp.matrix_world=a.matrix_world.copy()
 mod=temp.modifiers.new('_TEMP_EXACT_TOOL_INTERSECTION','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=b
 bpy.context.view_layer.objects.active=temp;temp.select_set(True);bpy.context.view_layer.update()
 if 'FINISHED' not in bpy.ops.object.modifier_apply(modifier=mod.name):raise RuntimeError(f'Exact tool-corridor boolean failed against {b.name}')
 bm=bmesh.new();bm.from_mesh(temp.data);volume=abs(bm.calc_volume(signed=True))*abs(temp.matrix_world.to_3x3().determinant())*1e9;bm.free()
 mesh=temp.data;bpy.data.objects.remove(temp,do_unlink=True)
 if mesh.users==0:bpy.data.meshes.remove(mesh)
 return volume


def main():
 build=json.loads(BUILD.read_text(encoding='utf-8'));scene_hash=sha(SCENE)
 if build.get('output_scene_sha256')!=scene_hash:raise RuntimeError('Sharp flare scene hash differs from builder report.')
 bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene;scene.frame_set(121);bpy.context.view_layer.update()
 rotor=bpy.data.objects[ROTOR];solids=[bpy.data.objects[name] for name in CHECK_SOLIDS]
 cap_bounds=bounds_local(solids[0],rotor);cap_top=cap_bounds[2][1]
 rows=[];temp_tools=[]
 for index,suffix in FASTENERS:
  head=bpy.data.objects[f'ROOT_CLAMP_M6_HEAD_{index}{suffix}']
  hb=bounds_local(head,rotor)
  x=(hb[0][0]+hb[0][1])/2;y=(hb[1][0]+hb[1][1])/2;head_top=hb[2][1]
  z0=head_top+TOOL_CLEARANCE_MM;z1=cap_top+5.0
  if z1<=z0:raise RuntimeError(f'No positive vertical access length at M6 head {index}{suffix}.')
  tool=make_cylinder(f'_M6_HEX_KEY_ACCESS_{index}{suffix}',rotor,x,y,z0,z1,CORRIDOR_RADIUS_MM);temp_tools.append(tool)
  intersections=[]
  for solid in solids:
   volume=exact_volume(tool,solid)
   intersections.append({'solid':solid.name,'intersection_volume_mm3':round(volume,6),'intersects':volume>0.001})
  rows.append({
   'fastener_id':f'{index}{suffix}','head_object':head.name,
   'axis_root_local_xy_mm':[round(x,3),round(y,3)],
   'head_top_z_mm':round(head_top,3),'cap_top_z_mm':round(cap_top,3),
   'tool_corridor_z_bounds_mm':[round(z0,3),round(z1,3)],
   'tool_corridor_radius_mm':round(CORRIDOR_RADIUS_MM,4),
   'assumed_hex_key_across_flats_mm':HEX_KEY_AF_MM,
   'intersection_checks':intersections,
   'collision_count':sum(item['intersects'] for item in intersections),
  })
 for tool in temp_tools:
  mesh=tool.data;bpy.data.objects.remove(tool,do_unlink=True)
  if mesh.users==0:bpy.data.meshes.remove(mesh)
 collisions=[{'fastener_id':row['fastener_id'],'solid':item['solid'],'volume_mm3':item['intersection_volume_mm3']} for row in rows for item in row['intersection_checks'] if item['intersects']]
 checks={
  'scene_hash_matches_builder_report':scene_hash==build['output_scene_sha256'],
  'four_vertical_m6_head_proxies_found':len(rows)==4,
  'all_tool_corridors_have_positive_length':all(r['tool_corridor_z_bounds_mm'][1]>r['tool_corridor_z_bounds_mm'][0] for r in rows),
  'all_four_corridors_clear_of_cap_cheeks_and_bottom_cap':not collisions,
 }
 result={
  'schema_version':'1.0','study':'compact_v2_external_axial_key_tapered_root_flare_m6_tool_access_v1',
  'status':'ASSUMED_5MM_HEX_KEY_STRAIGHT_ACCESS_CORRIDORS_CLEAR' if all(checks.values()) else 'ASSUMED_HEX_KEY_ACCESS_COLLISION_FOUND',
  'scene':str(SCENE.relative_to(ROOT)),'scene_sha256':scene_hash,'builder_report':str(BUILD.relative_to(ROOT)),
  'tested_frame':121,'tool_assumption':{'tool_type':'straight hex key shank represented by conservative circular cylinder','across_flats_mm':HEX_KEY_AF_MM,'circumradius_mm':TOOL_CIRCUMRADIUS_MM,'screen_corridor_radius_mm':CORRIDOR_RADIUS_MM,'radial_margin_mm':0.10,'head_stop_clearance_mm':TOOL_CLEARANCE_MM},
  'checked_solids':list(CHECK_SOLIDS),'fastener_count':len(rows),'pair_count':sum(len(row['intersection_checks']) for row in rows),
  'collision_count':len(collisions),'collisions':collisions,'results':rows,'checks':checks,'all_checks_passed':all(checks.values()),
  'limitations':[
   'The assumed 5 mm AF hex key is a serviceability probe only; the actual M6 fastener head style and recess are not physically specified.',
   'The corridor stops 0.10 mm above the simplified head proxy and does not model key engagement within the internal hex recess.',
   'The probe is straight and vertical; angled access, hand clearance, torque wrench swing and tool handle clearance are not evaluated.',
   'Only the cap, cheeks and bottom cap are tested; no full vehicle service envelope is certified.',
   'No physical fastener fit, preload, structural release, loaded motion or manufacturing release is authorized.',
  ],
  'authorizations':{'assumed_straight_hex_key_corridor_clear':not collisions,'actual_fastener_tool_compatibility_verified':False,'angled_tool_access_verified':False,'torque_tool_swing_verified':False,'structural_release':False,'loaded_motion_authorized':False,'manufacturing_release_authorized':False},
 }
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps({'status':result['status'],'tool_assumption':result['tool_assumption'],'rows':rows,'collisions':collisions,'checks':checks},indent=2))
 if not all(checks.values()):raise RuntimeError(f'M6 tool access corridor failed: {checks}')

if __name__=='__main__':main()
