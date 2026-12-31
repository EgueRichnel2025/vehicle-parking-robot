#!/usr/bin/env python3
"""Audit physical-source readiness for Compact V2 Mecanum without changing CAD."""
from __future__ import annotations

import csv
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
INPUT_REGISTER = ROOT / "docs/mechanical/registers/mechanical-input-evidence-register-v1.csv"
OUTPUT = ROOT / "cad/reports/robot/compact_v2_mecanum_physical_source_readiness_v1.json"
REQUIRED_IDS = (
    "CFG-003", "MET-001", "MET-002", "MET-003", "MET-004", "LOAD-002",
    "LOAD-004", "DRV-001", "DRV-002", "DRV-003", "JNT-001",
)
FORMAT_GROUPS = {
    "neutral_or_native_supplier_cad": (".step", ".stp", ".iges", ".igs", ".sldprt", ".sldasm", ".f3d", ".f3z", ".ipt", ".iam", ".x_t", ".x_b"),
    "technical_drawings_and_datasheets": (".pdf",),
    "supplier_spreadsheets": (".xlsx", ".xls"),
    "derived_mesh_exports": (".stl", ".obj"),
    "blender_scenes": (".blend",),
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def tracked_candidates() -> list[Path]:
    candidates = []
    excluded = {".git", ".venv", "venv", "__pycache__", ".pytest_cache"}
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in excluded for part in path.parts):
            continue
        candidates.append(path)
    return candidates


def checkout_scope() -> dict[str, Any]:
    sparse = subprocess.run(["git", "config", "--bool", "core.sparseCheckout"], cwd=ROOT, capture_output=True, text=True, check=False).stdout.strip() == "true"
    tracked_raw = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    status_raw = subprocess.run(["git", "ls-files", "-t", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    tracked_count = sum(1 for item in tracked_raw.split(b"\0") if item)
    skipped_count = sum(1 for item in status_raw.split(b"\0") if item.startswith(b"S "))
    visible_count = tracked_count - skipped_count
    return {
        "sparse_checkout_enabled": sparse,
        "tracked_file_count": tracked_count,
        "skip_worktree_file_count": skipped_count,
        "visible_tracked_file_count": visible_count,
        "visible_tracked_fraction": round(visible_count / tracked_count, 6) if tracked_count else 0.0,
        "scope": "current working-tree snapshot only; skip-worktree paths are not scanned" if sparse else "current working-tree snapshot",
    }


def load_register() -> list[dict[str, str]]:
    with INPUT_REGISTER.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    by_id = {row["id"]: row for row in rows}
    missing_ids = [item for item in REQUIRED_IDS if item not in by_id]
    if missing_ids:
        raise ValueError("Required evidence IDs are absent: " + ", ".join(missing_ids))
    return [by_id[item] for item in REQUIRED_IDS]


def build_report() -> dict[str, Any]:
    files = tracked_candidates()
    scope = checkout_scope()
    source_rows = load_register()
    inventory = {}
    for label, suffixes in FORMAT_GROUPS.items():
        matches = sorted(path for path in files if path.suffix.lower() in suffixes)
        inventory[label] = {
            "extensions": list(suffixes),
            "count": len(matches),
            "paths": [path.relative_to(ROOT).as_posix() for path in matches],
            "interpretation": (
                "No supplier-native or neutral engineering source CAD files are present in this repository snapshot."
                if label == "neutral_or_native_supplier_cad" and not matches else
                "No technical drawing or datasheet PDF is present in this repository snapshot."
                if label == "technical_drawings_and_datasheets" and not matches else
                "No supplier spreadsheet source is present in this repository snapshot."
                if label == "supplier_spreadsheets" and not matches else
                "These are derived project mesh exports; filenames and location do not establish supplier provenance or physical metrology."
                if label == "derived_mesh_exports" else
                "Blender scenes are study/presentation assets unless independently tied to controlled physical source evidence."
                if label == "blender_scenes" else
                "Files matching this evidence class are inventoried; each item still requires provenance review."
            ),
        }

    evidence = []
    for row in source_rows:
        evidence.append({
            "id": row["id"],
            "work_package": row["work_package"],
            "required_evidence": row["required_evidence"],
            "required_format": row["required_format"],
            "source_or_authority": row["source_or_authority"],
            "owner": row["owner"],
            "register_status": row["status"],
            "configuration_revision": row["configuration_revision"],
            "acceptance_criterion": row["acceptance_criterion"],
            "dependency": row["dependency"],
            "decision_impact": row["decision_impact"],
            "notes": row["notes"],
            "observed_value": None,
            "source_reference": None,
            "source_sha256": None,
            "reviewed_by": None,
            "reviewed_at": None,
            "readiness": "MISSING" if row["status"].upper() == "MISSING" else row["status"].upper(),
        })

    missing = [row["id"] for row in evidence if row["readiness"] != "ACCEPTED"]
    counts = {key: value["count"] for key, value in inventory.items()}
    report = {
        "schema_version": 1,
        "audit": "compact_v2_mecanum_physical_source_readiness_v1",
        "date": "2026-12-31",
        "status": "PHYSICAL_SOURCE_READINESS_NOT_MET",
        "purpose": "Read-only visible-working-tree and mechanical-input-register audit; no geometry or physical observations are inferred.",
        "working_tree_scope": scope,
        "input_register": {
            "path": INPUT_REGISTER.relative_to(ROOT).as_posix(),
            "sha256": sha256(INPUT_REGISTER),
            "required_record_count": len(evidence),
            "required_ids": list(REQUIRED_IDS),
        },
        "repository_asset_inventory": inventory,
        "asset_counts": counts,
        "source_evidence": evidence,
        "summary": {
            "required_evidence_records": len(evidence),
            "accepted_evidence_records": len(evidence) - len(missing),
            "missing_or_unaccepted_evidence_records": len(missing),
            "missing_evidence_ids": missing,
            "supplier_native_or_neutral_cad_files": counts["neutral_or_native_supplier_cad"],
            "technical_drawing_or_datasheet_pdfs": counts["technical_drawings_and_datasheets"],
            "supplier_spreadsheets": counts["supplier_spreadsheets"],
            "derived_mesh_exports": counts["derived_mesh_exports"],
            "blender_scenes": counts["blender_scenes"],
            "physical_source_authority_established": False,
        },
        "release_gates": {
            "physical_source_authority": False,
            "motor_gearbox_selected_and_rated": False,
            "output_shaft_geometry_and_ratings_verified": False,
            "chassis_rail_section_and_material_verified": False,
            "wheel_and_corner_loads_measured": False,
            "drive_contact_and_fault_loads_validated": False,
            "bearing_reactions_and_fits_defined": False,
            "rail_joint_and_attachment_defined": False,
            "ROB-02": "BLOCKED",
            "MOB-01": "BLOCKED",
        },
        "next_required_actions": [
            {"evidence_id": "CFG-003", "action": "Approve one wheel/drive family and its controlled interface definition."},
            {"evidence_id": "DRV-001", "action": "Provide manufacturer datasheets and exact motor, gearbox, brake and controller part numbers."},
            {"evidence_id": "MET-001/MET-002/MET-003", "action": "Identify the as-built robot rail and provide a controlled section drawing or the complete 17-field chassis survey with photos, datums and uncertainty."},
            {"evidence_id": "MET-004", "action": "Provide material grade, condition and traceability for the load-bearing chassis members."},
            {"evidence_id": "LOAD-002/LOAD-004", "action": "Measure corner reactions and define reviewed combined operating, impact, braking and fault load cases."},
            {"evidence_id": "DRV-002/DRV-003", "action": "Validate wheel-ground forces and output-shaft/bearing reactions from selected component data and approved load cases."},
            {"evidence_id": "JNT-001", "action": "Define the complete support-to-rail attachment after the actual rail geometry and material are accepted."},
        ],
        "limitations": [
            "A zero file count means no matching file is present in the visible working-tree snapshot only; sparse checkout is enabled and skipped paths are not scanned.",
            "The working tree currently exposes only the reported fraction of tracked paths; absence from this scan must not be interpreted as absence from the complete GitHub repository or an external supplier archive.",
            "Blender scenes, STL and OBJ files are not promoted to authoritative physical geometry by extension, filename or visual similarity.",
            "This audit reads repository paths and the existing evidence register only; it does not alter or open any CAD scene.",
            "No dimensions, materials, loads, ratings, fits or source identities are guessed or populated.",
        ],
    }
    return report


def main() -> None:
    report = build_report()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "asset_counts": report["asset_counts"], "source_records": report["summary"]["required_evidence_records"], "accepted": report["summary"]["accepted_evidence_records"], "output": OUTPUT.relative_to(ROOT).as_posix()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
