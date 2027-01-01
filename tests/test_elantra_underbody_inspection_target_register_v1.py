"""Tests for the non-geometric Elantra underbody inspection target register."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "cad/vehicle/tools/build_elantra_underbody_inspection_target_register_v1.py"
SOURCE = ROOT / "cad/reports/robot/underbody_component_collision_report_v1_1.json"
SPEC = importlib.util.spec_from_file_location("elantra_inspection_target_register", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def source_report():
    return json.loads(SOURCE.read_text(encoding="utf-8"))


def register(tracked=None):
    return MODULE.build_register(source_report(), tracked or set())


def test_register_contains_all_25_targets_but_no_physical_observations():
    data = register()
    assert data["component_target_count"] == 25
    assert len(data["targets"]) == 25
    assert data["status"] == "INSPECTION_PLAN_ONLY_NOT_PHYSICAL_INVENTORY"
    assert data["geometry_copied_from_source"] is False
    assert data["physical_observations_present"] is False
    assert data["clearance_authority"] is False
    assert all(target["inspection_status"] == "NOT_INSPECTED" for target in data["targets"])
    assert all(target["numeric_measurements"] == [] for target in data["targets"])


def test_proxy_geometry_fields_are_never_carried_forward():
    data = register()
    forbidden = {
        "centerline", "radius_mm", "shape", "position", "coordinates", "xyz",
        "dimensions", "diameter", "width_mm", "height_mm", "length_mm",
    }

    def walk(value):
        if isinstance(value, dict):
            for key, item in value.items():
                assert key not in forbidden
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(data)


def test_source_confidence_and_fitment_status_are_preserved_not_promoted():
    data = register()
    target = next(t for t in data["targets"] if t["target_id"] == "front_subframe_front_crossmember")
    assert target["source_report_confidence_class"] == "topology_supported_position_assumed"
    assert target["variant_fitment_status_from_source_report"] == "variant_fitment_confirmed"
    assert target["geometry_authority"] == "NONE"
    assert "section" in target["source_report_geometry_status"]


def test_unresolved_identity_source_keys_are_explicit():
    data = register()
    unresolved = set(data["summary"]["unresolved_identity_source_keys"])
    assert unresolved == {
        "engine_room_under_cover_service_reference",
        "exact_se_parts_catalog",
        "rear_torsion_beam_service_reference",
    }
    target = next(t for t in data["targets"] if t["target_id"] == "front_under_cover_left")
    assert set(target["unresolved_identity_source_keys"]) == {"exact_se_parts_catalog", "engine_room_under_cover_service_reference"}


def test_photo_tracking_distinguishes_git_presence_from_sparse_materialization():
    report = source_report()
    path = "assets/references/underbody_photos/cn7_front_underbody_workshop_reference.jpg"
    data = MODULE.build_register(report, {path})
    target = next(t for t in data["targets"] if t["target_id"] == "front_subframe_front_crossmember")
    photo = next(p for p in target["photo_references"] if p["repo_path"] == path)
    assert photo["repository_tracking"] == "TRACKED"
    assert photo["working_tree_materialization"] in {
        "PRESENT", "NOT_MATERIALIZED_OR_NOT_PRESENT_IN_WORKTREE"
    }
    assert path in data["summary"]["photo_refs_not_materialized_due_to_sparse_checkout"] or photo["working_tree_materialization"] == "PRESENT"


def test_missing_photo_and_part_references_are_reported_without_invention():
    data = register()
    assert set(data["summary"]["targets_without_photo_reference"]) == {
        "center_exhaust_pipe_rear", "rear_muffler", "rear_torsion_beam"
    }
    assert set(data["summary"]["targets_without_oem_part_candidate"]) == {
        "front_steering_rack", "front_stabilizer_bar", "front_engine_sump_guard"
    }


def test_part_candidates_retain_source_url_and_fitment_status():
    data = register()
    target = next(t for t in data["targets"] if t["target_id"] == "front_left_lower_arm_outer")
    candidate = target["oem_part_candidates"][0]
    assert candidate["part_number"] == "54500-AA100"
    assert candidate["fitment_status_from_source_report"] == "variant_fitment_confirmed"
    assert candidate["source_url"].startswith("https://")


def test_generator_is_deterministic_and_does_not_mutate_source():
    original = SOURCE.read_bytes()
    a = MODULE.build_register(source_report(), set())
    b = MODULE.build_register(source_report(), set())
    assert a == b
    assert SOURCE.read_bytes() == original


def test_source_report_must_have_component_models():
    bad = source_report()
    bad["component_models"] = []
    try:
        MODULE.build_register(bad, set())
    except ValueError as exc:
        assert "non-empty list" in str(exc)
    else:
        raise AssertionError("empty component model list must be rejected")
