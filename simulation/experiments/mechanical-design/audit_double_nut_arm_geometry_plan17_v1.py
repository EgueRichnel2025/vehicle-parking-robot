#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare the Plan17 closed-link prototype geometry with the current parametric CAD dimensions."""
from __future__ import annotations
import json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]; OUT=ROOT/'simulation/results/double_nut_arm_geometry_audit_plan17_v1.json'
# Dimensions transcribed from cad/robot/builders/build_tire_lift_mechanism_v1.py.
CAD={'arm_pivot_x_mm':220.0,'arm_pivot_y_mm':128.0,'arm_pivot_z_mm':25.0,
     'arm_link_attachment_radius_mm':45.0,'nut_x_abs_mm':90.0,'nut_axis_y_mm':100.0,'nut_axis_z_mm':65.0,
     'deployment_link_box_length_mm':110.0,'deployment_link_center_x_abs_mm':49.5,
     'deployment_link_center_y_abs_mm':112.0,'deployment_link_center_z_mm':45.0,
     'deployment_screw_axis':'X','deployment_screw_length_mm':360.0}
# A direct link from nut center to an arm pin at 45mm along the deployed arm.
# Because nut axis is 40mm above the arm-pivot plane, the concept requires an
# offset clevis/drop bracket to place the link pin at the arm's Z plane.
pivot=(-CAD['arm_pivot_x_mm'],CAD['arm_pivot_y_mm'],CAD['arm_pivot_z_mm'])
arm_pin=(pivot[0],pivot[1]+CAD['arm_link_attachment_radius_mm'],pivot[2])
nut=(-CAD['nut_x_abs_mm'],CAD['nut_axis_y_mm'],CAD['nut_axis_z_mm'])
raw_dist=math.dist(arm_pin,nut)
planar_dist=math.hypot(arm_pin[0]-nut[0],arm_pin[1]-nut[1])
link_center=-CAD['deployment_link_center_x_abs_mm']; link_ends=(link_center-CAD['deployment_link_box_length_mm']/2,link_center+CAD['deployment_link_box_length_mm']/2)
report={'source_file':'cad/robot/builders/build_tire_lift_mechanism_v1.py','comparison_scope':'dimensional consistency screen only; not proof of patent geometry or structural validity',
 'cad_dimensions':CAD,
 'derived_direct_link':{'arm_pin_left_mm':list(arm_pin),'nut_center_left_mm':list(nut),'straight_3d_distance_mm':raw_dist,
   'planar_link_length_after_40mm_drop_bracket_mm':planar_dist,'vertical_offset_to_bridge_mm':CAD['nut_axis_z_mm']-CAD['arm_pivot_z_mm']},
 'current_cad_link_box':{'left_link_center_x_mm':link_center,'left_link_x_limits_mm':list(link_ends),
   'distance_from_left_nut_x_to_link_center_mm':abs(nut[0]-link_center),
   'direct_link_length_difference_mm':CAD['deployment_link_box_length_mm']-planar_dist,
   'direct_link_length_shortfall_percent_vs_required':(planar_dist-CAD['deployment_link_box_length_mm'])/planar_dist*100},
 'plan17_prototype_assumptions':{'link_length_mm':149.093930124603,'attachment_radius_mm':45.0,'vertical_drop_bracket_mm':40.0,'nut_separation_deployed_mm':180.0,'nut_separation_stowed_mm':57.1177711093,'screw_lead_test_mm_rev':10.0},
 'findings':[
  'The CAD generator defines a 110 mm deployment-link box; a direct fixed-length link between the current nut-center and the 45 mm arm-pin location measures about 154.37 mm in 3D, or 149.09 mm after the proposed 40 mm vertical offset bracket.',
  'The conceptual link geometry in the current CAD source therefore does not yet dimensionally match the simple direct-link topology used by the Plan17 kinematic proof.',
  'The Plan17 10 mm/rev screw lead is a provisional test value; the current CAD source does not declare a deployment screw lead.',
  'The CAD link boxes are centered at x=±49.5 mm. Their role and exact pin-center connections are not sufficiently specified to infer a production linkage without an explicit joint/clevis drawing.'
 ],
 'recommendation':'Do not merge Plan17 motion directly into the full vehicle model yet. First revise or dimension the arm-link pin locations, link effective length, nut centers, and the 40 mm vertical offset bracket in CAD; then regenerate the linkage and rerun the kinematic closure audit.'}
OUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print(json.dumps(report,indent=2))
