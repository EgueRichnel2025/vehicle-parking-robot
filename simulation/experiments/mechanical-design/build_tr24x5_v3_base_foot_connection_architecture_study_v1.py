#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build an unranked architecture screen for V3 base-foot-to-frame joints."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MANIFEST = ROOT / "cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v3/tr24x5_dual_screw_bench_portal_concept_v3.json"
REGISTER = ROOT / "simulation/inputs/mechanical-design/tr24x5_v3_joint_definition_input_register_v1.json"
OUT = ROOT / "simulation/results/tr24x5_v3_base_foot_connection_architecture_study_v1/tr24x5_v3_base_foot_connection_architecture_study_v1.json"

ALTERNATIVES = [
    {
        "code": "A",
        "id": "CONTINUOUS_UNDERFRAME_SHOE",
        "name": "Semelle continue sous le nœud de bâti",
        "principle": "Une semelle inférieure continue par côté reçoit la traverse transversale et les deux longerons au droit de leurs zones de croisement. Les trois interfaces acier–acier sont détaillées sur la même pièce de semelle.",
        "conceptual_load_path": [
            "Montant du portique vers traverse transversale de base",
            "Traverse et longerons vers leurs surfaces de liaison sur la semelle continue",
            "Semelle vers le système d'appui et d'ancrage au sol, défini séparément",
        ],
        "potential_benefits": [
            "Une pièce continue peut relier les trois membres proxy associés à chaque pied.",
            "Le contour extérieur et les surfaces de fixation au sol peuvent être étudiés sur une seule pièce.",
            "Un assemblage d'atelier peut être organisé avant la pose sur site.",
        ],
        "risks_and_checks": [
            "Les surfaces réelles des trois profilés doivent être coplanaires ou recevoir un détail de calage conçu ; les AABB ne prouvent pas ce point.",
            "La semelle peut fléchir localement entre les zones d'introduction d'effort ; épaisseur, raidisseurs et détails restent à calculer.",
            "Les intersections des longerons et de la traverse doivent être résolues par une géométrie réelle avant de définir les cordons.",
            "Les soudures inférieures peuvent être difficiles à inspecter après fermeture ou pose ; séquence et accès doivent être démontrés.",
            "Le retrait thermique et le gauchissement peuvent modifier la planéité nécessaire à l'appui au sol.",
        ],
        "process_routes": {
            "welded": {"fit": "CONCEPTUALLY_COMPATIBLE", "checks": ["Préparation réelle des surfaces", "WPS/PQR et qualifications adaptées", "Séquence, retrait et contrôle de planéité", "Accès visuel et CND approprié"]},
            "bolted": {"fit": "CONDITIONAL", "checks": ["Géométrie des trous et accès aux deux côtés", "Écrasement/local bending des parois creuses", "Manchons, plaques internes ou diaphragmes si requis par le calcul", "Glissement, précharge, desserrage et tolérances"]},
            "hybrid": {"fit": "CONCEPTUALLY_COMPATIBLE", "checks": ["Sous-ensemble soudé en atelier", "Interface démontable définie et accessible", "Transfert d'efforts et raideurs des deux groupes de liaison", "Tolérances après soudage et montage"]},
        },
        "fabrication_and_inspection": [
            "Ordre de montage des trois membres sur la semelle",
            "Contrôle dimensionnel et planéité avant/après soudage",
            "Accès à l'inspection des liaisons sur toutes les faces pertinentes",
            "Protection anticorrosion des zones de recouvrement et cavités",
        ],
    },
    {
        "code": "B",
        "id": "THREE_LOCAL_SEATS_AND_NODE_CASSETTE",
        "name": "Trois sièges locaux reliés par une cassette de nœud",
        "principle": "Des sièges ou platines locales dédiés reprennent les deux longerons et la traverse ; des joues/goussets ou une cassette relient ces points au pied et assurent la continuité géométrique du nœud.",
        "conceptual_load_path": [
            "Montant et traverse vers le siège de traverse",
            "Deux longerons vers leurs sièges locaux respectifs",
            "Sièges vers les joues/goussets ou la cassette commune",
            "Cassette vers les interfaces d'appui et d'ancrage définies séparément",
        ],
        "potential_benefits": [
            "Chaque surface d'introduction d'effort peut être détaillée selon le profil réel correspondant.",
            "Les joues peuvent rendre certaines liaisons plus visibles et accessibles à l'inspection.",
            "Les pièces locales peuvent être adaptées aux différences éventuelles entre sections et niveaux réels.",
        ],
        "risks_and_checks": [
            "Plus de pièces et de jonctions augmentent les tolérances cumulées et la difficulté de montage.",
            "La continuité entre les trois sièges doit être démontrée ; leur proximité ne prouve pas une répartition commune des efforts.",
            "Les joues/goussets peuvent introduire excentricité, flexion locale et concentration de contraintes.",
            "Le contact réel, les jeux, les cales éventuelles et l'ordre de serrage/soudage doivent être définis.",
            "Les cavités et recouvrements peuvent compliquer l'inspection et la protection anticorrosion.",
        ],
        "process_routes": {
            "welded": {"fit": "CONCEPTUALLY_COMPATIBLE", "checks": ["Séquence de soudage des sièges et joues", "Accès et longueur efficace des soudures à calculer", "Distorsion différentielle des pièces multiples", "Inspection des zones masquées"]},
            "bolted": {"fit": "CONDITIONAL", "checks": ["Géométrie de chaque groupe de boulons", "Écrasement et flexion des parois de profilés creux", "Raideur relative et partage des efforts non supposé", "Accès aux écrous, rondelles et outils"]},
            "hybrid": {"fit": "CONCEPTUALLY_COMPATIBLE_BUT_DETAIL_INTENSIVE", "checks": ["Cassette soudée en atelier et interfaces boulonnées démontables", "Transfert entre sièges et cassette", "Tolérances des trois surfaces d'appui", "Inspection des soudures avant fermeture"]},
        },
        "fabrication_and_inspection": [
            "Gabarit d'assemblage pour positionner les trois sièges",
            "Contrôle des jeux et de la coplanarité des surfaces",
            "Inspection des soudures avant fermeture des joues",
            "Traçabilité de chaque pièce et de son orientation",
        ],
    },
    {
        "code": "C",
        "id": "DEMOUNTABLE_CLAMPING_SHOE",
        "name": "Sabot démontable à joues de serrage",
        "principle": "Un sabot inférieur et des joues latérales enveloppent les zones définies des membres de base. Les boulons ou attaches retiennent le bâti sur le sabot ; leur implantation et les renforts locaux restent à concevoir.",
        "conceptual_load_path": [
            "Membres de base vers surfaces d'appui et joues du sabot",
            "Joues et attaches vers le corps du sabot",
            "Sabot vers le système d'appui et d'ancrage au sol, défini séparément",
        ],
        "potential_benefits": [
            "Démontage et remplacement potentiellement plus simples si les fixations restent accessibles.",
            "Peut réduire les opérations de soudage directement sur le cadre principal.",
            "Permet d'envisager une sous-structure préparée séparément du portique.",
        ],
        "risks_and_checks": [
            "Le serrage sur une section creuse ne doit pas écraser ses parois ; manchons, entretoises internes ou renforts peuvent être nécessaires.",
            "Les efforts de glissement, la précharge, le desserrage et le transfert par frottement doivent être calculés et documentés.",
            "Les boulons traversants exigent accès, perçages et vérification de section nette, matage et arrachement.",
            "Les surfaces de contact et tolérances peuvent rendre le montage sensible aux déformations et revêtements.",
            "La maintenance doit permettre de contrôler et resserrer les fixations sans démonter d'autres composants.",
        ],
        "process_routes": {
            "welded": {"fit": "CONDITIONAL", "checks": ["Soudage des joues au corps du sabot", "Accès et inspection du sabot après assemblage", "Compatibilité avec le démontage du cadre", "Déformation des portées de serrage"]},
            "bolted": {"fit": "CONCEPTUALLY_COMPATIBLE_BUT_SECTION_DEPENDENT", "checks": ["Boulons, trous et distances aux bords", "Renfort anti-écrasement des sections creuses", "Précharge, glissement et contrôle du desserrage", "Accès d'installation et inspection périodique"]},
            "hybrid": {"fit": "CONCEPTUALLY_COMPATIBLE", "checks": ["Sabot soudé en sous-ensemble avec serrage boulonné du cadre", "Vérification séparée des soudures et groupes de boulons", "Jeux et raideurs des contacts", "Plan de maintenance et de resserrage"]},
        },
        "fabrication_and_inspection": [
            "Accès aux boulons et outil de serrage en position montée",
            "Moyen de contrôle de précharge ou de tension adapté",
            "Inspection des surfaces d'appui et des renforts locaux",
            "Procédure de démontage/remontage et traçabilité",
        ],
    },
]

REQUIRED_INPUTS = [
    "Sections réellement retenues pour les deux longerons et la traverse, nuances, épaisseurs, rayons et certificats",
    "Géométrie réelle des intersections longeron–traverse et du montant sur la traverse",
    "Torseurs simultanés à six composantes dans les mêmes cas et aux plans physiques des trois interfaces",
    "Exigences de rigidité, rotation, fatigue, inversion des efforts et critères réglementaires",
    "Capacités atelier prouvées : soudage qualifié, perçage, bridage, métrologie et contrôle non destructif",
    "Stratégie de maintenance, démontabilité, accès aux outils et environnement anticorrosion",
    "Géométrie réelle de la semelle, surfaces d'appui, tolérances et chemin d'ancrage vers une dalle relevée",
]


def build(manifest: dict, register: dict) -> dict:
    feet = register["portal_base_frame_interfaces"]["base_foot_to_frame_interfaces"]
    overlaps = register["portal_base_frame_interfaces"]["base_member_to_foot_envelope_interactions"]
    if len(feet) != 2 or len(overlaps) != 6:
        raise ValueError("Expected two base-foot interface slots and six distinct visual proxy interactions")
    members = {x["member_id"] for x in manifest["geometry"]["base_frame_proxy_members"]}
    mapping = []
    for foot in feet:
        links = set(foot["associated_base_frame_member_ids"])
        if len(links) != 3 or not links.issubset(members):
            raise ValueError(f"Invalid frame-member association for {foot['base_foot_member_id']}")
        if foot["joint_definition"]["connection_method"] is not None:
            raise ValueError("Architecture screen must not overwrite an already-populated connection method")
        mapping.append({
            "interface_id": foot["interface_id"],
            "base_foot_member_id": foot["base_foot_member_id"],
            "associated_proxy_member_ids": sorted(links),
            "visual_proxy_interaction_ids": sorted(foot["proxy_interaction_interface_ids"]),
            "structural_joint_status": "UNDEFINED",
        })
    return {
        "case": "tr24x5_v3_base_foot_connection_architecture_study_v1",
        "status": "QUALITATIVE_ARCHITECTURE_SCREEN_NO_SELECTION_NO_DIMENSIONING",
        "scope": "Steel-to-steel connection between each base-foot envelope and the portal base frame only.",
        "excluded_scope": [
            "Baseplate-to-concrete anchorage, slab bearing, grout, shear keys and concrete capacity",
            "Member section selection and local reinforcement sizing",
            "Weld, bolt, hole, plate, gusset or anchor dimensioning",
            "Structural qualification, FEA, fabrication or loading release",
        ],
        "source_manifest": str(MANIFEST.relative_to(ROOT)),
        "source_joint_register": str(REGISTER.relative_to(ROOT)),
        "known_geometry_context": {
            "member_geometry_classification": "VISUAL_AABB_PROXY_ONLY_NOT_A_SELECTED_STRUCTURAL_SECTION",
            "base_foot_envelope_dimensions_xyz_mm": [x["envelope_dimensions_xyz_mm"] for x in manifest["geometry"]["base_foot_envelope_proxies"]],
            "associated_member_mapping": mapping,
            "visual_proxy_interaction_count": len(overlaps),
            "interpretation": "SIX_AABB_INTERSECTIONS_ARE_NOT_SIX_STRUCTURAL_JOINTS",
        },
        "alternatives": [
            {
                **alternative,
                "selection": "NOT_SELECTED",
                "dimensioning_status": "NOT_DIMENSIONED",
            }
            for alternative in ALTERNATIVES
        ],
        "comparison_axes": [
            "Continuity and clarity of the steel-to-steel load path",
            "Fit-up sensitivity and tolerance accumulation",
            "Local effects on hollow member walls and section continuity",
            "Weld/bolt installation access and inspectability",
            "Distortion and control of support-face flatness",
            "Dismantling, maintenance and replacement",
            "Evidence and process capability available from the workshop",
        ],
        "required_inputs_before_selection": REQUIRED_INPUTS,
        "decision": "KEEP_ALL_THREE_ARCHITECTURE_FAMILIES_OPEN_PENDING_REAL_SECTION_LOAD_WORKSHOP_AND_FOUNDATION_EVIDENCE",
        "selection_note": "No weighted score or preferred route is issued: actual profiles, load wrenches, workshop evidence, service requirements and slab survey are absent.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()
    result = build(json.loads(MANIFEST.read_text(encoding="utf-8")), json.loads(REGISTER.read_text(encoding="utf-8")))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "alternatives": len(result["alternatives"]), "feet": len(result["known_geometry_context"]["associated_member_mapping"]), "selection": result["decision"]}, indent=2))


if __name__ == "__main__":
    main()
