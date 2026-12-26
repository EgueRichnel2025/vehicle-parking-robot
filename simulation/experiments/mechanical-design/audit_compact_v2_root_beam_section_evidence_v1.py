#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Measure the proxy root-beam cross-section and M5 through-wall geometry.

Run with Blender: blender -b --python <this file>
The saved .blend is opened read-only; it is never resaved.
"""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_positive_axial_stop_study_v1.blend'
REPORT=ROOT/'cad/reports/robot/compact_v2_root_beam_section_evidence_audit_v1.json'

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1<<20),b''):h.update(chunk)
 return h.hexdigest()

def hit_count(obj,point,direction):
 origin=Vector(point);direction=Vector(direction);n=0
 for _ in range(24):
  hit,loc,normal,index=obj.ray_cast(origin,direction,distance=2.5)
  if not hit:break
  n+=1;origin=loc+direction*1e-5
 return n

def intervals(values,predicate):
 out=[];start=None;last=None
 for v in values:
  inside=predicate(v)
  if inside and start is None:start=v
  elif not inside and start is not None:out.append([start,last]);start=None
  last=v
 if start is not None:out.append([start,last])
 return out

def root_to_local(obj,root_x,root_y,root_z=0.0):
 rotor=obj.parent
 coords=[v.co for v in obj.data.vertices]
 origin_local=Vector((min(v.x for v in coords),(min(v.y for v in coords)+max(v.y for v in coords))/2,
                      (min(v.z for v in coords)+max(v.z for v in coords))/2))
 origin_rotor=rotor.matrix_world.inverted()@(obj.matrix_world@origin_local)
 point_rotor=origin_rotor+Vector((root_x,root_y,root_z))*0.001
 return obj.matrix_world.inverted()@(rotor.matrix_world@point_rotor)

def measure_wall_layers(obj,root_x,root_y):
 base=root_to_local(obj,root_x+3.0,root_y,0.0)
 values=[-1.0+i*0.004 for i in range(501)]
 spans=intervals(values,lambda z:hit_count(obj,(base.x,base.y,z),(0,0,1))%2==1)
 scale=abs(obj.scale.z)*1000.0
 return [{'local_z_interval': [round(a,4),round(b,4)],'thickness_mm':round((b-a)*scale,3),
          'position':'bottom' if b<0 else 'top'} for a,b in spans]

def signed_mesh_volume_mm3(obj):
 mesh=obj.data;mesh.calc_loop_triangles()
 world=[obj.matrix_world@v.co for v in mesh.vertices]
 volume=0.0
 for tri in mesh.loop_triangles:
  a,b,c=(world[i] for i in tri.vertices)
  volume+=a.dot(b.cross(c))/6.0
 return abs(volume)*1e9

def audit_beam(obj):
 obj.data.calc_loop_triangles()
 dims=sorted((float(v)*1000.0 for v in obj.dimensions),reverse=True)
 envelope=math.prod(dims);volume=signed_mesh_volume_mm3(obj)
 root_rows=[]
 for x in (7.0,31.0):
  for y in (-15.0,15.0):
   root_rows.append({'m5_hole_root_local_mm':[x,y,0.0],
                     'wall_layers_3mm_axially_clear_of_hole':measure_wall_layers(obj,x,y)})
 mid=root_to_local(obj,74.5,0.0,0.0)
 values=[-1.0+i*0.004 for i in range(501)]
 side_spans=intervals(values,lambda y:hit_count(obj,(mid.x,y,mid.z),(0,1,0))%2==1)
 side_thickness=[round((b-a)*abs(obj.scale.y)*1000.0,3) for a,b in side_spans]
 return {'object':obj.name,'rotor_parent':obj.parent.name if obj.parent else None,
  'outer_dimensions_mm':dims,'mesh_vertices':len(obj.data.vertices),'mesh_faces':len(obj.data.polygons),
  'mesh_triangles':len(obj.data.loop_triangles),'mesh_volume_mm3':round(volume,2),
  'bounding_envelope_volume_mm3':round(envelope,2),'mesh_volume_fraction':round(volume/envelope,5),
  'topology_role':obj.get('topology_role'),'root_section_metadata_mm':list(obj.get('root_section_mm',[])),
  'hole_diameter_mm':obj.get('root_fastener_hole_diameter_mm'),
  'side_wall_intervals_at_midspan':side_spans,'side_wall_thickness_mm':side_thickness,
  'm5_row_wall_layers':root_rows,
  'wall_thickness_metadata_present':any('wall' in k.lower() for k in obj.keys())}

def main():
 bpy.ops.wm.open_mainfile(filepath=str(SCENE));bpy.context.view_layer.update()
 beams=sorted((o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role')=='CONSTANT_SECTION_ARM_OUTER_BEAM_PROXY'),key=lambda o:o.name)
 rows=[audit_beam(o) for o in beams]
 if len(rows)!=8:raise RuntimeError(f'Expected eight arm proxies; found {len(rows)}')
 all_layers=[layer['thickness_mm'] for b in rows for r in b['m5_row_wall_layers'] for layer in r['wall_layers_3mm_axially_clear_of_hole']]
 if not all_layers:raise RuntimeError('No through-wall section intersections were detected')
 top=[r['wall_layers_3mm_axially_clear_of_hole'][-1]['thickness_mm'] for b in rows for r in b['m5_row_wall_layers']]
 bottom=[r['wall_layers_3mm_axially_clear_of_hole'][0]['thickness_mm'] for b in rows for r in b['m5_row_wall_layers']]
 result={'schema_version':'1.0','study':'compact_v2_root_beam_section_evidence_audit_v1',
  'status':'ROOT_GUIDE_CHANNEL_PROXY_AUDITED_PHYSICAL_SECTION_UNVERIFIED',
  'scene':str(SCENE.relative_to(ROOT)),'scene_sha256':sha(SCENE),'beam_count':len(rows),'beams':rows,
  'source_evidence':{'upstream_beam_scene':'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_reach_integration_study_v2.blend',
   'telescopic_builder':'simulation/experiments/mechanical-design/build_compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1.py',
   'construction':'The telescope builder starts from a 146 × 54 × 16 mm solid beam proxy and subtracts a longitudinal 40 × 12 mm root guide channel, centred 1 mm below the beam mid-height. Later stop-ring unions extend the observed beam envelope to 149 mm.',
   'section_class':'Channelled solid proxy; not a standard RHS tube and not a measured physical section.',
   'physical_drawing_or_measurement_found':False},
  'representative_section_summary':{'outer_width_mm':54.0,'outer_height_mm':16.0,
   'side_wall_thickness_mm_min_max':[min(v for b in rows for v in b['side_wall_thickness_mm']),max(v for b in rows for v in b['side_wall_thickness_mm'])],
   'bottom_wall_thickness_mm_min_max':[min(bottom),max(bottom)],
   'top_wall_thickness_mm_min_max':[min(top),max(top)],
   'note':'Values are sampled from the Blender proxy mesh at beam stations and adjacent to the existing M5 bore locations; they are not physical measurements.'},
  'load_path_observation':{'root_channel_proxy_mm':[40.0,12.0],
   'root_channel_builder_operation':'Boolean subtraction from the original solid beam proxy to create the sliding Stage 1 guide passage.',
   'm5_bolt_axis':'Beam-local Z, through the top and bottom channel skins.',
   'm5_hole_transverse_locations_root_local_y_mm':[-15.0,15.0],
   'hole_locations_relative_to_section':'The ±15 mm rows lie inside the central cavity, not in the thick side webs.',
   'missing_interface_detail':'No crush sleeve or internal compression spacer is represented between the two skins.',
   'implication':'The 16 mm outer depth is not a valid single bearing-thickness input. Top and bottom skin engagement, local crushing and bolt bending must be considered separately.',
   'telescope_interference':'The M5 rows occupy the 40 × 12 mm sliding guide channel. Exact Boolean audits show the vertical M5 shafts intersect Stage 1 and (at the inner row) Stage 2 in the stowed end states.'},
  'checks':{'eight_beam_proxy_meshes_present':len(rows)==8,
   'all_outer_sections_are_54x16':all(abs(b['outer_dimensions_mm'][1]-54)<0.05 and abs(b['outer_dimensions_mm'][2]-16)<0.05 for b in rows),
   'all_eight_have_hollow_central_region_at_m5_rows':all(all(len(r['wall_layers_3mm_axially_clear_of_hole'])==2 for r in b['m5_row_wall_layers']) for b in rows),
   'all_eight_have_approximately_1mm_bottom_skin':all(abs(x-1.0)<0.08 for x in bottom),
   'all_eight_have_approximately_3mm_top_skin':all(abs(x-3.0)<0.08 for x in top),
   'all_eight_have_no_wall_gauge_metadata':all(not b['wall_thickness_metadata_present'] for b in rows)},
  'authorizations':{'physical_beam_section_verified':False,'physical_wall_gauges_verified':False,
   'm5_joint_capacity_verified':False,'crush_sleeves_selected':False,'structural_release':False,
   'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['This measures only the Blender proxy geometry, not a manufactured arm, drawing or supplier section.',
   'The cavity is a machined-guide-channel proxy cut into a solid beam envelope; it must not be described as a standard hollow structural section.',
   'The original M5 through-bolt/vertical sleeve arrangement intersects the moving telescope in stowed end states and is not a compatible final attachment layout.',
   'The unusual proxy skin thicknesses (approximately 1 mm and 3 mm) must not be assumed to be actual material gauges.',
   'The M5 holes are bores through both separated skins; no internal crush sleeve is represented.',
   'No material, local bearing, tear-out, bolt bending, panel buckling, fatigue or nonlinear contact capacity is calculated.']}
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps({'status':result['status'],'beam_count':len(rows),'section':result['representative_section_summary'],'checks':result['checks'],'report':str(REPORT)},indent=2))
if __name__=='__main__':main()
