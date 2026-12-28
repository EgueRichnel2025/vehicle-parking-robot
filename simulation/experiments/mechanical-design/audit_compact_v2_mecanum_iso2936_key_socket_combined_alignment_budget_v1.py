#!/usr/bin/env python3
"""Derive a conservative combined angular/translation budget from the ISO key-socket screen."""
from __future__ import annotations
import csv,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
INPUT=ROOT/'simulation/results/compact_v2_mecanum_iso2936_key_hex_socket_alignment_v1.json'
OUT=ROOT/'simulation/results/compact_v2_mecanum_iso2936_key_socket_combined_alignment_budget_v1.json'
CSV=ROOT/'simulation/results/compact_v2_mecanum_iso2936_key_socket_combined_alignment_budget_v1.csv'

def sha(path:Path):
 h=hashlib.sha256();h.update(path.read_bytes());return h.hexdigest()

def main():
 source=json.loads(INPUT.read_text(encoding='utf-8'))
 rows=[]
 for row in source['sweep']['rows']:
  clearance=float(row['remaining_flat_clearance_mm'])
  fits=bool(row['fits_without_interference'])
  # A translation vector whose magnitude is no greater than the minimum
  # remaining face clearance is guaranteed to satisfy all six face half-spaces.
  safe_offset=max(0.0,clearance) if fits else 0.0
  rows.append({'absolute_angular_misalignment_deg':float(row['absolute_misalignment_deg']),'worst_socket_face_normal_deg':float(row['worst_socket_face_normal_deg']),'key_support_radius_mm':float(row['key_support_radius_mm']),'socket_minimum_apothem_mm':float(row['socket_minimum_apothem_mm']),'remaining_minimum_face_clearance_mm':clearance,'centred_section_fits':fits,'conservative_all_direction_radial_offset_allowance_mm':safe_offset,'combined_offset_budget_status':'FEASIBLE_SCREEN_ONLY' if fits else 'CENTRED_PROFILE_ALREADY_INTERFERES'})
 limit=source['worst_case_clearance']['maximum_angular_misalignment_deg_before_geometric_interference']
 at0=next(x for x in rows if abs(x['absolute_angular_misalignment_deg'])<1e-12)
 at025=next(x for x in rows if abs(x['absolute_angular_misalignment_deg']-0.25)<1e-12)
 at05=next(x for x in rows if abs(x['absolute_angular_misalignment_deg']-0.50)<1e-12)
 at075=next(x for x in rows if abs(x['absolute_angular_misalignment_deg']-0.75)<1e-12)
 report={'audit':'compact_v2_mecanum_iso2936_key_socket_combined_alignment_budget_v1','status':'PARAMETRIC_COMBINED_ANGULAR_TRANSLATION_BUDGET_COMPLETE','date':'2026-12-28','input_report':str(INPUT.relative_to(ROOT)),'input_report_sha256':sha(INPUT),'profile_assumption':source['profile_model'],'dimensional_basis':{'key_AF_max_mm':source['key_limits']['maximum_AF_mm'],'key_across_corners_max_mm':source['key_limits']['maximum_across_corners_mm'],'socket_AF_min_mm':source['socket_limits']['minimum_AF_mm'],'socket_apothem_min_mm':source['socket_limits']['minimum_AF_mm']/2.0},'budget_method':{'condition':'For each of six socket face normals n_j, the translated key must satisfy d dot n_j + h_j(delta) <= socket_apothem_min.','conservative_translation_bound':'|d| <= min_j(socket_apothem_min - h_j(delta)); this inscribed circular bound guarantees the six face inequalities for any in-plane translation direction.','note':'This is a sufficient all-direction centring bound for the constructed polygon, not the exact largest translation region and not a manufacturing tolerance.'},'critical_values':{'maximum_geometric_angular_misalignment_deg':limit,'zero_angle_radial_offset_allowance_mm':at0['conservative_all_direction_radial_offset_allowance_mm'],'0p25deg_radial_offset_allowance_mm':at025['conservative_all_direction_radial_offset_allowance_mm'],'0p50deg_radial_offset_allowance_mm':at05['conservative_all_direction_radial_offset_allowance_mm'],'0p75deg_centred_fit':at075['centred_section_fits'],'0p75deg_centred_interference_mm':-at075['remaining_minimum_face_clearance_mm']},'sweep':{'rows':rows,'row_count':len(rows),'angle_step_deg':source['sweep']['step_deg'],'minimum_angle_deg':rows[0]['absolute_angular_misalignment_deg'],'maximum_angle_deg':rows[-1]['absolute_angular_misalignment_deg']},'decisions':{'combined_tolerance_screened':True,'key_socket_fit_accepted':False,'tool_access_accepted':False,'tool_product_selected':False,'manufacturing_release':False,'loaded_operation':False},'limitations':['The method derives a sufficient circular translation bound from minimum face clearance; it is conservative and does not compute the full anisotropic hexagonal translation polygon.','The key profile remains a 12-vertex envelope constrained by AFmax and across-corners max, not a supplier corner radius/chamfer drawing.','Socket entry chamfer, corner relief, burrs, coatings, wear, contamination, elastic deformation and insertion force are absent.','Angular/translation limits are not independent; values are coupled by the remaining face clearance.','No actual key manufacturer drawing, screw manufacturer drawing, physical insertion trial or operator assembly test is available.','The geometric screen does not approve a tolerance, tool choice, manufacturing or loaded operation.']}
 OUT.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
 with CSV.open('w',newline='',encoding='utf-8') as f:
  writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 print(json.dumps({'status':report['status'],'max_angle_deg':limit,'offset_at_0_mm':at0['conservative_all_direction_radial_offset_allowance_mm'],'offset_at_0p25_mm':at025['conservative_all_direction_radial_offset_allowance_mm'],'offset_at_0p5_mm':at05['conservative_all_direction_radial_offset_allowance_mm'],'fit_at_0p75':at075['centred_section_fits'],'interference_at_0p75_mm':-at075['remaining_minimum_face_clearance_mm'],'rows':len(rows)},indent=2))
if __name__=='__main__':main()
