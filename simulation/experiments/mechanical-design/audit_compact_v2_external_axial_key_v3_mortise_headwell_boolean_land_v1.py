#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exact Boolean audit of upper mortise cutters versus M6 Ø12 headwell cutters in V3."""
from __future__ import annotations
import hashlib,importlib.util,json,sys
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_interlock_study_v3.blend'
BASE=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v3_base.json'
REPORT=ROOT/'cad/reports/robot/compact_v2_external_axial_key_v3_mortise_headwell_boolean_land_v1.json'
spec=importlib.util.spec_from_file_location('v3_base_geometry_helpers',ROOT/'simulation/experiments/mechanical-design/build_compact_v2_external_axial_key_cap_interlock_study_v3_base.py')
geom=importlib.util.module_from_spec(spec);sys.modules[spec.name]=geom;spec.loader.exec_module(geom)
spec2=importlib.util.spec_from_file_location('v3_exact_boolean_helpers',ROOT/'simulation/experiments/mechanical-design/validate_compact_v2_external_axial_key_cap_interlock_study_v3.py')
check=importlib.util.module_from_spec(spec2);sys.modules[spec2.name]=check;spec2.loader.exec_module(check)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 base=json.loads(BASE.read_text(encoding='utf-8'));bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene
 rotor=bpy.data.objects['YAW_ROTOR_ROOT | Front | sx-1 sy-1'];beam=bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam']
 vv=[v.co for v in beam.data.vertices];local=Vector((min(v.x for v in vv),(min(v.y for v in vv)+max(v.y for v in vv))/2,(min(v.z for v in vv)+max(v.z for v in vv))/2))
 offset=[float(v)*1000 for v in (rotor.matrix_world.inverted()@(beam.matrix_world@local))]
 col=bpy.data.collections.new('_TEMP | V3 mortise/headwell exact intersection audit');scene.collection.children.link(col)
 rows=[]
 for side,sgn in (('positive',1.0),('negative',-1.0)):
  for xslot,xbolt in ((118.0,112.0),(124.0,130.0)):
   y=sgn*29.5;by=sgn*36.0
   slot=geom.mesh_box(f'TEMP_SLOT_{side}_{xslot:g}',
    ((xslot-2.2,xslot+2.2),(y-1.2,y+1.2),(7.95,10.75)),col,rotor,offset)
   headwell=geom.cylinder_z(f'TEMP_HEADWELL_{side}_{xbolt:g}',xbolt,by,9.5,13.1,6.0,col,rotor,offset)
   vol=check.exact_intersection(slot,headwell)
   # The exact intersection result is the overlap of void cutter volumes; zero means the cuts remain separate.
   sb=bounds=[xslot-2.2,xslot+2.2,y-1.2,y+1.2,7.95,10.75]
   dist_x=max(abs(xbolt-xslot)-2.2,0.0);dist_y=max(abs(by-y)-1.2,0.0)
   centre_distance=(dist_x**2+dist_y**2)**0.5;land=centre_distance-6.0
   rows.append({'side':side,'slot_x_mm':xslot,'slot_y_mm':y,'headwell_x_mm':xbolt,
    'headwell_y_mm':by,'slot_bounds_xy_z_mm':sb,'headwell_diameter_mm':12.0,
    'minimum_planar_land_mm':land,'exact_void_intersection_volume_mm3':round(vol,9),
    'voids_disjoint':vol<=1e-6})
   for o in (slot,headwell):
    me=o.data;bpy.data.objects.remove(o,do_unlink=True)
    if me.users==0:bpy.data.meshes.remove(me)
 bpy.data.collections.remove(col)
 status='V3_MORTISE_AND_HEADWELL_VOID_CUTS_EXACTLY_DISJOINT' if all(r['voids_disjoint'] for r in rows) else 'V3_MORTISE_HEADWELL_VOID_CUTS_OVERLAP'
 result={'schema_version':'1.0','study':'compact_v2_external_axial_key_v3_mortise_headwell_boolean_land_v1',
  'status':status,'scene':str(SCENE.relative_to(ROOT)),'scene_sha256':sha(SCENE),
  'base_report':str(BASE.relative_to(ROOT)),'tested_pair_count':len(rows),
  'results':rows,'summary':{'minimum_planar_land_mm':min(r['minimum_planar_land_mm'] for r in rows),
    'maximum_exact_void_intersection_volume_mm3':max(r['exact_void_intersection_volume_mm3'] for r in rows),
    'disjoint_pair_count':sum(r['voids_disjoint'] for r in rows)},
  'authorizations':{'continuous_physical_land_verified':False,'cap_local_strength_verified':False,
    'counterbore_fit_to_actual_head_verified':False,'structural_release':False,'manufacturing_release_authorized':False},
  'limitations':['The Boolean audit tests the nominal proxy cutter volumes only; no tolerance stack is applied.',
    'Planar land is the minimum distance from a rectangular mortise footprint to the circular headwell cutter.',
    'No cap bending, local tear-out, fatigue or physical head fit is calculated.',
    'The 0.522 mm value is geometric nominal land, not a structural wall-thickness allowable.']}
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps({'status':status,'pair_count':len(rows),'summary':result['summary'],'results':rows,'report':str(REPORT)},indent=2))
 if not all(r['voids_disjoint'] for r in rows):raise RuntimeError('V3 mortise/headwell cutters intersect')
if __name__=='__main__':main()
