# SPDX-License-Identifier: Apache-2.0
"""Regression checks for the equivalent vertical roller-support compliance screen."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
MESH = ROOT / "assets/meshes/mecanum/compact_v2_mecanum_roller_contact_v1.obj"
MESH_REPORT = ROOT / "simulation/results/compact_v2_mecanum_roller_contact_mesh_v1.json"
RIGID_REPORT = ROOT / "simulation/results/compact_v2_mecanum_roller_ground_contact_v1.json"
SCRIPT = ROOT / "simulation/experiments/mobility/simulate_compact_v2_mecanum_equivalent_support_compliance_v1.py"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_equivalent_support_compliance_v1.json"
CSV_REPORT = ROOT / "simulation/results/compact_v2_mecanum_equivalent_support_compliance_v1.csv"
DOC = ROOT / "docs/mechanical/compact-v2-mecanum-equivalent-support-compliance-v1.md"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def report_data() -> dict:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def case_rows() -> list[dict]:
    with CSV_REPORT.open(newline="", encoding="utf-8") as stream:
        raw_rows = list(csv.DictReader(stream))
    rows = []
    list_columns = {
        "active_roller_indices", "roller_normal_reactions_n",
        "roller_support_deflections_mm", "roller_first_touch_centre_heights_mm",
    }
    float_columns = {
        "support_stiffness_n_per_m", "support_stiffness_n_per_mm",
        "target_normal_load_n", "wheel_phase_deg", "max_roller_normal_reaction_n",
        "max_roller_load_share_percent", "concentration_factor_vs_equal_nine_way",
        "equivalent_support_sink_mm", "loaded_wheel_centre_height_mm",
        "total_normal_reaction_n", "normal_load_balance_error_percent",
    }
    for raw in raw_rows:
        row = dict(raw)
        for key in list_columns:
            row[key] = json.loads(row[key])
        for key in float_columns:
            row[key] = float(row[key])
        row["active_roller_count"] = int(row["active_roller_count"])
        row["equilibrium_screen_pass"] = row["equilibrium_screen_pass"] == "True"
        rows.append(row)
    return rows


def test_source_artifacts_and_documented_runner_exist():
    assert SCENE.is_file()
    assert MESH.is_file()
    assert MESH_REPORT.is_file()
    assert RIGID_REPORT.is_file()
    assert SCRIPT.is_file()
    assert DOC.is_file()


def test_derived_mesh_and_rigid_reference_share_the_current_scene_provenance():
    mesh = json.loads(MESH_REPORT.read_text(encoding="utf-8"))
    rigid = json.loads(RIGID_REPORT.read_text(encoding="utf-8"))
    report = report_data()
    assert sha256(SCENE) == mesh["source_scene_sha256"]
    assert sha256(MESH) == mesh["obj_sha256"]
    assert report["source"]["scene_sha256"] == mesh["source_scene_sha256"]
    assert report["source"]["roller_mesh_sha256"] == mesh["obj_sha256"]
    assert report["source"]["rigid_contact_reference_sha256"] == sha256(RIGID_REPORT)
    assert rigid["source"]["scene_sha256"] == report["source"]["scene_sha256"]
    assert report["source"]["source_physical_component"] is False


def test_full_phase_handedness_load_and_stiffness_grid_is_present():
    report = report_data()
    rows = case_rows()
    assert report["audit"] == "compact_v2_mecanum_equivalent_support_compliance_v1"
    assert report["status"] == "PARAMETRIC_EQUIVALENT_VERTICAL_SUPPORT_SPRING_SCREEN_NOT_PHYSICAL_VALIDATION"
    assert report["scenario_count"] == report["detailed_case_rows"] == 2916
    assert report["detailed_case_csv"] == str(CSV_REPORT.relative_to(ROOT))
    assert report["model"]["phase_interval_deg"] == [0.0, 40.0]
    assert report["model"]["phase_step_deg"] == 0.5
    assert len(report["model"]["support_stiffness_values_n_per_m"]) == 9
    assert len(rows) == 2916
    assert set(row["handedness"] for row in rows) == {"LEFT", "RIGHT"}
    assert set(row["load_case"] for row in rows) == {"front_provisional", "rear_provisional"}


def test_each_case_balances_the_prescribed_wheel_reaction():
    report = report_data()
    rows = case_rows()
    assert report["all_equilibrium_screens_pass"] is True
    for row in rows:
        assert row["equilibrium_screen_pass"] is True
        assert row["normal_load_balance_error_percent"] == pytest.approx(0.0, abs=1e-10)
        assert row["total_normal_reaction_n"] == pytest.approx(row["target_normal_load_n"], rel=1e-10)
        assert len(row["roller_normal_reactions_n"]) == 9
        assert len(row["roller_support_deflections_mm"]) == 9
        assert all(value >= 0.0 for value in row["roller_normal_reactions_n"])
        assert all(value >= 0.0 for value in row["roller_support_deflections_mm"])
        assert sum(row["roller_normal_reactions_n"]) == pytest.approx(row["target_normal_load_n"], rel=1e-10)


def test_high_stiffness_limit_reproduces_the_rigid_mujoco_phase_counts():
    report = report_data()
    comparison = report["high_stiffness_rigid_limit_comparison"]
    rigid = json.loads(RIGID_REPORT.read_text(encoding="utf-8"))
    assert len(comparison) == 4
    for key, value in comparison.items():
        assert value["matches_rigid_mujoco_source_counts"] is True
        assert value["high_stiffness_phase_cases_by_active_roller_count"] == value[
            "rigid_mujoco_phase_cases_by_active_roller_count"
        ]
        baseline = [
            row for row in rigid["cases"]
            if f"{row['handedness']}:{row['load_case']}" == key
        ]
        assert len(baseline) == 81
        assert value["high_stiffness_phase_cases_by_active_roller_count"] == {"1": 80, "2": 1}


def test_low_stiffness_scenarios_spread_load_but_show_large_equivalent_sink():
    report = report_data()
    front = report["group_summaries"]["100000N_per_m:RIGHT:front_provisional"]
    rear = report["group_summaries"]["100000N_per_m:RIGHT:rear_provisional"]
    assert front["phase_cases_by_active_roller_count"] == {"2": 23, "3": 58}
    assert rear["phase_cases_by_active_roller_count"] == {"2": 48, "3": 33}
    assert front["maximum_roller_load_share_percent"] < 60.0
    assert rear["maximum_roller_load_share_percent"] < 60.0
    assert front["maximum_equivalent_support_sink_mm"] > 9.0
    assert rear["maximum_equivalent_support_sink_mm"] > 7.0


def test_left_and_right_chiralities_have_mirrored_normal_reaction_results():
    rows = case_rows()
    right = {
        (row["support_stiffness_n_per_m"], row["load_case"], row["wheel_phase_deg"]): row
        for row in rows if row["handedness"] == "RIGHT"
    }
    left = {
        (row["support_stiffness_n_per_m"], row["load_case"], row["wheel_phase_deg"]): row
        for row in rows if row["handedness"] == "LEFT"
    }
    assert right.keys() == left.keys()
    for key in right:
        assert right[key]["roller_normal_reactions_n"] == pytest.approx(
            left[key]["roller_normal_reactions_n"], abs=1e-5,
        )
        assert right[key]["equivalent_support_sink_mm"] == pytest.approx(
            left[key]["equivalent_support_sink_mm"], abs=1e-7,
        )


def test_csv_matches_json_metadata_and_authorizations_remain_closed():
    report = report_data()
    rows = case_rows()
    assert len(rows) == report["scenario_count"] == 2916
    assert report["authorizations"] == {
        "roller_load_sharing_validated": False,
        "pin_strength_validated": False,
        "bearing_selection_authorized": False,
        "structural_analysis_authorized": False,
        "loaded_motion_authorized": False,
        "manufacturing_release_authorized": False,
    }
    assert report["model"]["stiffness_values_are_measured"] is False
    assert any("linear spring per roller" in item for item in report["limitations"])
