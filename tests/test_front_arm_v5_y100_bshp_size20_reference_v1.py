import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/front_arm_v5_y100_bshp_size20_reference_v1.json"


def test_v1_reference_screen_is_preserved_but_marked_superseded():
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    assert data["status"] == "SUPERSEDED_DIMENSION_AXIS_MAPPING_ERROR"
    assert data["superseded_by"] == "front_arm_v5_y100_bshp_size20_reference_v2.json"
    assert data["critical_erratum"]["do_not_use_v1_comparisons_for_design"] is True
    assert all(value is False for value in data["authorization"].values())
