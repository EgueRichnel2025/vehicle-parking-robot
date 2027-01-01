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


def test_missing_source_keys_are_resolved_only_to_scope_limited_references():
    data = register()
    assert data["summary"]["unresolved_identity_source_keys"] == []
    assert data["summary"]["scope_limited_identity_source_keys"] == [
        "engine_room_under_cover_service_reference",
        "exact_se_parts_catalog",
        "rear_torsion_beam_service_reference",
    ]
    target = next(t for t in data["targets"] if t["target_id"] == "front_under_cover_left")
    assert target["unresolved_identity_source_keys"] == []
    assert set(target["scope_limited_identity_source_keys"]) == {
        "exact_se_parts_catalog", "engine_room_under_cover_service_reference"
    }


def test_located_source_references_keep_fitment_and_geometry_authority_unresolved():
    data = register()
    under_cover = next(t for t in data["targets"] if t["target_id"] == "front_under_cover_left")
    source = next(
        s for s in under_cover["identity_source_references"]
        if s["source_key"] == "exact_se_parts_catalog"
    )
    assert source["resolution_status"] == "REFERENCE_LOCATED_APPLICABILITY_UNRESOLVED"
    assert source["candidate_part_numbers"] == ["84217-AA000", "84227-AA000"]
    assert "Korea built" in source["limitations"]
    assert source["exact_build_fitment_confirmed"] is False
    assert source["geometry_authority"] == "NONE"

    rear = next(t for t in data["targets"] if t["target_id"] == "rear_torsion_beam")
    source = next(
        s for s in rear["identity_source_references"]
        if s["source_key"] == "rear_torsion_beam_service_reference"
    )
    assert source["part_catalog_url"].startswith("https://")
    assert source["candidate_part_numbers"] == ["55101-AAHY0"]
    assert "multi-link" in source["limitations"]
    assert source["exact_build_fitment_confirmed"] is False
    assert source["geometry_authority"] == "NONE"


def test_rear_torsion_beam_se_configuration_is_confirmed_without_geometry_authority():
    data = register()
    target = next(t for t in data["targets"] if t["target_id"] == "rear_torsion_beam")
    refs = {r["reference_id"]: r for r in target["vehicle_configuration_references"]}

    manufacturer = refs["hyundai_usa_2025_elantra_se_trim_specification"]
    assert manufacturer["source_type"] == "official_manufacturer_trim_specification"
    assert manufacturer["trim_column_order"] == [
        "SE", "SEL Sport", "SEL Convenience", "Limited", "N Line"
    ]
    assert manufacturer["se_configuration"]["rear_suspension"] == "COUPLED_TORSION_BEAM_AXLE"
    assert manufacturer["se_configuration"]["multi_link_rear_suspension"] == "NOT_AVAILABLE"
    assert manufacturer["se_configuration"]["engine_displacement_l"] == 2.0
    assert manufacturer["se_configuration"]["fuel_system"] == "MPI"
    assert manufacturer["se_configuration"]["transmission"] == "IVT"
    assert manufacturer["exact_vin_build_fitment_confirmed"] is False
    assert manufacturer["geometry_authority"] == "NONE"

    catalog = refs["2025_se_filtered_catalog_torsion_axle_candidate"]
    assert catalog["part_number"] == "55101-AAHY0"
    assert "2025 Hyundai Elantra SE 2.0L L4 Gas" in catalog["vehicle_scope"]
    assert "torsion axle" in catalog["supports"].lower()
    assert catalog["exact_vin_build_fitment_confirmed"] is False
    assert catalog["geometry_authority"] == "NONE"

    assert target["inspection_status"] == "NOT_INSPECTED"
    assert target["geometry_authority"] == "NONE"
    assert target["numeric_measurements"] == []


def test_front_suspension_se_configuration_is_confirmed_without_geometry_authority():
    data = register()
    target = next(t for t in data["targets"] if t["target_id"] == "front_stabilizer_bar")
    refs = {r["reference_id"]: r for r in target["vehicle_configuration_references"]}

    manufacturer = refs["hyundai_usa_2025_elantra_se_front_suspension_specification"]
    assert manufacturer["source_type"] == "official_manufacturer_trim_specification"
    assert manufacturer["trim_column_order"] == [
        "SE", "SEL Sport", "SEL Convenience", "Limited", "N Line"
    ]
    assert manufacturer["se_configuration"]["front_suspension"] == "MACPHERSON_STRUT_WITH_COIL_SPRINGS"
    assert manufacturer["se_configuration"]["front_stabilizer_bar"] == "STANDARD"
    assert manufacturer["exact_vin_build_fitment_confirmed"] is False
    assert manufacturer["geometry_authority"] == "NONE"

    catalog = refs["2025_se_filtered_catalog_front_stabilizer_candidate"]
    assert catalog["part_number"] == "54810-AA000"
    assert catalog["catalog_name"] == "Bar Assy-FR Stabilizer"
    assert "2025 Hyundai Elantra SE 2.0L L4 Gas" in catalog["vehicle_scope"]
    assert catalog["exact_vin_build_fitment_confirmed"] is False
    assert catalog["geometry_authority"] == "NONE"

    assert target["inspection_status"] == "NOT_INSPECTED"
    assert target["geometry_authority"] == "NONE"
    assert target["numeric_measurements"] == []


def test_service_manual_mirror_does_not_become_oem_geometry_authority():
    data = register()
    target = next(t for t in data["targets"] if t["target_id"] == "front_engine_sump_guard")
    source = next(
        s for s in target["identity_source_references"]
        if s["source_key"] == "engine_room_under_cover_service_reference"
    )
    assert source["source_type"] == "third_party_service_manual_mirror"
    assert "TechInfo" in source["limitations"]
    assert source["geometry_authority"] == "NONE"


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
    assert data["summary"]["targets_without_oem_part_candidate"] == [
        "front_engine_sump_guard"
    ]
    assert data["summary"]["targets_with_related_catalog_reference_only"] == [
        "front_engine_sump_guard"
    ]


def test_part_candidates_retain_source_url_and_fitment_status():
    data = register()
    target = next(t for t in data["targets"] if t["target_id"] == "front_left_lower_arm_outer")
    candidate = target["oem_part_candidates"][0]
    assert candidate["part_number"] == "54500-AA100"
    assert candidate["fitment_status_from_source_report"] == "variant_fitment_confirmed"
    assert candidate["source_url"].startswith("https://")


def test_secondary_catalog_part_candidates_keep_vin_and_geometry_limits():
    data = register()
    steering = next(t for t in data["targets"] if t["target_id"] == "front_steering_rack")
    steering_parts = {part["part_number"]: part for part in steering["oem_part_candidates"]}
    assert set(steering_parts) == {"56531-AA000", "56500-AA000"}
    assert steering_parts["56531-AA000"]["candidate_status"] == "VARIANT_CANDIDATE_NOT_VIN_VERIFIED"
    assert steering_parts["56531-AA000"]["exact_build_fitment_confirmed"] is False
    assert steering_parts["56531-AA000"]["geometry_authority"] == "NONE"
    assert "2.0L" in steering_parts["56531-AA000"]["fitment_statement"]

    stabilizer = next(t for t in data["targets"] if t["target_id"] == "front_stabilizer_bar")
    assert len(stabilizer["oem_part_candidates"]) == 1
    bar = stabilizer["oem_part_candidates"][0]
    assert bar["part_number"] == "54810-AA000"
    assert "without multi-link rear suspension" in bar["fitment_statement"]
    assert bar["exact_build_fitment_confirmed"] is False
    assert bar["geometry_authority"] == "NONE"


def test_related_under_cover_reference_is_not_promoted_to_sump_guard_identity():
    data = register()
    target = next(t for t in data["targets"] if t["target_id"] == "front_engine_sump_guard")
    assert target["oem_part_candidates"] == []
    assert len(target["related_catalog_references"]) == 2
    related_by_part = {item["part_number"]: item for item in target["related_catalog_references"]}
    related = related_by_part["29110-AA000"]
    assert related["reference_status"] == "RELATED_CATALOG_REFERENCE_NOT_EQUIVALENT_IDENTITY_UNCONFIRMED"
    assert related["exact_build_fitment_confirmed"] is False
    assert related["geometry_authority"] == "NONE"
    assert "not identified as an oil-sump guard" in related["limitations"]
    cross_checks = related["catalog_cross_checks"]
    assert len(cross_checks) == 2
    assert {item["part_number"] for item in cross_checks} == {"29110-AA000"}
    engine_catalog = next(item for item in cross_checks if "HyundaiPartsDeal" in item["source_name"])
    assert engine_catalog["catalog_name"] == "Panel Assy-Under Cover"
    assert "2.0L - NU PE / DOHC - MPI" in engine_catalog["fitment_statement"]
    assert engine_catalog["source_url"].startswith("https://")
    assert "VIN-specific" in engine_catalog["limitations"]
    oil_pan = related["distinguishing_part_reference"]
    assert oil_pan["part_number"] == "21510-2J150"
    assert oil_pan["catalog_name"] == "Oil Pan"
    assert "does not establish" in oil_pan["interpretation"]
    protector = related_by_part["21591-2J000"]
    assert protector["catalog_name"] == "Protector"
    assert protector["catalog_code"] == "21097"
    assert protector["reference_status"] == "RELATED_CATALOG_PROTECTOR_ROLE_UNRESOLVED"
    assert "2.0L - NU PE / DOHC - MPI / CVT 2WD" in protector["fitment_statement"]
    assert protector["part_detail_url"].startswith("https://")
    assert "2021-2026 Hyundai Elantra" in protector["part_detail_fitment"]
    diagram = protector["exploded_diagram_reference"]
    assert diagram["source_type"] == "SECONDARY_DEALER_CATALOG_EXPLODED_DIAGRAM"
    assert diagram["callout_code"] == "21097"
    assert diagram["corresponding_part_number"] == "21591-2J000"
    assert diagram["diagram_image_url"].startswith("https://")
    assert "21510 engine oil-pan assembly" in diagram["depicted_context"]
    assert diagram["visual_review_status"] == "REVIEWED_AS_EXPLODED_DIAGRAM_ONLY"
    visual = diagram["detailed_visual_observations"]
    assert "separate small component symbol" in visual["callout_21097_rendering"]
    assert "21510" in visual["oil_pan_callout"]
    assert visual["other_visible_hardware_callouts"] == ["1140EM", "1140FX"]
    assert "no specific" in visual["hardware_relationship"]
    assert visual["spatial_relationship_status"] == "SAME_EXPLODED_PANEL_ONLY_NO_INSTALLED_POSITION_INFERRED"
    assert visual["protected_component_status"] == "UNRESOLVED"
    assert visual["part_function_status"] == "UNRESOLVED"
    assert visual["visual_source_is_installed_photograph"] is False
    assert diagram["repository_copy_created"] is False
    assert diagram["public_redistribution"] == "NOT_CLEARED"
    assert diagram["metric_use"] is False
    assert diagram["geometry_authority"] == "NONE"
    assert protector["contrast_part_reference"]["part_number"] == "21591-2M800"
    assert "does not identify the protected component" in protector["candidate_target_relation"]
    assert protector["exact_build_fitment_confirmed"] is False
    assert protector["geometry_authority"] == "NONE"
    assert target["oem_part_candidates"] == []
    assert data["summary"]["targets_without_oem_part_candidate"] == ["front_engine_sump_guard"]
    assert data["summary"]["targets_with_related_catalog_reference_only"] == ["front_engine_sump_guard"]


def test_external_visual_references_do_not_count_as_inspection_photos():
    data = register()
    missing_photo_ids = {
        "center_exhaust_pipe_rear", "rear_muffler", "rear_torsion_beam"
    }
    assert set(data["summary"]["targets_without_photo_reference"]) == missing_photo_ids
    assert set(data["summary"]["targets_with_external_visual_references"]) == missing_photo_ids
    for target_id in missing_photo_ids:
        target = next(t for t in data["targets"] if t["target_id"] == target_id)
        assert target["photo_references"] == []
        assert target["inspection_status"] == "NOT_INSPECTED"
        assert target["geometry_authority"] == "NONE"
        assert target["external_visual_references"]


def test_external_visual_references_are_link_only_and_not_geometry_authority():
    data = register()
    for target in data["targets"]:
        for ref in target["external_visual_references"]:
            assert ref["source_url"].startswith("https://")
            assert ref["rights"]["rights_status"] == "THIRD_PARTY_RIGHTS_NOT_CLEARED"
            assert ref["rights"]["repository_copy_created"] is False
            assert ref["rights"]["public_redistribution"] == "NOT_CLEARED"
            assert ref["rights"]["metric_use"] is False
            assert ref["rights"]["geometry_authority"] == "NONE"


def test_copart_undercarriage_listing_is_not_treated_as_target_visible_photo():
    data = register()
    for target_id in ("center_exhaust_pipe_rear", "rear_muffler", "rear_torsion_beam"):
        target = next(t for t in data["targets"] if t["target_id"] == target_id)
        ref = next(
            r for r in target["external_visual_references"]
            if r["reference_id"] == "copart_2025_elantra_se_undercarriage_listing"
        )
        assert ref["visual_review_status"] == "LISTING_METADATA_ONLY"
        assert ref["target_visibility_status"] == "NOT_VISUALLY_VERIFIED_FOR_THIS_COMPONENT"
        assert "not accessible" in ref["limitations"]


def test_rear_torsion_beam_visual_refs_separate_service_schematic_and_removed_part_photo():
    data = register()
    target = next(t for t in data["targets"] if t["target_id"] == "rear_torsion_beam")
    by_id = {r["reference_id"]: r for r in target["external_visual_references"]}
    service = by_id["cn7_rear_torsion_beam_service_location_illustration"]
    assert service["media_type"] == "service_location_illustration"
    assert service["visual_review_status"] == "REVIEWED_AS_SERVICE_ILLUSTRATION"
    removed = by_id["ebay_2023_2026_elantra_removed_rear_axle_beam_gallery"]
    assert removed["media_type"] == "removed_component_photograph_listing"
    assert removed["target_visibility_status"] == "REMOVED_COMPONENT_NOT_INSTALLED"
    assert "Not an in-situ" in removed["limitations"]


def test_exhaust_exploded_diagram_does_not_establish_installed_pipe_or_muffler_geometry():
    data = register()
    for target_id in ("center_exhaust_pipe_rear", "rear_muffler"):
        target = next(t for t in data["targets"] if t["target_id"] == target_id)
        ref = next(
            r for r in target["external_visual_references"]
            if r["reference_id"] == "hyundaipartsdeal_2025_elantra_exhaust_exploded_diagram"
        )
        assert ref["media_type"] == "exploded_parts_diagram"
        assert ref["target_visibility_status"] == "ASSEMBLY_TOPOLOGY_ONLY"
        assert "photograph" in ref["limitations"]
        assert "drawing" in ref["limitations"]


def test_center_exhaust_variant_catalog_evidence_preserves_option_uncertainty():
    data = register()
    target = next(t for t in data["targets"] if t["target_id"] == "center_exhaust_pipe_rear")
    records = {r["part_number"]: r for r in target["supplemental_catalog_evidence"]}
    assert set(records) == {"28600-AA600", "28650-AA600"}
    assert "2.0L - NU PE / DOHC - MPI" in " ".join(records["28650-AA600"]["catalog_fit_notes"])
    assert "LEV-3 SULEV 30" in records["28650-AA600"]["catalog_fit_notes"]
    assert "without rear catalytic converter" in records["28650-AA600"]["corroborating_catalog_entry"]["description"]
    assert "with rear catalytic converter" in records["28600-AA600"]["corroborating_catalog_entry"]["description"]
    assert all(r["geometry_authority"] == "NONE" for r in records.values())
    assert all(r["applicability_status"] == "SECONDARY_CATALOG_VARIANT_EVIDENCE_NOT_VIN_VERIFIED" for r in records.values())
    assert target["variant_fitment_status_from_source_report"] == "emissions_option_unresolved"


def test_rear_muffler_catalog_cross_check_does_not_clear_plant_or_vin_restriction():
    data = register()
    target = next(t for t in data["targets"] if t["target_id"] == "rear_muffler")
    record = target["supplemental_catalog_evidence"][0]
    assert record["part_number"] == "28710-AA600"
    assert "2.0L - NU PE / DOHC - MPI" in " ".join(record["catalog_fit_notes"])
    assert "single twin tip" in " ".join(record["catalog_fit_notes"])
    assert "Korea built" in record["corroborating_catalog_entry"]["description"]
    assert record["applicability_status"] == "VARIANT_CANDIDATE_PLANT_AND_VIN_UNRESOLVED"
    assert record["geometry_authority"] == "NONE"
    assert target["variant_fitment_status_from_source_report"] == "plant_restriction_unresolved"


def test_center_and_rear_heat_shield_catalog_cross_checks_have_no_geometry_authority():
    data = register()
    expected = {
        "center_heat_shield": ("28793-AA000", "2.0L without turbo, center"),
        "rear_heat_shield": ("28795-AA000", "2.0L without turbo, rear"),
    }
    for target_id, (part_number, note) in expected.items():
        target = next(t for t in data["targets"] if t["target_id"] == target_id)
        record = target["supplemental_catalog_evidence"][0]
        assert record["part_number"] == part_number
        assert note in record["catalog_fit_notes"]
        assert record["geometry_authority"] == "NONE"
        assert record["applicability_status"] == "SUPPLEMENTAL_2L_NA_CATALOG_CROSS_CHECK_NOT_VIN_VERIFIED"


def test_front_heat_protector_variant_evidence_does_not_promote_a_part_or_geometry():
    data = register()
    target = next(t for t in data["targets"] if t["target_id"] == "front_heat_shield")
    record = target["supplemental_catalog_evidence"][0]
    assert record["part_number"] == "28525-2J300"
    assert record["catalog_callout"] == "28525A"
    assert "2.0L - NU PE / DOHC - MPI / CVT 2WD" in " ".join(record["catalog_fit_notes"])
    assert "Mexico-type emissions label" in " ".join(record["catalog_fit_notes"])
    assert record["part_detail_reference"]["source_url"].startswith("https://")
    assert record["contrasting_front_heat_shield_catalog_entry"]["part_number"] == "28788-BY000"
    assert record["contrasting_front_heat_shield_catalog_entry"]["catalog_applications"] == [
        "1.6L hybrid", "1.6L turbo", "2.0L with turbo"
    ]
    assert record["applicability_status"] == (
        "CONDITIONAL_2L_MPI_MANIFOLD_CATALOG_REFERENCE_EMISSIONS_AND_VIN_UNRESOLVED"
    )
    assert record["geometry_authority"] == "NONE"
    assert "not prove that this manifold heat protector is identical" in record["limitations"]

    candidates = {p["part_number"]: p for p in target["oem_part_candidates"]}
    assert "28788-BY000" in candidates
    assert candidates["28788-BY000"]["fitment_status_from_source_report"] == "not_supported_for_target_variant"
    assert "28525-2J300" not in candidates
    assert target["inspection_status"] == "NOT_INSPECTED"
    assert target["geometry_authority"] == "NONE"
    assert target["numeric_measurements"] == []


def test_supplemental_catalog_evidence_is_separate_from_original_candidate_records():
    data = register()
    center = next(t for t in data["targets"] if t["target_id"] == "center_exhaust_pipe_rear")
    original = {p["part_number"] for p in center["oem_part_candidates"]}
    supplemental = {p["part_number"] for p in center["supplemental_catalog_evidence"]}
    assert original == {"28600-AA600", "28650-AA600"}
    assert supplemental == original
    rear = next(t for t in data["targets"] if t["target_id"] == "rear_muffler")
    assert rear["oem_part_candidates"][0]["fitment_status_from_source_report"] == "plant_restriction_unresolved"
    assert rear["supplemental_catalog_evidence"][0]["geometry_authority"] == "NONE"
    assert set(data["summary"]["targets_with_supplemental_catalog_evidence"]) == {
        "center_exhaust_pipe_rear", "rear_muffler", "center_heat_shield", "rear_heat_shield",
        "front_heat_shield",
    }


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



def test_photo_catalog_metadata_and_no_metric_use_are_attached():
    data = register()
    target = next(t for t in data["targets"] if t["target_id"] == "front_subframe_front_crossmember")
    photo = next(
        p for p in target["photo_references"]
        if p["repo_path"].endswith("cn7_front_underbody_workshop_reference.jpg")
    )
    assert photo["catalog_status"] == "CATALOG_ENTRY_PRESENT"
    assert "CN7" in photo["vehicle_scope"]
    assert photo["source_url"].startswith("https://")
    assert photo["metric_use"] is False
    assert photo["rights"]["public_redistribution"] == "NOT_CLEARED"
    assert photo["rights"]["rights_audit_ref"].endswith("THIRD_PARTY_ASSET_RIGHTS_AUDIT_2026-12-12.md")


def test_photo_rights_policy_is_not_overridden_by_project_cc_by_license():
    data = register()
    assert data["photo_rights_policy"]["rights_status"] == "THIRD_PARTY_RIGHTS_NOT_CLEARED"
    assert data["photo_rights_policy"]["public_redistribution"] == "NOT_CLEARED"
    for target in data["targets"]:
        for photo in target["photo_references"]:
            assert photo["rights"]["public_redistribution"] == "NOT_CLEARED"
            assert photo["metric_use"] is False


def test_photo_catalog_loader_rejects_duplicate_files(tmp_path):
    catalog = tmp_path / "reference_catalog.json"
    catalog.write_text(
        '[{"file":"same.jpg"},{"file":"same.jpg"}]', encoding="utf-8"
    )
    try:
        MODULE.load_photo_catalog(catalog)
    except ValueError as exc:
        assert "duplicate photo catalog entry" in str(exc)
    else:
        raise AssertionError("duplicate photo catalog entries must be rejected")
