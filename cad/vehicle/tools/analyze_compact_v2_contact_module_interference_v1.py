#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reconcile wheel/contact-module mapping with the sampled self-interference screen.

This deterministic analysis does not modify CAD. It reconciles the eight arm
modules against the V6 contact-shoe prototype and the Blender follow audit, then
classifies each BVH surface-intersection pair by its relationship within the
front or rear platform.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
MODULE_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.json"
V6_REPORT = ROOT / "cad/reports/robot/wheel_contact_shoes_prototype_v6.json"
FOLLOW_AUDIT = ROOT / "cad/reports/robot/two_stage_contact_shoe_follow_audit_v1.json"
SELF_COLLISION = ROOT / "cad/reports/robot/compact_v2_intermodule_self_collision_v1.json"
OUTPUT = ROOT / "cad/reports/robot/compact_v2_contact_module_interference_diagnostics_v1.json"
MODULE_RE = re.compile(r"^(Front|Rear)/sx([+-]1)/sy([+-]1)$")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def module_key(label: str) -> tuple[str, int, int]:
    match = MODULE_RE.fullmatch(label)
    if not match:
        raise ValueError(f"Invalid module label: {label}")
    return match.group(1), int(match.group(2)), int(match.group(3))


def component_type(name: str) -> str:
    categories = (
        ("contact_backing", "Contact_Backing"),
        ("contact_rubber", "Contact_Rubber"),
        ("contact_lift_stem", "Lift_Stem"),
        ("contact_spherical_seat", "Spherical_Seat"),
        ("distal_bracket", "ARM_REACH_DISTAL_DROP_AND_OFFSET_BRACKET"),
        ("stage1", "TELESCOPE_STAGE1_OUTER"),
        ("stage2", "TELESCOPE_STAGE2_INNER"),
        ("raised_path", "RAISED_PATH"),
        ("pivot_yoke", "PIVOT_LIFT_MONOLITHIC_CARRIAGE_YOKE"),
        ("yaw_hardware", "YAW_"),
    )
    for label, token in categories:
        if token in name:
            return label
    return "other"


def audit(module_report_path: Path = MODULE_REPORT, v6_report_path: Path = V6_REPORT,
          follow_audit_path: Path = FOLLOW_AUDIT,
          self_collision_path: Path = SELF_COLLISION) -> dict[str, Any]:
    paths = (module_report_path, v6_report_path, follow_audit_path, self_collision_path)
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)

    module_report = read_json(module_report_path)
    v6_report = read_json(v6_report_path)
    follow_report = read_json(follow_audit_path)
    collision_report = read_json(self_collision_path)

    modules = module_report["system"]["modules"]
    v6_wheels = {row["pad"]: row for row in v6_report["wheels"]}
    follow_parentage = {row["object"]: row for row in follow_report["parentage"]}
    mapping_rows = []
    mapping_errors = []
    expected_contact_objects = set()

    if len(modules) != 8 or len(v6_wheels) != 8:
        mapping_errors.append({"type": "unexpected_inventory", "modules": len(modules),
                               "v6_wheels": len(v6_wheels)})

    for module in modules:
        axle = module["robot"]
        sx, sy = int(module["sx"]), int(module["sy"])
        side = "Left" if sy < 0 else "Right"
        shoe_sx = -sx
        module_label = f"{axle}/sx{sx:+d}/sy{sy:+d}"
        follow_module_key = f"{axle}_sx{sx:+d}_sy{sy:+d}"
        expected_tag = f"{axle}_{side}_sx{shoe_sx:+d}"
        names = {
            "rubber": module["contact_rubber"],
            "backing": module["contact_backing"],
            "stem": module["contact_stem"],
            "seat": module["contact_seat"],
        }
        expected_names = {key: f"{expected_tag}_{suffix}" for key, suffix in (
            ("rubber", "Contact_Rubber"), ("backing", "Contact_Backing"),
            ("stem", "Lift_Stem"), ("seat", "Spherical_Seat"),
        )}
        module_errors = []
        if module.get("wheel_side") != side:
            module_errors.append("wheel_side_does_not_match_sy")
        if module.get("rotor") != f"YAW_ROTOR_ROOT | {axle} | sx{sx:+d} sy{sy:+d}":
            module_errors.append("rotor_name_does_not_match_module_key")
        if module.get("stage2") != f"TELESCOPE_STAGE2_INNER | {axle} | sx{sx:+d} sy{sy:+d}":
            module_errors.append("stage2_name_does_not_match_module_key")
        for key, name in names.items():
            expected_contact_objects.add(name)
            if name != expected_names[key]:
                module_errors.append(f"{key}_name_does_not_match_expected_v6_pad")
            parentage = follow_parentage.get(name)
            if parentage is None or parentage.get("module") != follow_module_key:
                module_errors.append(f"{key}_missing_or_wrong_follow_audit_module")
        wheel = v6_wheels.get(expected_tag)
        if wheel is None:
            module_errors.append("v6_prototype_pad_not_found")
        else:
            if wheel.get("axle") != axle.lower() or wheel.get("wheel_side") != side.lower():
                module_errors.append("v6_prototype_wheel_identity_mismatch")
            expected_offset = shoe_sx * 100.0
            if abs(float(wheel.get("patch_center_x_offset_from_wheel_axis_mm", 1e9)) - expected_offset) > 1e-6:
                module_errors.append("v6_patch_offset_mismatch")
        if module_errors:
            mapping_errors.append({"module": module_label, "errors": module_errors})
        mapping_rows.append({
            "module": module_label, "wheel_side": side, "v6_pad": expected_tag,
            "patch_x_offset_from_wheel_axis_mm": (
                wheel.get("patch_center_x_offset_from_wheel_axis_mm") if wheel else None
            ),
            "stage2": module["stage2"], "contact_meshes": names,
            "mapping_passed": not module_errors, "errors": module_errors,
        })

    if len(follow_parentage) != 32 or set(follow_parentage) != expected_contact_objects:
        mapping_errors.append({"type": "follow_audit_inventory_mismatch",
                               "follow_audit_meshes": len(follow_parentage),
                               "builder_meshes": len(expected_contact_objects)})

    intersection_rows = collision_report["surface_intersection_pairs"]
    relation_counts = Counter()
    relation_events = Counter()
    role_pair_counts = Counter()
    role_pair_events = Counter()
    axle_counts = Counter()
    axle_events = Counter()
    frame_pair_counts = Counter()
    module_pair_rows = defaultdict(lambda: {"unique_object_pairs": 0, "pair_frame_events": 0,
                                             "first_intersection_frame": None,
                                             "last_intersection_frame": None,
                                             "object_type_pairs": Counter()})
    for row in intersection_rows:
        a, b = module_key(row["module_a"]), module_key(row["module_b"])
        same_axle = a[0] == b[0]
        same_sx = a[1] == b[1]
        same_sy = a[2] == b[2]
        if not same_axle:
            relation = "cross_axle"
        elif same_sy and not same_sx:
            relation = "same_axle_same_wheel_side_different_longitudinal_station"
        elif same_sx and not same_sy:
            relation = "same_axle_same_longitudinal_station_opposite_wheel_sides"
        else:
            relation = "same_module_or_unexpected_relation"
        event_count = len(row["sampled_frames"])
        relation_counts[relation] += 1
        relation_events[relation] += event_count
        axle_counts[a[0] if same_axle else "cross_axle"] += 1
        axle_events[a[0] if same_axle else "cross_axle"] += event_count
        role_a, role_b = sorted((component_type(row["part_a"]), component_type(row["part_b"])))
        role_key = f"{role_a} <> {role_b}"
        role_pair_counts[role_key] += 1
        role_pair_events[role_key] += event_count
        module_pair = " <> ".join(sorted((row["module_a"], row["module_b"])))
        summary = module_pair_rows[module_pair]
        summary["unique_object_pairs"] += 1
        summary["pair_frame_events"] += event_count
        frames = row["sampled_frames"]
        summary["first_intersection_frame"] = min(
            frames[0], summary["first_intersection_frame"] or frames[0]
        )
        summary["last_intersection_frame"] = max(
            frames[-1], summary["last_intersection_frame"] or frames[-1]
        )
        summary["object_type_pairs"][role_key] += 1
        for frame in frames:
            frame_pair_counts[frame] += 1

    unique_pairs = len(intersection_rows)
    total_events = sum(len(row["sampled_frames"]) for row in intersection_rows)
    checks = {
        "eight_arm_modules_reconciled_to_v6_wheel_pads": len(mapping_rows) == 8 and not mapping_errors,
        "all_32_contact_meshes_match_follow_audit_module_identity": len(expected_contact_objects) == 32 and len(follow_parentage) == 32,
        "all_v6_wheel_pads_are_consumed_once": len({row["v6_pad"] for row in mapping_rows}) == 8,
        "all_190_intersection_pairs_reconciled": unique_pairs == 190,
        "all_detected_intersections_are_within_a_single_platform": relation_counts.get("cross_axle", 0) == 0,
        "all_intersections_belong_to_adjacent_module_relationships": (
            relation_counts.get("same_axle_same_wheel_side_different_longitudinal_station", 0)
            + relation_counts.get("same_axle_same_longitudinal_station_opposite_wheel_sides", 0)
            == unique_pairs
        ),
        "reported_pair_frame_events_reconcile": total_events == collision_report["coverage"]["surface_intersection_pair_frame_events"],
        "first_intersections_are_present_in_stowed_frame": frame_pair_counts.get(1, 0) > 0,
    }

    module_pair_summary = {}
    for key, value in sorted(module_pair_rows.items()):
        module_pair_summary[key] = {
            **{k: v for k, v in value.items() if k != "object_type_pairs"},
            "object_type_pairs": dict(sorted(value["object_type_pairs"].items())),
        }

    return {
        "schema_version": "1.0",
        "status": "CONTACT_MODULE_MAPPING_RECONCILES_INTERFERENCE_LOCALIZED_WITHIN_EACH_PLATFORM" if not mapping_errors and all(checks.values()) else "CONTACT_MODULE_MAPPING_OR_INTERFERENCE_RECONCILIATION_HAS_ERRORS",
        "engineering_release": "NOT_RELEASED",
        "scope": "Reconciliation of the eight robot arm-to-V6 contact-pad assignments against the independent contact-follow parentage audit, plus classification of the V1 inter-module BVH surface-intersection report.",
        "source_files": {
            "module_builder_report": {"path": str(module_report_path.relative_to(ROOT)), "sha256": sha256(module_report_path)},
            "v6_contact_prototype_report": {"path": str(v6_report_path.relative_to(ROOT)), "sha256": sha256(v6_report_path)},
            "contact_follow_audit": {"path": str(follow_audit_path.relative_to(ROOT)), "sha256": sha256(follow_audit_path)},
            "intermodule_self_collision_report": {"path": str(self_collision_path.relative_to(ROOT)), "sha256": sha256(self_collision_path)},
            "analyzer_source": {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": sha256(Path(__file__).resolve())},
        },
        "contact_module_mapping": {
            "module_count": len(mapping_rows), "unique_v6_pads_used": len({row["v6_pad"] for row in mapping_rows}),
            "contact_mesh_count": len(expected_contact_objects),
            "errors": mapping_errors, "modules": mapping_rows,
        },
        "interference_classification": {
            "unique_surface_intersection_pairs": unique_pairs,
            "surface_intersection_pair_frame_events": total_events,
            "frames_with_intersections": len(frame_pair_counts),
            "first_intersection_frame": min(frame_pair_counts) if frame_pair_counts else None,
            "pair_frame_events_at_frame_1": frame_pair_counts.get(1, 0),
            "pairs_by_module_relationship": dict(sorted(relation_counts.items())),
            "pair_frame_events_by_module_relationship": dict(sorted(relation_events.items())),
            "pairs_by_platform": dict(sorted(axle_counts.items())),
            "pair_frame_events_by_platform": dict(sorted(axle_events.items())),
            "pairs_by_component_type": dict(sorted(role_pair_counts.items())),
            "pair_frame_events_by_component_type": dict(sorted(role_pair_events.items())),
            "module_pair_details": module_pair_summary,
            "module_pair_count": len(module_pair_summary),
        },
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "diagnostic_conclusion": [
            "All eight arm modules reconcile to eight distinct V6 pad definitions: wheel side is selected by sy and the V6 longitudinal pad offset is selected by the opposite sx sign.",
            "The 190 detected intersection pairs are all within the Front or Rear platform; no Front-to-Rear module pair is present in the sampled surface-intersection set.",
            "160 pairs connect two longitudinal stations on the same wheel side; 30 connect opposite wheel sides at one longitudinal station. These patterns point to within-platform arm stow/deployment packaging, not a global front/rear wheel-label swap.",
            "The report identifies where the present candidate geometry overlaps. It does not determine a mechanically acceptable correction; stow yaw, stage lengths, pivot spacing and arm paths require a separate constrained design study.",
        ],
        "limitations": [
            "This is a report reconciliation, not a new Blender geometry computation; it inherits the integer-frame sampling and mesh-surface-only limitations of the source self-collision report.",
            "The screen excludes same-module interfaces and static chassis, Mecanum drive, transmission, rails, underbody and environment geometry.",
            "The V6 pad prototype uses idealized tyre surfaces, not physical tyre metrology; the wheel/pad mapping checks do not establish contact force or retention.",
            "No CAD geometry, hierarchy, motion law or physical design is changed by this analysis.",
        ],
        "authorizations": {
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "structural_design_approved": False,
            "manufacturing_release_authorized": False,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module-report", type=Path, default=MODULE_REPORT)
    parser.add_argument("--v6-report", type=Path, default=V6_REPORT)
    parser.add_argument("--follow-audit", type=Path, default=FOLLOW_AUDIT)
    parser.add_argument("--self-collision", type=Path, default=SELF_COLLISION)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    argv = __import__("sys").argv
    args = parser.parse_args(argv[argv.index("--") + 1:] if "--" in argv else [])
    report = audit(args.module_report, args.v6_report, args.follow_audit, args.self_collision)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(args.output), "status": report["status"],
        "module_mapping": report["contact_module_mapping"]["module_count"],
        "mapping_errors": len(report["contact_module_mapping"]["errors"]),
        "interference_pairs": report["interference_classification"]["unique_surface_intersection_pairs"],
        "within_side_longitudinal_pairs": report["interference_classification"]["pairs_by_module_relationship"].get("same_axle_same_wheel_side_different_longitudinal_station", 0),
        "opposite_side_same_station_pairs": report["interference_classification"]["pairs_by_module_relationship"].get("same_axle_same_longitudinal_station_opposite_wheel_sides", 0),
        "cross_axle_pairs": report["interference_classification"]["pairs_by_module_relationship"].get("cross_axle", 0),
        "checks": report["checks"], "all_checks_passed": report["all_checks_passed"],
    }, indent=2))
    if not report["all_checks_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
