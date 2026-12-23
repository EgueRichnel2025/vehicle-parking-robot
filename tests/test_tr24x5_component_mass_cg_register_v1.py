import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULT = ROOT / "simulation/results/tr24x5_component_mass_cg_register_v1/tr24x5_component_mass_cg_register_v1.json"


def load_register():
    return json.loads(RESULT.read_text(encoding="utf-8"))


def test_register_establishes_only_supported_frame_member_cgs():
    data = load_register()
    groups = {row["role"]: row for row in data["frame_member_groups"]}
    assert groups["base_x"]["cg_xyz_mm"] == [0.0, 0.0, 35.0]
    assert groups["base_y"]["cg_xyz_mm"] == [0.0, 0.0, 35.0]
    assert groups["column"]["cg_xyz_mm"] == [0.0, 0.0, 600.0]
    assert groups["crosshead"]["cg_xyz_mm"] == [0.0, 0.0, 1100.0]
    assert all(row["cg_status"] == "GEOMETRY_DERIVED_IDEALIZED_MEMBER_GROUP" for row in groups.values())


def test_full_portal_frame_cg_range_is_finite_and_centered():
    data = load_register()
    cg = data["frame_aggregate_cg"]["cg_xyz_range_mm"]
    assert abs(cg["x"]["min"]) < 1e-8 and abs(cg["x"]["max"]) < 1e-8
    assert abs(cg["y"]["min"]) < 1e-8 and abs(cg["y"]["max"]) < 1e-8
    assert 300.0 < cg["z"]["min"] < 350.0
    assert 520.0 < cg["z"]["max"] < 560.0
    assert data["frame_aggregate_cg"]["case_count"] == 162
    assert data["frame_aggregate_cg"]["section_combinations"] == 27
    assert data["frame_aggregate_cg"]["extreme_cg_cases"]["minimum_z"]["case_id"]
    assert data["frame_aggregate_cg"]["extreme_cg_cases"]["maximum_z"]["case_id"]


def test_packaging_centres_are_never_substituted_for_physical_component_cgs():
    data = load_register()
    markers = data["cad_packaging_markers"]
    assert markers
    assert all(m["meaning"] == "PACKAGING_ENVELOPE_CENTER_NOT_COMPONENT_CG" for m in markers)
    rows = {row["item_id"]: row for row in data["inventory_components"]}
    assert rows["CARRIAGE_BODY"]["cg_xyz_mm"] is None
    assert rows["SCREW_PAIR"]["cg_xyz_mm"] == [-72.43453646941074, 0.0, 140.0]
    assert rows["CROSS_SHAFT"]["cg_xyz_mm"] == [163.0, 0.0, 140.0]
    assert rows["MOTOR_M400"]["cg_xyz_mm"] is None


def test_complete_assembly_cg_remains_explicitly_unresolved():
    data = load_register()
    assert data["assembly_cg"]["xyz_mm"] is None
    assert data["assembly_cg"]["status"] == "NOT_ESTABLISHED"
    assert "DO_NOT_CLAIM" in data["decision"]
