#!/usr/bin/env python3
"""Consolidate Mecanum traction-drive interface evidence without editing CAD."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "simulation/results/compact_v2_mecanum_traction_drive_interface_authority_v1.json"
EVIDENCE = {
    "physical_load_path": "simulation/results/compact_v2_mecanum_physical_load_path_v1.json",
    "output_hub_coupling": "simulation/results/compact_v2_mecanum_output_hub_coupling_v1.json",
    "legacy_proxy_mapping": "simulation/results/compact_v2_mecanum_full_legacy_drive_proxy_mapping_v1.json",
    "paired_support": "simulation/results/compact_v2_mecanum_output_shaft_paired_support_envelope_v1.json",
    "annular_saddle": "simulation/results/compact_v2_mecanum_output_shaft_annular_saddle_v1.json",
    "bearing_housing": "simulation/results/compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1.json",
    "outer_race_retention": "simulation/results/compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_v1.json",
    "inner_race_retention": "simulation/results/compact_v2_mecanum_62_22_inner_race_retention_access_v1.json",
    "shaft_end_access": "simulation/results/compact_v2_mecanum_output_shaft_end_access_v1.json",
    "outboard_extension": "simulation/results/compact_v2_mecanum_output_shaft_outboard_extension_v1.json",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_inputs() -> dict[str, dict[str, Any]]:
    reports: dict[str, dict[str, Any]] = {}
    missing = []
    for key, relative in EVIDENCE.items():
        path = ROOT / relative
        if not path.is_file():
            missing.append(relative)
            continue
        reports[key] = json.loads(path.read_text(encoding="utf-8"))
    if missing:
        raise FileNotFoundError("Missing evidence reports: " + ", ".join(missing))
    return reports


def build_report() -> dict[str, Any]:
    r = load_inputs()
    coupling = r["output_hub_coupling"]
    mapping = r["legacy_proxy_mapping"]
    paired = r["paired_support"]
    saddle = r["annular_saddle"]
    housing = r["bearing_housing"]
    outer = r["outer_race_retention"]
    inner = r["inner_race_retention"]
    ends = r["shaft_end_access"]
    extension = r["outboard_extension"]

    ci = coupling["current_interface"]
    legacy = mapping["summary"]
    pgeom = paired["paired_support_geometry"]
    saddle_screen = saddle["ring_interface_screen"]
    hgeom = housing["housing_architecture"]
    retainer_gap = outer["housing_context"]["outboard_face_to_carrier_gap_after_retainer_min_mm"]
    inner_sites = inner["sites"]
    inboard_corridors = [site["bearing_sites"][0]["nearest_adjacent_axial_corridor"]["axial_gap_mm"] for site in inner_sites]
    outboard_corridors = [site["bearing_sites"][1]["nearest_adjacent_axial_corridor"]["axial_gap_mm"] for site in inner_sites]
    inner_max_width = max(
        row["diagnostic_width_mm"]
        for row in inner["candidate_sweep"]
        if row["bearing_side"] == "OUTBOARD" and row["clear_by_aabb"]
    )
    shaft_summary = ends["summary_mm"]
    extension_summary = extension["summary"]

    sources = []
    for key, relative in EVIDENCE.items():
        report = r[key]
        file_path = ROOT / relative
        source_hash_before = report.get("source_scene_sha256_before")
        source_hash_after = report.get("source_scene_sha256_after")
        if "source_scene_sha256_before" not in report and "source_files" in report:
            source_hash_before = report["source_files"].get("input_scene_sha256_before") or report["source_files"].get("source_scene_sha256_before")
            source_hash_after = report["source_files"].get("input_scene_sha256_after") or report["source_files"].get("source_scene_sha256_after")
        if "source_scene_sha256_before" not in report and key == "paired_support":
            source_hash_before = report["source_files"].get("source_scene_sha256_before")
            source_hash_after = report["source_files"].get("source_scene_sha256_after")
        sources.append({
            "id": key,
            "report_path": relative,
            "report_sha256": sha256(file_path),
            "upstream_status": report.get("status", "STATUS_NOT_EXPOSED"),
            "audited_scene": report.get("source_scene") or report.get("source_files", {}).get("input_scene") or report.get("source_files", {}).get("source_scene"),
            "audited_scene_sha256_before": source_hash_before,
            "audited_scene_sha256_after": source_hash_after,
            "audited_scene_unchanged": report.get("source_scene_unchanged", report.get("source_files", {}).get("input_scene_unchanged", report.get("source_files", {}).get("source_scene_unchanged"))),
            "candidate_scene": report.get("candidate_scene", {}).get("path"),
            "candidate_scene_sha256": report.get("candidate_scene", {}).get("sha256"),
        })

    paired_parent = paired["candidate_scene"]["path"]
    paired_parent_sha = paired["candidate_scene"]["sha256"]
    housing_source = housing["source_files"]["input_scene"]
    housing_source_sha = housing["source_files"]["input_scene_sha256_before"]
    saddle_source = saddle["source_files"]["input_paired_support_scene"]
    saddle_source_sha = saddle["source_files"]["input_paired_support_scene_sha256_before"]
    if (housing_source, housing_source_sha) != (paired_parent, paired_parent_sha):
        raise ValueError("Bearing-housing branch is no longer derived from the recorded paired-support scene")
    if (saddle_source, saddle_source_sha) != (paired_parent, paired_parent_sha):
        raise ValueError("Annular-saddle branch is no longer derived from the recorded paired-support scene")

    interfaces = [
        {
            "id": "gearbox_to_output_shaft",
            "status": "OPEN_PHYSICAL_SOURCE_MISSING",
            "finding": "The scene has a generic gearbox envelope and a continuous shaft study proxy; it has no authoritative motor/reducer output-shaft model or bearing interface.",
            "measured": {"generic_gearbox_insertion_mm": ci["nominal_gearbox_envelope_insertion_mm"], "physical_gearbox_output_shaft_in_scene": coupling["authorizations"]["physical_gearbox_output_defined"]},
            "evidence": ["output_hub_coupling", "legacy_proxy_mapping", "shaft_end_access"],
            "closure_inputs": ["manufacturer CAD/drawing", "shaft nominal diameter and tolerance", "shoulder/key/spline and bearing-seat dimensions", "continuous/peak/stall torque and speed limits"],
        },
        {
            "id": "output_shaft_to_hub_torque",
            "status": "OPEN_NO_TORQUE_COUPLING",
            "finding": "The 8 mm shaft/hub overlap is a clearance envelope, not a torque-transmitting joint.",
            "measured": {"corner_count": ci["corner_count"], "nominal_axial_overlap_mm": ci["minimum_current_shaft_hub_axial_overlap_mm"], "nominal_radial_clearance_mm": ci["current_shaft_hub_radial_clearance_mm"], "keyed_hub_width_mm": coupling["candidate_A_keyed_shaft_to_hub"]["current_hub_axial_width_mm"], "tabulated_key_minimum_length_mm": coupling["candidate_A_keyed_shaft_to_hub"]["tabulated_minimum_key_length_mm"]},
            "evidence": ["output_hub_coupling"],
            "closure_inputs": ["actual shaft nominal size", "selected coupling geometry", "fit/tolerance/material basis", "verified torque spectrum"],
        },
        {
            "id": "hub_to_wheel_monoblock_torque",
            "status": "OPEN_NO_CONTACT_OR_COUPLING",
            "finding": "The reference hub does not contact the monoblock drive annulus; the six-lug stepped sleeve remains an unbuilt concept.",
            "measured": {"radial_gap_mm": ci["current_hub_to_spider_radial_gap_mm"], "axial_gap_mm": ci["current_hub_to_spider_axial_gap_mm"], "annular_web_radial_width_mm": ci["current_spider_radial_wall_mm"], "six_lug_candidate_status": coupling["candidate_B_six_lug_hub_to_monoblock"]["status"]},
            "evidence": ["output_hub_coupling"],
            "closure_inputs": ["selected positive torque-transfer geometry", "local ligament and contact validation", "axial retention and assembly sequence"],
        },
        {
            "id": "output_shaft_radial_support_to_chassis",
            "status": "PARALLEL_CAD_CANDIDATES_NOT_INTEGRATED",
            "finding": "Two sibling packaging branches descend from the same paired-support scene: an OD40 annular-saddle land and a separate OD64 housing for SKF 62/22 envelopes. They are not one validated integrated assembly.",
            "measured": {"paired_support_face_backing_fraction_min": pgeom["projected_ring_face_support_fraction_min"], "saddle_face_backing_fraction_min": saddle_screen["support_fraction_min"], "saddle_positive_intersections": saddle_screen["all_16_ring_envelopes_have_no_material_intersection_with_integrated_rail"], "bearing_housing_sleeve_od_mm": hgeom["housing_land_od_mm"], "bearing_housing_top_overhang_mm": hgeom["housing_sleeve_top_overhang_beyond_proxy_rail_mm"]},
            "evidence": ["paired_support", "annular_saddle", "bearing_housing"],
            "closure_inputs": ["authoritative rail cross-section and material", "select one coherent housing/support architecture", "attachment/weld/fastener design and load path", "manufacturing and access review"],
        },
        {
            "id": "bearing_selection_and_fits",
            "status": "DIMENSIONAL_ENVELOPE_ONLY_NOT_SELECTED",
            "finding": "The SKF 62/22 is only a catalogue envelope in the study; neither bearing purchase selection nor shaft and housing fits are approved.",
            "measured": {"nominal_size_mm": [22.0, 50.0, 14.0], "bearing_envelope_count": housing["inventory"]["bearing_envelopes"], "bearing_selected": housing["decision"]["bearing_selected"], "bearing_centerline_span_min_mm": housing["paired_support_layout"]["minimum_bearing_centerline_span_mm"], "housing_nominal_radial_envelope_gap_mm": hgeom["nominal_radial_clearance_envelope_mm"]},
            "evidence": ["bearing_housing", "inner_race_retention", "outer_race_retention"],
            "closure_inputs": ["operating kinematics", "bearing manufacturer selection", "shaft and housing fit classes", "loads/speed/life/environment/lubrication/sealing"],
        },
        {
            "id": "outer_race_axial_retention",
            "status": "OPEN_RETENTION_AND_TOOL_ACCESS",
            "finding": "The 1.2 mm face-ring is an envelope only; the remaining outboard gap is too constrained to assume screw-head and tool access.",
            "measured": {"face_plate_thickness_mm": outer["face_plate_geometry"]["thickness_mm"], "remaining_outboard_gap_after_plate_mm": retainer_gap, "fastener_selected": outer["decision"]["fastener_selected"], "tool_access_verified": outer["decision"]["screw_head_and_tool_access_verified"]},
            "evidence": ["outer_race_retention"],
            "closure_inputs": ["retention load path and rated hardware", "thread engagement and edge distances", "head/tool access", "axial assembly and service sequence"],
        },
        {
            "id": "inner_race_axial_retention",
            "status": "OPEN_AXIAL_CORRIDOR_AND_ASSEMBLY",
            "finding": "The diagnostic AABB corridor is approximately 5 mm inboard and 1.629 mm outboard; a 1.6 mm outboard probe leaves only about 0.029 mm nominal margin and is not a retainer solution.",
            "measured": {"inboard_corridor_min_mm": min(inboard_corridors), "inboard_corridor_max_mm": max(inboard_corridors), "outboard_corridor_min_mm": min(outboard_corridors), "outboard_corridor_max_mm": max(outboard_corridors), "widest_outboard_probe_clear_by_aabb_mm": inner_max_width, "margin_after_probe_at_min_corridor_mm": min(outboard_corridors) - inner_max_width, "diagnostic_probe_count": inner["inventory"]["candidate_envelopes"]},
            "evidence": ["inner_race_retention", "shaft_end_access"],
            "closure_inputs": ["accessible shaft shoulders or redesigned retainer land", "bearing inner-race retention design", "exact assembly path and service access"],
        },
        {
            "id": "shaft_end_access",
            "status": "OPEN_BOTH_ENDS_RECESSED",
            "finding": "Neither shaft end exposes a demonstrated external retention land; the inboard end is assessed only against a generic gearbox AABB.",
            "measured": {"inboard_setback_inside_gearbox_aabb_mm": shaft_summary["inboard_end_setback_inside_gearbox_aabb_min"], "outboard_setback_inside_carrier_aabb_mm": shaft_summary["outboard_end_setback_inside_carrier_aabb_min"], "external_retention_land_demonstrated": ends["decision"]["retention_land_demonstrated"]},
            "evidence": ["shaft_end_access", "inner_race_retention"],
            "closure_inputs": ["co-designed shaft, gearbox and carrier end geometry", "retention feature and tool access", "validated installation sequence"],
        },
        {
            "id": "outboard_shaft_extension",
            "status": "GEOMETRY_SCREEN_ONLY_LEGACY_OPEN_PROXY_AMBIGUITY",
            "finding": "The extension probe clears closed/manifold neighbours, while four positive diagnostic results remain against legacy open base proxies; this is not a selected shaft length or release.",
            "measured": {"shafts": extension_summary["output_shafts"], "closed_mesh_checks": extension_summary["closed_manifold_neighbour_checks"], "closed_mesh_positive_intersections": extension_summary["closed_manifold_positive_intersections"], "legacy_open_proxy_positive_intersections": extension_summary["legacy_open_proxy_positive_intersections"], "extension_selected": extension["decision"]["shaft_extension_selected"]},
            "evidence": ["outboard_extension", "legacy_proxy_mapping"],
            "closure_inputs": ["authoritative base and wheel geometry", "defined shaft end, shoulder and retention", "bearing/coupling span and assembly path"],
        },
        {
            "id": "physical_geometry_and_load_authority",
            "status": "NOT_ESTABLISHED",
            "finding": "All 40 legacy objects are mapped as superseded hidden references; 16 active study gearbox/controller envelopes remain open generic surfaces. Physical source authority and a verified motor torque limit are absent.",
            "measured": {"legacy_reference_count": legacy["legacy_objects"], "mapping_pairs_passed": legacy["passed_pair_checks"], "mapping_pair_failures": legacy["failed_pair_checks"], "generic_open_envelopes": legacy["candidate_open_manifold_objects"] if "candidate_open_manifold_objects" in legacy else legacy["candidate_open_envelope_objects"], "controller_to_shaft_aabb_gap_min_mm": legacy["minimum_controller_shaft_aabb_gap_mm"], "simulated_peak_wheel_torque_nm": coupling["torque_basis"]["nominal_mission_peak_wheel_output_torque_nm"], "verified_wheel_torque_limit_configured": coupling["torque_basis"]["wheel_output_torque_limit_configured"]},
            "evidence": ["legacy_proxy_mapping", "output_hub_coupling", "physical_load_path"],
            "closure_inputs": ["OEM/revision-controlled geometry or physical metrology", "actual motor/reducer model and ratings", "measured load/speed/impact duty cycle", "material and process traceability"],
        },
    ]

    report = {
        "schema_version": 1,
        "audit": "compact_v2_mecanum_traction_drive_interface_authority_v1",
        "date": "2026-12-31",
        "status": "TRACTION_DRIVE_INTERFACES_INCOMPLETE_NO_PHYSICAL_AUTHORITY",
        "purpose": "Consolidate and reconcile existing interface evidence; no Blender scene is opened, modified or saved.",
        "evidence_sources": sources,
        "candidate_branch_lineage": [
            {"id": "paired_support_seed", "scene": paired_parent, "scene_sha256": paired_parent_sha, "parent": "through-pin welded-base study", "role": "common geometric study parent"},
            {"id": "annular_saddle_branch", "scene": saddle["candidate_scene"]["path"], "scene_sha256": saddle["candidate_scene"]["sha256"], "parent": "paired_support_seed", "relationship": "sibling candidate; not integrated into 62/22 bearing-housing scene"},
            {"id": "bearing_housing_branch", "scene": housing["candidate_scene"]["path"], "scene_sha256": housing["candidate_scene"]["sha256"], "parent": "paired_support_seed", "relationship": "sibling candidate; does not inherit the annular-saddle geometry"},
            {"id": "outer_race_retainer_branch", "scene": outer["candidate_scene"]["path"], "scene_sha256": outer["candidate_scene"]["sha256"], "parent": "bearing_housing_branch", "role": "face-ring envelope only"},
            {"id": "shaft_end_diagnostics", "scene": ends["source_scene"], "scene_sha256": ends["source_scene_sha256_before"], "parent": "bearing_housing_branch", "role": "read-only access and extension screens"},
        ],
        "interfaces": interfaces,
        "summary": {
            "interface_count": len(interfaces),
            "interfaces_fully_closed_and_physically_authoritative": 0,
            "legacy_references_mapped": legacy["legacy_objects"],
            "legacy_mapping_passed_pairs": legacy["passed_pair_checks"],
            "legacy_mapping_failed_pairs": legacy["failed_pair_checks"],
            "generic_open_envelopes": legacy["candidate_open_envelope_objects"],
            "candidate_branches_from_paired_support_seed": 2,
            "candidate_branches_proven_integrated_into_one_released_assembly": 0,
        },
        "release_gates": {
            "ROB-02": "BLOCKED",
            "MOB-01": "BLOCKED",
            "physical_source_authority": False,
            "actual_gearbox_output_defined": False,
            "shaft_to_hub_torque_path_defined": False,
            "hub_to_monoblock_torque_path_defined": False,
            "bearing_and_fits_selected": False,
            "inner_and_outer_race_retention_defined": False,
            "chassis_attachment_and_load_path_closed": False,
            "verified_load_spectrum_and_material_basis": False,
            "structural_fea_and_physical_test_complete": False,
            "structural_manufacturing_or_loaded_operation_release": False,
        },
        "recommended_order": [
            "Obtain revision-controlled motor/reducer, output-shaft and chassis-rail source geometry; identify materials and rated torque/speed limits.",
            "Choose one coherent support architecture; do not merge sibling annular-saddle and 62/22-housing candidates by assumption.",
            "Define the complete shaft–bearing–hub–monoblock torque and axial-retention interfaces, including assembly and service sequence.",
            "Select bearing, fits, lubrication, sealing and retention from verified operating loads, speed, environment and life requirements.",
            "Only then produce a reconciled CAD assembly and proceed to structural analysis and instrumented physical validation.",
        ],
        "limitations": [
            "This is an evidence-consolidation audit, not a new physical or geometric validation.",
            "All dimensions are inherited from study meshes, generic envelopes, AABB screens or catalogue envelope comparisons unless the upstream report says otherwise.",
            "The annular-saddle and SKF 62/22 bearing-housing candidates are sibling derivatives from the paired-support study scene; no evidence shows them combined in one CAD assembly.",
            "No material, fit, bearing, fastener, weld, coupling, shaft retention, load capacity, FEA, endurance test or manufacturing release is selected.",
        ],
    }
    return report


def main() -> None:
    report = build_report()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "interfaces": report["summary"]["interface_count"], "legacy_references": report["summary"]["legacy_references_mapped"], "output": str(OUT.relative_to(ROOT))}, ensure_ascii=False))


if __name__ == "__main__":
    main()
