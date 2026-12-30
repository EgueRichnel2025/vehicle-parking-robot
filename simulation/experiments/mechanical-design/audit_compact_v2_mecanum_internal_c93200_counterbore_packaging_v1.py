#!/usr/bin/env python3
"""Analytical envelope screen for internal C93200 sleeve counterbores; no CAD edits."""
import csv, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'simulation/results/compact_v2_mecanum_roller_support_kinematics_v1.json'
OUT=ROOT/'simulation/results/compact_v2_mecanum_internal_c93200_counterbore_packaging_v1.json'
CSV=ROOT/'simulation/results/compact_v2_mecanum_internal_c93200_counterbore_packaging_v1.csv'
def main():
 s=json.loads(SOURCE.read_text())
 g=s['current_geometry']; pack=s['internal_roller_shell_packaging_screen']
 L=g['roller_length_mm']; endR=pack['roller_end_outer_radius_mm']; bL=8.12
 seat_depths=[7.88,8.0,8.12,8.25,8.5]
 seat_diameters=[12.076,12.10,12.15,12.20,12.30]
 rows=[]
 for d in seat_diameters:
  for depth in seat_depths:
   rows.append({'seat_diameter_mm':d,'seat_depth_each_end_mm':depth,'central_web_length_mm':L-2*depth,'end_radial_envelope_minus_seat_radius_mm':endR-d/2,'catalog_OD_max_mm':12.076,'OD_growth_vs_catalog_max_mm':d-12.076,'depth_over_catalog_bushing_max_length_mm':depth-bL,'seat_wall_from_end_profile_mm':endR-d/2,'status':'ENVELOPE_ONLY_NOT_STRENGTH_OR_FIT'})
 data={'audit':'compact_v2_mecanum_internal_c93200_counterbore_packaging_v1','date':'2026-12-30','status':'PARAMETRIC_COUNTERBORE_ENVELOPE_SCREEN_NOT_CAD_OR_DESIGN_RELEASE','source_report':'simulation/results/compact_v2_mecanum_roller_support_kinematics_v1.json','source_scene_sha256':s['scene_geometry_audit']['source_scene_sha256'],'source_scene_modified':False,'inputs':{'roller_length_mm':L,'roller_end_outer_radius_mm':endR,'catalog_bushing_OD_max_mm':12.076,'catalog_bushing_length_max_mm':8.12,'current_pin_diameter_mm':g['roller_pin_diameter_mm'],'catalog_bore_range_mm':[7.975,8.025],'seat_diameter_sweep_mm':seat_diameters,'seat_depth_each_end_sweep_mm':seat_depths},'derived_baseline':{'current_bushing_max_depth_pair_central_web_mm':L-2*bL,'simple_end_radial_envelope_at_ODmax_mm':endR-12.076/2,'current_pin_to_bushing_diametral_clearance_range_mm':[7.975-g['roller_pin_diameter_mm'],8.025-g['roller_pin_diameter_mm']]},'sweep_rows':rows,'findings':['Depth increase subtracts twice the seat depth from central web; 8.12 mm per end leaves 9.753245 mm central web.','The available end radius is a single endpoint envelope value; no inner profile or local shell thickness field is available, so radial residual is only a simple radius subtraction.','Seat diameter larger than catalog OD maximum represents an unselected housing clearance/interference strategy; it is not a fit recommendation.','No shoulder, press fit, adhesive, axial retainer, lubricant, groove, thermal expansion or structural load is modeled.','No Blender scene or source CAD was edited.'],'authorization':{'seat_fit_selected':False,'counterbore_geometry_selected':False,'bearing_selected':False,'material_allowable_established':False,'physical_load_basis_measured':False,'manufacturing_or_motion_released':False}}
 OUT.write_text(json.dumps(data,indent=2)+'\n')
 with CSV.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
 print(f'Wrote {OUT} and {CSV}; {len(rows)} sweep rows; source scene untouched.')
if __name__=='__main__': main()
