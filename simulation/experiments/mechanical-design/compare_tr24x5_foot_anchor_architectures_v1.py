#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare floor-foot attachment topologies without sizing anchors or plates."""
from __future__ import annotations
import csv
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
SURVEY = ROOT / "simulation/inputs/mechanical-design/tr24x5_workshop_and_slab_survey_template_v1.json"
WINDOWS = ROOT / "simulation/results/tr24x5_foot_anchor_clearance_windows_v1/tr24x5_foot_anchor_clearance_windows_v1.json"
OUT = ROOT / "simulation/results/tr24x5_foot_anchor_architecture_comparison_v1"

ARCHITECTURES = [
    {
        "id": "A_EXTERNAL_EARS",
        "name": "Oreilles latérales extérieures",
        "concept": "Ajouter des oreilles/ailes latérales hors des enveloppes des longerons et de la traverse, reliées à la grille par des assemblages conçus pour transférer traction, cisaillement et moment.",
        "load_path": "Dalle → ancrages → oreilles → soudures/boulons et raidisseurs → longerons/traverse → portique.",
        "geometric_fit": "Les fenêtres latérales existantes ne font que 40 à 55 mm bruts. Une oreille assez large pour un produit d'ancrage pourrait devoir dépasser l'empreinte actuelle ; aucun encombrement de tête, rondelle ou outil n'est vérifié.",
        "advantages": ["Accès visuel et outil potentiellement meilleur qu'un trou sous un profilé.", "Peut déplacer les axes d'ancrage hors des parois des membres."],
        "risks": ["Porte-à-faux local et flexion/prying de l'oreille.", "Concentration d'efforts dans la liaison oreille–grille.", "Peut augmenter l'empreinte au sol et rencontrer des obstacles de dalle."],
        "required_checks": ["Définir l'enveloppe réelle de l'ancrage et les distances d'arête acier.", "Calculer flexion, prying, cisaillement et traction combinés de l'oreille.", "Vérifier soudures/boulons, raidisseurs et parois des profilés.", "Relever rives, joints, armatures, réseaux et épaisseur de dalle."],
        "status": "GEOMETRICALLY_PLAUSIBLE_CONCEPT_ONLY_NOT_SIZED",
    },
    {
        "id": "B_CONTINUOUS_BASE_PLATE",
        "name": "Platine continue sous la grille",
        "concept": "Employer une platine continue ou segmentée sous les membres, avec ancrages uniquement dans des zones périphériques réellement libres et un transfert explicite vers les trois membres de base.",
        "load_path": "Dalle → ancrages périphériques → platine → contacts/soudures des membres de base → portique.",
        "geometric_fit": "L'empreinte héritée de 160 × 650 mm est seulement un contour visuel. Les anciens repères centraux aux extrémités sont interdits ; les couloirs latéraux bruts ne suffisent pas à confirmer le logement d'un ancrage.",
        "advantages": ["Peut répartir les réactions entre plusieurs membres de la grille.", "Peut offrir une base de montage et de contrôle géométrique commune."],
        "risks": ["Platitude/contact réel difficiles à garantir sans relevé de dalle.", "Flexion locale de platine, prying et partage non uniforme des efforts.", "Masse, soudage, retrait et accessibilité des ancrages potentiellement pénalisants."],
        "required_checks": ["Relever planéité, niveau et géométrie réelle de la dalle.", "Définir épaisseur, appuis, calage, soudures et continuité de contact.", "Calculer plaque, flexion locale, prying et groupe d'ancrages.", "Vérifier installation, inspection et remplacement des ancrages."],
        "status": "GEOMETRICALLY_PLAUSIBLE_CONCEPT_ONLY_NOT_SIZED",
    },
    {
        "id": "C_INDEPENDENT_SUPPORT_SHOES",
        "name": "Appuis indépendants",
        "concept": "Créer des pieds ou sabots distincts associés aux zones d'appui de la grille, reliés par des interfaces dédiées plutôt que de placer les ancrages dans l'empreinte des profilés.",
        "load_path": "Dalle → sabots/ancrages → interfaces de liaison dédiées → longerons/traverses → portique.",
        "geometric_fit": "Les sabots peuvent être implantés hors des enveloppes de profilés, mais leur position et leur entraxe ne peuvent être définis avant le relevé de la dalle et la vérification des réactions réelles aux quatre appuis.",
        "advantages": ["Peut séparer l'accès aux ancrages de l'encombrement des profilés.", "Permet d'adapter chaque appui aux conditions locales de la dalle."],
        "risks": ["Risque de redistribution hyperstatique et de perte de contact entre appuis.", "Sensibilité au niveau de dalle et aux tolérances de hauteur.", "Interfaces locales supplémentaires à calculer et inspecter."],
        "required_checks": ["Extraire les réactions simultanées et enveloppes par appui.", "Relever niveau, planéité, fissures, rives et obstacles à chaque emplacement.", "Définir calage, contact, réglage et verrouillage des sabots.", "Calculer les interfaces locales, groupes d'ancrages et stabilité globale."],
        "status": "GEOMETRICALLY_PLAUSIBLE_CONCEPT_ONLY_NOT_SIZED",
    },
]


def build_report() -> dict[str, Any]:
    survey = json.loads(SURVEY.read_text(encoding="utf-8"))
    windows = json.loads(WINDOWS.read_text(encoding="utf-8"))
    slab_fields = [*survey["slab"]["geometry"].values(), *survey["slab"]["materials_and_reinforcement"].values(), *survey["slab"]["foundation_and_environment"].values()]
    return {
        "case": "tr24x5_foot_anchor_architecture_comparison_v1",
        "status": "CONCEPT_TOPOLOGY_COMPARISON_NO_SELECTION_NO_ANCHOR_DESIGN",
        "date": "2026-12-23", "units": "mm",
        "inputs": {
            "survey_status": survey.get("status"),
            "populated_slab_fields": sum(v is not None for v in slab_fields),
            "total_slab_fields": len(slab_fields),
            "foot_clearance_screen_status": windows.get("status"),
            "candidate_base_sections": [c["section"]["name"] for c in windows["configurations"]],
            "raw_side_window_widths_mm": windows["summary"]["raw_side_window_widths_mm"],
        },
        "comparison_basis": "Qualitative load-path and maintainability comparison. No weighted score is calculated because slab, anchor, reaction, plate and workshop evidence are absent.",
        "architectures": ARCHITECTURES,
        "decision": {
            "selected_architecture": None,
            "anchor_positions_defined": False,
            "plate_or_ear_dimensions_defined": False,
            "drilling_or_fabrication_authorized": False,
            "next_gate": "Obtain a measured slab/workshop survey and actual support-reaction envelope; then develop one or more dimensioned interface concepts for independent review.",
        },
        "blocking_evidence": [
            "Measured slab plan, thickness, levelness, edges, openings and construction joints",
            "Concrete strength evidence, reinforcement scan and embedded-services scan",
            "Actual simultaneous force and moment reactions at each of the four supports",
            "Anchor product approval, installation envelope, edge distances and spacing",
            "Actual member sections, wall thicknesses, tolerances and base-member joint details",
            "Workshop welding/fabrication capability and inspection evidence",
            "Independent structural review and site-owner authorization",
        ],
    }


def write_outputs(report: dict[str, Any]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tr24x5_foot_anchor_architecture_comparison_v1.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    fields = ["architecture_id", "name", "status", "concept", "load_path", "geometric_fit", "advantages", "risks", "required_checks"]
    with (OUT / "tr24x5_foot_anchor_architecture_comparison_v1.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for item in report["architectures"]:
            writer.writerow({"architecture_id": item["id"], "name": item["name"], "status": item["status"], "concept": item["concept"], "load_path": item["load_path"], "geometric_fit": item["geometric_fit"], "advantages": " | ".join(item["advantages"]), "risks": " | ".join(item["risks"]), "required_checks": " | ".join(item["required_checks"])})
    rows = ["# TR24×5 — comparaison des architectures de pied et d'ancrage", "", "**Statut :** CONCEPT_TOPOLOGY_COMPARISON_NO_SELECTION_NO_ANCHOR_DESIGN  ", f"**Relevé dalle :** {report['inputs']['survey_status']} ({report['inputs']['populated_slab_fields']}/{report['inputs']['total_slab_fields']} champs renseignés).", "", "Aucune architecture n'est sélectionnée. La comparaison est qualitative : les données de dalle, les réactions réelles et les produits d'ancrage manquent. Aucun score artificiel n'est calculé.", "", "## Architectures comparées", ""]
    for i, a in enumerate(report["architectures"], 1):
        rows += [f"### {i}. {a['name']}", "", a["concept"], "", f"**Chemin d'effort :** {a['load_path']}", "", f"**Compatibilité géométrique :** {a['geometric_fit']}", "", "**Atouts**", *[f"- {x}" for x in a["advantages"]], "", "**Risques**", *[f"- {x}" for x in a["risks"]], "", "**Vérifications requises**", *[f"- {x}" for x in a["required_checks"]], ""]
    rows += ["## Porte de décision", "", "| Critère | État |", "|---|---|", f"| Relevé dalle | {report['inputs']['survey_status']} |", "| Réactions réelles aux quatre appuis | Inconnues / non consolidées pour le dimensionnement du pied |", "| Produit d'ancrage | Non choisi |", "| Dimensions de platine/oreilles/sabots | Non définies |", "| Architecture | Aucune sélection |", "| Perçage / fabrication / chargement | Non autorisés |", "", "## Données bloquantes", "", *[f"- {x}" for x in report["blocking_evidence"]], "", "## Décision et suite", "", report["decision"]["next_gate"], "", "**Important :** cette étude ne dimensionne ni ancrage, ni platine, ni soudure. Les fenêtres libres du plan précédent ne démontrent pas qu'un produit d'ancrage peut y être installé. Aucun perçage, fabrication ou essai chargé n'est autorisé.", "", "Générateur : `simulation/experiments/mechanical-design/compare_tr24x5_foot_anchor_architectures_v1.py`", ""]
    (OUT / "tr24x5_foot_anchor_architecture_comparison_v1.md").write_text("\n".join(rows), encoding="utf-8")


def main() -> None:
    report = build_report()
    write_outputs(report)
    print(json.dumps({"status": report["status"], "architectures": len(report["architectures"]), "survey": report["inputs"]["survey_status"], "selection": report["decision"]["selected_architecture"]}, indent=2))


if __name__ == "__main__":
    main()
