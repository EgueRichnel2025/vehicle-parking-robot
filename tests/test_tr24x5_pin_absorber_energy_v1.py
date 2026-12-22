import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CASE='tr24x5_pin_absorber_energy_v1'
OUT=ROOT/'simulation/results'/CASE

def test_script_report_and_csv_exist():
 assert (ROOT/'simulation/experiments/mechanical-design'/f'screen_{CASE}.py').is_file()
 assert (ROOT/'docs/mechanical'/f'{CASE}.md').is_file()
 assert (OUT/f'{CASE}.json').is_file() and (OUT/f'{CASE}.csv').is_file()

def test_case_count_and_load_basis_are_not_verified():
 d=json.loads((OUT/f'{CASE}.json').read_text())
 assert d['case_count']==56
 assert d['load_basis']['verified'] is False
 assert d['load_basis']['peak_is_not_a_rated_load'] is True

def test_energy_balance_and_example_are_consistent():
 d=json.loads((OUT/f'{CASE}.json').read_text())
 r=d['example_8_25mm_drop_10mm_stroke_at_hypothetical_load']
 assert math.isclose(r['energy_to_manage_J'],128.9,abs_tol=.02)
 assert math.isclose(r['constant_force_absorber_average_N'],12890,abs_tol=2)
 assert math.isclose(r['ideal_linear_spring_peak_N'],25780,abs_tol=4)

def test_csv_covers_both_load_contexts_and_all_geometry_pairs():
 with (OUT/f'{CASE}.csv').open() as f: rows=list(csv.DictReader(f))
 assert len(rows)==56
 assert {r['load_basis'] for r in rows}=={'hypothetical_wheel_load','prior_mujoco_peak_context_only'}
 assert len({(r['initial_drop_mm'],r['absorber_stroke_mm']) for r in rows})==28

def test_report_warns_spring_stores_not_dissipates_energy():
 t=(ROOT/'docs/mechanical'/f'{CASE}.md').read_text().lower()
 assert 'ne la dissipe pas' in t
 assert 'aucun levage réel autorisé' in t
