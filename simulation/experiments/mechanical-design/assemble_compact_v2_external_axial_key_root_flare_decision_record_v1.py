#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Assemble a traceable decision record for sharp V1 and gated rounded V2 root-flare studies."""
from __future__ import annotations
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
REPORT=ROOT/'cad/reports/robot/compact_v2_external_axial_key_root_flare_decision_record_v1.json'
OUTPUTS={
 'sharp_geometry_build':'cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json',
 'sharp_geometry_validation':'cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1_validation.json',
 'sharp_telescope_envelope':'cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_all_telescope_envelope_v1.json',
 'sharp_all_frame_envelope':'cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_all_frame_envelope_v2.json',
 'sharp_yaw_envelope':'cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_yaw_envelope_v1.json',
 'sharp_vehicle_envelope':'cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_vehicle_envelope_v1.json',
 'sharp_m6_tool_access':'cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_m6_tool_access_v1.json',
 'sharp_anisotropic_beam':'simulation/results/compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.json',
 'sharp_geometry_variation':'simulation/results/compact_v2_external_axial_key_tapered_root_flare_geometry_variation_v1.json',
 'sharp_section_tradeoff':'simulation/results/compact_v2_external_axial_key_tapered_root_flare_section_tradeoff_v1.json',
 'sharp_xy_tradeoff':'simulation/results/compact_v2_external_axial_key_tapered_root_flare_xy_tradeoff_v1.json',
 'sharp_partial_contact':'simulation/results/compact_v2_external_axial_key_tapered_root_flare_partial_contact_v1.json',
 'sharp_rank_tolerance':'simulation/results/compact_v2_external_axial_key_tapered_root_flare_rank_tolerance_v1.json',
 'rounded_profile_integrity':'cad/reports/robot/compact_v2_external_axial_key_rounded_root_flare_profile_integrity_v1.json',
}


def load(key,path):
 p=ROOT/path
 if not p.is_file():return {'path':path,'exists':False,'data':None}
 try:d=json.loads(p.read_text(encoding='utf-8'))
 except (OSError,json.JSONDecodeError):return {'path':path,'exists':True,'data':None}
 return {'path':path,'exists':True,'data':d}


def main():
 evidence={key:load(key,path) for key,path in OUTPUTS.items()}
 checks={
  'sharp_build_report_exists':evidence['sharp_geometry_build']['data'] is not None,
  'sharp_independent_geometry_validation_passes':bool((evidence['sharp_geometry_validation']['data'] or {}).get('all_checks_passed')),
  'sharp_scene_hashes_aligned_across_build_validation_and_audits':len({(evidence[key]['data'] or {}).get('scene_sha256', (evidence[key]['data'] or {}).get('output_scene_sha256')) for key in ('sharp_geometry_build','sharp_geometry_validation','sharp_telescope_envelope','sharp_all_frame_envelope','sharp_vehicle_envelope','sharp_yaw_envelope','sharp_m6_tool_access')})==1 and all((evidence[key]['data'] or {}).get('scene_sha256', (evidence[key]['data'] or {}).get('output_scene_sha256')) for key in ('sharp_geometry_build','sharp_geometry_validation','sharp_telescope_envelope','sharp_all_frame_envelope','sharp_vehicle_envelope','sharp_yaw_envelope','sharp_m6_tool_access')),
  'sharp_all_telescope_envelope_passes':bool((evidence['sharp_telescope_envelope']['data'] or {}).get('all_checks_passed')),
  'sharp_all_241_frame_envelope_passes':bool((evidence['sharp_all_frame_envelope']['data'] or {}).get('all_checks_passed')) and (evidence['sharp_all_frame_envelope']['data'] or {}).get('total_pairs_screened')==61696 and (evidence['sharp_all_frame_envelope']['data'] or {}).get('collision_count')==0,
  'sharp_yaw_envelope_integrity_passes':bool((evidence['sharp_yaw_envelope']['data'] or {}).get('all_integrity_checks_passed')) and (evidence['sharp_yaw_envelope']['data'] or {}).get('total_pairs_screened')==20384,
  'sharp_yaw_selected_proxy_samples_collision_free':bool((evidence['sharp_yaw_envelope']['data'] or {}).get('selected_proxy_sampled_angles_collision_free')) and (evidence['sharp_yaw_envelope']['data'] or {}).get('exact_collision_count')==0,
  'sharp_vehicle_envelope_passes':bool((evidence['sharp_vehicle_envelope']['data'] or {}).get('all_checks_passed')),
  'sharp_m6_tool_access_corridors_clear':bool((evidence['sharp_m6_tool_access']['data'] or {}).get('all_checks_passed')),
  'sharp_anisotropic_beam_has_180_groups':(evidence['sharp_anisotropic_beam']['data'] or {}).get('case_count')==180,
  'sharp_geometry_variation_has_14580_cases':(evidence['sharp_geometry_variation']['data'] or {}).get('sweeps',{}).get('total_rows')==14580,
  'sharp_section_tradeoff_has_six_candidates':(evidence['sharp_section_tradeoff']['data'] or {}).get('summary',{}).get('candidate_count')==6,
  'sharp_xy_tradeoff_has_nine_candidates':(evidence['sharp_xy_tradeoff']['data'] or {}).get('summary',{}).get('candidate_count')==9,
  'sharp_partial_contact_has_2700_subsets':(evidence['sharp_partial_contact']['data'] or {}).get('summary',{}).get('total_subsets')==2700,
  'sharp_rank_tolerance_is_robust':bool((evidence['sharp_rank_tolerance']['data'] or {}).get('all_checks_passed')),
 }
 rounded=(evidence['rounded_profile_integrity']['data'] or {})
 rounded_status=rounded.get('status','MISSING_OR_UNREADABLE')
 all_sharp_checks=all(checks.values())
 result={
  'schema_version':'1.0','study':'compact_v2_external_axial_key_root_flare_decision_record_v1',
  'status':'SHARP_V1_EVIDENCE_ASSEMBLED' if all_sharp_checks else 'SHARP_V1_EVIDENCE_INCOMPLETE',
  'sharp_v1':{
   'geometry':'Separate sharp-sided tapered-root-flare study V1; not the V3 baseline assembly.',
   'geometry_status':(evidence['sharp_geometry_validation']['data'] or {}).get('status'),
   'telescope_status':(evidence['sharp_telescope_envelope']['data'] or {}).get('status'),
   'all_241_frame_telescope_status':(evidence['sharp_all_frame_envelope']['data'] or {}).get('status'),
   'all_241_frame_summary':{'frames':(evidence['sharp_all_frame_envelope']['data'] or {}).get('frame_count'),'pairs':(evidence['sharp_all_frame_envelope']['data'] or {}).get('total_pairs_screened'),'exact_tests':(evidence['sharp_all_frame_envelope']['data'] or {}).get('total_exact_tests'),'collisions':(evidence['sharp_all_frame_envelope']['data'] or {}).get('collision_count'),'minimum_positive_aabb_gap_mm':(evidence['sharp_all_frame_envelope']['data'] or {}).get('global_minimum_positive_aabb_distance_mm')},
   'yaw_scenario_status':(evidence['sharp_yaw_envelope']['data'] or {}).get('status'),
   'yaw_scenario_summary':{'offsets':(evidence['sharp_yaw_envelope']['data'] or {}).get('yaw_scenario',{}).get('offset_range_deg'),'samples':(evidence['sharp_yaw_envelope']['data'] or {}).get('yaw_scenario',{}).get('sample_count'),'pairs':(evidence['sharp_yaw_envelope']['data'] or {}).get('total_pairs_screened'),'exact_collisions':(evidence['sharp_yaw_envelope']['data'] or {}).get('exact_collision_count'),'minimum_positive_aabb_gap_mm':(evidence['sharp_yaw_envelope']['data'] or {}).get('global_minimum_positive_aabb_distance_mm'),'operating_range_established':False},
   'vehicle_status':(evidence['sharp_vehicle_envelope']['data'] or {}).get('status'),
   'm6_tool_access_status':(evidence['sharp_m6_tool_access']['data'] or {}).get('status'),
   'anisotropic_beam_summary':(evidence['sharp_anisotropic_beam']['data'] or {}).get('summary'),
   'geometry_variation_summary':(evidence['sharp_geometry_variation']['data'] or {}).get('summary'),
   'section_tradeoff_summary':(evidence['sharp_section_tradeoff']['data'] or {}).get('summary'),
   'xy_tradeoff_summary':(evidence['sharp_xy_tradeoff']['data'] or {}).get('summary'),
   'partial_contact_summary':(evidence['sharp_partial_contact']['data'] or {}).get('summary'),
   'rank_tolerance_summary':(evidence['sharp_rank_tolerance']['data'] or {}).get('classification_consistency'),
  },
  'rounded_v2':{
   'status':rounded_status,
   'accepted_as_current_rounded_profile':rounded_status=='ROUNDED_PROFILE_REVALIDATED',
   'report':OUTPUTS['rounded_profile_integrity'],
  },
  'checks':checks,'all_sharp_v1_checks_passed':all_sharp_checks,
  'evidence_sources':{key:{'path':item['path'],'exists':item['exists']} for key,item in evidence.items()},
  'engineering_decision_limits':[
   'The sharp V1 is a separate geometric/analytical study concept, not a released replacement for the V3 baseline.',
   'The load-sharing models are analytical sensitivities, not FEA, local contact mechanics or material capacity verification.',
   'The 241-frame telescope audit samples every saved integer frame but does not prove sub-frame continuous motion.',
   'The 0..90 degree yaw screen is an exploratory offset scenario over selected proxies, not an established operating range or continuous yaw certificate.',
   'AABB and exact Boolean collision screens cover saved CAD proxies; no loaded deflection is certified.',
   'No physical M6 fastener/tool qualification, material allowable, structural release, loaded motion, vehicle lifting or manufacturing release is authorized.',
   'The rounded V2 concept remains separately gated by its own current source/scene/independent-validation provenance status.',
  ],
 }
 REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps({'status':result['status'],'rounded_v2_status':rounded_status,'checks':checks,'all_sharp_v1_checks_passed':all_sharp_checks,'report':str(REPORT)},indent=2))
 if not all_sharp_checks:raise RuntimeError(f'Sharp flare decision record incomplete: {checks}')

if __name__=='__main__':main()
