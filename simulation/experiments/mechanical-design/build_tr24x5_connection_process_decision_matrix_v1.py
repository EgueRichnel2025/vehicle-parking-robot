#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a process-aware decision matrix for the TR24x5 bench joints.

This is a qualitative engineering-screening aid. It deliberately does not rank,
select, size or approve any topology or joining process.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "cad/assemblies/test-benches/tr24x5_connection_architecture_study_v1/tr24x5_connection_architecture_study_v1.json"
CASEWISE = ROOT / "simulation/results/tr24x5_joint_casewise_wrenches_v1/tr24x5_joint_casewise_wrenches_v1.json"
OUT_DIR = ROOT / "simulation/results/tr24x5_connection_process_decision_matrix_v1"
OUT = OUT_DIR / "tr24x5_connection_process_decision_matrix_v1.json"

PROCESS_FAMILIES = {
    "welded": {
        "general_fit": "PERMANENT_SHOP_ASSEMBLY",
        "advantages": [
            "Can provide a compact continuous steel-to-steel load path when joint preparation and weld details are designed correctly.",
            "Can reduce the number of field fasteners and external protrusions.",
        ],
        "risks_and_evidence": [
            "Requires an appropriate qualified welding procedure and qualified personnel for the actual material, thickness and process.",
            "Heat input, distortion, residual stress, local HAZ effects and sequence must be controlled.",
            "Weld access, root/fusion inspection and corrosion protection of cavities must be demonstrated.",
            "Weld size, effective length, termination and inspection class cannot be selected from the present concept study.",
        ],
        "maintenance_and_reversibility": "Low reversibility; repair or replacement generally requires cutting and rework.",
        "required_shop_evidence": [
            "Available welding process and position capability",
            "WPS/PQR or applicable qualified procedure route",
            "Welder qualification and inspection capability",
            "Distortion-control and dimensional inspection plan",
        ],
    },
    "bolted": {
        "general_fit": "DEMOUNTABLE_MECHANICAL_ASSEMBLY",
        "advantages": [
            "Can permit disassembly, replacement and field assembly without site welding.",
            "Can improve visual access to fasteners when the pattern and tool clearances are designed for it.",
        ],
        "risks_and_evidence": [
            "Bolt-group force distribution, eccentricity, prying, bearing, tear-out, net section, block shear and slip must be evaluated as applicable.",
            "Hollow-section walls may need sleeves, internal plates, diaphragms or other anti-crushing load paths.",
            "Through-bolt access, wrench clearance, hole tolerances and corrosion at faying surfaces must be resolved.",
            "Bolt grade, diameter, preload, hole type, tightening method and locking method remain unspecified.",
        ],
        "maintenance_and_reversibility": "Potentially high reversibility if bolts remain accessible and the joint is designed for repeat assembly.",
        "required_shop_evidence": [
            "Drilling/punching and hole-position capability",
            "Access for bolt insertion and tightening",
            "Torque/tension control and inspection method",
            "Local reinforcement or sleeve fabrication capability",
        ],
    },
    "hybrid": {
        "general_fit": "SHOP_WELDED_SUBASSEMBLY_WITH_BOLTED_FIELD_INTERFACE",
        "advantages": [
            "Can move difficult welding into a controlled shop environment while keeping a field connection demountable.",
            "Can separate a welded reinforcement/bracket from a serviceable bolted interface.",
        ],
        "risks_and_evidence": [
            "Both weld and bolt limit states must be designed with the full load path and load sharing defined.",
            "Tolerance stack between welded subassembly, drilled holes and mating member can prevent fit-up.",
            "Weld distortion, bolt access, galvanic/corrosion interfaces and inspection sequence all remain relevant.",
            "Do not assume the weld group and bolt group share loads equally without a justified stiffness model.",
        ],
        "maintenance_and_reversibility": "Moderate to high at the bolted interface; welded subassemblies remain permanent.",
        "required_shop_evidence": [
            "Qualified weld procedure and inspection",
            "Hole-position and assembly jig capability",
            "Bolted field assembly and tightening method",
            "Dimensional control after welding",
        ],
    },
}

TOPOLOGY_PROCESS_MATRIX = {
    ("TOP_FRAME_JOINT", "A"): {
        "short_name": "External side plates",
        "process_fit": {
            "welded": ("CONCEPTUALLY_COMPATIBLE", "Plates welded to both members; verify thin-wall load introduction, heat distortion and carriage clearance."),
            "bolted": ("CONDITIONAL", "Bolted plates require a designed attachment into both hollow members; through-bolts, sleeves or internal reinforcement may be needed."),
            "hybrid": ("CONCEPTUALLY_COMPATIBLE", "Shop-weld plates to one member and bolt to the other; the detachable side and full load-transfer stiffness need definition."),
        },
        "interface_specific_checks": [
            "External plate bearing/bridging across the physical beam-column intersection",
            "Local face bending, punching/crippling and prying in both HSS members",
            "Carriage/ram envelope, tool access and plate edge clearance",
            "Bolt insertion and inspection access if detachable",
        ],
    },
    ("TOP_FRAME_JOINT", "B"): {
        "short_name": "Paired external gussets",
        "process_fit": {
            "welded": ("CONCEPTUALLY_COMPATIBLE", "Gussets can be shop welded as part of a rigid corner; gusset buckling, weld termination and HSS wall transfer remain open."),
            "bolted": ("CONDITIONAL", "Bolted gusset cleats need a defined bracket and local wall reinforcement; plain bolts through unsupported HSS faces are not assumed adequate."),
            "hybrid": ("CONCEPTUALLY_COMPATIBLE", "Weld gusset brackets to a shop subassembly and bolt a mating member; avoid unverified stiffness/load-sharing assumptions."),
        },
        "interface_specific_checks": [
            "Gusset in-plane and out-of-plane buckling",
            "Weld toe/termination fatigue sensitivity and inspectability",
            "Eccentricity between gusset plane and member centreline",
            "Local wall yielding, crippling and load distribution into multiple faces",
        ],
    },
    ("TOP_FRAME_JOINT", "C"): {
        "short_name": "Internal diaphragms",
        "process_fit": {
            "welded": ("NATURAL_BUT_ACCESS_CRITICAL", "Internal diaphragms are normally integrated during open-end shop fabrication; internal weld access and inspection may govern."),
            "bolted": ("DIFFICULT", "Internal bolts or clamps require access openings and an inspectable fastening arrangement; these openings alter the member and need design."),
            "hybrid": ("CONDITIONAL_DIFFICULT", "A diaphragm can be welded inside one open member and connected to a bolted end/cover arrangement only if assembly and inspection access are proven."),
        },
        "interface_specific_checks": [
            "Installation sequence before closing hollow members",
            "Internal weld access, inspection and corrosion protection",
            "Diaphragm continuity and local panel stability",
            "Potential access holes and their effect on member resistance",
        ],
    },
    ("BASE_COLUMN_JOINT", "A"): {
        "short_name": "Paired base gussets",
        "process_fit": {
            "welded": ("CONCEPTUALLY_COMPATIBLE", "Shop-welded gussets give a visible base shear/bending path; inspect adjacent rail clearance and thin-wall load introduction."),
            "bolted": ("CONDITIONAL", "Bolted gusset brackets need a defined attachment to the column and base rail, with sleeves/reinforcement and tool access."),
            "hybrid": ("CONCEPTUALLY_COMPATIBLE", "Weld gusset plates to a base subassembly and bolt the column if replaceability is needed; design both paths."),
        },
        "interface_specific_checks": [
            "Interference with the longitudinal and transverse base rails",
            "Local wall crippling and bending at the base intersection",
            "Gusset buckling and load reversal/uplift transfer",
            "Access for inspection around the column perimeter",
        ],
    },
    ("BASE_COLUMN_JOINT", "B"): {
        "short_name": "Seat / saddle",
        "process_fit": {
            "welded": ("CONCEPTUALLY_COMPATIBLE", "A seat can be shop-welded to the base, but the bearing footprint and uplift restraint must be designed separately."),
            "bolted": ("CONCEPTUALLY_COMPATIBLE_WITH_REINFORCEMENT", "A bolted column-to-seat interface can be demountable; bearing, prying, wall crushing and bolt access need a deliberate load path."),
            "hybrid": ("CONCEPTUALLY_COMPATIBLE", "A welded seat with a bolted column interface is a plausible serviceable subassembly; no dimensions or capacities are established."),
        },
        "interface_specific_checks": [
            "Bearing/contact area and local indentation beneath the column",
            "Uplift and reversal restraint; gravity seating alone is insufficient",
            "Seat bending, prying and side restraint",
            "Level adjustment, shimming/grout strategy and tolerance stack",
        ],
    },
    ("BASE_COLUMN_JOINT", "C"): {
        "short_name": "Internal base diaphragms",
        "process_fit": {
            "welded": ("NATURAL_BUT_ACCESS_CRITICAL", "Internal diaphragms require an installation and welding sequence while the base member is accessible."),
            "bolted": ("DIFFICULT", "Bolted internal load spreaders need access openings or a through-bolt arrangement and require local opening checks."),
            "hybrid": ("CONDITIONAL_DIFFICULT", "Internal welded load spreaders plus an external bolted column interface may be possible, subject to access and inspectability."),
        },
        "interface_specific_checks": [
            "Access from an open end before rail closure",
            "Load transfer from column walls into the transverse rail walls",
            "Internal inspection and corrosion protection",
            "Interference between diaphragm, crossing rails and weld access",
        ],
    },
    ("FLOOR_SUPPORT", "A"): {
        "short_name": "Outboard anchor wings",
        "process_fit": {
            "welded": ("STEEL_PARTS_ONLY", "Wings may be welded to a steel foot/baseplate; the concrete interface still requires designed mechanical anchors or an engineered embedded connection."),
            "bolted": ("STEEL_PARTS_AND_CONCRETE_ANCHORS", "A bolted steel wing/plate arrangement and mechanical concrete anchors are possible concepts; slab edge distances and anchor group actions are unknown."),
            "hybrid": ("CONCEPTUALLY_COMPATIBLE", "A welded foot assembly with bolted anchors is a common concept route; concrete breakout, plate prying and anchor layout govern."),
        },
        "interface_specific_checks": [
            "Anchor tension/shear interaction, edge distance and group effects",
            "Concrete breakout, pullout, pryout and slab reinforcement",
            "Cantilever bending and prying of outboard wings",
            "Actual slab footprint, joints, edges, cracks and embedment feasibility",
        ],
    },
    ("FLOOR_SUPPORT", "B"): {
        "short_name": "Enlarged perimeter baseplate",
        "process_fit": {
            "welded": ("STEEL_PARTS_ONLY", "Frame members may be welded to a perimeter plate; slab attachment remains a separate anchor/grout/concrete design."),
            "bolted": ("STEEL_PARTS_AND_CONCRETE_ANCHORS", "A detachable frame-to-plate connection plus anchors is possible; bolt/anchor patterns and plate flexibility need design."),
            "hybrid": ("CONCEPTUALLY_COMPATIBLE", "Shop-weld frame to a larger plate and anchor the plate to concrete; inspect flatness, prying, grout and anchor layout."),
        },
        "interface_specific_checks": [
            "Plate bending, bearing footprint, flatness and grout support",
            "Anchor group tension/shear, edge distances and reinforcement clashes",
            "Clearance to base members, drive, service access and vehicle envelope",
            "Concrete slab thickness, strength, joints and local reinforcement",
        ],
    },
    ("FLOOR_SUPPORT", "C"): {
        "short_name": "Shear-key-assisted baseplate",
        "process_fit": {
            "welded": ("STEEL_PARTS_ONLY", "The key can be welded to the underside of a steel plate; shear transfer into concrete still requires an engineered pocket/bearing/grout detail and anchor strategy."),
            "bolted": ("CONDITIONAL", "A mechanically attached key or replaceable shear lug is possible only with a designed plate attachment; the concrete pocket and anchors remain separate."),
            "hybrid": ("CONCEPTUALLY_COMPATIBLE_BUT_DETAIL_INTENSIVE", "A welded key/plate subassembly with bolted anchors and a grouted concrete pocket is plausible; concrete bearing and key root remain critical."),
        },
        "interface_specific_checks": [
            "Key bearing and local concrete crushing/breakout",
            "Key-root plate bending and weld/bolt transfer",
            "Pocket construction, grout placement and inspectability",
            "Anchor group action under simultaneous uplift and shear",
        ],
    },
}

INTERFACE_DEMANDS = {
    "TOP_FRAME_JOINT": {
        "interface_ids": ["TOP_LEFT", "TOP_RIGHT"],
        "interpretation": "Reference-node envelope from the V2 rigid-offset beam model, not a connector capacity.",
        "qualifier": "Maximum force and maximum moment may occur in different cases; the load multiplier 2.0 is a sensitivity, not a code factor.",
    },
    "BASE_COLUMN_JOINT": {
        "interface_ids": ["BASE_COLUMN_LEFT", "BASE_COLUMN_RIGHT"],
        "interpretation": "Reference-node envelope from the V2 rigid-offset beam model, not a connector capacity.",
        "qualifier": "Member-end force and moment vectors must be taken from the same case and point; do not combine independent maxima.",
    },
    "FLOOR_SUPPORT": {
        "interface_ids": ["FOOT_FRONT_LEFT", "FOOT_FRONT_RIGHT", "FOOT_REAR_RIGHT", "FOOT_REAR_LEFT"],
        "interpretation": "Floor support reaction envelope, not anchor tension/shear or concrete capacity.",
        "qualifier": "Anchor group, plate flexibility, contact/grout and slab reinforcement are not represented in the space-frame model.",
    },
}


def build() -> dict:
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    casewise = json.loads(CASEWISE.read_text(encoding="utf-8"))
    alternatives = source["alternatives"]
    if len(alternatives) != 9:
        raise ValueError(f"Expected 9 existing topologies, found {len(alternatives)}")
    output_alternatives = []
    for alt in alternatives:
        key = (alt["interface"], alt["code"])
        if key not in TOPOLOGY_PROCESS_MATRIX:
            raise ValueError(f"No process matrix entry for topology {key}")
        detail = TOPOLOGY_PROCESS_MATRIX[key]
        process_fit = {}
        for process, (fit, note) in detail["process_fit"].items():
            process_fit[process] = {
                "conceptual_compatibility": fit,
                "assessment": note,
            }
        output_alternatives.append({
            "interface": alt["interface"],
            "code": alt["code"],
            "name": alt["name"],
            "short_name": detail["short_name"],
            "principle": alt["principle"],
            "potential_benefits": alt["potential_benefits"],
            "source_risks_and_checks": alt["risks_and_checks"],
            "process_fit": process_fit,
            "interface_specific_checks": detail["interface_specific_checks"],
            "selection": "NOT_SELECTED",
            "dimensioning_status": "NOT_DIMENSIONED",
        })
    if len(casewise["source_cases"]) == 0:
        raise ValueError("Casewise source case register is empty")
    demands = source["screening_demands_at_reference_nodes_not_connector_capacities"]
    return {
        "case": "tr24x5_connection_process_decision_matrix_v1",
        "date": "2026-12-22",
        "status": "QUALITATIVE_TOPOLOGY_AND_PROCESS_SCREEN_NO_SELECTION_NO_DIMENSIONING",
        "scope": "Nine pre-existing topology alternatives expanded into welded, bolted and hybrid process routes for the three structural interfaces.",
        "source_topology_manifest": str(SOURCE.relative_to(ROOT)),
        "source_casewise_wrench_summary": str(CASEWISE.relative_to(ROOT)),
        "source_cases": casewise["source_cases"],
        "process_family_comparison": PROCESS_FAMILIES,
        "interface_demand_context": {
            "screening_demands_at_reference_nodes_not_connector_capacities": demands,
            "interface_mapping_and_qualifiers": INTERFACE_DEMANDS,
        },
        "alternatives": output_alternatives,
        "cross_interface_decision_rules": [
            "Choose the actual hollow sections, grade, wall thickness, corners and member orientations before connector detailing.",
            "Define required frame stiffness, permitted joint rotation, load reversals, fatigue duty, accidental cases and governing design rules.",
            "Confirm actual shop processes, qualification, inspection, access, dimensional control and corrosion protection before preferring a joining route.",
            "For SHS/RHS connections, do not rely on unsupported face bearing or bolt clamping; evaluate wall bending, crippling, local buckling, sleeves, diaphragms and load spread.",
            "Keep force and moment vectors concurrent in each member-end free body, using the same case and same physical/reference point.",
            "For floor supports, distinguish frame-to-baseplate steel connection from baseplate-to-concrete anchorage; a welded-only connection to an existing concrete slab is not a complete attachment concept.",
            "Score or select alternatives only after the missing supplier, workshop, slab, maintenance and load-code inputs have been received.",
        ],
        "required_inputs_before_selection": [
            "Actual profile sections, wall thicknesses, orientation, corner radii, tolerances and batch certificates",
            "Governing structural design code, jurisdiction and load combinations",
            "Duty cycle, load reversals, fatigue requirements and service stiffness limits",
            "Workshop welding process, WPS/PQR route, qualified welders, inspection and distortion control",
            "Workshop drilling/boring capability, bolt installation access, tightening and locking methods",
            "Actual steel frame envelope, carriage clearances, maintenance and replacement strategy",
            "Floor slab drawings, concrete strength, thickness, reinforcement, joints, edges and condition",
            "Corrosion environment, coating and cavity sealing/inspection strategy",
            "Cost, lead time, manufacturing batch size and assembly logistics",
        ],
        "decisions": {
            "selected_topology_by_interface": {
                "TOP_FRAME_JOINT": None,
                "BASE_COLUMN_JOINT": None,
                "FLOOR_SUPPORT": None,
            },
            "selected_process_by_interface": {
                "TOP_FRAME_JOINT": None,
                "BASE_COLUMN_JOINT": None,
                "FLOOR_SUPPORT": None,
            },
            "material_or_profile_selected": False,
            "connection_dimensioning_complete": False,
            "local_fea_authorized": False,
            "fabrication_release": False,
            "structural_release": False,
        },
        "decision": "KEEP_ALL_OPTIONS_OPEN_PENDING_ACTUAL_PROFILE_SHOP_AND_SLAB_EVIDENCE",
        "not_a_score_note": "No weighted score is computed: supplier product, workshop capability, design code, duty cycle and slab properties remain unknown. A numerical score here would create false precision.",
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    result = build()
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": result["status"],
        "topologies": len(result["alternatives"]),
        "interfaces": len(INTERFACE_DEMANDS),
        "process_families": list(PROCESS_FAMILIES),
        "selections": result["decisions"]["selected_topology_by_interface"],
        "output": str(OUT),
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
