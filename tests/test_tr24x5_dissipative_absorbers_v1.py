import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; CASE='tr24x5_dissipative_absorbers_v1'; OUT=ROOT/'simulation/results'/CASE

def test_outputs_and_report_exist():
 assert (ROOT/'simulation/experiments/mechanical-design'/f'compare_{CASE}.py').is_file()
 assert (ROOT/'docs/mechanical'/f'{CASE}.md').is_file()
 assert (OUT/f'{CASE}.csv').is_file() and (OUT/f'{CASE}.json').is_file()

def test_case_count_and_unverified_basis():
 d=json.loads((OUT/f'{CASE}.json').read_text()); assert d['case_count']==160 and d['load_verified'] is False

def test_hydraulic_curve_area_matches_energy_and_peak_increases():
 d=json.loads((OUT/f'{CASE}.json').read_text()); rs=[r for r in d['example_8_25mm_drop_20mm_stroke'] if r['concept']=='hydraulic_damper_idealized']
 assert len(rs)==4 and all(math.isclose(r['absorbed_energy_J'],r['energy_required_J'],abs_tol=1e-8) for r in rs)
 assert rs[-1]['peak_force_N']>rs[0]['peak_force_N']

def test_crush_low_plateau_has_energy_shortfall():
 d=json.loads((OUT/f'{CASE}.json').read_text()); rs=[r for r in d['example_8_25mm_drop_20mm_stroke'] if r['concept']=='controlled_crush_element_idealized']
 assert rs[0]['energy_margin_J']<0 and rs[-1]['energy_margin_J']>0

def test_csv_contains_both_idealized_concepts():
 with (OUT/f'{CASE}.csv').open() as f: rows=list(csv.DictReader(f))
 assert len(rows)==160 and {r['concept'] for r in rows}=={'hydraulic_damper_idealized','controlled_crush_element_idealized'}

def test_report_disclaims_component_and_vehicle_validation():
 t=(ROOT/'docs/mechanical'/f'{CASE}.md').read_text().lower()
 assert 'courbes sont idéalisées' in t and 'aucun concept' in t and 'autorisé pour lever' in t
