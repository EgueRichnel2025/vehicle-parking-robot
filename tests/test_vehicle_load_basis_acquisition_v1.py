import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / "cad/reports/vehicle/vehicle_load_basis_acquisition_v1.json"
TEMPLATE = ROOT / "cad/reports/vehicle/vehicle_four_corner_weighing_template_v1.csv"
DOC = ROOT / "docs/mechanical/vehicle-load-basis-and-measurement-protocol-v1.md"

def test_published_curb_mass_is_not_gvwr_or_measured_wheel_load():
    d = json.loads(RECORD.read_text(encoding="utf-8"))
    assert d["published_reference"]["curb_mass_kg_range_approx"] == [1236, 1301]
    assert "not GVWR" in d["published_reference"]["scope"]
    assert d["regulatory_limits"] == {"gvwr_kg": None, "front_gawr_kg": None, "rear_gawr_kg": None}
    assert d["measured_vehicle"]["four_corner_wheel_loads_N"] is None

def test_legacy_load_inputs_remain_unverified():
    d = json.loads(RECORD.read_text(encoding="utf-8"))
    h = d["historical_hypotheses"]
    assert h["vehicle_mass_kg"] == {"value": 1600.0, "verified": False}
    assert h["front_rear_distribution"] == {"value": [0.6, 0.4], "verified": False}
    assert h["dynamic_factor"] == {"value": 1.5, "verified": False}
    assert h["two_arm_uneven_share"] == {"value": [0.6, 0.4], "verified": False}

def test_measurement_template_has_four_wheel_channels_and_is_blank():
    with TEMPLATE.open(newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    assert len(rows) == 1
    assert all(name in rows[0] for name in ("wheel_load_FL_N", "wheel_load_FR_N", "wheel_load_RL_N", "wheel_load_RR_N"))

def test_no_safety_release_is_authorized():
    d = json.loads(RECORD.read_text(encoding="utf-8"))
    assert set(d["gates"].values()) == {"BLOCKED"}
    assert all(value is False for value in d["authorizations"].values())
    assert "ne vaut ni GVWR" in DOC.read_text(encoding="utf-8") or "ne vaut ni GVWR" in (ROOT / "docs/project/specifications/vehicle-reference-parameters.md").read_text(encoding="utf-8")
