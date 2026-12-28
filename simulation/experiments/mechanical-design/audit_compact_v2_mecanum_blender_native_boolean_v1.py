#!/usr/bin/env python3
"""Run isolated Blender Exact intersections on native in-memory D2/P0 operands."""
from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
import bpy
import bmesh
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import audit_compact_v2_mecanum_key_mortise_dimensional_stack_v1 as dim
import audit_compact_v2_mecanum_dimensional_pose_interaction_v1 as combined
OUTPUT=ROOT/'simulation/results/compact_v2_mecanum_blender_native_boolean_v1.json'
STATE='D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO';POSE='P0_NOMINAL'

def sha256(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

def main():
 source_hash=sha256(dim.SCENE)
 build=json.loads(dim.BUILD.read_text());source=json.loads(dim.SOURCE.read_text());validation=json.loads(dim.VALIDATION.read_text())
 bpy.ops.wm.open_mainfile(filepath=str(dim.SCENE))
 mono_map,plate_map=dim.key_objects_by_identity()
 build_rows={(r['robot_end'],r['wheel_position'],r['face_side']):r for r in build['interfaces']}
 source_rows={(r['robot_end'],r['wheel_position'],r['face_side']):r for r in source['interfaces']}
 case=next(c for c in combined.compose_cases() if c['dimension_state_id']==STATE and c['pose_state_id']==POSE)
 reports=[]
 for template in validation['mesh_pair_templates']:
  rep=tuple(template['interfaces'][0]);mono=mono_map[rep];plate_src=plate_map[rep]
  sites=source_rows[rep]['sites'];iy=float(build_rows[rep]['interface_plane_local_y_mm'])
  male_template=dim.extract_male_projection(mono,iy,rep[2])
  male=dim.duplicate_mesh(male_template,'_NATIVE_BOOLEAN_MALE')
  female=dim.duplicate_mesh(plate_src,'_NATIVE_BOOLEAN_FEMALE')
  dim.transform_male_coupon(male,sites,iy,rep[2],case)
  dim.modify_female_plate(female,sites,iy,rep[2],case)
  female_check=dim.verify_female_geometry(female,sites,iy,rep[2],case)
  male_before=dim.mesh_stats_and_components(male,sites)
  female_before=dim.mesh_stats_and_components(female,sites)
  dim.apply_boolean(male,female,'INTERSECT','NATIVE_D2_P0_EXACT_INTERSECTION')
  intersection=dim.mesh_stats_and_components(male,sites)
  volume=intersection['absolute_component_volume_sum_mm3']
  classification='VOLUMETRIC_INTERFERENCE' if volume>dim.VOLUME_EPSILON_MM3 and not intersection['boundary_edges'] and not intersection['nonmanifold_edges'] else ('VOLUME_PRESENT_TOPOLOGY_UNCERTAIN' if volume>dim.VOLUME_EPSILON_MM3 else ('EMPTY_NO_INTERSECTION' if intersection['vertices']==0 else 'CONTACT_OR_BOOLEAN_TOPOLOGY_ONLY'))
  reports.append({'representative_interface':list(rep),'female_geometry_check':female_check,'native_male_operand':male_before,'native_female_operand':female_before,'blender_exact_intersection':intersection,'classification':classification,'robust_volume_mm3':volume if classification=='VOLUMETRIC_INTERFERENCE' else None})
  for obj in [male,male_template,female]:bpy.data.objects.remove(obj,do_unlink=True)
 hash_after=sha256(dim.SCENE)
 if hash_after!=source_hash:raise RuntimeError('Source blend changed')
 totals={'templates':len(reports),'keys':sum(len(r['native_male_operand']['components']) for r in reports),'intersections_with_positive_volume':sum(r['blender_exact_intersection']['absolute_component_volume_sum_mm3']>dim.VOLUME_EPSILON_MM3 for r in reports),'robust_volumetric_interference':sum(r['classification']=='VOLUMETRIC_INTERFERENCE' for r in reports),'topology_uncertain_positive_volume':sum(r['classification']=='VOLUME_PRESENT_TOPOLOGY_UNCERTAIN' for r in reports),'empty':sum(r['classification']=='EMPTY_NO_INTERSECTION' for r in reports),'source_scene_unchanged':hash_after==source_hash}
 report={'audit':'compact_v2_mecanum_blender_native_boolean_v1','status':'NATIVE_BLENDER_EXACT_BOOLEAN_RUN_COMPLETE','source_scene':str(dim.SCENE.relative_to(ROOT)),'source_scene_sha256_before':source_hash,'source_scene_sha256_after':hash_after,'source_scene_unchanged':hash_after==source_hash,'dimension_state':STATE,'pose_state':POSE,'kernel':'Blender Boolean modifier, solver EXACT','geometry_representation':'D2/P0 duplicated in-memory Blender polygon mesh operands, before STL serialization.','units':'mm','classification_rule':'Positive volume > VOLUME_EPSILON_MM3 and closed manifold result => robust interference; otherwise topology uncertainty or empty/contact.','totals':totals,'templates':reports}
 OUTPUT.write_text(json.dumps(report,indent=2)+'\n')
 print('BLENDER_NATIVE_EXACT_BOOLEAN',json.dumps(totals,indent=2))
 for r in reports:print(r['representative_interface'],r['classification'],'vol',r['blender_exact_intersection']['absolute_component_volume_sum_mm3'],'boundary',r['blender_exact_intersection']['boundary_edges'],'nonmanifold',r['blender_exact_intersection']['nonmanifold_edges'],'components',r['blender_exact_intersection']['connected_components'])

if __name__=='__main__':main()
