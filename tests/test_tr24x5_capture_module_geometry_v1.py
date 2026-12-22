import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = "tr24x5_capture_module_geometry_screen_v1"
OUT = ROOT / "simulation/results" / CASE

def data():
    return json.loads((OUT / f"{CASE}.json").read_text(encoding="utf-8"))

def test_sweep_counts_and_unverified_reference():
    d = data()
    assert d["sweep"]["tooth_root_case_count"] == 100
    assert d["sweep"]["pin_case_count"] == 5
    assert d["sweep"]["clevis_case_count"] == 20
    assert d["sweep"]["shoe_case_count"] == 5
    assert d["load_verified"] is False
    assert d["equal_load_sharing_assumed"] is False
    with (OUT / f"{CASE}.csv").open(encoding="utf-8") as f:
        assert len(list(csv.DictReader(f))) == 130

def test_reference_is_from_energy_screen_not_rated_peak():
    d = data()
    assert math.isclose(d["capture_reference_force_N"], 65532.26371103356, rel_tol=1e-10)
    assert "not a measured or rated" in d["capture_reference_definition"]

def test_visual_candidate_arithmetic():
    c = data()["visualization_candidate_screen"]
    assert math.isclose(c["tooth_root"]["nominal_bending_MPa"], 49.1492, rel_tol=1e-4)
    assert math.isclose(c["tooth_root"]["nominal_rectangular_shear_MPa"], 81.9153, rel_tol=1e-4)
    assert math.isclose(c["pivot_pin"]["nominal_average_double_shear_MPa"], 72.429053483421, rel_tol=1e-6)
    assert c["clevis_ear"]["single_ear_fault_nominal_MPa"] > c["clevis_ear"]["two_ear_equal_share_nominal_MPa"]

def test_report_and_limits():
    text = (ROOT / "docs/mechanical" / f"{CASE}.md").read_text(encoding="utf-8").lower()
    assert "non vérifiée" in text
    assert "un seul module" in text
    assert "aucun véhicule ne doit être soulevé" in text


def test_blender_capture_module_exports_and_render_exist():
    concept = "tr24x5_capture_module_concept_v1"
    folder = ROOT / "cad/exports/robot" / concept
    meta = json.loads((folder / f"{concept}.json").read_text(encoding="utf-8"))
    assert (folder / f"{concept}.blend").stat().st_size > 100_000
    assert (folder / f"{concept}_assembly.obj").stat().st_size > 100_000
    assert (folder / f"{concept}_assembly.stl").stat().st_size > 100_000
    assert (ROOT / "assets/renders" / f"{concept}.png").stat().st_size > 100_000
    assert meta["status"] == "VISUAL_ARCHITECTURE_STUDY_NOT_A_MANUFACTURING_OR_STRENGTH_DESIGN"
    params = meta["study_parameters_mm"]
    assert params["tooth_visual_width"] == 60.0
    assert params["tooth_visual_height"] == 20.0
    assert params["pivot_pin_diameter"] == 24.0
    assert params["visual_absorber_stroke_reference_mm"] == 20.0

def test_cad_includes_absorber_and_positive_end_stop_placeholders():
    concept = "tr24x5_capture_module_concept_v1"
    folder = ROOT / "cad/exports/robot" / concept
    meta = json.loads((folder / f"{concept}.json").read_text(encoding="utf-8"))
    names = meta["objects"]
    assert "Floating catch carrier | guided slider block" in names
    assert "Energy absorber | hydraulic body visual envelope" in names
    assert "Energy absorber | piston rod visual envelope" in names
    assert "Positive end-stop shoulder | left" in names
    limitations = " ".join(meta["limitations"]).lower()
    assert "no damping coefficient" in limitations
    assert "no manufacturing" in limitations
