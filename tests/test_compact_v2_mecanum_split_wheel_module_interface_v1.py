"""Regression checks for the selective Mecanum wheel-side interface screen."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_split_wheel_module_interface_v1.json"
DOC = ROOT / "docs/mechanical/compact-v2-mecanum-split-wheel-module-interface-v1.md"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def test_candidate_is_separate_and_source_scene_is_unchanged():
    data = report()
    source = ROOT / data["source_scene"]
    candidate = ROOT / data["candidate_scene"]
    assert data["source_scene_unchanged"] is True
    assert data["source_scene_sha256_before"] == data["source_scene_sha256_after"]
    assert sha256(source) == data["source_scene_sha256_before"]
    assert candidate.is_file()
    assert candidate.stat().st_size > 10_000_000
    assert candidate.resolve() != source.resolve()


def test_all_72_through_pins_and_all_8_drive_rings_clear_their_matching_base():
    audits = report()["exact_solid_audits"]
    pins = audits["through_pins"]
    rings = audits["drive_wheel_rings"]
    assert (pins["audited"], pins["positive_intersections"], pins["boolean_errors"]) == (72, 0, 0)
    assert (rings["audited"], rings["positive_intersections"], rings["boolean_errors"]) == (8, 0, 0)
    assert pins["total_positive_intersection_volume_mm3"] == 0
    assert rings["total_positive_intersection_volume_mm3"] == 0


def test_output_shaft_extension_is_closed_and_preserves_the_existing_rail_interference():
    data = report()
    audits = data["exact_solid_audits"]
    shafts = audits["extended_output_shafts"]
    assert (shafts["audited"], shafts["positive_intersections"], shafts["boolean_errors"]) == (8, 8, 0)
    assert abs(shafts["total_positive_intersection_volume_mm3"] - 115_981.9291) < 0.02
    assert abs(data["output_shaft_base_intersection_volume_delta_mm3"]) < 0.02
    extensions = data["shaft_extension"]["records"]
    assert len(extensions) == 8
    for row in extensions:
        assert abs(row["extension_added_mm"] - 6.5) < 0.05
        assert row["topology"]["closed_manifold"] is True
        assert row["topology"]["connected_components"] == 1


def test_fixed_gearboxes_remain_clear_and_all_shafts_fit_the_shifted_hub_rings():
    data = report()
    gearboxes = data["exact_solid_audits"]["fixed_gearbox_envelopes"]
    fit = data["shaft_to_hub_fit"]
    assert (gearboxes["audited"], gearboxes["positive_intersections"], gearboxes["boolean_errors"]) == (8, 0, 0)
    assert fit["audited"] == 8
    assert fit["geometric_fit_passes"] == 8
    assert fit["positive_radial_clearance_all"] is True
    assert fit["positive_axial_overlap_all"] is True
    assert fit["no_positive_boolean_intersection_all"] is True
    assert 0.09 <= fit["minimum_radial_clearance_mm"] <= 0.11
    assert fit["maximum_axis_offset_mm"] < 0.01
    assert 7.99 <= fit["minimum_axial_overlap_mm"] <= 8.01
    assert all(row["exact_shaft_hub_intersection"]["classification"] == "NO_POSITIVE_INTERSECTION"
               for row in fit["records"])


def test_global_surface_screen_has_no_new_pairs_and_removes_the_32_baseline_pairs():
    global_screen = report()["global_surface_screen"]
    assert global_screen["baseline"]["surface_overlap_pairs"] == 32
    assert global_screen["after_selective_shift"]["surface_overlap_pairs"] == 0
    assert global_screen["new_static_overlap_pairs"] == []
    assert global_screen["baseline_cross_module_overlap_pairs"] == 0
    assert global_screen["after_cross_module_overlap_pairs"] == 0
    assert global_screen["new_cross_module_overlap_pairs"] == []
    assert len(global_screen["removed_static_overlap_pairs"]) == 32


def test_structural_and_track_registration_gates_remain_blocked():
    data = report()
    decision = data["decision"]
    assert data["translation"]["wheel_side_module_outboard_shift_mm_per_side"] == 6.5
    assert data["translation"]["left_right_wheel_center_separation_change_mm"] == 13.0
    assert data["translation"]["gearboxes_and_controller_envelopes_moved"] is False
    assert data["translation"]["continuous_output_shafts_translated"] is False
    assert decision["track_width_registration_revalidated"] is False
    assert decision["structural_or_manufacturing_release"] is False
    assert decision["output_shaft_base_intersections_remain"] is True
    assert "ROB-02 and MOB-01 remain BLOCKED" in " ".join(data["limitations"])
    document = DOC.read_text(encoding="utf-8")
    assert "ROB-02 and MOB-01 BLOCKED" in document
    assert "No chassis holes" in document
    assert "vertex-derived nominal radial clearance estimate" in document
    assert "world-AABB axial overlap" in document
    assert any("Neither is an exact surface-distance" in item for item in data["limitations"])
