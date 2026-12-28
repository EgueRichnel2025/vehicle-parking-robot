#!/usr/bin/env python3
"""Export native pre-STL Blender mesh surfaces for a read-only D2/P0 contact audit."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bmesh
import bpy

ROOT=Path(__file__).resolve().parents[3]
SCRIPT_DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(SCRIPT_DIR))
import audit_compact_v2_mecanum_key_mortise_dimensional_stack_v1 as dim
import audit_compact_v2_mecanum_dimensional_pose_interaction_v1 as combined
import export_compact_v2_mecanum_opencascade_inputs_v1 as exporter

MANIFEST=Path('/tmp/mecanum-occt-140/manifest.json')
DEFAULT_OUTPUT=Path('/tmp/mecanum-native-d2-polygon-meshes-v1')
OUTPUT=ROOT/'simulation/results/compact_v2_mecanum_native_surface_contact_v1.json'
STATE='D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO'
POSE='P0_NOMINAL'


def sha256(path):
    digest=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):
            digest.update(chunk)
    return digest.hexdigest()


def source_mesh_info(obj):
    bm=bmesh.new();bm.from_mesh(obj.data);bm.normal_update()
    boundary=sum(e.is_boundary for e in bm.edges);nonmanifold=sum(not e.is_manifold for e in bm.edges)
    volume=bm.calc_volume(signed=True)*1e9 if bm.faces else 0.0
    valences={};residuals=[]
    for face in bm.faces:
        valences[str(len(face.verts))]=valences.get(str(len(face.verts)),0)+1
        centre=face.calc_center_median();normal=face.normal
        residuals.append(max((abs((v.co-centre).dot(normal))*1000.0 for v in face.verts),default=0.0))
    bm.free()
    return {'object_name':obj.name,'object_type':obj.type,'mesh_data_name':obj.data.name,'vertices':len(obj.data.vertices),'edges':len(obj.data.edges),'polygons':len(obj.data.polygons),'polygon_vertex_valence_counts':valences,'boundary_edges':boundary,'nonmanifold_edges':nonmanifold,'signed_volume_mm3':volume,'polygon_vertex_to_face_plane_residual_mm':{'max':max(residuals) if residuals else 0.0,'p95':float(sorted(residuals)[int(0.95*(len(residuals)-1))]) if residuals else 0.0},'modifiers':[{'name':m.name,'type':m.type,'show_viewport':m.show_viewport,'show_render':m.show_render} for m in obj.modifiers],'mesh_hash':dim.mesh_hash(obj)}


def assign_key_site_ids(bm,site_rows):
    groups=dim.connected_components(bm)
    if len(groups)!=dim.KEY_COUNT: raise RuntimeError(f'Expected 9 key components, got {len(groups)}')
    layer=bm.faces.layers.int.get('native_key_site') or bm.faces.layers.int.new('native_key_site')
    assignments=[]
    for group in groups:
        cx=sum(v.co.x for v in group)/len(group)*1000.0;cz=sum(v.co.z for v in group)/len(group)*1000.0
        site=min(site_rows,key=lambda s:((cx-float(s['key_centre_x_mm']))**2+(cz-float(s['key_centre_z_mm']))**2)**0.5)
        distance=((cx-float(site['key_centre_x_mm']))**2+(cz-float(site['key_centre_z_mm']))**2)**0.5
        if distance>dim.SITE_MAPPING_MAX_DISTANCE_MM: raise RuntimeError(f'Unmapped key group at {distance:.5f} mm')
        site_id=int(site['site_index'])
        for face in bm.faces:
            if all(v in group for v in face.verts): face[layer]=site_id
        assignments.append({'site_index':site_id,'centroid_local_x_mm':cx,'centroid_local_z_mm':cz,'site_center_distance_mm':distance,'vertices':len(group)})
    return layer,sorted(assignments,key=lambda x:x['site_index'])


def mesh_payload(obj,output_path,site_rows=None):
    bm=bmesh.new();bm.from_mesh(obj.data)
    site_layer=None;assignments=[]
    if site_rows is not None: site_layer,assignments=assign_key_site_ids(bm,site_rows)
    bm.transform(obj.matrix_world)
    bm.normal_update();bm.verts.ensure_lookup_table();bm.verts.index_update();bm.faces.ensure_lookup_table();bm.faces.index_update()
    vertices=[[float(v.co.x*1000.0),float(v.co.y*1000.0),float(v.co.z*1000.0)] for v in bm.verts]
    polygons=[[int(v.index) for v in face.verts] for face in bm.faces]
    face_site_ids=[int(face[site_layer]) for face in bm.faces] if site_layer else []
    plane_rows=[]
    for face in bm.faces:
        centre=face.calc_center_median();normal=face.normal
        residual=max((abs((v.co-centre).dot(normal))*1000.0 for v in face.verts),default=0.0)
        plane_rows.append({'face_index':int(face.index),'vertices':len(face.verts),'residual_mm':residual,'centroid_world_mm':[float(centre.x*1000.0),float(centre.y*1000.0),float(centre.z*1000.0)],'normal_world':[float(normal.x),float(normal.y),float(normal.z)]})
    residual_values=[x['residual_mm'] for x in plane_rows]
    native_counts={'vertices':len(vertices),'polygons':len(polygons),'boundary_edges':sum(e.is_boundary for e in bm.edges),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'signed_volume_mm3':bm.calc_volume(signed=True)*1e9 if bm.faces else 0.0,'polygon_vertex_to_face_plane_residual_mm':{'max':max(residual_values) if residual_values else 0.0,'p95':float(sorted(residual_values)[int(0.95*(len(residual_values)-1))]) if residual_values else 0.0,'faces_over_0_0001mm':sum(x>0.0001 for x in residual_values),'faces_over_0_001mm':sum(x>0.001 for x in residual_values),'faces_over_0_01mm':sum(x>0.01 for x in residual_values)}}
    nonplanar_extremes=sorted(plane_rows,key=lambda x:x['residual_mm'],reverse=True)[:20]
    triangulated=bmesh.new();triangulated.from_mesh(obj.data)
    tri_layer=None
    if site_rows is not None: tri_layer,_=assign_key_site_ids(triangulated,site_rows)
    triangulated.transform(obj.matrix_world)
    triangulated.normal_update()
    bmesh.ops.triangulate(triangulated,faces=list(triangulated.faces),quad_method='FIXED',ngon_method='EAR_CLIP')
    triangulated.normal_update();triangulated.verts.ensure_lookup_table();triangulated.verts.index_update();triangulated.faces.ensure_lookup_table();triangulated.faces.index_update()
    triangles=[[int(v.index) for v in face.verts] for face in triangulated.faces]
    triangle_site_ids=[int(face[tri_layer]) for face in triangulated.faces] if tri_layer else []
    alternate=bmesh.new();alternate.from_mesh(obj.data)
    alt_layer=None
    if site_rows is not None: alt_layer,_=assign_key_site_ids(alternate,site_rows)
    alternate.transform(obj.matrix_world);alternate.normal_update()
    bmesh.ops.triangulate(alternate,faces=list(alternate.faces),quad_method='BEAUTY',ngon_method='BEAUTY')
    alternate.normal_update();alternate.verts.ensure_lookup_table();alternate.verts.index_update();alternate.faces.ensure_lookup_table();alternate.faces.index_update()
    alternate_triangles=[[int(v.index) for v in face.verts] for face in alternate.faces]
    alternate_site_ids=[int(face[alt_layer]) for face in alternate.faces] if alt_layer else []
    payload={'units':'mm','coordinate_frame':'world','source_object_name':obj.name,'source_mesh_hash':dim.mesh_hash(obj),'native_polygon_mesh':{'vertices_world_mm':vertices,'polygons':polygons,'face_site_ids':face_site_ids,'topology':native_counts,'most_nonplanar_faces':nonplanar_extremes},'exporter_triangulated_mesh':{'vertices_world_mm':vertices,'triangles':triangles,'triangle_site_ids':triangle_site_ids},'alternate_beauty_triangulated_mesh':{'vertices_world_mm':vertices,'triangles':alternate_triangles,'triangle_site_ids':alternate_site_ids},'key_site_assignments':assignments}
    output_path.write_text(json.dumps(payload,separators=(',',':'))+'\n')
    bm.free();triangulated.free();alternate.free()
    return payload


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=DEFAULT_OUTPUT)
    argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    args=parser.parse_args(argv);args.output_dir.mkdir(parents=True,exist_ok=True)
    if not MANIFEST.is_file():raise FileNotFoundError(MANIFEST)
    manifest=json.loads(MANIFEST.read_text());manifest_templates={x['template_index']:x for x in manifest['templates']}
    build=json.loads(dim.BUILD.read_text());validation=json.loads(dim.VALIDATION.read_text());source=json.loads(dim.SOURCE.read_text())
    bpy.ops.wm.open_mainfile(filepath=str(dim.SCENE));source_hash_before=sha256(dim.SCENE)
    monoblocks,plates=dim.key_objects_by_identity()
    build_rows={(x['robot_end'],x['wheel_position'],x['face_side']):x for x in build['interfaces']}
    source_rows={(x['robot_end'],x['wheel_position'],x['face_side']):x for x in source['interfaces']}
    case=next(x for x in combined.compose_cases() if x['dimension_state_id']==STATE and x['pose_state_id']==POSE)
    reports=[]
    for template in validation['mesh_pair_templates']:
        ti=len(reports)+1;representative=tuple(template['interfaces'][0]);mono=monoblocks[representative];plate_source=plates[representative]
        sites=source_rows[representative]['sites'];interface_y=float(build_rows[representative]['interface_plane_local_y_mm'])
        raw={'monoblock':source_mesh_info(mono),'female_plate':source_mesh_info(plate_source)}
        male_template=dim.extract_male_projection(mono,interface_y,representative[2])
        male=dim.duplicate_mesh(male_template,'_NATIVE_D2_MALE');female=dim.duplicate_mesh(plate_source,'_NATIVE_D2_FEMALE')
        dim.transform_male_coupon(male,sites,interface_y,representative[2],case)
        dim.modify_female_plate(female,sites,interface_y,representative[2],case)
        female_check=dim.verify_female_geometry(female,sites,interface_y,representative[2],case)
        male_stats=dim.mesh_stats_and_components(male,sites);female_stats=dim.mesh_stats_and_components(female,sites)
        if male_stats['connected_components']!=9 or male_stats['boundary_edges'] or male_stats['nonmanifold_edges']:raise RuntimeError(f'Native male mesh not 9 closed solids: {male_stats}')
        if female_stats['connected_components']!=1 or female_stats['boundary_edges'] or female_stats['nonmanifold_edges']:raise RuntimeError(f'Native female mesh not closed: {female_stats}')
        male_json=args.output_dir/f'template_{ti}_{STATE}_male_native.json';female_json=args.output_dir/f'template_{ti}_{STATE}_female_native.json'
        male_payload=mesh_payload(male,male_json,sites);female_payload=mesh_payload(female,female_json)
        male_stl=args.output_dir/f'template_{ti}_{STATE}_male.stl';female_stl=args.output_dir/f'template_{ti}_{STATE}_female_base.stl'
        exporter.write_ascii_stl(male,male_stl);exporter.write_ascii_stl(female,female_stl)
        archived=manifest_templates[ti];state=next(x for x in archived['dimension_states'] if x['dimension_state_id']==STATE)
        male_hash=sha256(male_stl);female_hash=sha256(female_stl)
        reports.append({'template_index':ti,'representative_interface':list(representative),'interface_y_local_mm':interface_y,'original_source_mesh_objects':raw,'native_d2_operands':{'male_stats':male_stats,'female_stats':female_stats,'female_geometry_check':female_check,'male_native_polygon_counts':male_payload['native_polygon_mesh']['topology'],'female_native_polygon_counts':female_payload['native_polygon_mesh']['topology'],'male_export_triangles':len(male_payload['exporter_triangulated_mesh']['triangles']),'female_export_triangles':len(female_payload['exporter_triangulated_mesh']['triangles']),'male_native_json':str(male_json),'female_native_json':str(female_json)},'stl_reexport_comparison':{'male_reexport_sha256':male_hash,'male_archived_sha256':state['male_sha256'],'male_hash_matches_archived_stl':male_hash==state['male_sha256'],'female_reexport_sha256':female_hash,'female_archived_sha256':state['female_base_sha256'],'female_hash_matches_archived_stl':female_hash==state['female_base_sha256'],'stl_coordinate_rounding_bound_mm':5e-10}})
        for obj in (male,male_template,female):bpy.data.objects.remove(obj,do_unlink=True)
    source_hash_after=sha256(dim.SCENE)
    if source_hash_before!=source_hash_after:raise RuntimeError('Source Blender scene changed during native export audit')
    counts={'templates':len(reports),'key_sites':sum(len(x['native_d2_operands']['male_stats']['components']) for x in reports),'all_native_operands_closed':all(x['native_d2_operands']['male_stats']['boundary_edges']==0 and x['native_d2_operands']['male_stats']['nonmanifold_edges']==0 and x['native_d2_operands']['female_stats']['boundary_edges']==0 and x['native_d2_operands']['female_stats']['nonmanifold_edges']==0 for x in reports),'male_stl_hash_matches':sum(x['stl_reexport_comparison']['male_hash_matches_archived_stl'] for x in reports),'female_stl_hash_matches':sum(x['stl_reexport_comparison']['female_hash_matches_archived_stl'] for x in reports),'source_scene_unchanged':source_hash_before==source_hash_after}
    report={'audit':'compact_v2_mecanum_native_surface_contact_v1','status':'NATIVE_BLENDER_MESHES_EXPORTED_PRE_STL_FOR_INDEPENDENT_ADJUDICATION','source_scene':str(dim.SCENE.relative_to(ROOT)),'source_scene_sha256_before':source_hash_before,'source_scene_sha256_after':source_hash_after,'source_scene_unchanged':source_hash_before==source_hash_after,'geometry_representation':'Blender MESH polygon surfaces, not analytic NURBS/B-Rep surfaces; D2/P0 operands are constructed in memory by the existing mesh crop, vertex dimension transform and female Boolean-fill pipeline before STL serialization.','dimension_state':STATE,'pose_state':POSE,'units':'mm','native_geometry_exports':'JSON round-trip double-precision world-mm vertices with original Blender polygon loops and exporter-equivalent FIXED/EAR_CLIP triangles.','templates':reports,'counts':counts}
    OUTPUT.parent.mkdir(parents=True,exist_ok=True);OUTPUT.write_text(json.dumps(report,indent=2)+'\n')
    print('NATIVE_MESH_EXPORT',json.dumps(counts,indent=2))
    for row in reports:print(row['template_index'],row['representative_interface'],'native polygons',row['native_d2_operands']['male_native_polygon_counts']['polygons'],row['native_d2_operands']['female_native_polygon_counts']['polygons'],'STL hash match',row['stl_reexport_comparison']['male_hash_matches_archived_stl'],row['stl_reexport_comparison']['female_hash_matches_archived_stl'])

if __name__=='__main__':main()
