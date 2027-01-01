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


def source_reference(key: str, source_evidence: dict[str, Any]) -> dict[str, Any]:
    evidence = source_evidence.get(key)
    if not isinstance(evidence, dict):
        return {
            "source_key": key,
            "resolution_status": "UNRESOLVED_SOURCE_KEY_IN_SOURCE_REPORT",
            "url": None,
            "supports": None,
            "limitations": "The source report references this key but does not define its source record.",
        }
    return {
        "source_key": key,
        "resolution_status": "SOURCE_RECORD_PRESENT",
        "url": evidence.get("url"),
        "image_url": evidence.get("image"),
        "supports": evidence.get("supports"),
        "limitations": evidence.get("limitation"),
    }


def build_register(report: dict[str, Any], tracked_paths: set[str]) -> dict[str, Any]:
    source_evidence = report.get("source_evidence", {})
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
            photos.append({
                "repo_path": path,
                "repository_tracking": "TRACKED" if path in tracked_paths else "NOT_FOUND_IN_GIT_INDEX",
                "working_tree_materialization": (
                    "PRESENT" if (ROOT / path).is_file()
                    else "NOT_MATERIALIZED_OR_NOT_PRESENT_IN_WORKTREE"
                ),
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
                key for key in identity_keys if key not in source_evidence
            ],
            "oem_part_candidates": part_candidates,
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
    no_photo = [target["target_id"] for target in targets if not target["photo_references"]]
    no_part = [target["target_id"] for target in targets if not target["oem_part_candidates"]]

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
        "summary": {
            "unresolved_identity_source_key_count": len(unresolved),
            "unresolved_identity_source_keys": unresolved,
            "targets_without_photo_reference": no_photo,
            "targets_without_oem_part_candidate": no_part,
            "photo_refs_not_materialized_due_to_sparse_checkout": sorted({
                photo["repo_path"]
                for target in targets for photo in target["photo_references"]
                if photo["repository_tracking"] == "TRACKED"
                and photo["working_tree_materialization"] != "PRESENT"
            }),
        },
        "interpretation": [
            "Component presence, exact variant and installed positions are not established by this register.",
            "Part-number candidates retain the fitment status and URL recorded in the source report; they are not silently promoted to exact-build identity.",
            "Source report geometry is excluded. All 25 targets require physical/OEM evidence before any clearance claim.",
            "A missing photo in a sparse working tree is not evidence that the asset is absent from the repository.",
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
