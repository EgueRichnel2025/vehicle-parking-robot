#!/usr/bin/env python3
"""Independently validate the stored V8 three-sided C-weld CAD candidate."""
import bpy, bmesh, json, math
from pathlib import Path
ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v8_machined_saddle_c_weld_concept.blend'
SOURCE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v8_rhs_wraparound_saddle_concept.blend'
BUILD=ROOT/'cad/reports/robot/front_arm_v8_machined_saddle_c_weld_concept.json'
OUT=ROOT/'cad/reports/robot/front_arm_v8_machined_saddle_c_weld_concept_validation.json'
MM=1000.0
report=json.loads(BUILD.read_text(encoding='utf-8'))
bpy.ops.wm.open_mainfile(filepath=str(SCENE))
objects=[o for o in bpy.data.objects if o.name.startswith('WELD_')]
errors=[]
if len(objects)!=6: errors.append(f'expected 6 weld solids, found {len(objects)}')
volumes=[]; dims=[]
for obj in objects:
    if obj.type!='MESH':
        errors.append(f'{obj.name} is not a mesh')
        continue
    bm=bmesh.new(); bm.from_mesh(obj.data); bm.normal_update()
    volume=abs(float(bm.calc_volume(signed=True)))*MM**3
    bm.free()
    volumes.append(volume)
    corners=[obj.matrix_world @ __import__('mathutils').Vector(c) for c in obj.bound_box]
    ext=[(max(v[i] for v in corners)-min(v[i] for v in corners))*MM for i in range(3)]
    dims.append(ext)
    if volume<=0: errors.append(f'{obj.name} has non-positive mesh volume')
expected=sum(volumes)
if abs(expected-585.0)>1e-3: errors.append(f'weld bead volume mismatch: {expected}')
if round(float(report['RHS_attachment_candidate']['weld_total_length_mm']),6)!=130.0:
    errors.append('reported total weld path length is not 130 mm')
if abs(float(report['RHS_attachment_candidate']['effective_throat_mm_geometric_equal_leg'])-3.0/math.sqrt(2.0))>1e-8:
    errors.append('effective throat does not match equal-leg geometry')
if not SOURCE.exists(): errors.append('source V8 scene missing')
result={
 'schema_version':'1.0','study':'front_arm_v8_machined_saddle_c_weld_concept_validation',
 'status':'failed' if errors else 'validated_weld_bead_meshes_and_layout_metadata',
 'scene':str(SCENE),'source_v8_scene':str(SOURCE),
 'weld_object_count':len(objects),'weld_object_names':[o.name for o in objects],
 'individual_mesh_volumes_mm3':[round(v,6) for v in volumes],
 'total_mesh_volume_mm3':round(expected,6),
 'reported_weld_path_total_mm':report['RHS_attachment_candidate']['weld_total_length_mm'],
 'mesh_bounding_dimensions_mm':[[round(q,6) for q in d] for d in dims],
 'checks':{'six_triangular_bead_solids':len(objects)==6,'positive_mesh_volumes':all(v>0 for v in volumes),
           'total_volume_matches_585mm3':abs(expected-585.0)<=1e-3,
           'total_path_length_130mm':round(float(report['RHS_attachment_candidate']['weld_total_length_mm']),6)==130.0,
           'equal_leg_throat_consistent':abs(float(report['RHS_attachment_candidate']['effective_throat_mm_geometric_equal_leg'])-3.0/math.sqrt(2.0))<=1e-8},
 'errors':errors,
 'limitations':['This validates CAD mesh bookkeeping only, not weld access, joint quality, code compliance, load capacity or fabrication readiness.']
}
OUT.write_text(json.dumps(result,indent=2),encoding='utf-8')
print('STATUS',result['status'])
print('WELD_OBJECT_COUNT',len(objects))
print('WELD_TOTAL_VOLUME_MM3',round(expected,6))
print('WELD_LENGTH_MM',report['RHS_attachment_candidate']['weld_total_length_mm'])
print('ERRORS',errors)
print('REPORT',OUT)
if errors: raise SystemExit(1)
