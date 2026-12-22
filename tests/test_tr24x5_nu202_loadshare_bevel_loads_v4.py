import importlib.util
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_nu202_loadshare_bevel_loads_v4.py"
OUTPUT = ROOT / "simulation/results/tr24x5_nu202_loadshare_bevel_loads_v4/tr24x5_nu202_loadshare_bevel_loads_v4.json"
REFERENCE = ROOT / "simulation/results/tr24x5_nu202_loadshare_bevel_loads_v3/tr24x5_nu202_loadshare_bevel_loads_v3.json"
LOADSHARE = ROOT / "simulation/results/tr24x5_twin_screw_loadshare_v1/tr24x5_twin_screw_loadshare_v1.json"


def _load_module():
    spec = importlib.util.spec_from_file_location("loadshare_bevel_v4_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_v4_rebuilds_all_48_load_groups_and_384_orientation_scenarios():
    data = _read_json(OUTPUT)
    assert data["study"] == "tr24x5_nu202_loadshare_bevel_loads_v4"
    assert "RECALCULATED" in data["status"]
    assert len(data["load_case_summary"]) == 48
    assert len(data["axial_sign_sweep"]) == 96
    assert len(data["scenarios"]) == 384
    assert data["parameters"]["scenario_count"] == 384
    assert data["parameters"]["orientation_cases_per_load_split"] == 8


def test_v4_uses_all_twelve_source_splits_for_both_reference_payloads():
    data = _read_json(OUTPUT)
    source = _read_json(LOADSHARE)
    expected = source["selected_gear_load_split_cases"]
    assert len(expected) == 24
    for gear_case, payload in data["parameters"]["payload_reference_by_gear_case_kg"].items():
        rows = [r for r in data["load_case_summary"] if r["case_id"] == gear_case]
        assert len(rows) == 12
        assert {r["load_share_case_id"] for r in rows} == {
            r["case_id"] for r in expected if r["payload_mass_kg"] == payload
        }
        for row in rows:
            assert math.isclose(row["left_torque_share"] + row["right_torque_share"], 1.0, abs_tol=1e-12)
            assert row["payload_reference_kg"] == payload


def test_v4_branch_torques_preserve_total_cross_shaft_torque():
    data = _read_json(OUTPUT)
    gear = _read_json(ROOT / "simulation/results/tr24x5_bevel_ratio_architectures_v2/tr24x5_bevel_ratio_architectures_v2.json")
    architecture = next(a for a in gear["architectures"] if a["architecture_id"] == "reduction_at_two_lateral_outputs" and a["module_mm"] == 1.5)
    totals = {c["case_id"]: c["crossshaft_torque_total_Nm"] for c in architecture["load_cases"]}
    for row in data["load_case_summary"]:
        branch_rows = [s for s in data["scenarios"] if s["case_id"] == row["case_id"] and s["load_share_case_id"] == row["load_share_case_id"]]
        first = branch_rows[0]
        assert math.isclose(first["left_branch_torque_Nm"] + first["right_branch_torque_Nm"], totals[row["case_id"]], rel_tol=1e-12)
        assert math.isclose(first["left_branch_torque_Nm"] / totals[row["case_id"]], row["left_torque_share"], rel_tol=1e-12)


def test_v4_sign_envelope_covers_both_drive_and_radial_directions():
    data = _read_json(OUTPUT)
    assert set(data["parameters"]["drive_senses"]) == {-1, 1}
    assert {tuple(x) for x in data["parameters"]["radial_force_sign_options"]} == {
        (-1, -1), (-1, 1), (1, -1), (1, 1)
    }
    for summary in data["load_case_summary"]:
        rows = [s for s in data["scenarios"] if s["case_id"] == summary["case_id"] and s["load_share_case_id"] == summary["load_share_case_id"]]
        assert len(rows) == 8
        assert {s["drive_sense"] for s in rows} == {-1, 1}


def test_v4_reproduces_preserved_v3_scenarios_without_numerical_drift():
    new = _read_json(OUTPUT)
    old = _read_json(REFERENCE)
    old_by_id = {row["scenario_id"]: row for row in old["scenarios"]}
    new_by_id = {row["scenario_id"]: row for row in new["scenarios"]}
    assert old_by_id.keys() == new_by_id.keys()
    numeric_fields = (
        "left_branch_torque_Nm", "right_branch_torque_Nm",
        "central_7204_pair_external_radial_resultant_N", "maximum_local_7204_reaction_N",
        "nu202_minimum_load_N", "nu202_left_reaction_over_minimum",
        "nu202_right_reaction_over_minimum", "maximum_root_von_mises_MPa_at_Kts3",
    )
    for scenario_id, old_row in old_by_id.items():
        new_row = new_by_id[scenario_id]
        for field in numeric_fields:
            assert math.isclose(new_row[field], old_row[field], rel_tol=0.0, abs_tol=1e-12)
        assert new_row["support_reactions_N"] == old_row["support_reactions_N"]
        assert new_row["critical_root"] == old_row["critical_root"]


def test_v4_group_and_axial_outputs_match_preserved_v3_reference():
    new = _read_json(OUTPUT)
    old = _read_json(REFERENCE)
    for key in ("load_case_summary", "axial_sign_sweep"):
        assert len(new[key]) == len(old[key])
        for old_row, new_row in zip(old[key], new[key]):
            for field, value in old_row.items():
                assert new_row[field] == value, (key, field, old_row, new_row)


def test_v4_manifest_fingerprints_all_recomputation_inputs():
    data = _read_json(OUTPUT)
    module = _load_module()
    for key in (
        "mean_diameter_bevel_architecture_screen", "V3_assembly_metadata",
        "twin_screw_loadshare_model_and_cases", "variable_section_shaft_model",
    ):
        entry = data["inputs"][key]
        path = ROOT / entry["path"]
        assert path.is_file()
        assert module.sha256_file(path) == entry["sha256"]


def test_v4_retains_open_engineering_and_safety_gates():
    data = _read_json(OUTPUT)
    assert data["status"].endswith("NOT_DESIGN_RELEASE")
    text = " ".join(data["limitations"]).lower()
    assert "tooth" in text and "manufactured or tested" in text and "no vehicle has been lifted" in text
    assert "not a bearing selection" in text
