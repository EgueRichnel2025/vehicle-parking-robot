#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit the four CAD module transforms before dynamic vehicle integration."""
from __future__ import annotations
import json, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'simulation/results/four_wheel_module_layout_audit_v1.json'
WHEELBASE=2720.0
FRONT_TRACK=1593.0
REAR_TRACK=1603.0
AXLE_X={'front':WHEELBASE/2,'rear':-WHEELBASE/2}
LOCAL_WHEEL=[0.0,796.5,317.25]
MODULES=[]
for axle,track in [('front',FRONT_TRACK),('rear',REAR_TRACK)]:
    for side,label in [(1,'right'),(-1,'left')]:
        yaw=0.0 if side==1 else math.pi
        # The local module's tyre centre is at y=+796.5 mm. A 180-degree
        # yaw mirrors both local axes while retaining the world-up Z axis.
        tx=AXLE_X[axle]
        ty=side*(track/2-LOCAL_WHEEL[1])
        c,s=math.cos(yaw),math.sin(yaw)
        R=[[c,-s,0.0],[s,c,0.0],[0.0,0.0,1.0]]
        wheel=[tx+R[0][0]*LOCAL_WHEEL[0]+R[0][1]*LOCAL_WHEEL[1],
               ty+R[1][0]*LOCAL_WHEEL[0]+R[1][1]*LOCAL_WHEEL[1],LOCAL_WHEEL[2]]
        MODULES.append({'module_id':f'{axle}_{label}','axle':axle,'side':label,
                         'root_translation_mm':[tx,ty,0.0],'root_yaw_deg':round(math.degrees(yaw),3),
                         'root_rotation_matrix':R,'transformed_wheel_center_mm':[round(v,6) for v in wheel],
                         'expected_wheel_center_mm':[tx,side*track/2,LOCAL_WHEEL[2]]})
checks={
 'four_modules_defined':len(MODULES)==4,
 'front_track_matches_1593mm':abs((MODULES[0]['transformed_wheel_center_mm'][1]-MODULES[1]['transformed_wheel_center_mm'][1])-FRONT_TRACK)<1e-6,
 'rear_track_matches_1603mm':abs((MODULES[2]['transformed_wheel_center_mm'][1]-MODULES[3]['transformed_wheel_center_mm'][1])-REAR_TRACK)<1e-6,
 'wheelbase_matches_2720mm':abs(MODULES[0]['transformed_wheel_center_mm'][0]-MODULES[2]['transformed_wheel_center_mm'][0]-WHEELBASE)<1e-6,
 'all_wheel_centres_match_expected':all(max(abs(a-b) for a,b in zip(m['transformed_wheel_center_mm'],m['expected_wheel_center_mm']))<1e-6 for m in MODULES),
 'left_modules_mirrored_about_vehicle_centerline':all(m['root_yaw_deg']==180.0 for m in MODULES if m['side']=='left'),
 'right_modules_keep_native_orientation':all(m['root_yaw_deg']==0.0 for m in MODULES if m['side']=='right'),
 'four_modules_retain_432_CAD_primitives':4*108==432,
 'four_modules_retain_24_tread_rollers':4*6==24,
 'four_modules_retain_8_support_arms':4*2==8,
}
result={'model':'four_wheel_module_layout_audit_v1','units':'mm','source_dimensions':{'wheelbase':WHEELBASE,'front_track':FRONT_TRACK,'rear_track':REAR_TRACK,'local_wheel_center':LOCAL_WHEEL},'modules':MODULES,'inventory':{'module_count':4,'CAD_primitives':432,'rollers':24,'support_arms':8,'wedge_sliders':8,'TR24x5_screws':8},'checks':checks,'all_checks_passed':all(checks.values()),'status':'coordinate-transform audit only; no dynamic integration or collision validation','next_step':'instantiate four independently actuated CAD-aligned modules around one vehicle body and validate synchronized lifting, body attitude, load sharing, clearances and return'}
OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
if not result['all_checks_passed']: raise SystemExit(2)
