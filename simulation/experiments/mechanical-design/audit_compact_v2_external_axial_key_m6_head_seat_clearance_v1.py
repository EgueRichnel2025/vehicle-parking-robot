#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare M6 head mesh envelope, stored hardware metadata and V2 counterbore."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_interlock_study_v2.blend'
CLAMP=ROOT/'cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_study_v1.json'
REPORT=ROOT/'cad/reports/robot/compact_v2_external_axial_key_m6_head_seat_clearance_v1.json'
ROTOR='YAW_ROTOR_ROOT | Front | sx-1 sy-1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 clamp=json.loads(CLAMP.read_text(encoding='utf-8'));source=clamp['geometry_mm']['m6_side_screw']
 bpy.ops.wm.open_mainfile(filepath=str(SCENE));rotor=bpy.data.objects[ROTOR];inv=rotor.matrix_world.inverted()
 beam=bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam'];vv=[v.co for v in beam.data.vertices]
 local=Vector((min(v.x for v in vv),(min(v.y for v in vv)+max(v.y for v in vv))/2,(min(v.z for v in vv)+max(v.z for v in vv))/2))
 offset=[float(x)*1000 for x in (inv@(beam.matrix_world@local))]
 heads=[]
 for i,s in ((1,'N'),(1,'P'),(2,'N'),(2,'P')):
  obj=bpy.data.objects[f'ROOT_CLAMP_M6_HEAD_{i}{s}']
  pts=[inv@(obj.matrix_world@Vector(c)) for c in obj.bound_box]
  bounds={a:[round(min(p[j] for p in pts)*1000-offset[j],4),round(max(p[j] for p in pts)*1000-offset[j],4)] for j,a in enumerate(('x','y','z'))}
  heads.append({'object':obj.name,'bounds_root_local_mm':bounds,
   'mesh_diameter_x_mm':bounds['x'][1]-bounds['x'][0],
   'mesh_diameter_y_mm':bounds['y'][1]-bounds['y'][0],
   'mesh_head_height_mm':bounds['z'][1]-bounds['z'][0],
   'metadata':{k:obj.get(k) for k in ('topology_role','diameter_mm','axis')}})
 cap=bpy.data.objects['ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH']
 bore=float(cap.get('M6_head_counterbore_diameter_mm'))
 head_mesh=max(max(h['mesh_diameter_x_mm'],h['mesh_diameter_y_mm']) for h in heads)
 stored_corner=float(source['head_across_corners_mm'])
 head_z=[min(h['bounds_root_local_mm']['z'][0] for h in heads),max(h['bounds_root_local_mm']['z'][1] for h in heads)]
 cap_top=13.0;counterbore_bottom=9.5;counterbore_top=13.1
 result={'schema_version':'1.0','study':'compact_v2_external_axial_key_m6_head_seat_clearance_v1',
  'status':'M6_HEAD_PROXY_AND_STORED_ACROSS_CORNERS_METADATA_DISAGREE',
  'scene':str(SCENE.relative_to(ROOT)),'scene_sha256':sha(SCENE),
  'source_hardware_report':str(CLAMP.relative_to(ROOT)),
  'comparison':{'counterbore_diameter_mm':bore,
    'actual_saved_head_mesh_max_diameter_mm':head_mesh,
    'saved_head_mesh_radial_clearance_mm':(bore-head_mesh)/2,
    'source_head_across_corners_metadata_mm':stored_corner,
    'clearance_if_metadata_represents_outer_head_envelope_mm':bore-stored_corner,
    'radial_clearance_if_metadata_represents_outer_head_envelope_mm':(bore-stored_corner)/2,
    'diameter_discrepancy_metadata_vs_saved_head_mesh_mm':stored_corner-head_mesh,
    'head_mesh_z_bounds_mm':head_z,
    'counterbore_z_bounds_mm':[counterbore_bottom,counterbore_top],
    'upper_cap_outer_top_z_mm':cap_top,
    'head_top_recess_below_new_cap_surface_mm':cap_top-head_z[1],
    'headwell_extra_depth_beyond_head_bottom_mm':head_z[0]-counterbore_bottom},
  'head_meshes':heads,
  'checks':{'all_four_head_meshes_are_11mm_diameter':all(abs(h['mesh_diameter_x_mm']-11)<0.02 and abs(h['mesh_diameter_y_mm']-11)<0.02 for h in heads),
    'all_head_meshes_have_1p5mm_height':all(abs(h['mesh_head_height_mm']-1.5)<0.02 for h in heads),
    'counterbore_gives_positive_clearance_to_saved_proxy_mesh':bore>head_mesh,
    'stored_across_corners_metadata_exceeds_counterbore':stored_corner>bore,
    'head_top_is_recessed_about_2mm':abs((cap_top-head_z[1])-2.0)<0.02},
  'interpretation':{'proxy_fit':'The saved cylindrical Ø11 mm head proxies have 0.25 mm radial clearance in the Ø11.5 mm counterbores.',
    'physical_fit':'The source report separately stores 11.54 mm across-corners. If that value describes the maximum physical head envelope, it is 0.04 mm larger than the Ø11.5 mm recess before adding any required assembly clearance.',
    'decision':'The physical head shape and dimension must be resolved against the selected M6 fastener drawing. Do not infer a fit from the simplified cylindrical mesh.',
    'depth':'The V2 thickener extends the recess 2 mm above the original head top, leaving the current proxy head 2 mm below the new cap outer surface. Socket/driver access is not validated.'},
  'authorizations':{'M6_head_type_selected':False,'physical_head_envelope_verified':False,
    'counterbore_diameter_released':False,'socket_or_driver_access_verified':False,
    'head_bearing_verified':False,'preload_or_torque_selected':False,
    'structural_release':False,'manufacturing_release_authorized':False},
  'limitations':['The head meshes are simplified cylindrical proxies and are not real fastener models.',
    'The 11.54 mm stored across-corners value has not been reconciled with a selected head type/drawing.',
    'No head-seat flatness, local bearing, socket/driver clearance, tool swing, preload or installation access is checked.',
    'No manufacturing fit class or assembly clearance is selected.']}
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps({'status':result['status'],'comparison':result['comparison'],'checks':result['checks'],'interpretation':result['interpretation'],'report':str(REPORT)},indent=2))
if __name__=='__main__':main()
