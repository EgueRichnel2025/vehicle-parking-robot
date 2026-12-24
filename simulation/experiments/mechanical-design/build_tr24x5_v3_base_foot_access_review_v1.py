#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a non-scored assembly/inspection review matrix for V3 base-foot concepts."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
STUDY = ROOT / "simulation/results/tr24x5_v3_base_foot_connection_architecture_study_v1/tr24x5_v3_base_foot_connection_architecture_study_v1.json"
MOCKUPS = ROOT / "cad/assemblies/test-benches/tr24x5_v3_base_foot_architecture_mockups_v1/tr24x5_v3_base_foot_architecture_mockups_v1.json"
OUT = ROOT / "simulation/results/tr24x5_v3_base_foot_access_review_v1"
OUT.mkdir(parents=True, exist_ok=True)
JSON_OUT = OUT / "tr24x5_v3_base_foot_access_review_v1.json"
MD_OUT = OUT / "tr24x5_v3_base_foot_access_review_v1.md"

CRITERIA = [
    ("assembly_sequence", "Séquence d’assemblage", "L’ordre d’introduction et de positionnement des trois membres peut-il être exécuté sans collision ni démontage temporaire ?"),
    ("weld_torch_access", "Accès torche et soudage", "Les faces requises restent-elles accessibles à la torche, avec une position de soudage qualifiable ?"),
    ("bolt_tool_access", "Accès outil et contre-clé", "Les boulons, écrous et rondelles éventuels restent-ils accessibles avec les outils requis ?"),
    ("visual_inspection", "Inspection visuelle", "Les pieds de cordons, zones de contact, fixations et surfaces masquées restent-ils observables ?"),
    ("ndt_access", "Contrôle non destructif", "La méthode CND retenue peut-elle accéder aux zones critiques avec une couverture démontrable ?"),
    ("maintenance_access", "Maintenance et démontage", "Une inspection, un resserrage ou un remplacement peut-il être effectué sans déposer des composants non concernés ?"),
    ("corrosion_protection", "Protection anticorrosion", "Les recouvrements, crevasses et volumes fermés peuvent-ils être préparés, protégés et inspectés ?"),
]

# These are review prompts, not findings from geometric simulation. No access claim
# is treated as proven by the zero-thickness mockups.
PROMPTS = {
    "A": {
        "assembly_sequence": "À DÉMONTRER — séquence de pose des trois membres sur une semelle commune.",
        "weld_torch_access": "À VÉRIFIER — les soudures sous les membres peuvent devenir inaccessibles après fermeture.",
        "bolt_tool_access": "NON ÉVALUABLE — aucun groupe de boulons ni enveloppe d’outil n’est modélisé.",
        "visual_inspection": "À VÉRIFIER — contrôler les faces inférieures et les zones masquées par les membres.",
        "ndt_access": "NON ÉVALUABLE — méthode CND, préparation et volume de contrôle non définis.",
        "maintenance_access": "À DÉFINIR — une semelle continue peut imposer la dépose du sous-ensemble complet.",
        "corrosion_protection": "À VÉRIFIER — traiter les interfaces recouvertes et les pièges à humidité éventuels.",
    },
    "B": {
        "assembly_sequence": "À DÉMONTRER — gabarit et ordre de pose des trois sièges puis de la cassette.",
        "weld_torch_access": "À VÉRIFIER — inspecter les soudures des sièges avant fermeture par les joues/cassette.",
        "bolt_tool_access": "NON ÉVALUABLE — aucun groupe de boulons ni enveloppe d’outil n’est modélisé.",
        "visual_inspection": "À VÉRIFIER — les interfaces multiples peuvent créer des zones masquées.",
        "ndt_access": "NON ÉVALUABLE — accès CND à établir pour chaque jonction distincte.",
        "maintenance_access": "À DÉFINIR — identifier si un siège peut être remplacé indépendamment.",
        "corrosion_protection": "À VÉRIFIER — protéger les recouvrements et cavités entre sièges, joues et cassette.",
    },
    "C": {
        "assembly_sequence": "À DÉMONTRER — confirmer l’introduction du cadre dans le sabot sans interférence.",
        "weld_torch_access": "À VÉRIFIER — accès aux soudures du sabot avant installation des membres.",
        "bolt_tool_access": "À VÉRIFIER — définir accès direct, contre-clé, course d’outil et retrait des boulons.",
        "visual_inspection": "À VÉRIFIER — les joues peuvent masquer les surfaces de contact et les parois du cadre.",
        "ndt_access": "NON ÉVALUABLE — méthode CND et démontage nécessaire pour inspection non définis.",
        "maintenance_access": "À DÉMONTRER — vérifier démontage, remontage et remplacement sans déplacer le portique complet.",
        "corrosion_protection": "À VÉRIFIER — maîtriser les surfaces de contact et crevasses sous les joues.",
    },
}


def main() -> None:
    study = json.loads(STUDY.read_text(encoding="utf-8"))
    mockups = json.loads(MOCKUPS.read_text(encoding="utf-8"))
    study_by_code = {x["code"]: x for x in study["alternatives"]}
    mockup_by_code = {x["code"]: x for x in mockups["architectures"]}
    if set(study_by_code) != {"A", "B", "C"} or set(mockup_by_code) != {"A", "B", "C"}:
        raise ValueError("Expected architecture codes A, B and C in both source registers")
    architectures = []
    for code in ("A", "B", "C"):
        source = study_by_code[code]
        mockup = mockup_by_code[code]
        if source["id"] != mockup["id"]:
            raise ValueError(f"Architecture ID mismatch for option {code}")
        checks = [{"id": key, "criterion": title, "review_question": question,
                   "status": "OPEN_NOT_VERIFIED_FROM_SCHEMATIC_MOCKUP", "review_prompt": PROMPTS[code][key]}
                  for key, title, question in CRITERIA]
        architectures.append({"code": code, "id": source["id"], "name": source["name"],
                              "selection": "NOT_SELECTED", "checks": checks,
                              "source_mockup_files": mockup["files"]})
    data = {
        "case": "tr24x5_v3_base_foot_access_review_v1",
        "status": "QUALITATIVE_ACCESS_REVIEW_OPEN_NO_GEOMETRIC_CLEARANCE_PROOF_NO_SELECTION",
        "purpose": "Prepare an evidence-based review of assembly, tool access, inspection, maintenance and corrosion protection for the three schematic base-foot concepts.",
        "source_files": [str(STUDY.relative_to(ROOT)), str(MOCKUPS.relative_to(ROOT))],
        "method": "Unscored review prompts only. Zero-thickness topology markers cannot prove physical clearance, tool reach, weldability, inspectability or maintainability.",
        "criteria": [{"id": k, "name": n, "review_question": q} for k, n, q in CRITERIA],
        "architectures": architectures,
        "decision": "KEEP_ALL_OPTIONS_OPEN_UNTIL_REAL_SECTIONS_THICKNESSES_FASTENERS_WELD_DETAILS_TOOLS_AND_INSPECTION_METHODS_ARE_DEFINED",
        "excluded": ["No access envelope simulation", "No weld or bolt design", "No score or ranking", "No fabrication or structural release"],
    }
    JSON_OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# TR24×5 V3 — revue d’accès montage et inspection", "",
             "**Statut :** `QUALITATIVE_ACCESS_REVIEW_OPEN_NO_GEOMETRIC_CLEARANCE_PROOF_NO_SELECTION`  ",
             "**Décision :** aucune architecture retenue.", "",
             "Cette grille prépare une revue avec les sections, assemblages, outils et méthodes réels. Les maquettes actuelles sont des surfaces sans épaisseur : elles ne prouvent ni dégagement, ni accessibilité, ni soudabilité, ni inspectabilité.", "",
             "## Grille comparative", ""]
    for arch in architectures:
        lines += [f"## Option {arch['code']} — {arch['name']}", "", "| Point de revue | Statut | Question / vérification à mener |", "|---|---|---|"]
        for check in arch["checks"]:
            lines.append(f"| {check['criterion']} | {check['status']} | {check['review_prompt']} |")
        lines.append("")
    lines += ["## Preuves nécessaires avant clôture", "",
              "- Modèles des sections réelles avec épaisseurs, rayons et extrémités ;", "- géométrie des platines, joues, goussets, soudures, trous et boulons effectivement proposés ;",
              "- enveloppes d’outils, séquences de montage et positions opérateur ;", "- plans d’inspection visuelle/CND et accès aux zones critiques ;",
              "- méthode de préparation et de protection anticorrosion, y compris les surfaces recouvertes ;", "- procédure de démontage, remplacement et maintenance.", "",
              "Aucun score n’est attribué : les informations disponibles ne permettent pas une comparaison géométrique ou opérationnelle vérifiée.", ""]
    MD_OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {JSON_OUT.relative_to(ROOT)}")
    print(f"Wrote {MD_OUT.relative_to(ROOT)}")
    print(f"Architectures: {len(architectures)} | checks: {sum(len(x['checks']) for x in architectures)}")

if __name__ == "__main__":
    main()
