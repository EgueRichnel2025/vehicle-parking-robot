#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare M5 sleeve bore diameters against assembly-clearance sensitivities."""
from __future__ import annotations
import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SECTION=ROOT/'cad/reports/robot/compact_v2_root_beam_section_evidence_audit_v1.json'
OUT=ROOT/'simulation/results'
REPORT=OUT/'compact_v2_distal_reeving_m5_sleeve_bore_clearance_v1.json'
CSV=OUT/'compact_v2_distal_reeving_m5_sleeve_bore_clearance_v1.csv'
ODS=(7.0,8.0,9.0);IDS=(5.5,5.7,5.8,6.0,6.2);M5=5.0;TOLS=(0.05,0.1,0.2,0.3)
LOADS=(1000.0,3000.0,5000.0)
def main():
 sec=json.loads(SECTION.read_text(encoding='utf-8'));web=sec['representative_section_summary']['side_wall_thickness_mm_min_max'][1]
 half=(54.0-2*web)/2;rows=[]
 for od in ODS:
  side=half-15.0-od/2
  for id_ in IDS:
   if id_>=od:continue
   area=math.pi/4*(od*od-id_*id_)
   for tol in TOLS:
    bore=(id_-M5-2*tol)/2
    worst_side=side-(0.1+tol+tol+tol/2)
    rows.append({'outer_diameter_mm':od,'inner_diameter_mm':id_,'radial_wall_mm':(od-id_)/2,
      'annular_area_mm2':area,'nominal_side_web_clearance_mm':side,
      'tolerance_band_per_feature_mm':tol,'worst_case_sleeve_to_m5_radial_clearance_mm':bore,
      'worst_case_side_web_radial_clearance_mm':worst_side,
      'assembly_fit_no_interference':bore>=0 and worst_side>=0,
      'fit_with_0p1mm_radial_bore_margin':bore>=0.1 and worst_side>=0,
      'compression_stress_by_load_mpa':{str(load):load/area for load in LOADS}})
 selected=[r for r in rows if r['outer_diameter_mm']==8.0]
 summary={'od8_id_comparison':[{'ID_mm':i,'radial_wall_mm':(8-i)/2,'annular_area_mm2':math.pi/4*(64-i*i),
    'stress_at_5kn_mpa':5000/(math.pi/4*(64-i*i)),
    'worst_bore_clearance_at_0p2mm_each_mm':(i-M5-0.4)/2} for i in IDS if i<8],
  'od8_fit_status_by_tolerance':{str(t):{str(r['inner_diameter_mm']):r['fit_with_0p1mm_radial_bore_margin'] for r in selected if r['tolerance_band_per_feature_mm']==t} for t in TOLS},
  'preferred_bore_candidate_for_next_geometry_iteration_mm':5.8}
 result={'schema_version':'1.0','study':'compact_v2_distal_reeving_m5_sleeve_bore_clearance_v1',
  'status':'M5_SLEEVE_BORE_DIAMETER_AND_CLEARANCE_TRADE_SCREEN_ONLY',
  'source_section_audit':str(SECTION.relative_to(ROOT)),
  'model':{'bore_radial_clearance':'(minimum sleeve ID − maximum M5 shank OD)/2',
   'side_web_clearance':'uses worst proxy half-cavity width and combined symmetric width/web/row/OD tolerance bands.',
   'annular_compression_area':'π/4 × (OD² − ID²).',
   'tolerance_bands':'Illustrative equal per-feature sensitivity values, not manufacturing process capabilities.'},
  'sweeps':{'OD_mm':list(ODS),'ID_mm':list(IDS),'per_feature_tolerance_mm':list(TOLS),'compression_load_per_sleeve_n':list(LOADS)},
  'summary':summary,'rows':rows,'case_count':len(rows),
  'authorizations':{'bore_diameter_selected_for_manufacture':False,'sleeve_material_selected':False,
   'manufacturing_tolerances_selected':False,'physical_m5_shank_verified':False,'structural_release':False,
   'manufacturing_release_authorized':False},
  'limitations':['The M5 shank is represented by a nominal 5mm envelope; actual fastener tolerances are not selected.',
   'The inner side-web geometry is from the Blender proxy, not a physical section measurement.',
   'A larger bore reduces annular compression area; compressive capacity is not verified.',
   'The suggested 5.8mm bore is only a candidate for a next CAD variant and is not a final fit selection.'],
  'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))}}
 OUT.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 flat=[]
 for r in rows:
  for load,stress in r['compression_stress_by_load_mpa'].items():flat.append({k:v for k,v in r.items() if k!='compression_stress_by_load_mpa'}|{'compression_load_per_sleeve_n':float(load),'nominal_compression_stress_mpa':stress})
 fields=list(flat[0])
 with CSV.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(flat)
 print(json.dumps({'status':result['status'],'case_count':len(rows),'od8_id_comparison':summary['od8_id_comparison'],
  'fit_status':summary['od8_fit_status_by_tolerance'],'outputs':result['outputs']},indent=2))
if __name__=='__main__':main()
