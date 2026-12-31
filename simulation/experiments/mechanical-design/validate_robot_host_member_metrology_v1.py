#!/usr/bin/env python3
"""Validate as-built robot host-member identity, section, wall and material evidence.

Completeness only. This validator does not infer a section or material and never
accepts structural adequacy, joints, fabrication, FEA or loaded operation.
"""
from __future__ import annotations

import argparse
import json
import math
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
TEMPLATE = ROOT / "cad/reports/robot/robot_host_member_metrology_template_v1.json"
REPORT = ROOT / "cad/reports/robot/robot_host_member_metrology_validation_v1.json"
SECTION_TYPES = {"solid_bar", "closed_hollow_section", "open_channel", "other", "unknown"}
REQUIRED_CONTEXT = ("vehicle_build_id", "robot_assembly_id", "assembly_revision", "survey_date", "operator_id", "measurement_condition")
REQUIRED_IDENTITY = ("member_id", "component_location", "part_number", "revision", "serial_or_lot", "identification_method", "identification_evidence_ref")


def measurement_template(unit: str = "mm") -> dict[str, Any]:
    return {
        "status": "not_measured", "unit": unit, "readings": [None, None, None],
        "reading_ids": ["R1", "R2", "R3"], "method": None, "instrument_id": None,
        "instrument_resolution": None, "expanded_uncertainty": None,
        "calibration_certificate_ref": None, "datum_ref": None, "evidence_refs": [],
        "not_applicable_reason": None, "not_applicable_reviewed_by": None,
        "not_applicable_reviewed_on": None,
    }


def build_template() -> dict[str, Any]:
    return {
        "schema_id": "robot_host_member_metrology_v1", "schema_version": 1,
        "record_status": "NOT_MEASURED", "authority": "METROLOGY_CAPTURE_ONLY_NOT_DESIGN_AUTHORITY",
        "survey_context": {key: None for key in REQUIRED_CONTEXT},
        "members": [],
        "capture_rules": {
            "minimum_independent_readings_per_characteristic": 3,
            "section_station_count": 3,
            "note": "Three stations and three readings document variation/repeatability; they are not manufacturing tolerances.",
        },
    }


def member_template() -> dict[str, Any]:
    return {
        "identity": {key: None for key in REQUIRED_IDENTITY},
        "physical_sample_id": None,
        "section_type": "unknown",
        "section_profile_description": None,
        "section_sketch_or_drawing_ref": None,
        "datum_scheme": {"A": None, "B": None, "C": None, "photo_refs": []},
        "section_stations": [
            {"station_id": key, "longitudinal_location_description": None, "datum_ref": None,
             "outer_width": measurement_template(), "outer_height": measurement_template(),
             "additional_dimensions": []}
            for key in ("SECTION_NEAR_END", "SECTION_MOUNT_ZONE", "SECTION_FAR_END")
        ],
        "wall_faces": [],
        "wall_thickness_by_face": {},
        "material": {
            "status": "unknown", "grade_or_designation": None, "standard_or_specification": None,
            "manufacturer": None, "heat_or_lot": None, "certificate_or_traceability_ref": None,
            "identification_method": None, "reviewed_by": None, "reviewed_on": None,
        },
        "condition": {
            "inspection_method": None, "coating_or_surface_treatment": None,
            "corrosion_observations": None, "damage_or_repair_observations": None,
            "photo_refs": [],
        },
        "attachment_permissions": {
            "drilling": "unknown", "welding": "unknown", "authority_ref": None,
            "reviewed_by": None, "reviewed_on": None,
        },
        "general_photo_refs": [],
    }


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def validate_measurement(item: Any, label: str, issues: list[str], *, unit: str = "mm", positive: bool = True) -> tuple[bool, bool]:
    if not isinstance(item, dict):
        issues.append(f"{label}: measurement object required")
        return False, False
    if item.get("unit") != unit:
        issues.append(f"{label}: unit must be {unit}")
    status = item.get("status")
    if status == "not_applicable":
        keys = ("not_applicable_reason", "not_applicable_reviewed_by", "not_applicable_reviewed_on")
        if not all(_nonempty(item.get(key)) for key in keys):
            issues.append(f"{label}: N/A requires reason, reviewer and review date")
            return False, False
        try:
            date.fromisoformat(item["not_applicable_reviewed_on"])
        except ValueError:
            issues.append(f"{label}: N/A review date must be YYYY-MM-DD")
            return False, False
        return True, False
    if status != "measured":
        issues.append(f"{label}: not measured")
        return False, False
    readings = item.get("readings")
    if not isinstance(readings, list) or len(readings) != 3 or not all(_finite(v) for v in readings):
        issues.append(f"{label}: exactly three finite readings required")
    elif positive and any(v <= 0 for v in readings):
        issues.append(f"{label}: all readings must be positive")
    elif not positive and any(v < 0 for v in readings):
        issues.append(f"{label}: readings must be non-negative")
    reading_ids = item.get("reading_ids")
    if not isinstance(reading_ids, list) or len(reading_ids) != 3 or not all(_nonempty(v) for v in reading_ids) or len(set(reading_ids)) != 3:
        issues.append(f"{label}: three distinct repeat-reading IDs required")
    for key in ("method", "instrument_id", "calibration_certificate_ref", "datum_ref"):
        if not _nonempty(item.get(key)):
            issues.append(f"{label}: {key} required")
    if not _finite(item.get("instrument_resolution")) or item["instrument_resolution"] <= 0:
        issues.append(f"{label}: positive instrument_resolution required")
    if not _finite(item.get("expanded_uncertainty")) or item["expanded_uncertainty"] < 0:
        issues.append(f"{label}: non-negative expanded_uncertainty required")
    refs = item.get("evidence_refs")
    if not isinstance(refs, list) or not refs or not all(_nonempty(v) for v in refs):
        issues.append(f"{label}: evidence/photo references required")
    complete = not any(issue.startswith(label + ":") for issue in issues)
    return complete, complete


def validate_record(record: dict[str, Any]) -> dict[str, Any]:
    issues: list[str] = []
    if record.get("schema_id") != "robot_host_member_metrology_v1" or record.get("schema_version") != 1:
        issues.append("schema: unsupported identifier or version")
    context = record.get("survey_context")
    if not isinstance(context, dict):
        context = {}
        issues.append("survey_context: object required")
    for key in REQUIRED_CONTEXT:
        if not _nonempty(context.get(key)):
            issues.append(f"survey_context.{key}: required")
    if _nonempty(context.get("survey_date")):
        try:
            date.fromisoformat(context["survey_date"])
        except ValueError:
            issues.append("survey_context.survey_date: must be YYYY-MM-DD")

    members = record.get("members")
    if not isinstance(members, list):
        members = []
        issues.append("members: list required")
    ids: list[str] = []
    complete_members = 0
    measured_characteristics = 0
    expected_characteristics = 0
    member_summaries: list[dict[str, Any]] = []
    for index, member in enumerate(members):
        label = f"members[{index}]"
        member_issue_start = len(issues)
        if not isinstance(member, dict):
            issues.append(f"{label}: object required")
            continue
        identity = member.get("identity")
        if not isinstance(identity, dict):
            identity = {}
            issues.append(f"{label}.identity: object required")
        for key in REQUIRED_IDENTITY:
            if not _nonempty(identity.get(key)):
                issues.append(f"{label}.identity.{key}: required")
        mid = identity.get("member_id")
        if _nonempty(mid):
            ids.append(mid.strip())
        if not _nonempty(member.get("physical_sample_id")):
            issues.append(f"{label}.physical_sample_id: actual sample ID required")
        section_type = member.get("section_type")
        if section_type not in SECTION_TYPES - {"unknown"}:
            issues.append(f"{label}.section_type: physical section type must be identified")
        if not _nonempty(member.get("section_profile_description")) or not _nonempty(member.get("section_sketch_or_drawing_ref")):
            issues.append(f"{label}: section profile description and measured sketch/drawing reference required")
        datum = member.get("datum_scheme")
        if not isinstance(datum, dict) or not all(_nonempty(datum.get(axis)) for axis in ("A", "B", "C")) or not isinstance(datum.get("photo_refs"), list) or not datum.get("photo_refs"):
            issues.append(f"{label}.datum_scheme: A/B/C datums and identifying photos required")

        stations = member.get("section_stations")
        station_ids: list[str] = []
        if not isinstance(stations, list) or len(stations) != 3:
            issues.append(f"{label}.section_stations: exactly three physical section stations required")
            stations = stations if isinstance(stations, list) else []
        member_measured = 0
        member_complete = True
        for si, station in enumerate(stations):
            slabel = f"{label}.section_stations[{si}]"
            if not isinstance(station, dict):
                issues.append(f"{slabel}: object required")
                member_complete = False
                continue
            sid = station.get("station_id")
            if not _nonempty(sid):
                issues.append(f"{slabel}.station_id: required")
            else:
                station_ids.append(sid)
            if not _nonempty(station.get("longitudinal_location_description")) or not _nonempty(station.get("datum_ref")):
                issues.append(f"{slabel}: location description and datum reference required")
            for dim in ("outer_width", "outer_height"):
                expected_characteristics += 1
                before = len(issues)
                complete, measured = validate_measurement(station.get(dim), f"{slabel}.{dim}", issues)
                member_complete &= complete
                member_measured += int(measured)
                if complete and len(issues) != before:
                    member_complete = False
        if len(station_ids) != len(set(station_ids)):
            issues.append(f"{label}.section_stations: station IDs must be unique")
        if len(station_ids) != 3:
            member_complete = False

        wall_faces = member.get("wall_faces")
        wall_map = member.get("wall_thickness_by_face")
        if not isinstance(wall_faces, list) or not all(_nonempty(v) for v in wall_faces) or len(wall_faces) != len(set(wall_faces)):
            issues.append(f"{label}.wall_faces: unique, explicitly named physical faces required (empty only for solid bar)")
            wall_faces = []
        if not isinstance(wall_map, dict):
            issues.append(f"{label}.wall_thickness_by_face: object required")
            wall_map = {}
        if set(wall_map) - set(wall_faces):
            issues.append(f"{label}.wall_thickness_by_face: contains undeclared wall-face keys")
            member_complete = False
        if section_type in {"closed_hollow_section", "open_channel"}:
            if not wall_faces:
                issues.append(f"{label}: hollow/open sections require every wall face to be named")
            for face in wall_faces:
                series = wall_map.get(face)
                if not isinstance(series, list) or len(series) != 3:
                    issues.append(f"{label}.wall_thickness_by_face.{face}: three station measurements required")
                    member_complete = False
                    continue
                for wi, entry in enumerate(series):
                    expected_characteristics += 1
                    complete, measured = validate_measurement(entry, f"{label}.wall_thickness_by_face.{face}[{wi}]", issues)
                    member_complete &= complete
                    member_measured += int(measured)
        elif section_type == "solid_bar" and (wall_faces or wall_map):
            issues.append(f"{label}: solid bar must not declare wall thickness; document solid section explicitly")
            member_complete = False
        elif section_type == "other" and not _nonempty(member.get("section_profile_description")):
            member_complete = False

        material = member.get("material")
        material_ok = isinstance(material, dict) and material.get("status") == "identified" and all(_nonempty(material.get(k)) for k in ("grade_or_designation", "standard_or_specification", "certificate_or_traceability_ref", "identification_method", "reviewed_by", "reviewed_on"))
        if material_ok:
            try:
                date.fromisoformat(material["reviewed_on"])
            except ValueError:
                material_ok = False
        if not material_ok:
            issues.append(f"{label}.material: traceable grade/specification and independent review required")
            member_complete = False
        condition = member.get("condition")
        condition_ok = isinstance(condition, dict) and all(_nonempty(condition.get(k)) for k in ("inspection_method", "coating_or_surface_treatment", "corrosion_observations", "damage_or_repair_observations")) and isinstance(condition.get("photo_refs"), list) and bool(condition.get("photo_refs"))
        if not condition_ok:
            issues.append(f"{label}.condition: inspection method, condition findings and photos required")
            member_complete = False
        permissions = member.get("attachment_permissions")
        permissions_ok = isinstance(permissions, dict) and all(permissions.get(k) in {"allowed", "prohibited"} for k in ("drilling", "welding")) and all(_nonempty(permissions.get(k)) for k in ("authority_ref", "reviewed_by", "reviewed_on"))
        if permissions_ok:
            try:
                date.fromisoformat(permissions["reviewed_on"])
            except ValueError:
                permissions_ok = False
        if not permissions_ok:
            issues.append(f"{label}.attachment_permissions: drilling/welding permissions and authority review required")
            member_complete = False
        photos = member.get("general_photo_refs")
        if not isinstance(photos, list) or len(photos) < 2 or not all(_nonempty(v) for v in photos):
            issues.append(f"{label}.general_photo_refs: at least two context photos required")
            member_complete = False
        if len(issues) > member_issue_start:
            member_complete = False
        if member_complete:
            complete_members += 1
        measured_characteristics += member_measured
        member_summaries.append({"member_id": mid, "section_type": section_type, "measured_characteristics": member_measured, "complete": member_complete})
    if len(ids) != len(set(ids)):
        issues.append("members: member_id values must be unique")

    if record == build_template():
        status = "TEMPLATE_EMPTY"
    elif members and complete_members == len(members) and not issues:
        status = "MET-001-003-004_COMPLETE_PENDING_ENGINEERING_REVIEW"
    else:
        status = "INCOMPLETE"
    return {
        "schema_id": "robot_host_member_metrology_validation_v1", "schema_version": 1,
        "status": status, "member_count": len(members), "complete_member_count": complete_members,
        "expected_numeric_characteristics": expected_characteristics,
        "measured_numeric_characteristics": measured_characteristics,
        "member_summaries": member_summaries, "issues": issues,
        "physical_acceptance": False, "engineering_review_required": True,
        "structural_design_authorized": False, "fea_authorized": False,
        "fabrication_authorized": False, "loaded_operation_authorized": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=TEMPLATE)
    parser.add_argument("--output", type=Path, default=REPORT)
    parser.add_argument("--init-template", action="store_true")
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    if args.init_template:
        args.input.parent.mkdir(parents=True, exist_ok=True)
        args.input.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Template written: {args.input}")
        return 0
    try:
        record = json.loads(args.input.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Cannot read input: {exc}")
        return 2
    report = validate_record(record)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("status", "member_count", "complete_member_count", "measured_numeric_characteristics", "physical_acceptance")}, indent=2, ensure_ascii=False))
    if args.require_complete and report["status"] != "MET-001-003-004_COMPLETE_PENDING_ENGINEERING_REVIEW":
        return 2
    return 0 if report["status"] in {"TEMPLATE_EMPTY", "MET-001-003-004_COMPLETE_PENDING_ENGINEERING_REVIEW"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
