#!/usr/bin/env python3
"""Compare the 2.25 and 1.75 mm V8 solid-FE screening meshes."""
import json,csv
from pathlib import Path
ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
COARSE=ROOT/'simulation/results/front_arm_v8_rhs_shell_fea_screen_v1.json'
FINE=ROOT/'simulation/results/front_arm_v8_rhs_shell_fea_screen_v1_mesh1p75.json'
OUT=ROOT/'simulation/results/front_arm_v8_rhs_shell_fea_mesh_convergence_v1.json'
CSV=ROOT/'simulation/results/front_arm_v8_rhs_shell_fea_mesh_convergence_v1.csv'
a=json.loads(COARSE.read_text());b=json.loads(FINE.read_text())
rows=[]
for ca in a['load_case_results']:
 cb=next(x for x in b['load_case_results'] if x['distribution']==ca['distribution'])
 disp_pct=100*(cb['maximum_displacement_mm']/ca['maximum_displacement_mm']-1)
 rows.append({'distribution':ca['distribution'],'part':'all','region':'global','metric':'maximum_displacement_mm',
              'coarse_value':ca['maximum_displacement_mm'],'fine_value':cb['maximum_displacement_mm'],
              'change_percent':disp_pct})
 for sa in ca['stress_summary']:
  sb=next(x for x in cb['stress_summary'] if x['part']==sa['part'] and x['region']==sa['region'])
  for metric in ['von_mises_p95_MPa','von_mises_p99_MPa','von_mises_max_gauss_MPa']:
   rows.append({'distribution':ca['distribution'],'part':sa['part'],'region':sa['region'],'metric':metric,
                'coarse_value':sa[metric],'fine_value':sb[metric],
                'change_percent':100*(sb[metric]/sa[metric]-1)})
peak_changes=[abs(r['change_percent']) for r in rows if r['metric']=='von_mises_max_gauss_MPa']
percentile_changes=[abs(r['change_percent']) for r in rows if r['metric'] in ('von_mises_p95_MPa','von_mises_p99_MPa')]
disp_changes=[abs(r['change_percent']) for r in rows if r['metric']=='maximum_displacement_mm']
report={
 'schema_version':'1.0','study':'front_arm_v8_rhs_shell_fea_mesh_convergence_v1',
 'status':'GLOBAL_DISPLACEMENT_STABLE_LOCAL_STRESS_NOT_CONVERGED',
 'meshes':[
  {'file':str(COARSE),'max_edge_mm':a['mesh']['max_element_edge_mm'],'wall_elements_through_thickness':a['mesh']['minimum_RHS_wall_through_thickness_elements'],'elements':a['mesh']['active_elements'],'nodes':a['mesh']['nodes'],'dofs':a['mesh']['degrees_of_freedom']},
  {'file':str(FINE),'max_edge_mm':b['mesh']['max_element_edge_mm'],'wall_elements_through_thickness':b['mesh']['minimum_RHS_wall_through_thickness_elements'],'elements':b['mesh']['active_elements'],'nodes':b['mesh']['nodes'],'dofs':b['mesh']['degrees_of_freedom']},
 ],
 'comparison_summary':{
  'maximum_absolute_displacement_change_percent':max(disp_changes),
  'maximum_absolute_stress_percentile_change_percent':max(percentile_changes),
  'maximum_absolute_peak_stress_change_percent':max(peak_changes),
  'global_displacement_within_2_percent':max(disp_changes)<2.0,
  'local_stress_percentiles_within_5_percent':max(percentile_changes)<5.0,
  'local_peak_stresses_within_5_percent':max(peak_changes)<5.0,
 },
 'rows':rows,
 'interpretation':[
  'The maximum displacement changes by about 1% between the two meshes, indicating reasonably stable global stiffness for this idealized boundary/load model.',
  'The stress percentiles and local peak stresses change materially between meshes (roughly 7–15% for percentiles and 12–14% for maxima). The local stress field is not mesh converged.',
  'The maximum V8-saddle stress is located at the 4 x 4 mm traction patch on the outer saddle leg; the maximum host stress lies near the proximal end of the saddle at its abrupt termination. Both locations are sensitive to the simplified load patch and perfect-bond edge.',
  'The current 1.75 mm mesh has three elements through the nominal 4.5 mm wall. A finer, locally refined mesh and a realistic weld/bolt load-transfer model are needed before using peak stresses for design.'
 ],
 'decision':'Use only for qualitative hotspot identification; do not size the weld or release the joint.'
}
OUT.write_text(json.dumps(report,indent=2),encoding='utf-8')
with CSV.open('w',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0].keys()));w.writeheader();w.writerows(rows)
print('STATUS',report['status'])
print('MAX_DISPLACEMENT_CHANGE_PCT',round(max(disp_changes),2))
print('MAX_STRESS_PERCENTILE_CHANGE_PCT',round(max(percentile_changes),2))
print('MAX_PEAK_STRESS_CHANGE_PCT',round(max(peak_changes),2))
print('FINE_MESH_FINE_THROUGH_WALL',b['mesh']['minimum_RHS_wall_through_thickness_elements'])
print('REPORT',OUT)
