#!/usr/bin/env python3
"""Build a traceable mass/centre-of-gravity register for the TR24x5 test portal.

Packaging-envelope centres are deliberately kept separate from physical CG data.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
INVENTORY = ROOT / "simulation/results/tr24x5_component_mass_inventory_v1/tr24x5_component_mass_inventory_v1.json"
SELF_WEIGHT = ROOT / "simulation/results/tr24x5_bench_self_weight_v1/tr24x5_bench_self_weight_v1.json"
CAD_MANIFEST = ROOT / "cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v2/tr24x5_dual_screw_bench_portal_concept_v2.json"
LOCAL_CG_AUDIT = ROOT / "simulation/results/tr24x5_local_cg_coordinate_audit_v1/tr24x5_local_cg_coordinate_audit_v1.json"
OUT = ROOT / "simulation/results/tr24x5_component_mass_cg_register_v1"

# Physical member centrelines from analyze_tr24x5_bench_space_frame_v2.py.
FRAME_ROLE_CG = {
    "base_x": [0.0, 0.0, 35.0],
    "base_y": [0.0, 0.0, 35.0],
    "column": [0.0, 0.0, 600.0],
    "crosshead": [0.0, 0.0, 1100.0],
}
FRAME_ROLE_NOTES = {
    "base_x": "Deux longerons de base centrés à y=±300 mm dans l'implantation V2; leur centre géométrique commun est (0,0,35) mm.",
    "base_y": "Deux traverses de base centrées à x=±470 mm, span physique Y=650 mm; leur centre géométrique commun est (0,0,35) mm.",
    "column": "Deux montants de z=60 à 1140 mm, centrés à x=±470 mm; centre géométrique commun z=600 mm.",
    "crosshead": "Traverse supérieure centrée sur x=0 et z=1100 mm.",
}

# These are CAD proxy centres only. They are never copied into a component CG field.
CAD_PACKAGING_MARKERS = [
    {"marker_id": "carriage_neutral", "component": "Chariot en position neutre", "center_xyz_mm": [0.0, 0.0, 965.0], "size_mm": [170.0, 190.0, 64.0]},
    {"marker_id": "actuator_body", "component": "Enveloppe corps actionneur", "center_xyz_mm": [0.0, 0.0, 865.0], "size_mm": [92.0, 92.0, 150.0]},
    {"marker_id": "actuator_rod", "component": "Enveloppe tige actionneur", "center_xyz_mm": [0.0, 0.0, 735.0], "size_mm": [38.0, 38.0, 120.0]},
    {"marker_id": "actuator_load_cell", "component": "Enveloppe cellule d'effort actionneur", "center_xyz_mm": [0.0, 0.0, 655.0], "size_mm": [64.0, 64.0, 34.0]},
    {"marker_id": "load_platen", "component": "Enveloppe plateau de chargement", "center_xyz_mm": [0.0, 0.0, 570.0], "size_mm": [180.0, 150.0, 22.0]},
    {"marker_id": "test_article", "component": "Enveloppe éprouvette", "center_xyz_mm": [0.0, 0.0, 495.0], "size_mm": [420.0, 120.0, 46.0]},
    {"marker_id": "load_cell_left", "component": "Enveloppe cellule gauche", "center_xyz_mm": [-140.0, 0.0, 416.0], "size_mm": [72.0, 72.0, 58.0]},
    {"marker_id": "load_cell_right", "component": "Enveloppe cellule droite", "center_xyz_mm": [140.0, 0.0, 416.0], "size_mm": [72.0, 72.0, 58.0]},
    {"marker_id": "screw_left", "component": "Axe proxy vis gauche", "center_xyz_mm": [-140.0, 150.0, 220.0], "size_mm": [24.0, 24.0, 260.0]},
    {"marker_id": "screw_right", "component": "Axe proxy vis droite", "center_xyz_mm": [140.0, 150.0, 220.0], "size_mm": [24.0, 24.0, 260.0]},
    {"marker_id": "reduction_left", "component": "Enveloppe réducteur gauche", "center_xyz_mm": [-140.0, 260.0, 125.0], "size_mm": [100.0, 82.0, 68.0]},
    {"marker_id": "reduction_right", "component": "Enveloppe réducteur droite", "center_xyz_mm": [140.0, 260.0, 125.0], "size_mm": [100.0, 82.0, 68.0]},
    {"marker_id": "torque_sensor_left", "component": "Enveloppe couplemètre gauche", "center_xyz_mm": [-140.0, 150.0, 105.0], "size_mm": [60.0, 60.0, 48.0]},
    {"marker_id": "torque_sensor_right", "component": "Enveloppe couplemètre droite", "center_xyz_mm": [140.0, 150.0, 105.0], "size_mm": [60.0, 60.0, 48.0]},
]


def _range(values: list[float]) -> dict[str, float]:
    return {"min": float(min(values)), "max": float(max(values))}


def build_register() -> dict[str, Any]:
    inventory = json.loads(INVENTORY.read_text(encoding="utf-8"))
    self_weight = json.loads(SELF_WEIGHT.read_text(encoding="utf-8"))
    cad = json.loads(CAD_MANIFEST.read_text(encoding="utf-8"))
    integration = json.loads(LOCAL_CG_AUDIT.read_text(encoding="utf-8"))
    cases = self_weight["candidate_cases"]
    if not cases:
        raise ValueError("Self-weight report has no candidate cases")

    cg_axes = list(zip(*(case["member_mass_centre_xyz_mm"] for case in cases)))
    aggregate_cg_range = {axis: _range([float(v) for v in values]) for axis, values in zip("xyz", cg_axes)}
    low_z_case = min(cases, key=lambda case: float(case["member_mass_centre_xyz_mm"][2]))
    high_z_case = max(cases, key=lambda case: float(case["member_mass_centre_xyz_mm"][2]))
    extreme_cg_cases = {
        "minimum_z": {"case_id": low_z_case["case_id"], "candidate_sections": {"crosshead": low_z_case["crosshead_candidate"], "columns": low_z_case["column_candidate"], "base": low_z_case["base_candidate"]}, "cg_xyz_mm": low_z_case["member_mass_centre_xyz_mm"]},
        "maximum_z": {"case_id": high_z_case["case_id"], "candidate_sections": {"crosshead": high_z_case["crosshead_candidate"], "columns": high_z_case["column_candidate"], "base": high_z_case["base_candidate"]}, "cg_xyz_mm": high_z_case["member_mass_centre_xyz_mm"]},
    }
    role_mass_ranges = self_weight["summary"]["member_mass_by_role_range_kg"]

    frame_groups = []
    for role in ("base_x", "base_y", "column", "crosshead"):
        mass = role_mass_ranges[role]
        frame_groups.append({
            "item_id": f"FRAME_{role.upper()}_MEMBERS",
            "role": role,
            "mass_min_kg": float(mass["minimum_kg"]),
            "mass_max_kg": float(mass["maximum_kg"]),
            "cg_xyz_mm": FRAME_ROLE_CG[role],
            "coordinate_frame": "PORTAL_GLOBAL_XYZ_MM",
            "cg_status": "GEOMETRY_DERIVED_IDEALIZED_MEMBER_GROUP",
            "source_reference": "simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v2.py",
            "geometry_note": FRAME_ROLE_NOTES[role],
        })

    item_rows = []
    for source_row in inventory["inventory_rows"]:
        row = dict(source_row)
        row.update({
            "cg_xyz_mm": None,
            "cg_xyz_range_mm": None,
            "coordinate_frame": None,
            "cg_status": "NOT_ESTABLISHED",
            "packaging_marker_ids": [],
            "cg_note": "Aucune position de centre de gravité physique suffisamment justifiée dans les sources disponibles.",
        })
        item_id = row["item_id"]
        if item_id == "FRAME_MEMBERS":
            row.update({
                "cg_xyz_range_mm": aggregate_cg_range,
                "coordinate_frame": "PORTAL_GLOBAL_XYZ_MM",
                "cg_status": "GEOMETRY_DERIVED_RANGE_ACROSS_27_SECTION_COMBINATIONS",
                "cg_note": "Centre de gravité calculé par le modèle de poids propre pour les membres RHS/SHS seuls; plaques, assemblages et accessoires exclus.",
            })
        elif item_id in {"CARRIAGE_BODY", "CARRIAGE_ROLLERS", "CARRIAGE_FOLLOWERS"}:
            row["cg_note"] = "Ces masses appartiennent au mécanisme de levage testé (modèle MuJoCo), pas au chariot horizontal de réglage excentré du banc. Leur CG local est calculé séparément dans tr24x5_local_cg_coordinate_audit_v1; aucune transformation vers le repère du portique n'est définie."
        elif item_id == "CROSS_SHAFT":
            row["cg_xyz_mm"] = integration["portal_frame_component_cg_candidates"]["cross_shaft_cg_xyz_mm"]
            row["coordinate_frame"] = "PORTAL_GLOBAL_XYZ_MM_CANDIDATE_V2"
            row["cg_status"] = "GEOMETRY_DERIVED_V3_BAR_CG_MAPPED_BY_RZ90"
            row["cg_note"] = "CG de la barre principale Ø18 de 516,5 mm transformé dans le layout V2; engrenages, paliers, épaulements, clavettes et accessoires non compris."
        elif item_id == "BENCH_ECCENTRIC_CARRIAGE_GUIDES":
            row["packaging_marker_ids"] = ["carriage_neutral"]
            row["cg_note"] = "Le marqueur est le centre de l'enveloppe du chariot de réglage du banc; sa masse et son CG physiques restent inconnus. Ne pas lui attribuer les 17,1 kg du mécanisme testé."
        elif item_id == "SCREW_PAIR":
            row["cg_xyz_mm"] = integration["portal_frame_component_cg_candidates"]["screw_pair_cg_xyz_mm"]
            row["coordinate_frame"] = "PORTAL_GLOBAL_XYZ_MM_CANDIDATE_V2"
            row["cg_status"] = "GEOMETRY_DERIVED_SOLID_ENVELOPE_CG_MAPPED_BY_RZ90"
            row["cg_note"] = "CG de la paire d'enveloppes de vis transformé dans le layout V2 par rotation Z +90° et translation; les 280 mm de mesure sont suivant X, les 440 mm entre vis suivant Y. Masse et CG des pièces filetées réelles à confirmer."
        elif item_id in {"MOTOR_M400", "MOTOR_M750", "REDUCER_AB090", "REDUCER_PLE040", "REDUCER_PLE060", "REDUCER_PLE080"}:
            row["packaging_marker_ids"] = ["reduction_left", "reduction_right"]
            row["cg_note"] = "Les boîtes sont des enveloppes de packaging bilatérales, tandis que les masses candidates décrivent des architectures alternatives; aucune correspondance masse/position/CG n'est validée."
        elif item_id == "INSTRUMENTATION":
            row["packaging_marker_ids"] = ["load_cell_left", "load_cell_right", "torque_sensor_left", "torque_sensor_right"]
            row["cg_note"] = "Centres des enveloppes CAO seulement; références fournisseurs, masses et supports réels non enregistrés."
        item_rows.append(row)

    return {
        "case": "tr24x5_component_mass_cg_register_v1",
        "status": "FRAME_MEMBER_GROUP_CG_ESTABLISHED_OTHER_ASSEMBLY_CG_OPEN",
        "units": {"mass": "kg", "coordinates": "mm", "weight": "N"},
        "coordinate_convention": {
            "frame": "PORTAL_GLOBAL_XYZ_MM; axes X transversal, Y profondeur, Z vertical; coordonnées issues du modèle spatial du portique.",
            "origin": "Origine au centre du portique en plan; le plan de contact au sol est z=5 mm dans le modèle de structure.",
            "cad_alignment": "Les enveloppes de packaging CAO utilisent les mêmes axes nominaux et les dimensions du portique, mais leurs centres restent des centres d'enveloppe, jamais des CG sans preuve de distribution de matière.",
        },
        "sources": {
            "mass_inventory": str(INVENTORY.relative_to(ROOT)),
            "self_weight_model": str(SELF_WEIGHT.relative_to(ROOT)),
            "cad_manifest": str(CAD_MANIFEST.relative_to(ROOT)),
            "frame_geometry_source": "simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v2.py",
            "cad_geometry_source": "cad/robot/builders/build_tr24x5_dual_screw_bench_portal_concept_v2.py",
            "local_cg_audit": str(LOCAL_CG_AUDIT.relative_to(ROOT)),
        },
        "frame_member_groups": frame_groups,
        "frame_aggregate_cg": {
            "mass_min_kg": float(self_weight["summary"]["member_mass_range_kg"]["minimum"]),
            "mass_max_kg": float(self_weight["summary"]["member_mass_range_kg"]["maximum"]),
            "cg_xyz_range_mm": aggregate_cg_range,
            "case_count": len(cases),
            "section_combinations": int(self_weight["section_combinations"]),
            "extreme_cg_cases": extreme_cg_cases,
            "status": "IDEALIZED_STEEL_TUBES_ONLY_NO_PLATES_WELDS_OR_ACCESSORIES",
        },
        "inventory_components": item_rows,
        "cad_packaging_markers": [
            {**marker, "coordinate_frame": "CAD_CONCEPT_GLOBAL_XYZ_MM", "meaning": "PACKAGING_ENVELOPE_CENTER_NOT_COMPONENT_CG"}
            for marker in CAD_PACKAGING_MARKERS
        ],
        "assembly_cg": {
            "xyz_mm": None,
            "status": "NOT_ESTABLISHED",
            "reason": "Masses et/ou CG non établis pour le chariot, la transmission complète, les paliers, l'actionneur, l'instrumentation, les platines, protections, câbles et outillages. Les centres d'enveloppes CAO ne peuvent pas être substitués aux CG physiques.",
        },
        "decision": "USE_FRAME_MEMBER_AND_MAPPED_SHAFT_CGS_FOR_PACKAGING_ONLY; DO_NOT_CLAIM_A_COMPLETE_RIG_CG_OR_TOTAL_MASS",
    }


def write_outputs(data: dict[str, Any]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tr24x5_component_mass_cg_register_v1.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    fields = ["item_id", "subsystem", "component", "quantity", "total_mass_min_kg", "total_mass_max_kg", "evidence_status", "cg_xyz_mm", "cg_xyz_range_mm", "coordinate_frame", "cg_status", "packaging_marker_ids", "cg_note"]
    with (OUT / "tr24x5_component_mass_cg_register_v1.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in data["inventory_components"]:
            writer.writerow({key: json.dumps(row.get(key), ensure_ascii=False) if isinstance(row.get(key), (list, dict)) else row.get(key) for key in fields})
    cg = data["frame_aggregate_cg"]["cg_xyz_range_mm"]
    lines = [
        "# Registre des masses et centres de gravité TR24×5 — V1", "",
        f"Statut : `{data['status']}`", "",
        "## Résultat exploitable", "",
        f"- Masse théorique des seuls tubes du portique : {data['frame_aggregate_cg']['mass_min_kg']:.2f} à {data['frame_aggregate_cg']['mass_max_kg']:.2f} kg.",
        f"- CG X : {cg['x']['min']:.6f} à {cg['x']['max']:.6f} mm.",
        f"- CG Y : {cg['y']['min']:.6f} à {cg['y']['max']:.6f} mm.",
        f"- CG Z : {cg['z']['min']:.3f} à {cg['z']['max']:.3f} mm.",
        f"- Calcul basé sur {data['frame_aggregate_cg']['case_count']} cas de poids propre et {data['frame_aggregate_cg']['section_combinations']} combinaisons de sections.",
        f"- Cas CG Z minimal : `{data['frame_aggregate_cg']['extreme_cg_cases']['minimum_z']['case_id']}`.",
        f"- Cas CG Z maximal : `{data['frame_aggregate_cg']['extreme_cg_cases']['maximum_z']['case_id']}`.", "",
        "## Centres des groupes de membres idéalisés", "",
        "| Groupe | CG X (mm) | CG Y (mm) | CG Z (mm) | Masse min–max (kg) |", "|---|---:|---:|---:|---:|",
    ]
    for group in data["frame_member_groups"]:
        x, y, z = group["cg_xyz_mm"]
        lines.append(f"| {group['item_id']} | {x:.1f} | {y:.1f} | {z:.1f} | {group['mass_min_kg']:.2f}–{group['mass_max_kg']:.2f} |")
    mapped = {row["item_id"]: row for row in data["inventory_components"]}
    lines += ["", "## Centroïdes candidats des arbres intégrés — V2", "", "| Sous-ensemble | CG candidat X, Y, Z (mm) | Base |", "|---|---:|---|"]
    for key, label, basis in (
        ("SCREW_PAIR", "Paire d'enveloppes de vis TR24×5", "enveloppe cylindrique pleine transformée par Rz(+90°)"),
        ("CROSS_SHAFT", "Barre principale d'arbre transversal V3", "barre pleine Ø18 × 516,5 mm"),
    ):
        row = mapped[key]
        xyz = row["cg_xyz_mm"]
        lines.append(f"| {label} | ({xyz[0]:.3f}; {xyz[1]:.3f}; {xyz[2]:.3f}) | {basis} |")
    motor = data["inventory_components"]
    lines += ["", "Ces coordonnées sont des centroïdes géométriques candidats transformés dans le repère du portique V2. Elles n'incluent pas tous les composants de transmission et ne sont pas des mesures de pièces réelles.", "", "## Ce qui reste inconnu", "", "Le CG de l'assemblage complet n'est pas établi. Le groupe mobile de 17,1 kg appartient au mécanisme de levage simulé; son CG local est connu dans le modèle MuJoCo mais il n'est pas transféré dans le repère du banc. Les masses des paliers, capteurs, carters, engrenages, accouplements, écrous, actionneur, chariot de réglage, platines, ancrages, câbles et accessoires sont absentes ou incomplètes.", "", "Les centres d'enveloppes de packaging CAO restent séparés des centres de gravité des pièces physiques. La plaque du module V2 déborde de 15 mm par côté en profondeur; le fit-up et le chemin d'effort restent à traiter. Le CG global du banc reste inconnu.", "", "## Décision", "", "Utiliser les CG des groupes de tubes pour le poids propre et les CG transformés des arbres uniquement pour le packaging V2. Ne pas utiliser ce registre pour annoncer la masse totale ou le CG complet du banc, ni pour autoriser une fabrication ou un essai physique.", ""]
    (OUT / "tr24x5_component_mass_cg_register_v1.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    result = build_register()
    write_outputs(result)
    print(json.dumps({
        "status": result["status"],
        "frame_aggregate_cg": result["frame_aggregate_cg"],
        "frame_member_groups": result["frame_member_groups"],
        "inventory_rows": len(result["inventory_components"]),
        "packaging_markers": len(result["cad_packaging_markers"]),
        "assembly_cg": result["assembly_cg"],
    }, indent=2, ensure_ascii=False))
