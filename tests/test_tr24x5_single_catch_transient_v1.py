import csv, json, math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
CASE = "tr24x5_single_catch_transient_v1"
OUT = ROOT / "simulation/results" / CASE
def test_outputs_and_case_count():
    d=json.loads((OUT/f"{CASE}.json").read_text())
    assert d["case_count"] == 120 and d["load_verified"] is False
    with (OUT/f"{CASE}.csv").open() as f: assert len(list(csv.DictReader(f))) == 120
def test_reference_case_stops_near_20mm():
    d=json.loads((OUT/f"{CASE}.json").read_text())
    r=next(x for x in d["example_8_25mm_gap_20mm_stroke"] if x["force_ratio_to_load"]==1.4125)
    assert r["stopped_within_stroke"]
    assert math.isclose(r["absorber_travel_mm"],20.0,abs_tol=0.08)
    assert abs(r["energy_residual_J"]) < 0.2
def test_low_force_ratio_exceeds_available_stroke():
    d=json.loads((OUT/f"{CASE}.json").read_text())
    r=next(x for x in d["example_8_25mm_gap_20mm_stroke"] if x["force_ratio_to_load"]==1.1)
    assert r["stroke_limit_reached"] and not r["stopped_within_stroke"]
def test_higher_force_reduces_stopping_travel():
    d=json.loads((OUT/f"{CASE}.json").read_text())
    rows=sorted(d["example_8_25mm_gap_20mm_stroke"],key=lambda x:x["force_ratio_to_load"])
    travels=[r["absorber_travel_mm"] for r in rows if r["stopped_within_stroke"]]
    assert travels and all(a>b for a,b in zip(travels,travels[1:]))
def test_report_disclaims_real_damper_and_vehicle_validation():
    t=(ROOT/"docs/mechanical"/f"{CASE}.md").read_text().lower()
    assert "modèle 1d" in t and "non vérifiée" in t and "aucun levage" in t
