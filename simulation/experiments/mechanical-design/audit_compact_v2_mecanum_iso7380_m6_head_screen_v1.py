#!/usr/bin/env python3
"""ISO 7380-1 M6 button-head dimensional and bearing-area screen."""
from __future__ import annotations
import csv, json, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
INPUT=ROOT/'simulation/results/compact_v2_mecanum_keyed_hub_axial_retention_variant_v2.json'
OUT=ROOT/'simulation/results/compact_v2_mecanum_iso7380_m6_head_screen_v1.json'
CSV=ROOT/'simulation/results/compact_v2_mecanum_iso7380_m6_head_bearing_pressure_v1.csv'

def main():
    source=json.loads(INPUT.read_text(encoding='utf-8'))
    design=source['per_corner'][0]['axial_retention']
    proxy={'head_diameter_mm':float(design['head_od_mm']),'head_height_mm':float(design['head_height_mm']),'socket_across_corners_mm':4.7,'socket_depth_mm':2.5}
    iso={'standard':'ISO 7380-1:2022','thread':'M6x1','head_diameter_min_mm':10.07,'head_diameter_max_mm':10.50,'bearing_face_diameter_min_mm':9.26,'head_height_min_mm':3.00,'head_height_max_mm':3.30,'socket_across_flats_min_mm':4.020,'socket_across_flats_max_mm':4.095,'socket_depth_min_mm':2.08,'socket_depth_max_mm':2.26,'bearing_face_ratio_to_min_head_diameter':0.92,'head_loadability_fraction_of_thread_ultimate':0.80,'minimum_bearing_wall_thickness_mm':0.74}
    clearance=6.5
    old_area=math.pi/4*(proxy['head_diameter_mm']**2-clearance**2)
    new_area=math.pi/4*(iso['bearing_face_diameter_min_mm']**2-clearance**2)
    if new_area<=0: raise RuntimeError('M6 head bearing annulus is not positive')
    loads=[50,100,250,500,1000,2000,3000,5000]
    rows=[]
    for force in loads:
        rows.append({'assumed_axial_force_N':force,'legacy_proxy_projected_area_mm2':old_area,'legacy_proxy_average_pressure_MPa':force/old_area,'iso7380_min_bearing_face_projected_area_mm2':new_area,'iso7380_min_bearing_face_average_pressure_MPa':force/new_area,'pressure_understatement_factor_from_legacy_area':old_area/new_area,'status':'IDEALISED_UNIFORM_PRESSURE_SCREEN_ONLY'})
    report={'audit':'compact_v2_mecanum_iso7380_m6_head_screen_v1','status':'PARAMETRIC_ISO7380_HEAD_SCREEN_COMPLETE_FASTENER_NOT_SELECTED','date':'2026-12-28','input_report':str(INPUT.relative_to(ROOT)),'input_scene':source['variant_scene'],'corner_count':source['corner_count'],'existing_head_proxy':proxy,'iso7380_1_m6_reference':iso,'cap_central_clearance_diameter_mm':clearance,'bearing_area_method':'pi/4 * (minimum ISO 7380-1 bearing-face diameter squared - cap central clearance diameter squared)','legacy_projected_bearing_area_mm2':old_area,'iso7380_minimum_bearing_face_annulus_mm2':new_area,'legacy_to_iso7380_pressure_understatement_factor':old_area/new_area,'relative_area_reduction_fraction':1-new_area/old_area,'axial_pressure_sensitivity':rows,'mechanical_implications':{'head_geometry_proxy_matches_iso7380_1_m6':False,'proxy_head_diameter_below_standard_minimum_mm':iso['head_diameter_min_mm']-proxy['head_diameter_mm'],'proxy_head_height_above_standard_maximum_mm':proxy['head_height_mm']-iso['head_height_max_mm'],'proxy_socket_depth_above_standard_maximum_mm':proxy['socket_depth_mm']-iso['socket_depth_max_mm'],'proxy_socket_af_from_across_corners_mm':proxy['socket_across_corners_mm']*math.sqrt(3)/2,'iso7380_head_loadability_fraction_of_thread_ultimate':iso['head_loadability_fraction_of_thread_ultimate'],'warning':'ISO 7380-1 is explicitly a reduced-loadability button-head standard. The 80% head/thread ultimate-load relation is not a proof-load rating and does not set an allowable preload.'},'sources':[{'reference':'ISO 7380-1:2022','url':'https://cdn.standards.iteh.ai/samples/78699/a175805085534f98983d6c8aa583a5b0/ISO-7380-1-2022.pdf','support':'Scope and reduced loadability; Table 1 M6 head, bearing-face and socket dimensions; dw,min = 0.92 dk,min.'},{'reference':'pgb-Europe M6x20 ISO 7380-1 product page, class 010.9','url':'https://www.pgb-europe.com/en-gb/207865/button-screw-010-9-iso7380-1-m6x20','support':'Example product: M6, HEX4, head diameter 10.5 mm, head height 3.3 mm; manufacturer warns of limited tensile/torsional load capacity.'}],'limitations':['The ISO bearing-face diameter is a minimum geometric datum; the calculated annulus assumes uniform full-face contact and does not represent local edge pressure or flatness.','The cap bore Ø6.5 mm is taken from the existing geometry proxy, not a released drawing.','ISO 7380-1 head loadability is 80% of the thread ultimate load; it must not be substituted for proof load or an approved preload.','No fastener product, class marking, coating, lubrication, torque, material, service load or tightening process is selected.','This screen does not assess cap material, cap bearing yield, fatigue, loosening, tool access or actual thread stripping.'],'authorization':{'iso7380_geometry_reference_screened':True,'fastener_selected':False,'preload_or_torque_selected':False,'cap_bearing_capacity_approved':False,'structural_release':False,'manufacturing_release':False,'loaded_operation':False}}
    OUT.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    with CSV.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(json.dumps({'status':report['status'],'old_area_mm2':old_area,'new_area_mm2':new_area,'pressure_factor':old_area/new_area,'area_reduction_pct':100*(1-new_area/old_area),'at_5kN_MPa':rows[-1]['iso7380_min_bearing_face_average_pressure_MPa'],'proxy_mismatches':report['mechanical_implications']},indent=2))
if __name__=='__main__': main()
