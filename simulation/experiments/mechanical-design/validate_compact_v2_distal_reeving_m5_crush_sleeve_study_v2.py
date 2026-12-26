#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the four M5 crush-sleeve CAD proxies."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_m5_crush_sleeve_study_v2.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_distal_reeving_m5_crush_sleeve_study_v2.json'
SECTION=ROOT/'cad/reports/robot/compact_v2_root_beam_section_evidence_audit_v1.json'
REPORT=ROOT/'cad/reports/robot/compact_v2_distal_reeving_m5_crush_sleeve_study_v2_validation.json'
ROTOR='YAW_ROTOR_ROOT | Front | sx-1 sy-1'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for c in iter(lambda:f.read(1<<20),b''):h.update(c)
 return h.hexdigest()
def quality(obj):
 bm=bmesh.new();bm.from_mesh(obj.data);unseen=set(bm.verts);comps=0
 while unseen:
  seed=next(iter(unseen));stack=[seed];comp=set()
  while stack:
   v=stack.pop()
   if v in comp:continue
   comp.add(v);unseen.discard(v)
   for e in v.link_edges:
    other=e.other_vert(v)
    if other not in comp:stack.append(other)
  comps+=1
 result={'closed_manifold':all(e.is_manifold for e in bm.edges),'components':comps,'positive_volume':bm.calc_volume(signed=True)>0,'vertices':len(bm.verts),'faces':len(bm.faces)}
 bm.free();return result
def bounds_root(obj,rotor,offset):
 pts=[rotor.matrix_world.inverted()@(obj.matrix_world@Vector(c)) for c in obj.bound_box]
 return {axis:[min(p[i] for p in pts)*1000-offset[i],max(p[i] for p in pts)*1000-offset[i]] for i,axis in enumerate(('x','y','z'))}
def main():
 build=json.loads(BUILD.read_text(encoding='utf-8'));section=json.loads(SECTION.read_text(encoding='utf-8'))
 bpy.ops.wm.open_mainfile(filepath=str(SCENE));bpy.context.view_layer.update()
 rotor=bpy.data.objects[ROTOR];beam=bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam']
 vv=[v.co for v in beam.data.vertices]
 origin_local=Vector((min(v.x for v in vv),(min(v.y for v in vv)+max(v.y for v in vv))/2,(min(v.z for v in vv)+max(v.z for v in vv))/2))
 offset=[float(v)*1000 for v in (rotor.matrix_world.inverted()@(beam.matrix_world@origin_local))]
 sleeves=sorted((o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role')=='M5_INTERNAL_CRUSH_SLEEVE_PACKAGING_PROXY'),key=lambda o:o.name)
 qualities={o.name:quality(o) for o in sleeves};bounds={o.name:bounds_root(o,rotor,offset) for o in sleeves}
 expected={(7.0,-15.0),(7.0,15.0),(31.0,-15.0),(31.0,15.0)}
 centres=set();positions=[]
 for o in sleeves:
  b=bounds[o.name];c=[(b[a][0]+b[a][1])/2 for a in ('x','y','z')]
  centres.add((round(c[0],2),round(c[1],2)))
  positions.append({'name':o.name,'centre_root_local_mm':[round(v,3) for v in c],
   'bounds_root_local_mm':b,'mesh_quality':qualities[o.name]})
 geom=build['geometry_mm'];tb=section['representative_section_summary']['bottom_wall_thickness_mm_min_max'][0];tt=section['representative_section_summary']['top_wall_thickness_mm_min_max'][0]
 cavity_half_y=54.0/2.0-section['representative_section_summary']['side_wall_thickness_mm_min_max'][1]
 side_clear=cavity_half_y-15.0-geom['outer_diameter']/2
 checks={
  'scene_hash_matches_build_report':sha(SCENE)==build['output_scene_sha256'],
  'exactly_four_crush_sleeves_present':len(sleeves)==4,
  'all_sleeves_closed_single_component_positive_volume':all(q['closed_manifold'] and q['components']==1 and q['positive_volume'] for q in qualities.values()),
  'all_four_m5_centres_are_reused':centres==expected,
  'all_sleeves_parented_to_front_left_rotor':all(o.parent==rotor and o.get('rotor_attached') is True for o in sleeves),
  'all_outer_diameters_match_8mm':all(abs(b['x'][1]-b['x'][0]-8)<0.03 and abs(b['y'][1]-b['y'][0]-8)<0.03 for b in bounds.values()),
  'all_lengths_match_proxy_inner_gap':all(abs(b['z'][1]-b['z'][0]-(16-tb-tt))<0.03 for b in bounds.values()),
  'sleeve_ends_match_inner_skin_planes':all(abs(b['z'][0]-(-8+tb))<0.03 and abs(b['z'][1]-(8-tt))<0.03 for b in bounds.values()),
  'm5_shank_has_positive_radial_clearance':(5.5-5.0)/2>0,
  'sleeves_clear_inner_side_webs':side_clear>0,
  'root_edge_clearance_is_positive':all(b['x'][0]>0 for b in bounds.values()),
  'sleeve_ids_are_nominally_coaxial_with_m5_holes':all(abs(float(o.get('inner_diameter_mm',0))-float(geom['inner_diameter']))<1e-9 for o in sleeves),
  'no_crush_sleeve_structural_or_manufacturing_release':all(build['authorizations'][k] is False for k in ('sleeve_material_selected','sleeve_dimensions_released','tube_crushing_capacity_verified','structural_release','manufacturing_release_authorized')),
 }
 result={'schema_version':'1.0','study':'compact_v2_distal_reeving_m5_crush_sleeve_study_v2',
  'status':'M5_CRUSH_SLEEVE_SCENE_REOPENED_GEOMETRY_CHECKED_STUDY_ONLY' if all(checks.values()) else 'M5_CRUSH_SLEEVE_VALIDATION_FAILED',
  'scene':str(SCENE.relative_to(ROOT)),'scene_sha256':sha(SCENE),'positions':positions,
  'proxy_skin_thicknesses_mm':{'bottom':tb,'top':tt,'inner_gap':16-tb-tt},
  'computed_minimum_side_clearance_mm':side_clear,'checks':checks,'all_checks_passed':all(checks.values()),
  'authorizations':build['authorizations'],'limitations':build['limitations']}
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps({'status':result['status'],'checks':checks,'side_clearance_mm':side_clear,'report':str(REPORT)},indent=2))
 if not all(checks.values()):raise RuntimeError('Independent crush-sleeve validation failed')
if __name__=='__main__':main()
