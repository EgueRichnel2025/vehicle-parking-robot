import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_v5_v8_interface_disposition_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_disposition_audit_reconciles_geometry_without_claiming_integration():
    data = report()
    assert data["audit"] == "compact_v2_v5_v8_interface_disposition_v1"
    assert data["status"] == "P2_GEOMETRIC_RELIEF_VERIFIED_IN_ISOLATED_V8_SCENARIO_HOST_MISMATCH_AND_ACCESS_UNRESOLVED"
    assert data["all_checks_passed"] is True
    assert data["selected_compact_v2_architecture"]["architecture_id"] == "RAISED_PIVOT_TELESCOPIC_SIDEWALL_ARM"


def test_v5_open_u_and_v8_closed_rhs_are_not_directly_substitutable():
    item = report()["host_section_comparison"]
    assert item["v5_outer_envelope_width_height_mm"] == [54.0, 16.0]
    assert item["v5_nominal_wall_mm_in_builder"] == 2.0
    assert item["v5_is_open_section"] is True
    assert item["v5_physical_measurement"] is False
    assert item["v8_outer_envelope_width_height_mm"] == [76.0, 88.0]
    assert item["v8_wall_mm_scenario"] == 4.5
    assert item["v8_is_closed_section"] is True
    assert item["v8_physical_measurement"] is False
    assert item["width_difference_v5_minus_v8_mm"] == -22.0
    assert item["height_difference_v5_minus_v8_mm"] == -72.0
    assert item["direct_section_substitution_possible"] is False
    assert item["direct_part_correspondence"] is False


def test_static_weld_relief_is_verified_only_for_the_isolated_variant():
    item = report()["static_saddle_weld_relief"]
    assert item["original_v8_assembly_status"] == "assembled_but_saddle_weld_interference_detected_redesign_required"
    assert item["relief_variant_status"] == "GEOMETRIC_RELIEF_SCENARIO_CREATED_PENDING_INDEPENDENT_REOPEN_VALIDATION"
    assert item["independent_reopen_validation_status"] == "INDEPENDENT_REOPEN_GEOMETRY_SCREEN_PASSED_NOT_ENGINEERING_RELEASE"
    assert item["static_intersection_screen_passed_for_isolated_variant"] is True
    assert max(item["pair_intersection_residuals_mm3"].values()) < item["numeric_tolerance_mm3"]
    assert "not a weld preparation" in item["interpretation"]


def test_access_and_installation_sequences_remain_unresolved():
    item = report()["assembly_and_access"]
    assert item["side_access_probe_count"] == 50
    assert item["side_access_probe_hits"] == 50
    assert item["all_probes_cross_saddle_wall"] is True
    assert set(item["installation_paths"]) == {
        "axial_from_minus_x", "vertical_from_below", "lateral_from_minus_y"
    }
    assert all(not path["collision_free_to_final_pose"] for path in item["installation_paths"].values())
    assert all(path["final_pose_below_intersection_tolerance"] for path in item["installation_paths"].values())
    assert "no complete six-degree-of-freedom" in item["scope_limit"]


def test_p1_dependency_and_all_engineering_authorizations_remain_blocked():
    data = report()
    assert data["p1_dependency"]["status"] == "P1_BLOCKED_PHYSICAL_CHASSIS_METROLOGY_AND_VERIFIED_LOAD_BASIS_MISSING"
    assert set(data["p1_dependency"]["blockers"]) == {
        "P1_ROBOT_HOST_MEMBER_METROLOGY", "P1_VERIFIED_VEHICLE_AND_DESIGN_LOAD_BASIS"
    }
    assert all(value is False for value in data["authorizations"].values())
    assert data["disposition"]["v8_to_v5_adapter"] == "NOT_STARTED_NOT_AUTHORIZED"


def test_source_report_hashes_match_the_audited_inputs():
    for source in report()["source_reports"].values():
        path = ROOT / source["path"]
        assert path.is_file()
        assert hashlib.sha256(path.read_bytes()).hexdigest() == source["sha256"]


def test_project_task_register_remains_a_well_formed_csv_and_links_the_disposition():
    path = ROOT / "docs/project/project-task-register-v1.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.reader(stream))
    assert rows
    assert all(len(row) == len(rows[0]) for row in rows)
    rob07 = next(row for row in rows[1:] if row[0] == "ROB-07")
    assert rob07[3] == "PARTIAL"
    assert "compact-v2-v5-v8-interface-disposition-v1.md" in rob07[-1]
    assert "compact_v2_v5_v8_interface_disposition_v1.json" in rob07[-1]
