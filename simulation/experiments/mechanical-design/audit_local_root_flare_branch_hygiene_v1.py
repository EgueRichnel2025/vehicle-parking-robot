#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit local branch state and ensure pre-existing user CSV work is never staged."""
from __future__ import annotations
import json
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
REPORT=ROOT/'cad/reports/robot/compact_v2_external_axial_key_local_branch_hygiene_v1.json'
PROTECTED={
'cad/reports/robot/compact_v2_clearance_hotspots_v2.csv',
'cad/reports/robot/data/exhaust_robot_clearance_comparison_v1.csv',
'cad/reports/robot/data/robot_compact_v2_clearance_pairs.csv',
'cad/reports/robot/data/wheel_lift_mechanism_load_cases_v1.csv',
'cad/reports/robot/front_arm_twin_rail_captured_guide_study_v4_cassette_schedule.csv',
'cad/vehicle/specifications/oem_fitment_2025_elantra_se_2.0_na.csv',
'simulation/results/controller_driven_3d_v1.csv',
'simulation/results/guide_friction_measurements_template_v1.csv',
'simulation/results/lift_fault_injection_v1.csv',
'simulation/results/lift_sequence_nominal_v1.csv',
'simulation/results/mechanical_loss_duty_sweep_v1.csv',
'simulation/results/motor_gearbox_ratio_sweep_v1.csv',
'simulation/results/quarter_car_lift_physics_v1.csv',
'simulation/results/screw_friction_measurements_template_v1.csv',
'simulation/results/tire_lift_kinematics_v1.csv',
'simulation/results/tr24x5_bearing_load_screen_v3/bearing_pair_checks_v3.csv',
'simulation/results/tr24x5_bearing_load_screen_v3/bearing_reactions_v3.csv',
'simulation/results/tr24x5_v3_base_foot_access_envelope_audit_v1/tr24x5_v3_base_foot_access_envelope_v1.csv',
'simulation/results/tr24x5_v3_concurrent_bearing_foot_action_set_v1/tr24x5_v3_concurrent_bearing_foot_action_set_v1.csv',
'simulation/results/tr24x5_v3_crossshaft_foot_equivalent_actions_v1/tr24x5_v3_crossshaft_foot_equivalent_actions_v1.csv',
'simulation/results/tr24x5_wedge_lift_physics_v1.csv',
'simulation/results/tr24x5_wedge_lift_physics_v2.csv',
'simulation/results/tr24x5_wedge_lift_physics_v3.csv',
}
EXEMPT={str(REPORT.relative_to(ROOT))}


def run(*args):
 return subprocess.check_output(['git',*args],cwd=ROOT,text=True).strip()


def parse_porcelain(text):
 rows=[]
 for line in text.splitlines():
  if not line:continue
  code=line[:2];path=line[3:]
  if ' -> ' in path:path=path.split(' -> ',1)[1]
  rows.append({'status':code,'path':path})
 return rows


def main():
 branch=run('branch','--show-current')
 upstream=subprocess.run(['git','rev-parse','--verify','origin/main'],cwd=ROOT,text=True,capture_output=True)
 ahead=int(run('rev-list','--count','origin/main..HEAD')) if upstream.returncode==0 else None
 status=parse_porcelain(run('status','--porcelain','--untracked-files=all'))
 status=[row for row in status if row['path'] not in EXEMPT]
 staged=parse_porcelain(run('diff','--cached','--name-status')) if False else []
 staged_paths=run('diff','--cached','--name-only').splitlines()
 protected_staged=sorted(set(staged_paths)&PROTECTED)
 protected_present=sorted(row['path'] for row in status if row['path'] in PROTECTED)
 dirty_csvs=[row for row in status if row['path'].lower().endswith('.csv')]
 unexpected_csvs=[row for row in dirty_csvs if row['path'] not in PROTECTED]
 other_worktree_changes=[row for row in status if row['path'] not in PROTECTED]
 checks={
  'expected_local_feature_branch':branch=='feat/yoke-yaw-arm-interface-study-20261225',
  'origin_main_available':upstream.returncode==0,
  'no_preexisting_csv_is_staged':not protected_staged,
  'all_remaining_dirty_csvs_belong_to_preserved_preexisting_set':not unexpected_csvs,
 }
 result={
  'schema_version':'1.0','study':'compact_v2_external_axial_key_local_branch_hygiene_v1',
  'status':'LOCAL_BRANCH_HYGIENE_OK' if all(checks.values()) else 'LOCAL_BRANCH_HYGIENE_REQUIRES_REVIEW',
  'branch':branch,'commits_ahead_of_origin_main':ahead,
  'protected_preexisting_csv_count':len(PROTECTED),'protected_csvs_currently_dirty':protected_present,
  'protected_csvs_staged':protected_staged,'other_dirty_csvs':unexpected_csvs,'other_worktree_changes':other_worktree_changes,
  'staged_paths':staged_paths,'checks':checks,'all_checks_passed':all(checks.values()),
  'policy':{'push_performed':False,'pull_request_created':False,'protected_csvs_staged':False},
 }
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps(result,indent=2))

if __name__=='__main__':main()
