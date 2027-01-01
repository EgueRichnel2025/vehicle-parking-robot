#!/usr/bin/env python3
"""Build a non-geometric field-inspection target register from the qualitative underbody report.

Only component IDs, source/provenance labels, OEM part candidates, and tracked photo
references are carried forward. No proxy coordinates, shapes, dimensions, or radii
are copied into the field register.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "cad/reports/robot/underbody_component_collision_report_v1_1.json"
OUTPUT = ROOT / "cad/reports/vehicle/elantra_se_2025_underbody_inspection_target_register_v1.json"
PHOTO_ROOT = "assets/references/underbody_photos"
PHOTO_CATALOG_PATH = ROOT / PHOTO_ROOT / "reference_catalog.json"
PHOTO_RIGHTS_AUDIT = "docs/project/repository/THIRD_PARTY_ASSET_RIGHTS_AUDIT_2026-12-12.md"
PHOTO_RIGHTS_POLICY = {
    "rights_status": "THIRD_PARTY_RIGHTS_NOT_CLEARED",
    "license_status": "NO_GENERAL_REDISTRIBUTION_PERMISSION_RECORDED",
    "public_redistribution": "NOT_CLEARED",
    "rights_audit_ref": PHOTO_RIGHTS_AUDIT,
    "note": (
        "The project documentation license does not license these third-party photographs. "
        "The source/rights audit records no general permission to redistribute originals or derivatives."
    ),
}

SOURCE_REFERENCE_CATALOG = {
    "engine_room_under_cover_service_reference": {
        "resolution_status": "REFERENCE_LOCATED_APPLICABILITY_UNRESOLVED",
        "source_type": "third_party_service_manual_mirror",
        "url": "https://www.helantra7.com/hyundai_elantra_cn7_engine_room_under_cover-3284.html",
        "supports": (
            "The CN7 2021-2026 service-manual mirror contains an Engine Room Under Cover "
            "chapter and a removal/installation procedure naming the front under-cover component."
        ),
        "limitations": (
            "Third-party mirror, not an authenticated Hyundai TechInfo copy. It establishes the "
            "component family and service chapter only; it does not supply installed coordinates, "
            "panel contours, dimensions, or exact-build fitment evidence."
        ),
        "exact_build_fitment_confirmed": False,
        "geometry_authority": "NONE",
        "vehicle_scope": "Hyundai Elantra CN7 service-family mirror, model years 2021-2026; not VIN-specific.",
    },
    "exact_se_parts_catalog": {
        "resolution_status": "REFERENCE_LOCATED_APPLICABILITY_UNRESOLVED",
        "source_type": "secondary_hyundai_parts_catalog",
        "url": (
            "https://www.hyundaioempartsdirect.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/"
            "body--floor?assembly=5"
        ),
        "supports": (
            "The page is filtered to 2025 Hyundai Elantra SE 2.0L L4 Gas and lists left/right "
            "under-cover candidates 84217-AA000 and 84227-AA000."
        ),
        "limitations": (
            "The same catalog explicitly qualifies both candidates as Korea built, without N. "
            "The candidate vehicle's assembly plant and exact VIN/build are not confirmed, so "
            "these references remain conditional and must not be promoted to installed part identity. "
            "The catalog provides no installed geometry or dimensions."
        ),
        "exact_build_fitment_confirmed": False,
        "geometry_authority": "NONE",
        "vehicle_scope": "2025 Elantra SE 2.0L L4 Gas filtered catalog entry; Korea-built restriction remains.",
        "candidate_part_numbers": ["84217-AA000", "84227-AA000"],
    },
    "rear_torsion_beam_service_reference": {
        "resolution_status": "REFERENCE_LOCATED_APPLICABILITY_UNRESOLVED",
        "source_type": "third_party_service_manual_mirror_with_secondary_parts_cross_reference",
        "url": "https://www.helantra7.com/hyundai_elantra_cn7_rear_torsion_beam_axle-3487.html",
        "supports": (
            "The CN7 2021-2026 rear torsion beam axle chapter identifies the torsion beam axle "
            "and chassis bracket and describes service removal/replacement context. A separate "
            "parts-catalog candidate cross-reference is 55101-AAHY0."
        ),
        "limitations": (
            "The service-manual mirror is not an authenticated Hyundai TechInfo copy and does "
            "not provide installed coordinates, section dimensions, envelope or structural capacity. "
            "The 55101-AAHY0 parts-catalog candidate is listed for Elantra torsion-axle applications "
            "from 2023-08-07 / 2024-2026, without multi-link rear suspension; exact VIN/build "
            "applicability still requires confirmation."
        ),
        "exact_build_fitment_confirmed": False,
        "geometry_authority": "NONE",
        "vehicle_scope": "CN7 2021-2026 service-family mirror; separate 55101-AAHY0 candidate has conditional torsion-axle application.",
        "part_catalog_url": "https://www.hyundaipartsdeal.com/genuine/hyundai-torsion-axle-complete~55101-aahy0.html",
        "candidate_part_numbers": ["55101-AAHY0"],
    },
}


# Secondary dealer-catalog references discovered after the first register audit.
# These are traceable candidates, not VIN-confirmed installed parts or geometry.
PART_REFERENCE_CATALOG = {
    "front_steering_rack": [
        {
            "part_number": "56531-AA000",
            "catalog_name": "Rack And Pinion Rack Gear",
            "fitment_statement": (
                "Catalog row: Elantra 2.0L, without N / without N-Line; shown on the "
                "2025 Elantra SE 2.0L L4 Gas-filtered steering catalog route."
            ),
            "candidate_provenance": "SECONDARY_DEALER_PARTS_CATALOG",
            "candidate_status": "VARIANT_CANDIDATE_NOT_VIN_VERIFIED",
            "source_url": (
                "https://hyundai.oempartsonline.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/"
                "steering--steering-gear-and-linkage"
            ),
            "exact_build_fitment_confirmed": False,
            "geometry_authority": "NONE",
            "limitations": (
                "The catalog labels this rack gear as included with the steering gear assembly "
                "and lists the 2.0L/non-N application. Its page still prompts the buyer to confirm "
                "fitment by vehicle/VIN. It is a secondary catalog record, not a VIN-specific "
                "Hyundai EPC extract or a dimensioned drawing."
            ),
        },
        {
            "part_number": "56500-AA000",
            "catalog_name": "Gear Assembly-Steering (Rack Assembly)",
            "fitment_statement": (
                "Catalog row: 2025 Elantra 2.0L MPI, without N / without N-Line; complete assembly."
            ),
            "candidate_provenance": "SECONDARY_DEALER_PARTS_CATALOG",
            "candidate_status": "ASSEMBLY_CROSS_REFERENCE_NOT_VIN_VERIFIED",
            "source_url": "https://www.hyundaipartsdeal.com/parts-list/2025-hyundai-elantra-gas/chassis/power_steering_gear_box.html",
            "exact_build_fitment_confirmed": False,
            "geometry_authority": "NONE",
            "limitations": (
                "The catalog distinguishes the DOHC-MPI assembly from the TCI/GDI candidate. "
                "This assembly reference supports the rack-gear candidate relationship only; "
                "it does not confirm the exact installed VIN/build or provide geometry."
            ),
        },
    ],
    "front_stabilizer_bar": [
        {
            "part_number": "54810-AA000",
            "catalog_name": "Bar Assy-FR Stabilizer",
            "fitment_statement": (
                "Catalog row: 2025 Elantra SE 2.0L L4 Gas route; front position; without "
                "multi-link rear suspension; 2.0L."
            ),
            "candidate_provenance": "SECONDARY_DEALER_PARTS_CATALOG",
            "candidate_status": "VARIANT_CANDIDATE_NOT_VIN_VERIFIED",
            "source_url": (
                "https://hyundai.oempartsonline.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/"
                "suspension--front-suspension"
            ),
            "exact_build_fitment_confirmed": False,
            "geometry_authority": "NONE",
            "limitations": (
                "The listing states that brackets and bushings are included and differentiates "
                "the 2.0L/no-multi-link candidate from the 1.6L/multi-link candidate. Fitment "
                "still requires vehicle/VIN confirmation; the catalog is not an authenticated "
                "VIN-specific Hyundai EPC extract and supplies no installed geometry."
            ),
        },
    ],
}

RELATED_PART_REFERENCE_CATALOG = {
    "front_engine_sump_guard": [
        {
            "part_number": "29110-AA000",
            "catalog_name": "Radiator Support Splash Shield / Under Cover",
            "reference_status": "RELATED_CATALOG_REFERENCE_NOT_EQUIVALENT_IDENTITY_UNCONFIRMED",
            "fitment_statement": (
                "2025 Elantra catalog row: front under cover; without N; Korea built."
            ),
            "source_url": (
                "https://www.hyundaioempartsdirect.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/"
                "body--radiator-support?assembly=1"
            ),
            "exact_build_fitment_confirmed": False,
            "geometry_authority": "NONE",
            "limitations": (
                "This is cataloged as a front radiator-support splash shield/under cover, not "
                "identified as an oil-sump guard. The Korea-built restriction and unconfirmed "
                "vehicle assembly plant prevent an exact-build match. Keep it as a related lead, "
                "not an OEM part candidate for the hypothesized sump-guard target."
            ),
        },
    ],
}


KIND_QUESTIONS = {
    "subframe": [
        "Confirm physical presence and exact installed part/build identity.",
        "Capture the as-installed 3D envelope and actual section transitions; do not reuse proxy tube sections.",
        "Record visible attachment locations and nearby structures without treating them as approved robot interfaces.",
        "Record local lowest points and inaccessible/occluded regions with method and uncertainty.",
    ],
    "steering": [
        "Identify the physical steering assembly and installed variant.",
        "Capture the housing, rack, rods and connected envelope in safely controlled steering states.",
        "Record motion-dependent keep-outs only under an approved inspection procedure.",
    ],
    "suspension": [
        "Identify the physical links, arms, stabilizer and joints individually.",
        "Capture the installed geometry and state-dependent swept envelope using an approved safe suspension procedure.",
        "Record tire/wheel relationships and occlusions without assuming a static photo represents full travel.",
    ],
    "under_cover": [
        "Confirm exact panel identity, side, installed state and variant applicability.",
        "Capture the visible panel boundary, local lower surface, seams and visible attachment locations.",
        "Record hidden overlaps and areas masked by adjacent panels as not inspected.",
    ],
    "exhaust_pipe": [
        "Confirm exact exhaust/emissions variant and installed route.",
        "Capture the complete outer pipe envelope, joints, hangers and heat-shield relationships.",
        "Record thermal/service exclusion zones separately from mechanical support geometry.",
    ],
    "exhaust_canister": [
        "Confirm whether the canister is physically present and identify its exact variant/part.",
        "Capture the installed 3D envelope, connections, hangers and local lowest points.",
        "Record catalyst/emissions option uncertainty and service-removal access.",
    ],
    "heat_shield": [
        "Identify the exact shield and installed position.",
        "Capture its actual contour, stand-off, attachment locations and relationship to hot components.",
        "Do not treat a shield as a structural member or approved support surface.",
    ],
}


def git_tracked_paths(root: Path) -> set[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z"], cwd=root, check=True, capture_output=True
    )
    return {item.decode("utf-8") for item in result.stdout.split(b"\0") if item}


def load_photo_catalog(path: Path = PHOTO_CATALOG_PATH) -> dict[str, dict[str, Any]]:
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("underbody photo reference_catalog must be a list")
    catalog: dict[str, dict[str, Any]] = {}
    for item in data:
        if not isinstance(item, dict) or not isinstance(item.get("file"), str):
            continue
        if item["file"] in catalog:
            raise ValueError(f"duplicate photo catalog entry: {item['file']}")
        catalog[item["file"]] = item
    return catalog


def source_reference(key: str, source_evidence: dict[str, Any]) -> dict[str, Any]:
    evidence = source_evidence.get(key)
    if isinstance(evidence, dict):
        return {
            "source_key": key,
            "resolution_status": "SOURCE_RECORD_PRESENT",
            "source_type": "source_report_record",
            "url": evidence.get("url"),
            "image_url": evidence.get("image"),
            "supports": evidence.get("supports"),
            "limitations": evidence.get("limitation"),
            "exact_build_fitment_confirmed": False,
            "geometry_authority": "NONE",
        }
    fallback = SOURCE_REFERENCE_CATALOG.get(key)
    if fallback is not None:
        return {"source_key": key, **fallback}
    return {
        "source_key": key,
        "resolution_status": "UNRESOLVED_SOURCE_KEY_IN_SOURCE_REPORT",
        "source_type": "unresolved",
        "url": None,
        "supports": None,
        "limitations": "The source report references this key but no source record or traceable fallback has been located.",
        "exact_build_fitment_confirmed": False,
        "geometry_authority": "NONE",
    }


def build_register(
    report: dict[str, Any],
    tracked_paths: set[str],
    photo_catalog: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    source_evidence = report.get("source_evidence", {})
    if photo_catalog is None:
        photo_catalog = load_photo_catalog()
    models = report.get("component_models")
    if not isinstance(models, list) or not models:
        raise ValueError("source report component_models must be a non-empty list")

    targets: list[dict[str, Any]] = []
    for component in models:
        if not isinstance(component, dict) or not isinstance(component.get("id"), str):
            raise ValueError("each component model must have a stable string id")
        identity_keys = component.get("component_identity_evidence", [])
        if not isinstance(identity_keys, list):
            raise ValueError(f"{component['id']}: component_identity_evidence must be a list")
        photo_refs = component.get("photo_zone_reference", [])
        if not isinstance(photo_refs, list):
            raise ValueError(f"{component['id']}: photo_zone_reference must be a list")

        photos = []
        for filename in photo_refs:
            path = f"{PHOTO_ROOT}/{filename}"
            catalog_entry = photo_catalog.get(filename)
            photos.append({
                "repo_path": path,
                "repository_tracking": "TRACKED" if path in tracked_paths else "NOT_FOUND_IN_GIT_INDEX",
                "working_tree_materialization": (
                    "PRESENT" if (ROOT / path).is_file()
                    else "NOT_MATERIALIZED_OR_NOT_PRESENT_IN_WORKTREE"
                ),
                "catalog_status": "CATALOG_ENTRY_PRESENT" if catalog_entry else "NO_CATALOG_ENTRY",
                "vehicle_scope": catalog_entry.get("vehicle") if catalog_entry else None,
                "zone": catalog_entry.get("zone") if catalog_entry else None,
                "source_url": catalog_entry.get("source") if catalog_entry else None,
                "direct_image_url": catalog_entry.get("direct_image") if catalog_entry else None,
                "source_evidence_note": catalog_entry.get("evidence") if catalog_entry else None,
                "permitted_qualitative_use": catalog_entry.get("use") if catalog_entry else None,
                "metric_use": catalog_entry.get("metric_use") if catalog_entry else None,
                "rights": dict(PHOTO_RIGHTS_POLICY),
            })

        part_candidates = []
        for part in component.get("oem_parts", []):
            if not isinstance(part, dict):
                continue
            part_candidates.append({
                "part_number": part.get("number"),
                "catalog_name": part.get("name"),
                "fitment_statement": part.get("fitment"),
                "fitment_status_from_source_report": part.get("status"),
                "source_url": part.get("source"),
            })

        catalog_candidates = [dict(item) for item in PART_REFERENCE_CATALOG.get(component["id"], [])]
        related_catalog_references = [
            dict(item) for item in RELATED_PART_REFERENCE_CATALOG.get(component["id"], [])
        ]

        targets.append({
            "target_id": component["id"],
            "component_family": component.get("kind"),
            "assembly_group": component.get("oem_assembly"),
            "inspection_status": "NOT_INSPECTED",
            "geometry_authority": "NONE",
            "source_report_geometry_status": component.get("status"),
            "source_report_confidence_class": component.get("evidence_confidence_class"),
            "source_report_oem_geometry_note": component.get("oem_geometry_status"),
            "variant_fitment_status_from_source_report": component.get("oem_fitment_status"),
            "variant_fitment_label_from_source_report": component.get("oem_fitment_label"),
            "identity_source_references": [
                source_reference(key, source_evidence) for key in identity_keys
            ],
            "unresolved_identity_source_keys": [
                key for key in identity_keys
                if key not in source_evidence and key not in SOURCE_REFERENCE_CATALOG
            ],
            "scope_limited_identity_source_keys": [
                key for key in identity_keys
                if key in SOURCE_REFERENCE_CATALOG
            ],
            "oem_part_candidates": part_candidates + catalog_candidates,
            "related_catalog_references": related_catalog_references,
            "photo_references": photos,
            "inspection_questions": KIND_QUESTIONS.get(component.get("kind"), [
                "Confirm physical presence and exact installed identity/variant.",
                "Capture the as-installed 3D envelope, datums, method, instrument and uncertainty.",
                "Record local obstructions, adjacent components and service access.",
                "Mark occluded/inaccessible areas as not inspected; do not interpolate proxy geometry.",
            ]),
            "capture_record_ref": None,
            "numeric_measurements": [],
            "notes": (
                "This is an inspection target, not a physical inventory or measured geometry. "
                "No source proxy coordinates, centerlines, radii, dimensions or shape parameters "
                "are carried into this register."
            ),
        })

    unresolved = sorted({
        key for target in targets for key in target["unresolved_identity_source_keys"]
    })
    scope_limited = sorted({
        key for target in targets for key in target["scope_limited_identity_source_keys"]
    })
    no_photo = [target["target_id"] for target in targets if not target["photo_references"]]
    photo_without_catalog = sorted({
        photo["repo_path"]
        for target in targets for photo in target["photo_references"]
        if photo["catalog_status"] != "CATALOG_ENTRY_PRESENT"
    })
    no_part = [target["target_id"] for target in targets if not target["oem_part_candidates"]]
    related_only = [
        target["target_id"] for target in targets
        if target["related_catalog_references"] and not target["oem_part_candidates"]
    ]

    return {
        "schema_id": "elantra_se_2025_underbody_inspection_target_register_v1",
        "schema_version": 1,
        "status": "INSPECTION_PLAN_ONLY_NOT_PHYSICAL_INVENTORY",
        "vehicle_candidate": report.get("vehicle"),
        "source_report": "cad/reports/robot/underbody_component_collision_report_v1_1.json",
        "source_report_status": report.get("status"),
        "source_report_assumption": report.get("assumptions"),
        "component_target_count": len(targets),
        "geometry_copied_from_source": False,
        "physical_observations_present": False,
        "clearance_authority": False,
        "vehicle_contact_or_support_authority": False,
        "loaded_lift_or_operation_authority": False,
        "photo_rights_policy": dict(PHOTO_RIGHTS_POLICY),
        "summary": {
            "unresolved_identity_source_key_count": len(unresolved),
            "unresolved_identity_source_keys": unresolved,
            "scope_limited_identity_source_key_count": len(scope_limited),
            "scope_limited_identity_source_keys": scope_limited,
            "targets_without_photo_reference": no_photo,
            "photo_refs_without_catalog_entry": photo_without_catalog,
            "targets_without_oem_part_candidate": no_part,
            "targets_with_related_catalog_reference_only": related_only,
            "photo_refs_not_materialized_due_to_sparse_checkout": sorted({
                photo["repo_path"]
                for target in targets for photo in target["photo_references"]
                if photo["repository_tracking"] == "TRACKED"
                and photo["working_tree_materialization"] != "PRESENT"
            }),
        },
        "interpretation": [
            "Component presence, exact variant and installed positions are not established by this register.",
            "Part-number candidates retain their provenance and fitment limits; secondary dealer-catalog candidates are not silently promoted to exact-build identity.",
            "Related catalog references are not counted as OEM part candidates when component equivalence is not established.",
            "A located secondary source resolves a missing source key only at the document-reference level; applicability and geometry authority remain unresolved.",
            "Source report geometry is excluded. All 25 targets require physical/OEM evidence before any clearance claim.",
            "A missing photo in a sparse working tree is not evidence that the asset is absent from the repository.",
            "Photo references are qualitative only (metric_use=false) and are not cleared for public redistribution; see the linked third-party rights audit.",
        ],
        "targets": targets,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    try:
        report = json.loads(args.input.read_text(encoding="utf-8"))
        inventory = build_register(report, git_tracked_paths(ROOT))
    except (OSError, json.JSONDecodeError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(inventory, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "status": inventory["status"],
        "component_target_count": inventory["component_target_count"],
        "geometry_copied_from_source": inventory["geometry_copied_from_source"],
        **inventory["summary"],
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
