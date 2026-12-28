#!/usr/bin/env python3
"""Independent VTK surface/closure audit for the four D2/P0 Mecanum interfaces."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import vtk

ROOT = Path(__file__).resolve().parents[3]
MANIFEST = Path('/tmp/mecanum-occt-140/manifest.json')
FRAMES = ROOT / 'simulation/results/compact_v2_mecanum_surface_contact_frame_metadata_v1.json'
OUTPUT = ROOT / 'simulation/results/compact_v2_mecanum_independent_surface_contact_v1.json'
STATE = 'D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO'
TOL = 1e-5


def read_stl(path: str):
    reader = vtk.vtkSTLReader(); reader.SetFileName(path); reader.Update()
    poly = vtk.vtkPolyData(); poly.DeepCopy(reader.GetOutput())
    if poly.GetNumberOfCells() == 0: raise RuntimeError(f'Empty STL: {path}')
    return poly


def edge_counts(poly):
    def count(boundary, nonmanifold):
        f=vtk.vtkFeatureEdges(); f.SetInputData(poly)
        f.BoundaryEdgesOn() if boundary else f.BoundaryEdgesOff()
        f.NonManifoldEdgesOn() if nonmanifold else f.NonManifoldEdgesOff()
        f.FeatureEdgesOff(); f.ManifoldEdgesOff(); f.Update()
        return f.GetOutput().GetNumberOfCells()
    return count(True,False), count(False,True)


def clean_triangles(source, cell_ids):
    pts=vtk.vtkPoints(); polys=vtk.vtkCellArray()
    for cid in cell_ids:
        cell=source.GetCell(cid); ids=[]
        for j in range(3): ids.append(pts.InsertNextPoint(source.GetPoint(cell.GetPointId(j))))
        polys.InsertNextCell(3,ids)
    raw=vtk.vtkPolyData(); raw.SetPoints(pts); raw.SetPolys(polys)
    clean=vtk.vtkCleanPolyData(); clean.SetInputData(raw); clean.Update()
    result=vtk.vtkPolyData(); result.DeepCopy(clean.GetOutput())
    return result


def transform_world_mm_to_local(points, matrix_world):
    m=np.array(matrix_world,dtype=float)
    # Blender matrix translations are metres; STL vertices are millimetres.
    m[:3,3] *= 1000.0
    inv=np.linalg.inv(m)
    h=np.column_stack([points,np.ones(len(points))])
    return (h @ inv.T)[:,:3]


def main():
    manifest=json.loads(MANIFEST.read_text()); frames=json.loads(FRAMES.read_text())['templates']
    template_by_index={x['template_index']:x for x in manifest['templates']}
    summaries=[]
    for frame in frames:
        ti=frame['template_index']; templ=template_by_index[ti]
        state=next(x for x in templ['dimension_states'] if x['dimension_state_id']==STATE)
        male=read_stl(state['male_stl']); female=read_stl(state['female_base_stl'])
        sites=frame['sites']; centres=np.array([[s['key_centre_x_mm'],s['key_centre_z_mm']] for s in sites])
        cell_centroids=[]
        for cid in range(male.GetNumberOfCells()):
            c=male.GetCell(cid); p=np.array([male.GetPoint(c.GetPointId(j)) for j in range(3)])
            cell_centroids.append(p.mean(axis=0))
        local=transform_world_mm_to_local(np.array(cell_centroids),frame['matrix_world'])
        assigned=[[] for _ in sites]; nearest=[]
        for cid,point in enumerate(local):
            d=np.linalg.norm(centres-point[[0,2]],axis=1); k=int(d.argmin())
            assigned[k].append(cid); nearest.append(float(d[k]))
        male_keys=[]
        all_sample_points=[]; all_sample_key_ids=[]
        for i,cids in enumerate(assigned):
            key=clean_triangles(male,cids); boundary,nonmanifold=edge_counts(key)
            mp=vtk.vtkMassProperties(); mp.SetInputData(key); mp.Update()
            samples=[]
            for cid in cids:
                c=male.GetCell(cid); p=[np.array(male.GetPoint(c.GetPointId(j))) for j in range(3)]
                samples.extend(p+[sum(p)/3.0])
            samples=np.asarray(samples); all_sample_points.extend(samples); all_sample_key_ids.extend([i+1]*len(samples))
            male_keys.append({'key_site':i+1,'triangles':len(cids),'vertices_after_weld':key.GetNumberOfPoints(),'boundary_edges':boundary,'nonmanifold_edges':nonmanifold,'closed_two_manifold':boundary==0 and nonmanifold==0,'surface_volume_mm3':float(mp.GetVolume())})
        f_boundary,f_nonmanifold=edge_counts(female)
        fmp=vtk.vtkMassProperties(); fmp.SetInputData(female); fmp.Update()
        # Enclosure is evaluated independently of Boolean operations. Distances are
        # unsigned magnitudes; VTK's signed orientation is intentionally not trusted.
        enclosed=vtk.vtkSelectEnclosedPoints(); enclosed.SetSurfaceData(female); enclosed.SetTolerance(1e-8); enclosed.Initialize(female)
        implicit=vtk.vtkImplicitPolyDataDistance(); implicit.SetInput(female)
        by_key=[]
        for i in range(9):
            indices=[j for j,k in enumerate(all_sample_key_ids) if k==i+1]
            pts=np.asarray([all_sample_points[j] for j in indices])
            inside=[]; distances=[]
            for p in pts:
                inside.append(bool(enclosed.IsInsideSurface(float(p[0]),float(p[1]),float(p[2]))))
                distances.append(abs(float(implicit.EvaluateFunction(p))))
            inside_d=[d for d,flag in zip(distances,inside) if flag]
            by_key.append({'key_site':i+1,'sample_points_vertices_plus_face_centroids':len(pts),'enclosed_sample_count':sum(inside),'enclosed_min_unsigned_distance_mm':min(inside_d) if inside_d else None,'enclosed_max_unsigned_distance_mm':max(inside_d) if inside_d else None,'near_surface_samples_le_0_01mm':sum(d<=0.01 for d in distances),'minimum_unsigned_surface_distance_mm':min(distances)})
        enclosed.Complete()
        summaries.append({'template_index':ti,'representative_interface':frame['key'],'male_stl_facets_read':male.GetNumberOfCells(),'male_manifest_facets':state['male_triangle_count'],'female_stl_facets_read':female.GetNumberOfCells(),'female_manifest_facets':state['female_triangle_count'],'local_frame_reconstruction':'inverse of Blender matrix_world; STL mm converted to local mm','nearest_site_assignment_max_error_mm':max(nearest),'male_key_components':male_keys,'male_key_count':len(male_keys),'male_keys_all_closed_two_manifold':all(x['closed_two_manifold'] for x in male_keys),'male_key_volume_sum_mm3':sum(x['surface_volume_mm3'] for x in male_keys),'female_boundary_edges':f_boundary,'female_nonmanifold_edges':f_nonmanifold,'female_closed_two_manifold':f_boundary==0 and f_nonmanifold==0,'female_surface_volume_mm3':float(fmp.GetVolume()),'contact_samples_by_key':by_key,'interpretation':'Unsigned nearest-surface and enclosed-sample evidence only. Surface samples alone do not prove volumetric penetration; coplanar points can be classified inconsistently by point-in-solid tolerances.'})
    report={'audit':'compact_v2_mecanum_independent_surface_contact_v1','status':'GEOMETRY_PARTITION_AND_SURFACE_SAMPLING_COMPLETE_INTERPRETATION_LIMITED','kernel':'VTK 9.5.2 (independent of OCCT Boolean and Manifold)','source_scene_unchanged':True,'dimension_state':STATE,'pose_state':'P0_NOMINAL','tolerance_mm':TOL,'templates':summaries,'counts':{'templates':len(summaries),'male_keys_expected':36,'male_keys_closed':sum(sum(1 for k in x['male_key_components'] if k['closed_two_manifold']) for x in summaries),'female_shells_closed':sum(x['female_closed_two_manifold'] for x in summaries),'key_site_sample_groups_with_surface_contact':sum(sum(1 for k in x['contact_samples_by_key'] if k['near_surface_samples_le_0_01mm']>0) for x in summaries),'near_surface_sample_points_le_0_01mm':sum(sum(k['near_surface_samples_le_0_01mm'] for k in x['contact_samples_by_key']) for x in summaries)}}
    OUTPUT.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report['counts'],indent=2))
    for x in summaries: print(x['template_index'],x['representative_interface'],'triangles/key',[k['triangles'] for k in x['male_key_components']],'closed',x['male_keys_all_closed_two_manifold'],'vol',round(x['male_key_volume_sum_mm3'],6),'female_closed',x['female_closed_two_manifold'],'inside',[k['enclosed_sample_count'] for k in x['contact_samples_by_key']])

if __name__=='__main__': main()
