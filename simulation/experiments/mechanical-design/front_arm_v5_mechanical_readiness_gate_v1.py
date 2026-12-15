#!/usr/bin/env python3
"""Aggregate V5 mechanical prerequisites without granting engineering approval.

This is a read-only readiness audit. It does not create geometry, select parts,
size joints, certify a structure, or authorize manufacture or vehicle lifting.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_METROLOGY = ROOT / "cad/reports/robot/front_arm_v5_chassis_interface_metrology_validation_v1.json"
DEFAULT_LOAD_PATH = ROOT / "cad/reports/robot/front_arm_v5_load_path_and_actuation_gate_v1.json"
DEFAULT_OUTPUT = ROOT / "cad/reports/robot/front_arm_v5_mechanical_readiness_gate_v1.json"


def _at(record: dict[str, Any], *keys: str, default: Any = None) -> Any:
    value: Any = record
    for key in keys:
        if not isinstance(value, dict) or key not in value:
            return default
        value = value[key]
    return value


def _gate(gate_id: str, title: str, ready: bool, evidence: list[str], blockers: list[str],
          next_action: str) -> dict[str, Any]:
    return {
        "id": gate_id,
        "title": title,
        "status": "INPUTS_PRESENT_REVIEW_REQUIRED" if ready else "BLOCKED",
        "inputs_present": bool(ready),
        "evidence": evidence,
        "blockers": blockers,
        "next_action": next_action,
    }


def evaluate(metrology: dict[str, Any], load_path: dict[str, Any]) -> dict[str, Any]:
    gates: list[dict[str, Any]] = []

    metrology_complete = (
        metrology.get("physical_interface_input_complete") is True
        and metrology.get("status") == "measurements_complete_pending_engineering_review"
        and not metrology.get("errors")
    )
    gates.append(_gate(
        "physical_chassis_interface", "Physical chassis interface characterization", metrology_complete,
        [f"metrology status: {metrology.get('status', 'missing')}",
         f"measurement definitions: {metrology.get('measurement_definitions_complete', 0)}/"
         f"{metrology.get('measurement_definitions_expected', 17)}"],
        [] if metrology_complete else [
            "A complete, valid physical metrology record with identified sample, section type, wall faces where applicable, material evidence, attachment permissions and traceable photos is missing."
        ],
        "Measure the real host member and complete the metrology input; then obtain an engineering fit review.",
    ))

    basis_verified = (
        _at(load_path, "load_basis", "vehicle_mass_verified") is True
        and _at(load_path, "load_basis", "design_load_cases_verified") is True
        and _at(load_path, "load_basis", "status") == "verified_engineering_load_basis"
    )
    gates.append(_gate(
        "verified_design_loads", "Verified vehicle and design load basis", basis_verified,
        [f"vehicle mass verified: {_at(load_path, 'load_basis', 'vehicle_mass_verified', default=False)}",
         f"load basis status: {_at(load_path, 'load_basis', 'status', default='missing')}",
         f"design load cases verified: {_at(load_path, 'load_basis', 'design_load_cases_verified', default=False)}"],
        [] if basis_verified else [
            "The current load report marks the 1,600 kg vehicle mass and derived loads as historical assumptions; a verified set of vertical, horizontal, overturning, transient and uneven-load cases is absent."
        ],
        "Replace historical assumptions with traceable vehicle data and approved worst-case load cases, including dynamic and asymmetric cases.",
    ))

    guide = _at(load_path, "mechanical_architecture_gates", "linear_guidance", default={})
    guide_ready = (
        isinstance(guide, dict)
        and guide.get("status") == "APPROVED"
        and guide.get("supplier_ratings_verified") is True
        and guide.get("guide_spacing_verified") is True
    )
    gates.append(_gate(
        "linear_guidance", "Wide-spaced linear guidance and support structure", guide_ready,
        [f"architecture status: {_at(load_path, 'mechanical_architecture_gates', 'linear_guidance', 'status', default='missing')}",
         f"supplier ratings verified: {_at(load_path, 'mechanical_architecture_gates', 'linear_guidance', 'supplier_ratings_verified', default=False)}",
         f"guide spacing verified: {_at(load_path, 'mechanical_architecture_gates', 'linear_guidance', 'guide_spacing_verified', default=False)}"],
        [] if guide_ready else [
            "The Ø8 mm rods at 30 mm pitch were rejected for service-moment support; no approved replacement guide, supplier moment/static ratings or verified support spacing is recorded."
        ],
        "Redesign around rated profile rails or a captured carriage; calculate moment, direct shear, stiffness, fasteners and mounting structure from verified loads.",
    ))

    pivot = _at(load_path, "pivot_interface_candidate", default={})
    retention = _at(load_path, "mechanical_architecture_gates", "pivot_axial_retention", default={})
    pivot_ready = (
        isinstance(pivot, dict) and pivot.get("selected_for_this_V5_assembly") is True
        and isinstance(retention, dict) and retention.get("status") == "APPROVED"
        and retention.get("supplier_installation_reviewed") is True
    )
    gates.append(_gate(
        "pivot_and_axial_retention", "Pivot bearing, hub and axial retention", pivot_ready,
        [f"bearing selected for V5: {_at(load_path, 'pivot_interface_candidate', 'selected_for_this_V5_assembly', default=False)}",
         f"axial retention status: {_at(load_path, 'mechanical_architecture_gates', 'pivot_axial_retention', 'status', default='missing')}",
         f"supplier installation reviewed: {_at(load_path, 'mechanical_architecture_gates', 'pivot_axial_retention', 'supplier_installation_reviewed', default=False)}"],
        [] if pivot_ready else [
            "The Ø34 mm open boss is not a bearing seat; no V5 bearing selection, controlled hub/shoulders, retaining flange or supplier-reviewed installation is recorded."
        ],
        "Define a dedicated annular bearing housing and hub, then verify fit, stiffness, bolt group, retention and supplier installation requirements.",
    ))

    chassis = _at(load_path, "mechanical_architecture_gates", "chassis_mount", default={})
    chassis_ready = (
        isinstance(chassis, dict) and chassis.get("status") == "APPROVED"
        and chassis.get("joint_calculation_status") == "APPROVED"
        and metrology_complete
    )
    gates.append(_gate(
        "chassis_attachment", "Structural subframe and chassis attachment", chassis_ready,
        [f"chassis mount status: {_at(load_path, 'mechanical_architecture_gates', 'chassis_mount', 'status', default='missing')}",
         f"joint calculation status: {_at(load_path, 'mechanical_architecture_gates', 'chassis_mount', 'joint_calculation_status', default='missing')}",
         f"physical interface complete: {metrology_complete}"],
        [] if chassis_ready else [
            "No accepted structural mounting zone, approved drilling/welding method, joint calculation or verified host-member section is recorded."
        ],
        "Design a subframe matched to the measured section and permitted attachment method; document the complete load path and joint calculations.",
    ))

    locks = _at(load_path, "mechanical_architecture_gates", "anti_backdrive", default={})
    locks_ready = (
        isinstance(locks, dict) and locks.get("status") == "APPROVED"
        and locks.get("hardware_defined") is True
        and locks.get("lock_state_sensing_verified") is True
    )
    gates.append(_gate(
        "positive_load_locks", "Independent positive mechanical load locks", locks_ready,
        [f"anti-backdrive status: {_at(load_path, 'mechanical_architecture_gates', 'anti_backdrive', 'status', default='missing')}",
         f"hardware defined: {_at(load_path, 'mechanical_architecture_gates', 'anti_backdrive', 'hardware_defined', default=False)}",
         f"lock sensing verified: {_at(load_path, 'mechanical_architecture_gates', 'anti_backdrive', 'lock_state_sensing_verified', default=False)}"],
        [] if locks_ready else [
            "No independent positive lock hardware, lock engagement geometry, sensing or control interlock is defined; the drive screw or motor brake cannot substitute for the locks."
        ],
        "Design mechanically captured service locks that transfer load into the fixed frame; add independent state sensing and a motion interlock.",
    ))

    ready_count = sum(g["inputs_present"] for g in gates)
    all_inputs_present = ready_count == len(gates)
    blocked_ids = [g["id"] for g in gates if not g["inputs_present"]]
    return {
        "schema_version": "1.0",
        "study": "front_arm_v5_mechanical_readiness_gate_v1",
        "status": "INPUTS_PRESENT_ENGINEERING_REVIEW_REQUIRED" if all_inputs_present else "BLOCKED_PREREQUISITES_MISSING",
        "scope": "readiness audit only; not a design approval, safety certification or release authorization",
        "gate_count": len(gates),
        "gates_with_inputs_present": ready_count,
        "gates_blocked": len(gates) - ready_count,
        "blocked_gate_ids": blocked_ids,
        "preliminary_mechanical_design_inputs_complete": all_inputs_present,
        "manufacturing_release_authorized": False,
        "fea_authorized": False,
        "loaded_motion_authorized": False,
        "vehicle_lifting_authorized": False,
        "gates": gates,
        "decision": (
            "All prerequisite inputs are present, but qualified engineering review, independent verification and formal release remain mandatory."
            if all_inputs_present else
            "Do not freeze the chassis interface, size its attachment, generate a production interface or treat the assembly as load-bearing. Continue only with non-committal concept work while the listed evidence is missing."
        ),
        "limitations": [
            "The gate only checks the explicit fields in its source reports; it does not verify the authenticity of external evidence.",
            "An INPUTS_PRESENT status is not a calculation, independent review, design acceptance or proof of safety.",
            "This program never grants manufacturing, FEA, loaded-motion or vehicle-lifting authorization.",
        ],
        "sources": {
            "metrology_validation": str(DEFAULT_METROLOGY.relative_to(ROOT)),
            "load_path_assessment": str(DEFAULT_LOAD_PATH.relative_to(ROOT)),
        },
    }


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: JSON root must be an object")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrology", type=Path, default=DEFAULT_METROLOGY)
    parser.add_argument("--load-path", type=Path, default=DEFAULT_LOAD_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--require-inputs", action="store_true", help="return exit 2 if any prerequisite gate is blocked")
    args = parser.parse_args()
    try:
        metrology = _read_json(args.metrology)
        load_path = _read_json(args.load_path)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"INPUT_ERROR: {exc}")
        return 1

    report = evaluate(metrology, load_path)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("STATUS", report["status"])
    print("GATES", f"{report['gates_with_inputs_present']}/{report['gate_count']} inputs present")
    print("BLOCKED", ",".join(report["blocked_gate_ids"]) or "none")
    print("MANUFACTURING_RELEASE_AUTHORIZED", report["manufacturing_release_authorized"])
    print("VEHICLE_LIFTING_AUTHORIZED", report["vehicle_lifting_authorized"])
    print("REPORT", args.output)
    if args.require_inputs and not report["preliminary_mechanical_design_inputs_complete"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
