#!/usr/bin/env python3
"""VTK surface-overlap sweep against temporary D2/P0 female relief-depth variants."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import vtk
ROOT=Path(__file__).resolve().parents[3]
MANIFEST=Path('/tmp/mecanum-occt-140/manifest.json')
SWEEP_REPORT=ROOT/'simulation/results/compact_v2_mecanum_relief_depth_sweep_v1.json'
SWEEP_DIR=Path('/tmp/mecanum-relief-depth-sweep-v1')
OUTPUT=ROOT/'simulation/results/compact_v2_mecanum_relief_depth_vtk_sweep_v1.json'
D1='D1_SIDE_CLEARANCE_005_AXIAL_ZERO'
D2='D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO'
SUBDIVISIONS=16
THRESHOLDS_MM=(0.0001,0.00025)

def read_stl(path):
 r=vtk.vtkSTLReader();r.SetFileName(str(path));r.Update();p=vtk.vtkPolyData();p.DeepCopy(r.GetOutput())
 if p.GetNumberOfCells()==0:raise RuntimeError(f'Empty STL: {path}')
 return p

def clean_key(source,ids):
 pts=vtk.vtkPoints();cells=vtk.vtkCellArray()
 for cid in ids:
  c=source.GetCell(cid);inds=[pts.InsertNextPoint(source.GetPoint(c.GetPointId(j))) for j in range(3)];cells.InsertNextCell(3,inds)
 p=vtk.vtkPolyData();p.SetPoints(pts);p.SetPolys(cells);f=vtk.vtkCleanPolyData();f.SetInputData(p);f.Update();o=vtk.vtkPolyData();o.DeepCopy(f.GetOutput());return o

def world_to_local(points,matrix):
 m=np.array(matrix,float);m[:3,3]*=1000;h=np.c_[points,np.ones(len(points))];return(h@np.linalg.inv(m).T)[:,:3]

def key_groups(male,frame):
 centres=np.array([[s['key_centre_x_mm'],s['key_centre_z_mm']] for s in frame['sites']]);centroids=[]
 for cid in range(male.GetNumberOfCells()):
  c=male.GetCell(cid);centroids.append(np.mean([male.GetPoint(c.GetPointId(j)) for j in range(3)],axis=0))
 local=world_to_local(np.array(centroids),frame['matrix_world']);groups=[[] for _ in frame['sites']];errors=[]
 for cid,p in enumerate(local):
  d=np.linalg.norm(centres-p[[0,2]],axis=1);i=int(d.argmin());groups[i].append(cid);errors.append(float(d[i]))
 if any(len(g)!=84 for g in groups):raise RuntimeError(f'Expected 84 triangles/key; got {[len(g) for g in groups]}')
 return groups,max(errors)

def samples(poly,n):
 spt=(n-1)*(n-2)//2
 for cid in range(poly.GetNumberOfCells()):
  c=poly.GetCell(cid);v=np.array([poly.GetPoint(c.GetPointId(j)) for j in range(3)],float);area=.5*float(np.linalg.norm(np.cross(v[1]-v[0],v[2]-v[0])))
  for i in range(1,n):
   for j in range(1,n-i):
    k=n-i-j
    if k>0:yield (i*v[0]+j*v[1]+k*v[2])/n,area,spt

def audit_key(key,female,frame,site,threshold):
 nf=vtk.vtkPolyDataNormals();nf.SetInputData(key);nf.ConsistencyOn();nf.AutoOrientNormalsOn();nf.SplittingOff();nf.ComputeCellNormalsOn();nf.ComputePointNormalsOff();nf.Update();male=nf.GetOutput()
 inside=vtk.vtkSelectEnclosedPoints();inside.SetSurfaceData(female);inside.SetTolerance(1e-8);inside.Initialize(female)
 implicit=vtk.vtkImplicitPolyDataDistance();implicit.SetInput(female)
 sign=1 if frame['key'][2]=='LEFT' else -1;iy=float(frame['interface_y_mm'])
 count=0;area_est=volume_est=0;qs=[];depths=[];spt=(SUBDIVISIONS-1)*(SUBDIVISIONS-2)//2
 for p,a,per_tri in samples(male,SUBDIVISIONS):
  d=float(implicit.EvaluateFunction(p))
  if d>=-threshold or not inside.IsInsideSurface(float(p[0]),float(p[1]),float(p[2])):continue
  count+=1;depth=abs(d);depths.append(depth);local=world_to_local(np.array([p]),frame['matrix_world'])[0];qs.append(sign*(local[1]-iy))
  area_est+=a/per_tri;volume_est+=a*depth/per_tri
 inside.Complete()
 return {'inside_samples':count,'estimated_overlap_area_mm2':area_est,'estimated_overlap_volume_mm3':volume_est,'male_surface_q_mm_min_median_max':np.percentile(qs,[0,50,100]).tolist() if qs else None,'penetration_depth_um_min_median_max':(np.percentile(depths,[0,50,100])*1000).tolist() if depths else None}

def main():
 manifest=json.loads(MANIFEST.read_text());sweep=json.loads(SWEEP_REPORT.read_text())
 if not sweep['source_scene_unchanged'] or not sweep['counts']['all_variants_closed_manifold']:raise RuntimeError('Blender relief-depth sweep failed source/topology gates')
 frames=json.loads((ROOT/'simulation/results/compact_v2_mecanum_surface_contact_frame_metadata_v1.json').read_text())['templates']
 depths=sweep['depth_sweep_mm'];reports=[]
 for frame in frames:
  ti=frame['template_index'];mt=manifest['templates'][ti-1]
  d1state=next(x for x in mt['dimension_states'] if x['dimension_state_id']==D1)
  state=next(x for x in mt['dimension_states'] if x['dimension_state_id']==D2)
  d1male=read_stl(d1state['male_stl']);d1female=read_stl(d1state['female_base_stl'])
  d1groups,d1assignment_error=key_groups(d1male,frame)
  male=read_stl(state['male_stl']);groups,assignment_error=key_groups(male,frame);key_reports=[]
  variant_report=sweep['templates'][ti-1]['relief_depth_variants']
  for ki,cells in enumerate(groups):
   key=clean_key(male,cells);site=frame['sites'][ki]
   d1key=clean_key(d1male,d1groups[ki])
   row={'key_site':int(site['site_index']),'D1_positive_clearance':{str(th):audit_key(d1key,d1female,frame,site,th) for th in THRESHOLDS_MM},'baseline':{str(th):audit_key(key,read_stl(state['female_base_stl']),frame,site,th) for th in THRESHOLDS_MM},'depth_variants':{}}
   for variant in variant_report:
    depth=float(variant['relief_fill_transition_depth_mm']);female=read_stl(variant['female_stl'])
    row['depth_variants'][str(depth)]={str(th):audit_key(key,female,frame,site,th) for th in THRESHOLDS_MM}
   key_reports.append(row)
  reports.append({'template_index':ti,'representative_interface':frame['key'],'D1_male_stl_sha256':d1state['male_sha256'],'D1_female_stl_sha256':d1state['female_base_sha256'],'D1_max_site_assignment_error_mm':d1assignment_error,'male_stl_sha256':state['male_sha256'],'max_site_assignment_error_mm':assignment_error,'keys':key_reports})
  print('TEMPLATE',ti,'processed D1 + D2 across 9 keys and',len(depths),'relief depths',flush=True)
 totals={}
 for label in ['D1_positive_clearance','baseline']+[str(float(d)) for d in depths]:
  totals[label]={}
  for th in THRESHOLDS_MM:
   results=[]
   for t in reports:
    for k in t['keys']:
     if label=='D1_positive_clearance':x=k[label][str(th)]
     elif label=='baseline':x=k['baseline'][str(th)]
     else:x=k['depth_variants'][label][str(th)]
     results.append(x)
   totals[label][str(th)]={'keys':len(results),'keys_with_inside_samples':sum(x['inside_samples']>0 for x in results),'inside_samples':sum(x['inside_samples'] for x in results),'estimated_overlap_area_mm2':sum(x['estimated_overlap_area_mm2'] for x in results),'estimated_overlap_volume_mm3':sum(x['estimated_overlap_volume_mm3'] for x in results)}
 report={'audit':'compact_v2_mecanum_relief_depth_vtk_sweep_v1','status':'D1_D2_ROOT_RELIEF_DEPTH_SENSITIVITY_MEASURED','kernel':'VTK 9.5.2','units':'mm','sampling':{'barycentric_subdivisions':SUBDIVISIONS,'triangles_per_key':84,'interior_samples_per_triangle':(SUBDIVISIONS-1)*(SUBDIVISIONS-2)//2,'samples_per_key':84*(SUBDIVISIONS-1)*(SUBDIVISIONS-2)//2,'signed_distance_thresholds_mm':list(THRESHOLDS_MM),'inside_confirmation':'vtkSelectEnclosedPoints independently confirms every accepted sample.'},'source_scene_unchanged':sweep['source_scene_unchanged'],'source_scene_sha256':sweep['source_scene_sha256_after'],'D1_dimension_state':D1,'D2_dimension_state':D2,'pose_state':'P0_NOMINAL','depth_sweep_mm':depths,'geometry_stack':sweep['D2_stack'],'summary_by_relief_depth':totals,'templates':reports,'interpretation':{'D1_vs_D2':'D1 preserves 0.05 mm radial/tangential clearance per side; D2 reduces this clearance to zero. Both use the same 1.10 mm axial projection stack in this comparison.','metric':'A relief-fill transition depth is the q value at which the female undersize annular fill begins; increasing it retains the original 5.3 x 3.3 mm mortise width longer before the slot transitions to the D2 5.15 x 3.15 mm size. It does not alter the 1.10 mm main mortise floor depth.','caution':'This is a numerical sensitivity sweep on temporary polygon meshes and triangulated STL surfaces, not a validated design dimension, manufacturing tolerance or structural release.'}}
 OUTPUT.write_text(json.dumps(report,indent=2)+'\n')
 print('RELIEF_DEPTH_TOTALS',json.dumps(totals,indent=2))

if __name__=='__main__':main()
