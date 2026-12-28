#!/usr/bin/env python3
"""Dense VTK signed-distance/ray audit of microscopic D2/P0 key penetration."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import vtk

ROOT=Path(__file__).resolve().parents[3]
MANIFEST=Path('/tmp/mecanum-occt-140/manifest.json')
FRAMES=ROOT/'simulation/results/compact_v2_mecanum_surface_contact_frame_metadata_v1.json'
OUTPUT=ROOT/'simulation/results/compact_v2_mecanum_surface_penetration_v3.json'
BOOLEAN_REPORT=ROOT/'simulation/results/compact_v2_mecanum_opencascade_coplanar_sensitivity_diagnostic_v1.json'
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend'
STATE='D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO'
BARY_SUBDIVISIONS=32
SIGN_DEPTH_THRESHOLD_MM=1e-4
RAY_MAX_MM=0.01
BISECTION_STEPS=20


def read_stl(path):
    reader=vtk.vtkSTLReader(); reader.SetFileName(str(path)); reader.Update()
    poly=vtk.vtkPolyData(); poly.DeepCopy(reader.GetOutput())
    if poly.GetNumberOfCells()==0: raise RuntimeError(f'Empty STL: {path}')
    return poly


def clean_triangles(source, cell_ids):
    points=vtk.vtkPoints(); polys=vtk.vtkCellArray()
    for cid in cell_ids:
        cell=source.GetCell(cid); ids=[]
        for j in range(3): ids.append(points.InsertNextPoint(source.GetPoint(cell.GetPointId(j))))
        polys.InsertNextCell(3,ids)
    raw=vtk.vtkPolyData(); raw.SetPoints(points); raw.SetPolys(polys)
    clean=vtk.vtkCleanPolyData(); clean.SetInputData(raw); clean.Update()
    result=vtk.vtkPolyData(); result.DeepCopy(clean.GetOutput())
    return result


def world_to_local(points, matrix_world):
    m=np.array(matrix_world,dtype=float); m[:3,3]*=1000.0
    h=np.column_stack([points,np.ones(len(points))])
    return (h@np.linalg.inv(m).T)[:,:3]


def translate(poly,delta):
    transform=vtk.vtkTransform(); transform.Translate(*delta)
    f=vtk.vtkTransformPolyDataFilter(); f.SetTransform(transform); f.SetInputData(poly); f.Update()
    result=vtk.vtkPolyData(); result.DeepCopy(f.GetOutput()); return result


def orient_normals(poly):
    f=vtk.vtkPolyDataNormals(); f.SetInputData(poly)
    f.ConsistencyOn(); f.AutoOrientNormalsOn(); f.SplittingOff()
    f.ComputeCellNormalsOn(); f.ComputePointNormalsOff(); f.Update()
    result=vtk.vtkPolyData(); result.DeepCopy(f.GetOutput())
    normals=result.GetCellData().GetNormals()
    if normals is None or normals.GetNumberOfTuples()!=result.GetNumberOfCells():
        raise RuntimeError('Cell normals unavailable after orientation')
    return result,normals


def triangle_area(vertices):
    return 0.5*float(np.linalg.norm(np.cross(vertices[1]-vertices[0],vertices[2]-vertices[0])))


def barycentric_samples(poly,normals):
    samples=[]; cell_areas=[]
    for cid in range(poly.GetNumberOfCells()):
        cell=poly.GetCell(cid); v=np.array([poly.GetPoint(cell.GetPointId(j)) for j in range(3)],dtype=float)
        cell_areas.append(triangle_area(v)); normal=np.asarray(normals.GetTuple(cid),dtype=float)
        for i in range(1,BARY_SUBDIVISIONS):
            for j in range(1,BARY_SUBDIVISIONS-i):
                k=BARY_SUBDIVISIONS-i-j
                if k<1: continue
                w=np.array([i,j,k],dtype=float)/BARY_SUBDIVISIONS
                samples.append((w@v,normal,cid))
    return samples,cell_areas


def ray_exit_depth(implicit,point,inward,initial_signed):
    lo=0.0; hi=RAY_MAX_MM
    if float(implicit.EvaluateFunction(point-hi*inward))<=0:
        return None
    for _ in range(BISECTION_STEPS):
        mid=(lo+hi)/2.0
        if float(implicit.EvaluateFunction(point-mid*inward))<=0: lo=mid
        else: hi=mid
    return (lo+hi)/2.0


def analyse_key(key_poly,female_poly):
    poly,normals=orient_normals(key_poly); samples,areas=barycentric_samples(poly,normals)
    inside=vtk.vtkSelectEnclosedPoints(); inside.SetSurfaceData(female_poly); inside.SetTolerance(1e-8); inside.Initialize(female_poly)
    implicit=vtk.vtkImplicitPolyDataDistance(); implicit.SetInput(female_poly)
    hits_by_cell=[[] for _ in areas]; ray_depths=[]; negative_signed=0; enclosed_hits=0; negative_but_outside=0
    signed_values=[]; negative_outside_values=[]
    for point,normal,cid in samples:
        signed=float(implicit.EvaluateFunction(point))
        if signed < -SIGN_DEPTH_THRESHOLD_MM:
            negative_signed+=1
            is_inside=bool(inside.IsInsideSurface(float(point[0]),float(point[1]),float(point[2])))
            if is_inside:
                enclosed_hits+=1; depth=abs(signed); signed_values.append(depth)
                hits_by_cell[cid].append(depth)
                exit_depth=ray_exit_depth(implicit,point,normal,signed)
                if exit_depth is not None: ray_depths.append(exit_depth)
            else:
                negative_but_outside+=1
                negative_outside_values.append(abs(signed))
    inside.Complete()
    area_est=volume_est=0.0; occupied_triangles=0; partial_triangles=0
    # The strictly interior integer barycentric lattice has (n-1)(n-2)/2 samples.
    samples_per_triangle=(BARY_SUBDIVISIONS-1)*(BARY_SUBDIVISIONS-2)//2
    for area,depths in zip(areas,hits_by_cell):
        if depths:
            occupied_triangles+=1
            if len(depths)<samples_per_triangle: partial_triangles+=1
            area_est += area*len(depths)/samples_per_triangle
            volume_est += area*sum(depths)/samples_per_triangle
    return {'triangles':len(areas),'surface_samples':len(samples),'samples_per_triangle':samples_per_triangle,'surface_points_signed_inside_female_over_threshold':negative_signed,'surface_points_confirmed_inside_female':enclosed_hits,'negative_signed_but_point_classifier_outside':negative_but_outside,'negative_signed_outside_distance_mm':{'min':min(negative_outside_values) if negative_outside_values else None,'median':float(np.median(negative_outside_values)) if negative_outside_values else None,'max':max(negative_outside_values) if negative_outside_values else None},'occupied_triangles_sampled':occupied_triangles,'partially_occupied_triangles_sampled':partial_triangles,'signed_surface_penetration_depth_mm':{'min':min(signed_values) if signed_values else None,'median':float(np.median(signed_values)) if signed_values else None,'p95':float(np.percentile(signed_values,95)) if signed_values else None,'max':max(signed_values) if signed_values else None},'inward_normal_ray_exit_depth_mm':{'resolved_rays':len(ray_depths),'unresolved_rays':enclosed_hits-len(ray_depths),'min':min(ray_depths) if ray_depths else None,'median':float(np.median(ray_depths)) if ray_depths else None,'p95':float(np.percentile(ray_depths,95)) if ray_depths else None,'max':max(ray_depths) if ray_depths else None},'estimated_penetration_contact_area_mm2':area_est,'estimated_penetration_volume_mm3':volume_est}


def main():
    global BARY_SUBDIVISIONS
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--barycentric-subdivisions',type=int,default=BARY_SUBDIVISIONS,help='Interior lattice resolution per triangle (default: 32).')
    parser.add_argument('--output-json',type=Path,default=OUTPUT,help='Output JSON path.')
    args=parser.parse_args()
    if args.barycentric_subdivisions < 5:
        raise ValueError('Barycentric subdivisions must be at least 5')
    BARY_SUBDIVISIONS=args.barycentric_subdivisions
    manifest=json.loads(MANIFEST.read_text()); frames=json.loads(FRAMES.read_text())['templates']
    boolean_report=json.loads(BOOLEAN_REPORT.read_text())
    source_hash=hashlib.sha256(SCENE.read_bytes()).hexdigest()
    expected_source_hash=boolean_report['created_from']['source_scene_sha256']
    if source_hash != expected_source_hash:
        raise RuntimeError('Source Blender scene hash differs from the prior Boolean audit; refusing to claim unchanged source geometry')
    by_index={x['template_index']:x for x in manifest['templates']}; reports=[]; control=None
    for frame in frames:
        ti=frame['template_index']; tm=by_index[ti]
        state=next(x for x in tm['dimension_states'] if x['dimension_state_id']==STATE)
        male=read_stl(state['male_stl']); female=read_stl(state['female_base_stl'])
        centres=np.array([[s['key_centre_x_mm'],s['key_centre_z_mm']] for s in frame['sites']])
        centroids=[]
        for cid in range(male.GetNumberOfCells()):
            c=male.GetCell(cid); p=np.array([male.GetPoint(c.GetPointId(j)) for j in range(3)])
            centroids.append(p.mean(axis=0))
        local=world_to_local(np.asarray(centroids),frame['matrix_world'])
        groups=[[] for _ in frame['sites']]; errors=[]
        for cid,p in enumerate(local):
            d=np.linalg.norm(centres-p[[0,2]],axis=1); idx=int(d.argmin())
            groups[idx].append(cid); errors.append(float(d[idx]))
        keys=[]
        for ki,cells in enumerate(groups):
            key=clean_triangles(male,cells)
            if key.GetNumberOfCells()!=84: raise RuntimeError(f'Unexpected triangle count template={ti} key={ki+1}')
            keys.append({'key_site':ki+1,'penetration':analyse_key(key,female)})
            if ti==2 and ki==0:
                pos=analyse_key(translate(key,(0.05,0,0)),female)
                neg=analyse_key(translate(key,(0,0.05,0)),female)
                control={'template_index':ti,'key_site':ki+1,'positive_control_translation_mm':[0.05,0,0],'positive_control':pos,'negative_control_translation_mm':[0,0.05,0],'negative_control':neg,'positive_control_detected':pos['surface_points_confirmed_inside_female']>0,'negative_control_clear':neg['surface_points_confirmed_inside_female']==0}
        reports.append({'template_index':ti,'representative_interface':frame['key'],'male_stl_sha256':state['male_sha256'],'female_base_stl_sha256':state['female_base_sha256'],'male_stl_triangles':male.GetNumberOfCells(),'female_stl_triangles':female.GetNumberOfCells(),'max_local_site_assignment_error_mm':max(errors),'keys':keys})
    keys=[k for t in reports for k in t['keys']]; p=[x['penetration'] for x in keys]
    boolean_cases={tuple(x['representative_interface']):x for x in boolean_report['nominal_coplanar_cases']}
    boolean_comparison=[]
    for template in reports:
        estimate=sum(k['penetration']['estimated_penetration_volume_mm3'] for k in template['keys'])
        reference=boolean_cases[tuple(template['representative_interface'])]
        boolean_comparison.append({'template_index':template['template_index'],'representative_interface':template['representative_interface'],'vtk_surface_quadrature_estimate_mm3':estimate,'manifold_boolean_volume_mm3':reference['manifold_volume_mm3'],'vtk_estimate_over_manifold_ratio':estimate/reference['manifold_volume_mm3'],'occt_boolean_volume_mm3':reference['occt_volume_mm3'],'occt_over_vtk_estimate_ratio':reference['occt_volume_mm3']/estimate})
    depths=[x['signed_surface_penetration_depth_mm']['max'] for x in p if x['signed_surface_penetration_depth_mm']['max'] is not None]
    rays=[x['inward_normal_ray_exit_depth_mm']['max'] for x in p if x['inward_normal_ray_exit_depth_mm']['max'] is not None]
    report={'audit':'compact_v2_mecanum_surface_penetration_v3','status':'MICRON_SCALE_LOCAL_INTERFERENCE_ESTIMATED_WITH_DENSE_SURFACE_SAMPLING','kernel':'VTK 9.5.2','source_scene':str(SCENE.relative_to(ROOT)),'source_scene_sha256':source_hash,'expected_source_scene_sha256':expected_source_hash,'source_scene_unchanged':source_hash==expected_source_hash,'dimension_state':STATE,'pose_state':'P0_NOMINAL','method':'Dense barycentric surface samples; signed distance to the closed female shell; enclosed-point cross-check; inward male-normal ray exit depth via bisection; area-weighted surface quadrature estimates penetration volume.','sampling':{'triangles_per_key':84,'barycentric_subdivisions':BARY_SUBDIVISIONS,'interior_samples_per_triangle':(BARY_SUBDIVISIONS-1)*(BARY_SUBDIVISIONS-2)//2,'samples_per_key':84*(BARY_SUBDIVISIONS-1)*(BARY_SUBDIVISIONS-2)//2,'keys':36,'signed_penetration_threshold_mm':SIGN_DEPTH_THRESHOLD_MM,'ray_max_mm':RAY_MAX_MM,'ray_bisection_steps':BISECTION_STEPS},'templates':reports,'boolean_volume_comparison':boolean_comparison,'controls':control,'summary':{'keys':len(keys),'keys_with_resolved_penetration_samples':sum(x['surface_points_confirmed_inside_female']>0 for x in p),'surface_points_confirmed_inside_female':sum(x['surface_points_confirmed_inside_female'] for x in p),'surface_points_negative_signed_candidates':sum(x['surface_points_signed_inside_female_over_threshold'] for x in p),'negative_sign_samples_rejected_by_enclosure_check':sum(x['negative_signed_but_point_classifier_outside'] for x in p),'estimated_penetration_contact_area_mm2':sum(x['estimated_penetration_contact_area_mm2'] for x in p),'estimated_penetration_volume_mm3':sum(x['estimated_penetration_volume_mm3'] for x in p),'max_signed_surface_penetration_depth_mm':max(depths) if depths else None,'median_of_key_max_signed_penetration_depths_mm':float(np.median(depths)) if depths else None,'max_inward_normal_ray_exit_depth_mm':max(rays) if rays else None,'median_of_key_max_ray_exit_depths_mm':float(np.median(rays)) if rays else None,'positive_control_detected':control['positive_control_detected'],'negative_control_clear':control['negative_control_clear']}}
    args.output_json.parent.mkdir(parents=True,exist_ok=True)
    args.output_json.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report['summary'],indent=2)); print('control',json.dumps(control,indent=2))
    for t in reports:
        print(t['template_index'],t['representative_interface'],'per key',[(k['key_site'],k['penetration']['surface_points_confirmed_inside_female'],round(k['penetration']['estimated_penetration_volume_mm3'],6),k['penetration']['signed_surface_penetration_depth_mm']['max'],k['penetration']['inward_normal_ray_exit_depth_mm']['max']) for k in t['keys']])

if __name__=='__main__': main()
