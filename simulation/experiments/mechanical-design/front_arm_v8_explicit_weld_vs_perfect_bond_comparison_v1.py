#!/usr/bin/env python3
"""Compare V8 explicit C-weld solid model against the perfect-bond baseline."""
from __future__ import annotations
import csv,json
from pathlib import Path
ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
PERFECT=ROOT/'simulation/results/front_arm_v8_rhs_shell_fea_screen_v1_mesh1p4_wall0p9.json'
WELDED=ROOT/'simulation/results/front_arm_v8_rhs_explicit_weld_fea_screen_v1_leg3.json'
OUT=ROOT/'simulation/results/front_arm_v8_explicit_weld_vs_perfect_bond_comparison_v1.json'
CSV=ROOT/'simulation/results/front_arm_v8_explicit_weld_vs_perfect_bond_comparison_v1.csv'

def load(path):
    d=json.loads(path.read_text(encoding='utf-8'))
    if len(d.get('load_case_results',[]))!=2:
        raise ValueError(f'Expected two load distributions in {path}')
    for case in d['load_case_results']:
        if case['relative_residual']>=2e-7 or case['force_balance_error_percent']>=1e-5:
            raise ValueError(f'Numerical solve or force balance not accepted in {path}')
    return d

perfect=load(PERFECT); welded=load(WELDED)
if int(welded.get('mesh',{}).get('weld_elements',0)) <= 0:
    raise ValueError('Explicit-weld report must contain positive weld element count')
if len(welded.get('stress_results',[])) == 0 or not any(x.get('part')=='fillet_weld_solid' for x in welded['stress_results']):
    raise ValueError('Explicit-weld report must contain weld-solid stress rows')
if any(x.get('allowable_proxy_MPa') is not None for x in welded['stress_results'] if x.get('part')=='fillet_weld_solid'):
    raise ValueError('Weld-metal rows must not inherit a base-metal allowable proxy')
rows=[]; summary_rows=[]
perfect_cases={x['distribution']:x for x in perfect['load_case_results']}
welded_cases={x['distribution']:x for x in welded['load_case_results']}
for distribution,wc in welded_cases.items():
    pc=perfect_cases[distribution]
    compliance_ratio=wc['maximum_displacement_mm']/pc['maximum_displacement_mm']
    summary_rows.append({
      'distribution':distribution,
      'load_N':wc['load_N'],
      'perfect_bond_max_displacement_mm':pc['maximum_displacement_mm'],
      'explicit_C_weld_max_displacement_mm':wc['maximum_displacement_mm'],
      'compliance_ratio_explicit_over_perfect':compliance_ratio,
      'compliance_increase_percent':100.0*(compliance_ratio-1.0),
    })
    pmap={(x['part'],x['region']):x for x in pc['stress_summary']}
    wmap={(x['part'],x['region']):x for x in wc['stress_summary']}
    for part in ('RHS_host','V8_saddle','fillet_weld_solid'):
      key=(part,'all')
      ps=pmap.get(key); ws=wmap.get(key)
      for metric in ('von_mises_p95_MPa','von_mises_p99_MPa','von_mises_max_gauss_MPa'):
        pv=None if ps is None else ps[metric]
        wv=None if ws is None else ws[metric]
        rows.append({
          'distribution':distribution,'part':part,'metric':metric,
          'perfect_bond_value_MPa':pv,'explicit_C_weld_value_MPa':wv,
          'change_percent':None if pv is None or wv is None or pv==0 else 100.0*(wv/pv-1.0),
          'explicit_weld_hotspot_xyz_mm':None if ws is None else ws['von_mises_max_element_centroid_xyz_mm'],
          'note':'Weld-solid stress has no allowable assigned; base-metal proxy comparisons are screening indicators only.'
        })

report={
 'schema_version':'1.0','study':'front_arm_v8_explicit_weld_vs_perfect_bond_comparison_v1',
 'status':'matched_load_compliance_and_stress_distribution_comparison_no_structural_pass',
 'perfect_bond_report':str(PERFECT),'explicit_weld_report':str(WELDED),
 'comparison_basis':{
  'global_max_element_edge_mm':1.4,
  'RHS_wall_max_element_edge_mm':0.9,
  'same_historical_loads_and_distributions':True,
  'same_proximal_fixed_section_and_free_distal_end':True,
  'same_M5_4x4mm_surface_traction_surrogate':True,
  'connection_change':'Perfect shared-node tie replaced by six explicit triangular C-weld solids; direct host/saddle tie and roof bearing/contact are removed.'
 },
 'weld_assumptions':welded['weld_geometry'],
 'compliance_summary':summary_rows,
 'stress_comparison':rows,
 'interpretation':[
  'The explicit-weld model isolates the influence of the assumed three-sided C-weld path under the same nominal load and support conditions as the perfect-bond baseline.',
  'The explicit weld metal uses the parent steel elastic E and nu only; no certified weld-metal strength, HAZ or residual stress is represented.',
  'The highest weld-solid von Mises value is a local linear-elastic screen near a bead toe/termination and requires targeted mesh convergence; it is not a weld-code demand/capacity check.',
  'The perfect-bond model is an ideal stiffness upper bound. The explicit C-weld model is still idealized because the bead-parent fusion is perfect and contact is omitted.'
 ],
 'decision':'Use for joint-stiffness and hotspot comparison only. No weld-size pass/fail, fabrication release, vehicle lifting or loaded telescopic operation.'
}
OUT.write_text(json.dumps(report,indent=2),encoding='utf-8')
with CSV.open('w',newline='',encoding='utf-8') as f:
    writer=csv.DictWriter(f,fieldnames=list(rows[0].keys()));writer.writeheader();writer.writerows(rows)
print('STATUS',report['status'])
for x in summary_rows:
 print('COMPLIANCE',x['distribution'],'ratio',round(x['compliance_ratio_explicit_over_perfect'],4),'increase_pct',round(x['compliance_increase_percent'],2))
print('COMPARISON_ROWS',len(rows))
print('REPORT',OUT)
print('CSV',CSV)
