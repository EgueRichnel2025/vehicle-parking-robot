import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_distal_reeving_m5_crush_sleeve_tolerance_stack_v1.json'
CSV=ROOT/'simulation/results/compact_v2_distal_reeving_m5_crush_sleeve_tolerance_stack_v1.csv'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_tolerance_screen_contains_axial_and_radial_worst_case_grids():
 d=read();assert d['status']=='M5_CRUSH_SLEEVE_WORST_CASE_TOLERANCE_SENSITIVITY_ONLY'
 assert d['summary']['axial_case_count']==20 and d['summary']['side_case_count']==5
 with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==25
def test_nominal_exact_axial_match_is_not_robust_without_selective_assembly():
 d=read();rows=d['axial_stack_rows']
 assert all(r['worst_case_sleeve_proud_interference_mm']>0 for r in rows)
 assert all(r['worst_case_sleeve_end_gap_mm']>0 for r in rows)
 assert all(r['both_contact_planes_guaranteed_without_selection_or_matching'] is False for r in rows)
def test_radial_fit_is_sensitive_to_tolerance_stack():
 rows=read()['radial_clearance_rows'];by={r['bounded_tolerance_assumption_mm_per_feature']:r for r in rows}
 assert by[0.2]['side_web_clearance_nonnegative'] is True
 assert by[0.2]['m5_shank_clearance_nonnegative'] is True
 assert by[0.3]['m5_shank_clearance_nonnegative'] is False
 assert by[0.5]['side_web_clearance_nonnegative'] is False
def test_tolerance_sensitivity_does_not_claim_released_tolerances_or_fit():
 d=read();assert all(v is False for v in d['authorizations'].values())
 assert d['summary']['nominally_exact_fit_is_not_tolerance_robust'] is True
