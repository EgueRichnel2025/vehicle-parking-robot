import json, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_mecanum_internal_c93200_counterbore_packaging_v1.json'
CSV=ROOT/'simulation/results/compact_v2_mecanum_internal_c93200_counterbore_packaging_v1.csv'
def data(): return json.loads(REPORT.read_text())
def test_report_is_screen_only_and_source_scene_unchanged():
 d=data(); assert d['status']=='PARAMETRIC_COUNTERBORE_ENVELOPE_SCREEN_NOT_CAD_OR_DESIGN_RELEASE'; assert d['source_scene_modified'] is False; assert len(d['source_scene_sha256'])==64
 assert all(v is False for v in d['authorization'].values())
def test_baseline_web_and_shell_envelope_reconciles():
 b=data()['derived_baseline']; assert math.isclose(b['current_bushing_max_depth_pair_central_web_mm'],9.753245276417486,abs_tol=1e-9); assert math.isclose(b['simple_end_radial_envelope_at_ODmax_mm'],1.996059490175103,abs_tol=1e-9)
def test_sweep_is_complete_and_only_envelope_sensitivity():
 d=data(); rows=d['sweep_rows']; assert len(rows)==25; assert set(r['seat_diameter_mm'] for r in rows)==set(d['inputs']['seat_diameter_sweep_mm']); assert set(r['seat_depth_each_end_mm'] for r in rows)==set(d['inputs']['seat_depth_each_end_sweep_mm']); assert all(r['status']=='ENVELOPE_ONLY_NOT_STRENGTH_OR_FIT' for r in rows)
def test_deeper_seats_reduce_central_web_and_larger_diameter_reduces_end_wall():
 rows=data()['sweep_rows']; a=next(r for r in rows if r['seat_diameter_mm']==12.076 and r['seat_depth_each_end_mm']==8.0); b=next(r for r in rows if r['seat_diameter_mm']==12.076 and r['seat_depth_each_end_mm']==8.5); c=next(r for r in rows if r['seat_diameter_mm']==12.3 and r['seat_depth_each_end_mm']==8.0); assert b['central_web_length_mm']<a['central_web_length_mm']; assert c['seat_wall_from_end_profile_mm']<a['seat_wall_from_end_profile_mm']
def test_csv_artifact_exists_and_matches_json_sweep():
 assert CSV.exists(); assert len(CSV.read_text().splitlines())==26
