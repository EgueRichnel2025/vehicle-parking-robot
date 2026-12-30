# SPDX-License-Identifier: Apache-2.0
"""Regression checks for the V3-derived Mecanum roller contact screen."""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
EXPORTER = ROOT / "cad/robot/tools/export_compact_v2_mecanum_roller_contact_mesh_v1.py"
SIMULATOR = ROOT / "simulation/experiments/mobility/simulate_compact_v2_mecanum_roller_ground_contact_v1.py"
MESH = ROOT / "assets/meshes/mecanum/compact_v2_mecanum_roller_contact_v1.obj"
MESH_REPORT = ROOT / "simulation/results/compact_v2_mecanum_roller_contact_mesh_v1.json"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_roller_ground_contact_v1.json"
CSV_REPORT = ROOT / "simulation/results/compact_v2_mecanum_roller_ground_contact_v1.csv"
DOC = ROOT / "docs/mechanical/compact-v2-mecanum-roller-ground-contact-screen-v1.md"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def mesh_data() -> dict:
    return json.loads(MESH_REPORT.read_text(encoding="utf-8"))


def report_data() -> dict:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_exporter_and_simulation_documented_sources_exist():
    assert SCENE.is_file()
    assert EXPORTER.is_file()
    assert SIMULATOR.is_file()
    assert DOC.is_file()


def test_exported_mesh_is_provenanced_and_matches_the_current_v3_scene():
    export = mesh_data()
    assert MESH.is_file() and MESH.stat().st_size > 10_000
    assert export["status"] == "EXPORTED_DERIVED_GEOMETRY_PROXY_NOT_PHYSICAL"
    assert export["source_scene_unchanged"] is True
    assert export["physical_component"] is False
    assert export["source_scene_sha256"] == sha256(SCENE)
    assert export["obj_sha256"] == sha256(MESH)
    assert export["source_mesh_vertices"] == 1200
    assert export["source_mesh_faces"] == 1200
    assert export["roller_skew_angle_deg"] == 45.0
    assert math.isclose(export["roller_axis_length_mm"], 25.9932452764, abs_tol=1e-7)
    assert export["manufacturing_release_authorized"] is False


def test_obj_mesh_dimensions_are_in_metres_and_match_the_barrel_envelope():
    vertices = [
        tuple(float(value) for value in line.split()[1:4])
        for line in MESH.read_text(encoding="utf-8").splitlines()
        if line.startswith("v ")
    ]
    assert len(vertices) == 1200
    bounds = [
        (min(vertex[axis] for vertex in vertices), max(vertex[axis] for vertex in vertices))
        for axis in range(3)
    ]
    sizes = [upper - lower for lower, upper in bounds]
    assert sizes[0] == pytest.approx(0.018, abs=2e-6)
    assert sizes[1] == pytest.approx(0.018, abs=2e-6)
    assert sizes[2] == pytest.approx(0.0259932453, abs=2e-7)


def test_contact_screen_covers_complete_40_degree_period_for_both_hands_and_loads():
    report = report_data()
    assert report["audit"] == "compact_v2_mecanum_roller_ground_contact_v1"
    assert report["status"] == "MUJOCO_STATIC_ROLLER_CONTACT_DISTRIBUTION_SCREEN_NOT_PHYSICAL_VALIDATION"
    assert report["scenario_count"] == 324
    assert report["model"]["phase_step_deg"] == 0.5
    assert report["model"]["phase_interval_deg"] == [0.0, 40.0]
    assert report["model"]["phase_periodicity_basis"].startswith("nine identical rollers")
    assert report["model"]["roller_inertia_diagonal_kg_m2"] == [4e-6, 4e-6, 2.43e-6]
    assert set(report["group_summaries"]) == {
        "RIGHT:front_provisional", "RIGHT:rear_provisional",
        "LEFT:front_provisional", "LEFT:rear_provisional",
    }
    assert all(summary["phase_count"] == 81 for summary in report["group_summaries"].values())
    assert len(report["cases"]) == 324


def test_all_cases_recover_the_imposed_vertical_reaction_and_remain_numerically_settled():
    report = report_data()
    for case in report["cases"]:
        assert case["equilibrium_screen_pass"] is True
        assert abs(case["normal_load_balance_error_percent"]) < 0.001
        assert abs(case["vertical_support_speed_mm_s"]) < 0.02
        assert len(case["roller_normal_loads_n"]) == 9
        assert len(case["roller_contact_sample_counts"]) == 9
        assert all(value >= 0.0 for value in case["roller_normal_loads_n"])
        assert math.isclose(
            sum(case["roller_normal_loads_n"]),
            case["measured_total_normal_load_n"],
            rel_tol=1e-10,
            abs_tol=1e-8,
        )
        assert math.isclose(
            case["measured_total_normal_load_n"],
            case["target_normal_load_n"],
            rel_tol=1e-5,
            abs_tol=0.01,
        )


def test_rigid_contact_screen_finds_one_or_two_active_rollers_and_symmetric_handoff():
    report = report_data()
    for hand in ("RIGHT", "LEFT"):
        for load_case in ("front_provisional", "rear_provisional"):
            group = [
                case for case in report["cases"]
                if case["handedness"] == hand and case["load_case"] == load_case
            ]
            assert sum(case["active_roller_count"] == 1 for case in group) == 80
            assert sum(case["active_roller_count"] == 2 for case in group) == 1
            handoff = next(case for case in group if case["wheel_phase_deg"] == 10.0)
            assert handoff["active_roller_indices"] == [6, 7]
            assert handoff["maximum_roller_load_share_percent"] == pytest.approx(50.0, abs=0.01)
            assert handoff["maximum_simultaneous_contact_rollers"] == 2
            assert all(
                case["active_roller_count"] == 1
                for case in group if case["wheel_phase_deg"] != 10.0
            )


def test_left_and_right_chiralities_are_mirror_symmetric_for_normal_contact():
    report = report_data()
    right = {
        (case["load_case"], case["wheel_phase_deg"]): case
        for case in report["cases"] if case["handedness"] == "RIGHT"
    }
    left = {
        (case["load_case"], case["wheel_phase_deg"]): case
        for case in report["cases"] if case["handedness"] == "LEFT"
    }
    assert right.keys() == left.keys()
    for key in right:
        assert right[key]["roller_normal_loads_n"] == pytest.approx(
            left[key]["roller_normal_loads_n"], abs=1e-6,
        )


def test_csv_rows_match_json_cases_and_release_flags_remain_closed():
    report = report_data()
    with CSV_REPORT.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == len(report["cases"]) == 324
    assert report["authorizations"] == {
        "roller_contact_capacity_validated": False,
        "pin_strength_validated": False,
        "mecanum_traction_validated": False,
        "loaded_motion_authorized": False,
        "manufacturing_release_authorized": False,
    }
    assert any("convex collision representation" in item for item in report["limitations"])
    assert any("provisional reactions" in item for item in report["limitations"])
    assert any("support-body mass is chosen" in item for item in report["limitations"])
