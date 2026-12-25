import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_distal_reeving_m5_crush_sleeve_compression_v1.json'
CSV=ROOT/'simulation/results/compact_v2_distal_reeving_m5_crush_sleeve_compression_v1.csv'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_compression_screen_has_full_od_load_sf_grid():
 d=read();assert d['status']=='CRUSH_SLEEVE_FIT_AND_AXIAL_COMPRESSION_DEMAND_SENSITIVITY_ONLY'
 assert d['case_count']==6*7*3==126
 with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==126
def test_od_fit_tradeoff_rejects_interference_and_flags_tight_od10():
 rows=read()['summary']['candidate_od_comparison']
 od={r['outer_diameter_mm']:r for r in rows}
 assert od[8.0]['minimum_radial_clearance_to_inner_web_mm']>1.0
 assert od[9.0]['fits_with_0p5mm_minimum_clearance'] is True
 assert od[10.0]['fits_with_0p5mm_minimum_clearance'] is False
 assert od[11.0]['fits_proxy_with_nonnegative_clearance'] is False
def test_od8_annulus_compression_stress_scales_linearly_with_load():
 summary=read()['summary'];stress=summary['od8_stress_mpa_by_load']
 assert abs(stress['1000.0']-37.72561614030112)<1e-9
 assert abs(stress['5000.0']-5*stress['1000.0'])<1e-9
 assert abs(summary['od8_5kn_sf2_case']['required_compressive_strength_mpa']-377.2561614030112)<1e-9
def test_candidate_is_not_authorized_or_material_selected():
 d=read();assert all(v is False for v in d['authorizations'].values())
 assert 'not derived bolt preload' in d['model']['compression_loads']
