import importlib.util
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'simulation/experiments/mechanical-design/validate_combined_operational_load_cases_load_004_v1.py'
S=importlib.util.spec_from_file_location('load004',P); M=importlib.util.module_from_spec(S); S.loader.exec_module(M)
def test_empty_template_remains_unapproved():
 r=M.validate({'schema_id':'combined_operational_load_cases_load_004_v1','record_status':'NOT_DEFINED','vehicle_context':{},'cases':[{'case_id':k,'category':v,'status':'not_defined'} for k,v in M.EXPECTED.items()]})
 assert r['status']=='TEMPLATE_EMPTY' and not r['load_case_approval'] and not r['design_authorized']
def test_missing_case_blocks_completion():
 d={'schema_id':'combined_operational_load_cases_load_004_v1','record_status':'NOT_DEFINED','vehicle_context':{},'cases':[]}
 assert M.validate(d)['status']=='INCOMPLETE'
def test_wrong_case_category_is_rejected():
 d={'schema_id':'combined_operational_load_cases_load_004_v1','vehicle_context':{},'cases':[{'case_id':k,'category':'wrong','status':'proposed'} for k in M.EXPECTED]}
 assert any('category mismatch' in x for x in M.validate(d)['issues'])
def test_complete_capture_never_authorizes_design():
 d={'schema_id':'combined_operational_load_cases_load_004_v1','vehicle_context':{k:'REF' for k in ('vehicle_build_id','configuration_revision','payload_definition_ref','operating_envelope_ref')},'cases':[],'combination_rules':{'combination_definitions':['REF'],'factors_and_basis':'REF','concurrency_rationale':'REF','fatigue_or_repetition_spectrum':'REF','governing_case_selection_method':'REF','source_evidence_refs':['REF']},'approval':{k:'REF' for k in ('authority_name','role_and_qualification','organization','approval_date','approval_record_ref')}}
 for case_id,category in M.EXPECTED.items():
  d['cases'].append({'case_id':case_id,'category':category,'status':'approved','scenario_definition':'REF','configuration_ref':'REF','payload_state_ref':'REF','assumptions_and_uncertainty':'REF','load_components':[{'component':'REF','value':'REF','unit':'REF','source_ref':'REF','uncertainty_basis':'REF','review_disposition':'REF'}],'source_evidence_refs':['REF']})
 r=M.validate(d); assert r['status']=='COMPLETE_PENDING_INDEPENDENT_ENGINEERING_REVIEW'; assert not r['load_case_approval'] and not r['component_sizing_authorized'] and not r['design_authorized']
def test_missing_factor_basis_blocks_completion():
 d={'schema_id':'combined_operational_load_cases_load_004_v1','vehicle_context':{},'cases':[],'combination_rules':{'factors_and_basis':None}}
 assert any('factors_and_basis' in x for x in M.validate(d)['issues'])
