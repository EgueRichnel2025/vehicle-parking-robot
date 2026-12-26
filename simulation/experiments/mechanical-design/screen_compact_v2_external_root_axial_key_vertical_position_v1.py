#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Find a balanced vertical position for the external side-key pocket pair."""
from __future__ import annotations
import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
BUILD=ROOT/'cad/reports/robot/compact_v2_external_root_axial_key_study_v1.json'
SECTION=ROOT/'cad/reports/robot/compact_v2_root_beam_section_evidence_audit_v1.json'
OUT=ROOT/'simulation/results'
REPORT=OUT/'compact_v2_external_root_axial_key_vertical_position_v1.json'
CSV=OUT/'compact_v2_external_root_axial_key_vertical_position_v1.csv'
POCKET_HEIGHT=8.0;KEY_HEIGHT=7.4
CHANNEL_BOTTOM=-7.04;CHANNEL_TOP=5.024
CENTRES=(-3.0,-2.5,-2.0,-1.5,-1.25,-1.008,-1.0,-0.75,-0.5,0.0,0.5,1.0)
MIN_LIGAMENT=1.5

def screen(z):
 p_bottom=z-POCKET_HEIGHT/2;p_top=z+POCKET_HEIGHT/2
 k_bottom=z-KEY_HEIGHT/2;k_top=z+KEY_HEIGHT/2
 return {'pocket_centre_z_mm':z,'pocket_bottom_z_mm':p_bottom,'pocket_top_z_mm':p_top,
  'bottom_ligament_to_channel_mm':p_bottom-CHANNEL_BOTTOM,
  'top_ligament_to_channel_mm':CHANNEL_TOP-p_top,
  'minimum_channel_ligament_mm':min(p_bottom-CHANNEL_BOTTOM,CHANNEL_TOP-p_top),
  'key_bottom_z_mm':k_bottom,'key_top_z_mm':k_top,
  'key_vertical_clearance_to_pocket_mm':(POCKET_HEIGHT-KEY_HEIGHT)/2,
  'fits_with_minimum_ligament':min(p_bottom-CHANNEL_BOTTOM,CHANNEL_TOP-p_top)>=MIN_LIGAMENT}

def main():
 build=json.loads(BUILD.read_text(encoding='utf-8'));section=json.loads(SECTION.read_text(encoding='utf-8'))
 rows=[screen(z) for z in CENTRES]
 optimum=(CHANNEL_TOP+CHANNEL_BOTTOM)/2
 selected=screen(-1.0)
 result={'schema_version':'1.0','study':'compact_v2_external_root_axial_key_vertical_position_v1',
  'status':'EXTERNAL_AXIAL_KEY_VERTICAL_LIGAMENT_POSITION_SCREEN_ONLY',
  'source_key_build_report':str(BUILD.relative_to(ROOT)),'source_section_audit':str(SECTION.relative_to(ROOT)),
  'proxy_geometry':{'channel_bottom_z_mm':CHANNEL_BOTTOM,'channel_top_z_mm':CHANNEL_TOP,
    'channel_height_mm':CHANNEL_TOP-CHANNEL_BOTTOM,'pocket_height_mm':POCKET_HEIGHT,'key_height_mm':KEY_HEIGHT,
    'minimum_ligament_screen_mm':MIN_LIGAMENT,'current_v1_pocket_centre_z_mm':0.0},
  'model':{'top_ligament':'channel_top − (pocket_centre + pocket_height/2)',
    'bottom_ligament':'(pocket_centre − pocket_height/2) − channel_bottom',
    'objective':'Maximize the smaller of the two remaining channel ligaments while retaining the full pocket in the side web.',
    'analytical_equal_ligament_centre_mm':optimum,
    'scope':'Vertical packaging geometry only; no structural capacity or actual manufacturing tolerance.'},
  'sweep_centres_z_mm':list(CENTRES),'rows':rows,
  'comparison':{'v1_z0':screen(0.0),'rounded_v2_z_minus1':selected,'analytical_optimum':screen(optimum)},
  'summary':{'v1_minimum_ligament_mm':screen(0.0)['minimum_channel_ligament_mm'],
    'rounded_v2_minimum_ligament_mm':selected['minimum_channel_ligament_mm'],
    'analytical_maximum_minimum_ligament_mm':screen(optimum)['minimum_channel_ligament_mm'],
    'rounded_v2_minimum_ligament_improvement_factor':selected['minimum_channel_ligament_mm']/screen(0.0)['minimum_channel_ligament_mm'],
    'rounded_v2_has_at_least_1p5mm_each_side':selected['fits_with_minimum_ligament']},
  'authorizations':{'vertical_position_selected_for_manufacture':False,'physical_channel_faces_verified':False,
    'ligament_strength_verified':False,'key_bearing_capacity_verified':False,'structural_release':False,
    'loaded_motion_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['Channel faces are measured in the Blender proxy only.',
    'The 1.5 mm remaining-ligament threshold is an internal geometric screen, not a strength allowable or standard.',
    'No tolerances, stress concentration, contact, fatigue, or local wall capacity are calculated.'],
  'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))}}
 OUT.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 with CSV.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 print(json.dumps({'status':result['status'],'comparison':result['comparison'],'summary':result['summary'],'outputs':result['outputs']},indent=2))
if __name__=='__main__':main()
