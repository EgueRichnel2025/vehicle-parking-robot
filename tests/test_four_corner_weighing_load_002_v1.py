import importlib.util
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'simulation/experiments/mechanical-design/validate_four_corner_weighing_load_002_v1.py'
S=importlib.util.spec_from_file_location('load002',P); M=importlib.util.module_from_spec(S); S.loader.exec_module(M)
def complete():
 d=M.build_template(); d['context']={k:'TEST' for k in M.CONTEXT}; s=d['scale_setup']; s['leveling_method']='synthetic test'; s['zero_check_evidence_refs']=['TEST-ZERO']
 for c in M.CORNERS:
  s['scale_ids'][c]='S-'+c; s['calibration_certificate_refs'][c]='CAL-'+c; s['capacity_per_scale_kg'][c]=1000.; s['resolution_kg'][c]=.1
  d['corner_reactions'][c]={'status':'measured','unit':'kg','readings':[100.,100.1,99.9],'instrument_id':'S-'+c,'calibration_certificate_ref':'CAL-'+c,'expanded_uncertainty_kg':.2,'position_evidence_ref':'TEST-'+c}
 return d
def test_empty_template_is_not_accepted():
 r=M.validate(M.build_template()); assert r['status']=='TEMPLATE_EMPTY' and not r['physical_acceptance'] and r['total_measured_mass_kg'] is None
def test_complete_record_reports_only_measured_means():
 r=M.validate(complete()); assert r['status']=='COMPLETE_PENDING_ENGINEERING_REVIEW'; assert r['total_measured_mass_kg']==400.; assert r['front_share_fraction']==.5; assert not r['wheel_sizing_authorized']
def test_missing_corner_blocks_completion():
 d=complete(); d['corner_reactions']['rear_right']['readings'][2]=None; assert M.validate(d)['status']=='INCOMPLETE'
def test_calibration_must_match_scale():
 d=complete(); d['corner_reactions']['front_left']['calibration_certificate_ref']='OTHER'; assert M.validate(d)['status']=='INCOMPLETE'
def test_scale_overload_is_rejected():
 d=complete(); d['corner_reactions']['front_left']['readings']=[1001.,100.,100.]; assert M.validate(d)['status']=='INCOMPLETE'
