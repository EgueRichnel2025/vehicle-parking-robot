#!/usr/bin/env python3
"""Reconcile the three existing TR24x5 interface fit-up studies.

This is an envelope-consistency audit only. It does not select profiles,
design connectors, or release the bench for fabrication or loading.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
TOP_PATH = ROOT / "cad/assemblies/test-benches/tr24x5_top_joint_section_fitup_study_v1/tr24x5_top_joint_section_fitup_study_v1.json"
BASE_PATH = ROOT / "cad/assemblies/test-benches/tr24x5_base_column_fitup_study_v1/tr24x5_base_column_fitup_study_v1.json"
FOOT_PATH = ROOT / "cad/assemblies/test-benches/tr24x5_floor_foot_interface_fitup_study_v1/tr24x5_floor_foot_interface_fitup_study_v1.json"
OUTPUT_DIR = ROOT / "simulation/results/tr24x5_bench_integrated_fitup_v1"


def _load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as stream:
        value = json.load(stream)
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return value


def load_manifests() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Load the already-generated top, base-column, and floor-foot studies."""
    manifests = (_load_json(TOP_PATH), _load_json(BASE_PATH), _load_json(FOOT_PATH))
    expected = (
        "tr24x5_top_joint_section_fitup_study_v1",
        "tr24x5_base_column_fitup_study_v1",
        "tr24x5_floor_foot_interface_fitup_study_v1",
    )
    for manifest, case_name in zip(manifests, expected):
        if manifest.get("case") != case_name:
            raise ValueError(f"Unexpected source case: {manifest.get('case')!r}; expected {case_name!r}")
        if manifest.get("decision") in {"SELECTED", "RELEASED_FOR_FABRICATION"}:
            raise ValueError(f"Unexpected selection/release state in {case_name}")
        if not isinstance(manifest.get("configurations"), list):
            raise ValueError(f"Missing configurations in {case_name}")
    return manifests


def _number(mapping: dict[str, Any], key: str) -> float:
    value = mapping.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Expected numeric field {key!r}, received {value!r}")
    return float(value)


def build_integrated_records(
    top_manifest: dict[str, Any],
    base_manifest: dict[str, Any],
    foot_manifest: dict[str, Any],
) -> list[dict[str, Any]]:
    """Join candidates only when the physical column/base section is identical."""
    foot_by_base: dict[str, dict[str, Any]] = {}
    for foot in foot_manifest["configurations"]:
        name = foot["base_section"]["name"]
        if name in foot_by_base:
            raise ValueError(f"Duplicate floor-foot candidate for {name}")
        foot_by_base[name] = foot

    records: list[dict[str, Any]] = []
    for top in top_manifest["configurations"]:
        top_column_name = top["column"]["name"]
        for base in base_manifest["configurations"]:
            base_column_name = base["column"]["name"]
            if top_column_name != base_column_name:
                continue

            base_section_name = base["base_member"]["name"]
            foot = foot_by_base.get(base_section_name)
            if foot is None:
                continue

            top_fit = top["fitup_screen"]
            base_fit = base["fitup_screen"]
            foot_fit = foot["fitup_screen"]
            top_intrusion = _number(
                top_fit, "crosshead_end_intrusion_inside_column_outer_X_envelope_mm"
            )
            column_protrusion = _number(
                top_fit, "column_end_protrusion_above_crosshead_top_face_mm"
            )
            column_recess = _number(
                top_fit, "column_end_recess_below_crosshead_top_face_mm"
            )
            base_interference = _number(
                base_fit, "vertical_outer_envelope_interference_mm"
            )
            floor_intrusion = _number(
                foot_fit, "member_intrusion_below_floor_reference_mm"
            )
            plate_interference = _number(
                foot_fit, "plate_to_member_outer_envelope_interference_mm"
            )
            anchor_inside = foot_fit.get(
                "anchor_marker_inside_longitudinal_member_outer_envelope"
            )
            anchor_requires_penetration = foot_fit.get(
                "anchor_marker_requires_undefined_member_wall_penetrations"
            )
            if not isinstance(anchor_inside, bool) or not isinstance(anchor_requires_penetration, bool):
                raise ValueError("Missing boolean anchor-marker geometry evidence")

            observations: list[str] = []
            if top_intrusion > 1e-9:
                observations.append("TOP_CROSSHEAD_INTRUDES_COLUMN_ENVELOPE")
            if column_protrusion > 1e-9 or column_recess > 1e-9:
                observations.append("TOP_MEMBER_ENDS_NOT_COPLANAR")
            if base_interference > 1e-9:
                observations.append("BASE_COLUMN_OUTER_ENVELOPES_OVERLAP")
            if _number(base_fit, "column_overhang_each_side_x_mm") > 1e-9:
                observations.append("COLUMN_OVERHANGS_BASE_MEMBER")
            if floor_intrusion > 1e-9:
                observations.append("BASE_MEMBER_EXTENDS_BELOW_FLOOR_DATUM")
            if plate_interference > 1e-9:
                observations.append("INHERITED_FOOT_ENVELOPE_OVERLAPS_BASE_MEMBER")
            if anchor_inside:
                observations.append("ANCHOR_MARKERS_LIE_INSIDE_LONGITUDINAL_MEMBER")
            if anchor_requires_penetration:
                observations.append("ANCHOR_MARKERS_REQUIRE_UNDEFINED_MEMBER_WALL_PENETRATIONS")

            records.append(
                {
                    "system_configuration_id": (
                        f"{top['configuration_id']}__{base['configuration_id']}__{foot['configuration_id']}"
                    ),
                    "top_configuration_id": top["configuration_id"],
                    "base_column_configuration_id": base["configuration_id"],
                    "floor_foot_configuration_id": foot["configuration_id"],
                    "crosshead_section": top["crosshead"]["name"],
                    "crosshead_orientation": top["crosshead"].get("orientation_code", "NOT_RECORDED"),
                    "column_section_at_top": top_column_name,
                    "column_section_at_base": base_column_name,
                    "base_member_section": base_section_name,
                    "floor_base_member_section": foot["base_section"]["name"],
                    "top_crosshead_intrusion_mm": top_intrusion,
                    "column_top_protrusion_mm": column_protrusion,
                    "column_top_recess_mm": column_recess,
                    "base_column_vertical_interference_mm": base_interference,
                    "column_overhang_each_side_mm": _number(
                        base_fit, "column_overhang_each_side_x_mm"
                    ),
                    "base_ledge_each_side_mm": _number(
                        base_fit, "base_ledge_each_side_x_mm"
                    ),
                    "base_column_outer_envelope_support_fraction": _number(
                        base_fit, "column_footprint_supported_width_fraction_by_outer_envelope"
                    ),
                    "base_member_floor_signed_gap_mm": _number(
                        foot_fit, "member_bottom_to_floor_signed_gap_mm"
                    ),
                    "base_member_floor_intrusion_mm": floor_intrusion,
                    "inherited_plate_member_interference_mm": plate_interference,
                    "anchor_markers_inside_longitudinal_member": anchor_inside,
                    "anchor_markers_require_wall_penetrations": anchor_requires_penetration,
                    "selection_status": "UNSELECTED_CANDIDATE",
                    "release_status": "NO_FABRICATION_OR_LOADING_RELEASE",
                    "observations": observations,
                }
            )

    records.sort(key=lambda row: row["system_configuration_id"])
    if len(records) != 45:
        raise ValueError(f"Expected 45 physically continuous candidate combinations, got {len(records)}")
    return records


def build_report() -> dict[str, Any]:
    top, base, foot = load_manifests()
    records = build_integrated_records(top, base, foot)
    summary = {
        "integrated_candidate_combinations": len(records),
        "unique_crosshead_sections": sorted({r["crosshead_section"] for r in records}),
        "unique_column_sections": sorted({r["column_section_at_top"] for r in records}),
        "unique_base_member_sections": sorted({r["base_member_section"] for r in records}),
        "rows_with_top_crosshead_intrusion": sum(r["top_crosshead_intrusion_mm"] > 1e-9 for r in records),
        "rows_with_non_coplanar_top_member_ends": sum(
            r["column_top_protrusion_mm"] > 1e-9 or r["column_top_recess_mm"] > 1e-9
            for r in records
        ),
        "rows_with_base_column_envelope_interference": sum(
            r["base_column_vertical_interference_mm"] > 1e-9 for r in records
        ),
        "rows_with_base_member_below_floor_datum": sum(
            r["base_member_floor_intrusion_mm"] > 1e-9 for r in records
        ),
        "rows_with_foot_envelope_overlap": sum(
            r["inherited_plate_member_interference_mm"] > 1e-9 for r in records
        ),
        "rows_with_anchor_markers_inside_longitudinal_member": sum(
            r["anchor_markers_inside_longitudinal_member"] for r in records
        ),
        "rows_requiring_undefined_anchor_wall_penetrations": sum(
            r["anchor_markers_require_wall_penetrations"] for r in records
        ),
        "selection_count": 0,
        "fabrication_release_count": 0,
    }
    return {
        "case": "tr24x5_bench_integrated_fitup_v1",
        "status": "INTEGRATED_ENVELOPE_RECONCILIATION_ONLY_NO_SELECTION",
        "date": "2026-12-23",
        "units": "mm",
        "source_manifests": {
            "top_joint": str(TOP_PATH.relative_to(ROOT)),
            "base_column": str(BASE_PATH.relative_to(ROOT)),
            "floor_foot": str(FOOT_PATH.relative_to(ROOT)),
        },
        "source_statuses": {
            "top_joint": top.get("status"),
            "base_column": base.get("status"),
            "floor_foot": foot.get("status"),
        },
        "join_rule": (
            "A row is created only when the top and lower studies use the same column section, "
            "and the lower and floor studies use the same base-member section."
        ),
        "summary": summary,
        "records": records,
        "decision": "DO_NOT_SELECT_OR_FABRICATE_FROM_THIS_AUDIT",
        "limitations": [
            "Sharp-corner outer envelopes only; no actual corner radii or supplier tolerances.",
            "No Boolean trims, cope geometry, contact, bearing, welds, bolts, plates or anchors designed.",
            "The 160x650x20 mm inherited foot is a visual envelope, not a selected plate.",
            "Anchor markers are placeholders, not holes or approved anchor coordinates.",
            "No material, load combination, structural capacity, FEA or independent review is established.",
        ],
    }


def write_outputs(report: dict[str, Any]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    json_path = OUTPUT_DIR / "tr24x5_bench_integrated_fitup_v1.json"
    csv_path = OUTPUT_DIR / "tr24x5_bench_integrated_fitup_v1.csv"
    markdown_path = OUTPUT_DIR / "tr24x5_bench_integrated_fitup_v1.md"

    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    fields = [key for key, value in report["records"][0].items() if not isinstance(value, list)]
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in report["records"]:
            writer.writerow({key: value for key, value in row.items() if key in fields})

    summary = report["summary"]
    markdown = [
        "# TR24×5 — réconciliation géométrique intégrée des trois interfaces",
        "",
        f"Date : {report['date']}  ",
        f"Statut : {report['status']}  ",
        "Décision : DO_NOT_SELECT_OR_FABRICATE_FROM_THIS_AUDIT",
        "",
        "## Résultat",
        "",
        f"La jointure des trois études produit **{summary['integrated_candidate_combinations']} combinaisons continues** : la section du montant est identique en haut et en bas, et la section de traverse de base est identique entre le raccord montant–base et le pied–sol.",
        "",
        "| Observation d'enveloppe | Combinaisons concernées |",
        "|---|---:|",
        f"| Intrusion du bout de traverse haute dans l'enveloppe du montant | {summary['rows_with_top_crosshead_intrusion']} |",
        f"| Extrémités hautes non coplanaires | {summary['rows_with_non_coplanar_top_member_ends']} |",
        f"| Interférence d'enveloppe au raccord montant–base | {summary['rows_with_base_column_envelope_interference']} |",
        f"| Traverse de base sous le plan de référence du sol | {summary['rows_with_base_member_below_floor_datum']} |",
        f"| Recouvrement avec l'enveloppe visuelle de pied | {summary['rows_with_foot_envelope_overlap']} |",
        f"| Repères d'ancrage à l'intérieur du membre longitudinal | {summary['rows_with_anchor_markers_inside_longitudinal_member']} |",
        "",
        "## Ce que cette réconciliation clarifie",
        "",
        "- Les trois études indépendantes peuvent désormais être lues comme des variantes de portique géométriquement continues, sans mélanger des montants ou traverses de sections différentes.",
        "- Le pied reste le blocage géométrique majeur : les repères d'ancrage historiques ne sont pas des trous valides et demanderaient des pénétrations de paroi non définies.",
        "- L'enveloppe de pied 160×650×20 mm intersecte les membres de base dans les trois familles étudiées ; elle ne doit donc pas être transformée en platine réelle sans redéfinir la géométrie.",
        "",
        "## Limites",
        "",
        "Les intersections signalées sont des intersections de boîtes extérieures, pas des volumes réels de matière. Ce résultat ne valide ni appui, ni assemblage, ni platine, ni ancrage, ni capacité. Les sections demeurent non sélectionnées. Les profils réels, rayons, tolérances, matériaux, détails de liaison, mesures de dalle et combinaisons de charges manquent toujours.",
        "",
        "Aucune fabrication, aucun perçage et aucun chargement ne sont autorisés par ce rapport.",
        "",
        "Fichiers reproductibles :",
        f"- JSON : {json_path.relative_to(ROOT)}",
        f"- CSV : {csv_path.relative_to(ROOT)}",
        f"- Générateur : {Path(__file__).relative_to(ROOT)}",
    ]
    markdown_path.write_text("\n".join(markdown) + "\n", encoding="utf-8")


def main() -> None:
    report = build_report()
    write_outputs(report)
    print(json.dumps(report["summary"], indent=2))
    print(f"\nStatus: {report['status']}")


if __name__ == "__main__":
    main()
