#!/usr/bin/env python3
"""Combine geometry, independent validation and V5 root-offset motion screens."""
from __future__ import annotations
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CAD=ROOT/'cad/reports/robot/front_arm_v5_pivot_root_interface_family_v1.json'
VALID=ROOT/'cad/reports/robot/front_arm_v5_pivot_root_interface_family_v1_validation.json'
MOTION={
 '0.0':ROOT/'cad/reports/robot/front_arm_deployment_sequence_v5_collision_validation.json',
 '6.0':ROOT/'cad/reports/robot/front_arm_v5_root_offset_plus6mm_validation.json',
 '6.5':ROOT/'cad/reports/robot/front_arm_v5_root_offset_plus6p5mm_validation.json',
}
PHASES=('lift','yaw','stow_slide','telescope_extension','tip_vertical_alignment','tip_unfold','tip_drop')
def main():
 d=json.loads(CAD.read_text());v=json.loads(VALID.read_text())
 data={}
 for offset,path in MOTION.items():
  r=json.loads(path.read_text());states=sum(int(r[p]['states']) for p in PHASES)
  colliding=sum(int(r[p]['colliding_state_count']) for p in PHASES)
  pairs=sum(int(r[p]['total_exact_intersections']) for p in PHASES)
  z=r['stored_envelope_mm']['z'];over=max(0.0,round(z[1]-90.0,6))
  data[offset]={'assumed_root_z_offset_mm':float(offset),'sampled_motion_states':states,'states_with_exact_triangle_intersections':colliding,'exact_triangle_intersection_pairs':pairs,'phase_results':{p:{'states':int(r[p]['states']),'colliding_states':int(r[p]['colliding_state_count']),'triangle_intersection_pairs':int(r[p]['total_exact_intersections']),'collision_free_all_samples':bool(r[p]['collision_free_all_samples'])} for p in PHASES},'within_nominal_620x384x90_stored_envelope':bool(r['within_nominal_compact_envelope']),'stored_z_bounds_mm':[round(x,3) for x in z],'stored_height_overrun_mm':over,'interstage_checks':int(r['interstage_clearance_validation']['total_interface_checks']),'interstage_triangle_intersections':int(r['interstage_clearance_validation']['total_exact_triangle_intersections']),'all_lock_pin_shaft_paths_clear':bool(r['lock_pin_fit_validation']['all_shaft_bore_paths_clear']),'validation_report':str(path.relative_to(ROOT))}
 d['independent_validation']={'status':v['status'],'solid_mesh_count':v['solid_mesh_count'],'all_solids_closed_manifold_single_component_positive':v['all_solids_closed_manifold_single_component_positive'],'all_boss_bottom_plate_intersections_at_or_below_1e-5_mm3':v['all_variant_boss_bottom_plate_intersections_at_or_below_1e-5_mm3'],'report':str(VALID.relative_to(ROOT))}
 d['system_motion_screens']=data
 d['interpretation']=[
  'The V5 validator retains the existing pivot support as an intentional mounting exclusion. Its system-motion results do not validate the new boss/adapter interface or load path.',
  'The notch and bottom-plate cutback preserve the original root datum; their global motion geometry is therefore the baseline V5 sweep, but their local root interface still requires a separate adapter/retention design.',
  'The +6.0 mm root lift is collision-free in the sampled motion phases (412 states) but exceeds the nominal stored Z envelope by 0.5 mm.',
  'The +6.5 mm root lift exceeds the stored Z envelope by 1.0 mm and creates one sampled tip-drop collision (12 exact triangle pairs).',
  'The 0.5 mm nominal gap and the +6 mm coplanar contact are geometric assumptions, not tolerance or contact-pressure results.'
 ]
 d['status']='geometry_family_and_independent_checks_complete_no_interface_selected'
 CAD.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
 print('STATUS',d['status'])
 for off,x in data.items(): print('OFFSET',off,'states',x['sampled_motion_states'],'colliding',x['states_with_exact_triangle_intersections'],'pairs',x['exact_triangle_intersection_pairs'],'envelope_ok',x['within_nominal_620x384x90_stored_envelope'],'z_overrun',x['stored_height_overrun_mm'])
 print('REPORT',CAD)
if __name__=='__main__':main()
