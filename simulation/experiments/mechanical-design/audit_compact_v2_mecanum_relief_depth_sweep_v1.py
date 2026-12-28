#!/usr/bin/env python3
"""Build temporary D2/P0 female variants to sweep the axial start of the undersize-fill ring."""
from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import audit_compact_v2_mecanum_key_mortise_dimensional_stack_v1 as dim
import audit_compact_v2_mecanum_dimensional_pose_interaction_v1 as combined
import export_compact_v2_mecanum_opencascade_inputs_v1 as exporter
STATE='D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO';POSE='P0_NOMINAL'
RELIEF_DEPTHS_MM=(0.180,0.185,0.190,0.1935)
TEMP=Path('/tmp/mecanum-relief-depth-sweep-v1')
OUTPUT=ROOT/'simulation/results/compact_v2_mecanum_relief_depth_sweep_v1.json'

def sha256(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

def main():
 scene_hash=sha256(dim.SCENE)
 build=json.loads(dim.BUILD.read_text());source=json.loads(dim.SOURCE.read_text());validation=json.loads(dim.VALIDATION.read_text())
 bpy.ops.wm.open_mainfile(filepath=str(dim.SCENE));monos,plates=dim.key_objects_by_identity()
 build_rows={(r['robot_end'],r['wheel_position'],r['face_side']):r for r in build['interfaces']}
 source_rows={(r['robot_end'],r['wheel_position'],r['face_side']):r for r in source['interfaces']}
 case=next(c for c in combined.compose_cases() if c['dimension_state_id']==STATE and c['pose_state_id']==POSE)
 TEMP.mkdir(parents=True,exist_ok=True);templates=[];original_depth=dim.MOUTH_RELIEF_DEPTH_MM
 for template in validation['mesh_pair_templates']:
  rep=tuple(template['interfaces'][0]);sites=source_rows[rep]['sites'];iy=float(build_rows[rep]['interface_plane_local_y_mm'])
  male_template=dim.extract_male_projection(monos[rep],iy,rep[2]);male=dim.duplicate_mesh(male_template,'_RELIEF_SWEEP_MALE')
  dim.transform_male_coupon(male,sites,iy,rep[2],case)
  male_stats=dim.mesh_stats_and_components(male,sites);variants=[]
  for depth in RELIEF_DEPTHS_MM:
   female=dim.duplicate_mesh(plates[rep],f'_RELIEF_SWEEP_FEMALE_{depth:.4f}')
   dim.MOUTH_RELIEF_DEPTH_MM=depth
   try:
    dim.modify_female_plate(female,sites,iy,rep[2],case)
    verification=dim.verify_female_geometry(female,sites,iy,rep[2],case)
   finally:
    dim.MOUTH_RELIEF_DEPTH_MM=original_depth
   stats=dim.mesh_stats_and_components(female,sites)
   closed=(stats['connected_components']==1 and stats['boundary_edges']==0 and stats['nonmanifold_edges']==0)
   if not verification['passed'] or not closed:raise RuntimeError(f'{rep} depth {depth}: modified female failed verification/topology: {verification} {stats}')
   path=TEMP/f'template_{len(templates)+1}_{STATE}_female_relief_{depth:.4f}.stl'
   exporter.write_ascii_stl(female,path)
   variants.append({'relief_fill_transition_depth_mm':depth,'female_geometry_check':verification,'female_mesh_stats':stats,'female_stl':str(path),'female_stl_sha256':sha256(path),'closed_manifold_single_solid':closed})
   bpy.data.objects.remove(female,do_unlink=True)
  templates.append({'representative_interface':list(rep),'interface_y_local_mm':iy,'male_mesh_stats':male_stats,'relief_depth_variants':variants})
  bpy.data.objects.remove(male,do_unlink=True);bpy.data.objects.remove(male_template,do_unlink=True)
 after=sha256(dim.SCENE)
 if scene_hash!=after:raise RuntimeError('Source Blender scene changed during relief-depth sensitivity sweep')
 report={'audit':'compact_v2_mecanum_relief_depth_sweep_v1','status':'D2_RELIEF_DEPTH_SWEEP_EXPORTED_NON_DESTRUCTIVELY','source_scene':str(dim.SCENE.relative_to(ROOT)),'source_scene_sha256_before':scene_hash,'source_scene_sha256_after':after,'source_scene_unchanged':scene_hash==after,'dimension_state':STATE,'pose_state':POSE,'units':'mm','geometry_representation':'Temporary Blender MESH copies. Only dim.MOUTH_RELIEF_DEPTH_MM, which sets the starting depth of the female undersize-fill ring, is varied; male D2 geometry and main mortise dimensions are held fixed. The original entry-relief mouth is retained.','depth_sweep_mm':list(RELIEF_DEPTHS_MM),'D2_stack':{'male_key_dimensions_mm':[5.15,3.15],'female_main_mortise_dimensions_mm':[5.15,3.15],'male_projection_mm':1.10,'female_main_mortise_depth_mm':1.10,'original_mouth_relief_depth_mm':original_depth,'root_fillet_radius_mm':0.175,'root_fillet_segments':4},'templates':templates,'counts':{'templates':len(templates),'female_variants':sum(len(t['relief_depth_variants']) for t in templates),'all_variants_closed_manifold':all(v['closed_manifold_single_solid'] for t in templates for v in t['relief_depth_variants']),'source_scene_unchanged':scene_hash==after}}
 OUTPUT.write_text(json.dumps(report,indent=2)+'\n')
 print('RELIEF_DEPTH_SWEEP',json.dumps(report['counts'],indent=2))
 for t in templates:print(t['representative_interface'],[(v['relief_fill_transition_depth_mm'],v['female_mesh_stats']['boundary_edges'],v['female_mesh_stats']['nonmanifold_edges']) for v in t['relief_depth_variants']])

if __name__=='__main__':main()
