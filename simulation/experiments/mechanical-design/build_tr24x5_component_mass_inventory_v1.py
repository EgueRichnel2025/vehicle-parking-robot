#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a traceable, non-release mass inventory for the TR24x5 test portal.

Known model estimates, catalogue candidates and unknown hardware are kept
separate. No complete assembly mass is asserted and alternative candidates
are never summed together.
"""
from __future__ import annotations
import csv
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
FRAME = ROOT / "simulation/results/tr24x5_bench_self_weight_v1/tr24x5_bench_self_weight_v1.json"
BEARING = ROOT / "simulation/results/tr24x5_bearing_load_screen_v3/tr24x5_bearing_load_screen_v3.json"
MODULE_V3 = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.json"
MECHANISM_SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_twin_screw_loadshare_v1.py"
MOTOR_CANDIDATES = ROOT / "simulation/inputs/mechanical-design/tr24x5_servo_motor_candidate_screen_v1.json"
GEARBOX_SCREEN = ROOT / "simulation/results/tr24x5_gearbox_candidate_screen_v1/tr24x5_gearbox_candidate_screen_v1.json"
INSTRUMENTATION = ROOT / "simulation/results/tr24x5_dual_screw_bench_instrumentation_v1/tr24x5_dual_screw_bench_instrumentation_v1.json"
BEARING_DOC = ROOT / "docs/mechanical/tr24x5-shaft-bearing-detail-v1.md"
OUT = ROOT / "simulation/results/tr24x5_component_mass_inventory_v1"


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def build_report() -> dict[str, Any]:
    frame = _read(FRAME)
    shafts = _read(BEARING)
    module_v3 = _read(MODULE_V3)
    motors = _read(MOTOR_CANDIDATES)
    gearbox = _read(GEARBOX_SCREEN)
    instrumentation = _read(INSTRUMENTATION)
    mechanism_source = MECHANISM_SCRIPT.read_text(encoding="utf-8")
    marker = "MECHANISM_MASS_KG = 15.0 + 6 * 0.20 + 2 * 0.45"
    if marker not in mechanism_source:
        raise RuntimeError("The documented 17.1 kg mechanism assumption has changed; review before regenerating")

    frame_range = frame["summary"]["member_mass_range_kg"]
    screw_unit = float(shafts["shaft_self_weight"]["screw_upper_envelope_mass_kg"])
    cross_shaft_length_mm = float(module_v3["updated_drive_geometry"]["cross_shaft_length_mm"])
    cross_shaft_mass = 7850.0 * 3.141592653589793 * (18.0 / 1000.0) ** 2 / 4.0 * (cross_shaft_length_mm / 1000.0)
    motor_input_shaft_mass = float(shafts["shaft_self_weight"]["motor_input_upper_envelope_mass_kg"])

    rows: list[dict[str, Any]] = []
    def add(item_id: str, subsystem: str, component: str, quantity: int | None,
            unit_min: float | None, unit_max: float | None,
            total_min: float | None, total_max: float | None,
            status: str, basis: str, source: str,
            subtotal: bool = False, note: str = "") -> None:
        rows.append({
            "item_id": item_id, "subsystem": subsystem, "component": component,
            "quantity": quantity, "unit_mass_min_kg": unit_min, "unit_mass_max_kg": unit_max,
            "total_mass_min_kg": total_min, "total_mass_max_kg": total_max,
            "evidence_status": status, "mass_basis": basis,
            "source_reference": source, "included_in_partial_subtotal": subtotal,
            "selection_or_overlap_note": note,
        })

    add("FRAME_MEMBERS", "Structure fixe", "Membres RHS/SHS du portique (traverse, montants, grille de base)",
        1, frame_range["minimum"], frame_range["maximum"], frame_range["minimum"], frame_range["maximum"],
        "THEORETICAL_GEOMETRY_27_SECTION_COMBINATIONS", "Masses théoriques de profilés à coins vifs, densité 7850 kg/m³; plaques et assemblages exclus.",
        str(FRAME.relative_to(ROOT)), True,
        "Une combinaison de sections seulement; les 27 variantes sont alternatives, aucune n'est sélectionnée.")

    # The 17.1 kg assumption is explicitly decomposed, not represented as a whole mechanism mass.
    add("CARRIAGE_BODY", "Mécanisme de levage testé", "Chariot mobile du mécanisme testé", 1, 15.0, 15.0, 15.0, 15.0,
        "MODEL_ASSUMPTION_NOT_MEASURED", "Masse inertielle de 15 kg déclarée pour le corps lift_carriage dans le modèle MuJoCo; hypothèse non pesée.",
        "simulation/models/tr24x5_wedge_lift_mujoco_v3.xml; " + str(MECHANISM_SCRIPT.relative_to(ROOT)), True,
        "Appartient au mécanisme de levage testé; ne pas confondre avec le chariot horizontal de réglage excentré du banc.")
    add("CARRIAGE_ROLLERS", "Mécanisme de levage testé", "Rouleaux du mécanisme testé", 6, 0.20, 0.20, 1.20, 1.20,
        "MODEL_ASSUMPTION_NOT_MEASURED", "6 masses inertielles de 0,20 kg dans le modèle MuJoCo.",
        "simulation/models/tr24x5_wedge_lift_mujoco_v3.xml; " + str(MECHANISM_SCRIPT.relative_to(ROOT)), True)
    add("CARRIAGE_FOLLOWERS", "Mécanisme de levage testé", "Suiveurs du mécanisme testé", 2, 0.45, 0.45, 0.90, 0.90,
        "MODEL_ASSUMPTION_NOT_MEASURED", "2 masses inertielles de 0,45 kg dans le modèle MuJoCo.",
        "simulation/models/tr24x5_wedge_lift_mujoco_v3.xml; " + str(MECHANISM_SCRIPT.relative_to(ROOT)), True)

    add("SCREW_PAIR", "Transmission mécanique", "Vis TR24×5", 2, screw_unit, screw_unit,
        2 * screw_unit, 2 * screw_unit, "THEORETICAL_SOLID_ENVELOPE", 
        "Masse calculée par enveloppe cylindrique: noyau sur longueur non filetée et diamètre majeur sur longueur filetée; acier 7850 kg/m³.",
        str(BEARING.relative_to(ROOT)), True,
        "Une masse par vis; longueur de référence 620 mm dont 460 mm filetés. Pas de certificat ni pesée.")
    add("CROSS_SHAFT", "Transmission mécanique", "Arbre transversal de synchronisation", 1,
        cross_shaft_mass, cross_shaft_mass, cross_shaft_mass, cross_shaft_mass,
        "THEORETICAL_SOLID_SHAFT_GEOMETRY", f"Masse géométrique de la barre principale Ø18 sur {cross_shaft_length_mm:.1f} mm (géométrie V3); densité acier 7850 kg/m³ supposée.",
        str(MODULE_V3.relative_to(ROOT)), True,
        "Ne comprend pas les engrenages, accouplements, clavettes ou paliers.")
    add("MOTOR_INPUT_SHAFT", "Transmission mécanique", "Arbre d'entrée du train central", 1,
        motor_input_shaft_mass, motor_input_shaft_mass, motor_input_shaft_mass, motor_input_shaft_mass,
        "THEORETICAL_SOLID_SHAFT_GEOMETRY_OVERLAP_REVIEW", "Masse géométrique du modèle de poutre source.",
        str(BEARING.relative_to(ROOT)), False,
        "Exclu du sous-total partiel: interface exacte avec arbre moteur/réducteur non close; risque de double comptage.")

    for motor in motors["motor_candidates"]:
        mass = float(motor["mass_with_brake_kg"])
        add(f"MOTOR_{motor['id']}", "Entraînement", f"Moteur {motor['manufacturer']} {motor['model']} avec frein", 1,
            mass, mass, mass, mass, "MANUFACTURER_CANDIDATE_NOT_SELECTED",
            "Masse avec frein telle qu'enregistrée dans le dossier candidat; quantité d'architecture = un moteur pour deux vis.",
            str(MOTOR_CANDIDATES.relative_to(ROOT)), False,
            "Options alternatives; ne pas additionner M400 et M750. Couple, durée de pointe et thermique non validés.")

    seen: dict[str, float] = {}
    for item in gearbox.get("ratio_screen", []):
        gid = str(item["gearbox_id"])
        mass = float(item["mass_kg"])
        if gid in seen and abs(seen[gid] - mass) > 1e-9:
            raise RuntimeError(f"Conflicting documentary mass values for reducer {gid}")
        seen[gid] = mass
    for gid, mass in sorted(seen.items()):
        add(f"REDUCER_{gid}", "Entraînement", f"Réducteur candidat {gid}", 1,
            mass, mass, mass, mass, "CATALOGUE_CANDIDATE_NOT_SELECTED",
            "Masse catalogue reportée par l'écran documentaire des réducteurs.",
            str(GEARBOX_SCREEN.relative_to(ROOT)), False,
            "Options alternatives; une seule architecture de réduction serait retenue. Le dimensionnement n'est pas libéré.")

    # Bearing quantities are transcribed from the existing preliminary bearing BOM.
    add("BEARINGS_7204", "Paliers", "SKF 7204 BEGAP", 6, None, None, None, None,
        "CATALOGUE_REFERENCE_MASS_NOT_CAPTURED", "Trois paires DB/O: deux vis et une paire centrale d'arbre transversal V3.",
        str(BEARING_DOC.relative_to(ROOT)), False, "Masse unitaire fabricant à récupérer; ne pas assimiler capacité C/C0 à masse.")
    add("BEARINGS_NU204", "Paliers", "SKF NU 204 ECP", 5, None, None, None, None,
        "CATALOGUE_REFERENCE_MASS_NOT_CAPTURED", "Cinq roulements flottants radiaux selon la nomenclature préliminaire.",
        str(BEARING_DOC.relative_to(ROOT)), False)
    add("BEARINGS_6204", "Paliers", "SKF 6204", 1, None, None, None, None,
        "CATALOGUE_REFERENCE_MASS_NOT_CAPTURED", "Un roulement de positionnement d'arbre d'entrée, architecture à confirmer avec le réducteur.",
        str(BEARING_DOC.relative_to(ROOT)), False)

    sensor_rows = instrumentation.get("candidate_sensor_schedule", [])
    sensor_count = sum(int(x.get("channels", 0)) for x in sensor_rows)
    add("INSTRUMENTATION", "Instrumentation", "Capteurs du plan d'instrumentation (cellules, couples, codeurs, positions, températures)",
        sensor_count, None, None, None, None, "CANDIDATE_SCHEDULE_MASS_NOT_CAPTURED",
        "Nombre de canaux du planning: 3 cellules d'effort + 2 couples + 2 codeurs + 2 positions + 4 températures.",
        str(INSTRUMENTATION.relative_to(ROOT)), False,
        "Le nombre de canaux est connu; le nombre de références physiques, câbles et supports peut varier selon le fournisseur.")
    add("BEVEL_GEARS_AND_COUPLINGS", "Transmission mécanique", "Engrenages coniques, moyeux, clavettes et accouplements", None,
        None, None, None, None, "GEOMETRY_OR_PART_MASS_NOT_CAPTURED",
        "Les efforts de denture sont étudiés séparément; masses physiques des roues et interfaces non consolidées dans ce registre.",
        "docs/mechanical/tr24x5-bevel-ratio-architecture-screen-v1.md", False)
    add("NUTS_AND_SCREW_CARRIERS", "Ensemble mobile", "Écrous TR24×5, porte-écrous et interfaces de chariot", 2,
        None, None, None, None, "PART_MASS_NOT_CAPTURED",
        "Deux voies de vis dans l'architecture; masse des écrous et porte-écrous non enregistrée.",
        "docs/mechanical/tr24x5-dual-screw-bench-design-v1.md", False)
    add("BENCH_ECCENTRIC_CARRIAGE_GUIDES", "Portique d'essai", "Chariot horizontal de réglage excentré, rails, blocs et verrouillage", 1,
        None, None, None, None, "CAD_ENVELOPE_ONLY_MASS_NOT_CAPTURED",
        "Le chariot de réglage de la ligne de charge est représenté par une enveloppe CAO de 170×190×64 mm; rails, patins et verrouillage restent conceptuels.",
        "cad/robot/builders/build_tr24x5_dual_screw_bench_portal_concept_v1.py", False,
        "Sous-ensemble distinct du chariot de levage testé de 15 kg; masse et CG physiques à établir.")
    add("ACTUATOR_STACK", "Actionnement d'essai", "Actionneur, tige, siège sphérique et plateau de chargement", 1,
        None, None, None, None, "ENVELOPE_ONLY_MASS_NOT_CAPTURED",
        "Les volumes CAO sont des enveloppes conceptuelles; aucun modèle commercial sélectionné.",
        "cad/robot/builders/build_tr24x5_dual_screw_bench_portal_concept_v1.py", False)
    add("BEARING_HOUSINGS", "Paliers", "Cartouches, carters, couvercles, supports et logements de paliers", None,
        None, None, None, None, "PART_GEOMETRY_MASS_NOT_CAPTURED",
        "Packaging et interfaces non calculés ni nomenclaturés en masse.",
        str(BEARING_DOC.relative_to(ROOT)), False)
    add("DRIVE_ELECTRONICS", "Entraînement", "Variateur, alimentation, résistance de freinage et câblage puissance", None,
        None, None, None, None, "CANDIDATE_MASS_NOT_CAPTURED",
        "Références de variateurs documentaires; masse et accessoires non enregistrés.",
        str(MOTOR_CANDIDATES.relative_to(ROOT)), False)
    add("LOAD_FIXTURE", "Outillage d'essai", "Éprouvette, sièges, adaptateurs et outillage de réaction", None,
        None, None, None, None, "FIXTURE_MASS_NOT_CAPTURED",
        "La pièce d'essai est une enveloppe de packaging; aucune masse réelle assignée.",
        "cad/robot/builders/build_tr24x5_dual_screw_bench_portal_concept_v1.py", False)
    add("FOOT_JOINTS_AND_ANCHORS", "Structure fixe", "Oreilles/platines de pied, goussets, raidisseurs, boulons et ancrages", None,
        None, None, None, None, "NOT_DESIGNED_MASS_NOT_CAPTURED",
        "Les trois topologies de pied restent non sélectionnées; aucune pièce d'ancrage n'est dimensionnée.",
        "docs/mechanical/tr24x5-foot-anchor-architecture-comparison-v1.md", False)
    add("WELDS_GUARDS_CABLES_MISC", "Éléments auxiliaires", "Métal de soudure, carters, protections, câbles, capteurs de température auxiliaires et fixations", None,
        None, None, None, None, "MASS_NOT_CAPTURED",
        "Aucun métré ou pesage consolidé; à détailler sur la future nomenclature d'exécution.",
        "docs/mechanical/tr24x5-dual-screw-bench-design-v1.md", False)

    # Deliberately restricted subtotal: excludes ambiguous input shaft, all motor/reducer alternatives,
    # bearings and every item with unknown mass.
    subtotal_rows = [r for r in rows if r["included_in_partial_subtotal"]]
    subtotal_min = sum(float(r["total_mass_min_kg"]) for r in subtotal_rows)
    subtotal_max = sum(float(r["total_mass_max_kg"]) for r in subtotal_rows)
    unknown_count = sum(r["total_mass_min_kg"] is None for r in rows)
    return {
        "case": "tr24x5_component_mass_inventory_v1",
        "status": "PARTIAL_COMPONENT_MASS_REGISTER_NO_COMPLETE_ASSEMBLY_MASS_NO_RELEASE",
        "date": "2026-12-23",
        "scope": "Portique d'essai du système de levage à deux vis TR24×5: charpente fixe, mécanisme de levage testé, chariot de réglage du banc, transmission, actionnement et instrumentation.",
        "sources": [str(p.relative_to(ROOT)) for p in (FRAME, BEARING, MODULE_V3, MECHANISM_SCRIPT, MOTOR_CANDIDATES, GEARBOX_SCREEN, INSTRUMENTATION, BEARING_DOC)],
        "inventory_rows": rows,
        "partial_subtotal": {
            "minimum_kg": subtotal_min,
            "maximum_kg": subtotal_max,
            "included_item_ids": [r["item_id"] for r in subtotal_rows],
            "interpretation": "Partial known-mass subtotal only: frame member alternatives + modelled mobile carriage components + two screw envelopes + cross shaft. Excludes motor-input shaft due overlap ambiguity, all motor/reducer candidate masses, bearing masses, gear masses, instrumentation, actuator, housings, joints, fixtures and auxiliaries. Not the total mass of the rig.",
        },
        "completeness": {
            "inventory_line_count": len(rows),
            "lines_without_mass": unknown_count,
            "motor_candidates": len(motors["motor_candidates"]),
            "reducer_candidates": len(seen),
            "bearing_count_known_mass_unknown": 12,
            "instrumentation_channel_count": sensor_count,
            "mass_of_complete_test_portal_known": False,
            "measured_mass_available": False,
        },
        "decision": {
            "motor_selected": False,
            "reducer_selected": False,
            "bearing_mass_supplier_data_complete": False,
            "instrument_mass_complete": False,
            "moving_assembly_mass_verified": False,
            "complete_assembly_mass_available": False,
            "mass_properties_or_centres_of_gravity_released": False,
            "structural_or_anchor_design_authorized": False,
            "fabrication_or_loading_authorized": False,
            "next_gate": "Resolve component identities and supplier variants, obtain manufacturer masses and detailed CAD volumes, locate each component centre of gravity, then weigh representative subassemblies and the assembled rig.",
        },
        "limitations": [
            "No sum is made across alternative motor or reducer candidates.",
            "The 17.1 kg moving mechanism assumption is the MuJoCo lift_carriage plus six rollers and two followers; it is not the test portal's eccentric positioning carriage, whose mass is separately unknown.",
            "Two TR24x5 screw masses use an upper-envelope solid-cylinder approximation; thread groove volume and actual purchased screw mass may differ.",
            "The motor-input shaft upper-envelope estimate comes from bearing load screen V3 (150 mm Ø20 proxy) and is excluded from the partial subtotal because its interface boundary with the motor/reducer remains open.",
            "The 41.85–89.04 kg frame range represents alternative profile combinations, not uncertainty on a selected frame.",
            "The cross-shaft bar mass follows the V3 extended 516.5 mm geometry; bevel blanks, retainers, journals, couplings and bearings remain excluded.",
            "The test portal eccentricity-adjustment carriage and its guides are separate from the 17.1 kg simulated lift mechanism; the portal carriage mass remains unknown.",
            "Masses of bearings, gears, nuts, actuator, load cells, torque transducers, encoders, cables, housings, welds, foot plates, anchors and fixtures remain unknown.",
            "No complete centre-of-gravity coordinates are available for the full rig; only the member-frame mass centroid is separately calculated in the prior self-weight screen.",
        ],
    }


def write_outputs(report: dict[str, Any]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tr24x5_component_mass_inventory_v1.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    fields = list(report["inventory_rows"][0].keys())
    with (OUT / "tr24x5_component_mass_inventory_v1.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(report["inventory_rows"])
    s = report["partial_subtotal"]
    c = report["completeness"]
    lines = [
        "# TR24×5 — registre des masses des composants du portique d'essai", "",
        "**Statut :** `PARTIAL_COMPONENT_MASS_REGISTER_NO_COMPLETE_ASSEMBLY_MASS_NO_RELEASE`  ",
        "**Périmètre :** portique d'essai du système de levage à deux vis TR24×5 (charpente fixe, ensemble mobile, transmission, actionnement et instrumentation).", "",
        "Ce registre sépare les masses théoriques calculées, les hypothèses de modèle, les masses de candidats catalogue et les masses inconnues. Il ne prétend pas connaître la masse totale de l'équipement.", "",
        "## 1. Masses déjà disponibles", "",
        "| Sous-ensemble | Quantité / périmètre | Masse | Statut |",
        "|---|---|---:|---|",
    ]
    for r in report["inventory_rows"]:
        if r["total_mass_min_kg"] is not None and r["item_id"] in {"FRAME_MEMBERS", "CARRIAGE_BODY", "CARRIAGE_ROLLERS", "CARRIAGE_FOLLOWERS", "SCREW_PAIR", "CROSS_SHAFT", "MOTOR_INPUT_SHAFT"}:
            mass = f"{r['total_mass_min_kg']:.2f} kg" if r["total_mass_min_kg"] == r["total_mass_max_kg"] else f"{r['total_mass_min_kg']:.2f}–{r['total_mass_max_kg']:.2f} kg"
            lines.append(f"| {r['component']} | {r['quantity'] if r['quantity'] is not None else '—'} | {mass} | {r['evidence_status']} |")
    lines += [
        "", "### Clarification des 17,1 kg", "",
        "La masse de 17,1 kg utilisée dans le modèle de partage de charge correspond au sous-ensemble mobile du mécanisme de levage simulé : 15,0 kg de corps `lift_carriage` + 6 rouleaux × 0,20 kg + 2 suiveurs × 0,45 kg. Elle ne correspond pas au chariot horizontal de réglage excentré dessiné sur le portique; la masse de ce dernier reste inconnue.", "",
        "## 2. Candidats catalogue — options alternatives", "",
        "| Composant | Candidat | Quantité d'architecture | Masse enregistrée | Statut |",
        "|---|---|---:|---:|---|",
    ]
    for r in report["inventory_rows"]:
        if r["item_id"].startswith("MOTOR_") or r["item_id"].startswith("REDUCER_"):
            lines.append(f"| {r['subsystem']} | {r['component']} | {r['quantity']} | {r['unit_mass_min_kg']:.2f} kg | {r['evidence_status']} |")
    lines += [
        "", "Les masses moteur et réducteur sont des valeurs de candidats. Il ne faut pas additionner les options moteur entre elles, ni les réducteurs entre eux. Aucun moteur ou réducteur n'est choisi ; les compatibilités couple, vitesse, frein, interface et thermique restent ouvertes.", "",
        "## 3. Composants identifiés mais sans masse enregistrée", "",
        "| Sous-ensemble | Quantité connue | Masse | Information manquante |",
        "|---|---:|---:|---|",
    ]
    for r in report["inventory_rows"]:
        if r["total_mass_min_kg"] is None:
            qty = str(r["quantity"]) if r["quantity"] is not None else "À relever"
            lines.append(f"| {r['component']} | {qty} | À renseigner | {r['mass_basis']} |")
    lines += [
        "", "La nomenclature préliminaire des paliers comporte 6 SKF 7204 BEGAP, 5 SKF NU 204 ECP et 1 SKF 6204. Les masses unitaires fabricant ne sont pas encore reprises. Le plan d'instrumentation compte 13 canaux d'appareils : 3 cellules d'effort, 2 transducteurs de couple, 2 codeurs, 2 mesures de position et 4 températures. Les masses et supports de ces appareils restent à obtenir.", "",
        "## 4. Sous-total partiel — à ne pas confondre avec la masse totale", "",
        f"**{s['minimum_kg']:.2f} à {s['maximum_kg']:.2f} kg** pour les seuls éléments listés comme inclus dans le sous-total : charpente candidate + groupe mobile du mécanisme de levage simulé + deux enveloppes de vis + barre principale d'arbre transversal V3.",
        "", s["interpretation"],
        "", "## 5. État de complétude", "",
        f"- Lignes d'inventaire : {c['inventory_line_count']} ; lignes sans masse : {c['lines_without_mass']}.",
        f"- Candidats moteur : {c['motor_candidates']} ; candidats réducteur : {c['reducer_candidates']}.",
        f"- Roulements identifiés : {c['bearing_count_known_mass_unknown']} ; masse fabricant non saisie.",
        f"- Canaux d'instrumentation : {c['instrumentation_channel_count']} ; masses non saisies.",
        "- Masse complète du portique d'essai : inconnue ; aucun pesage réel disponible.",
        "", "## 6. Décision et suite", "",
        "Le registre permet maintenant de distinguer les éléments connus, les variantes candidates et les masses manquantes sans les confondre. La suite consiste à verrouiller les références physiques, obtenir les masses fabricant, mesurer les pièces non cataloguées, créer les volumes CAO manquants et relever les centres de gravité. Enfin, il faudra peser les sous-ensembles puis l'équipement assemblé.",
        "", "Aucune masse totale, aucun centre de gravité global, aucune capacité structurelle et aucune masse d'ancrage ne sont libérés. Aucun achat, perçage, fabrication ou chargement n'est autorisé par ce registre.",
        "", "Générateur : `simulation/experiments/mechanical-design/build_tr24x5_component_mass_inventory_v1.py`", "JSON : `simulation/results/tr24x5_component_mass_inventory_v1/tr24x5_component_mass_inventory_v1.json`", "CSV : `simulation/results/tr24x5_component_mass_inventory_v1/tr24x5_component_mass_inventory_v1.csv`", "",
    ]
    (OUT / "tr24x5_component_mass_inventory_v1.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    report = build_report()
    write_outputs(report)
    print(json.dumps({
        "status": report["status"],
        "inventory_lines": report["completeness"]["inventory_line_count"],
        "unknown_mass_lines": report["completeness"]["lines_without_mass"],
        "partial_subtotal_kg": report["partial_subtotal"],
        "motor_candidates": report["completeness"]["motor_candidates"],
        "reducer_candidates": report["completeness"]["reducer_candidates"],
        "bearings_without_mass": report["completeness"]["bearing_count_known_mass_unknown"],
        "instrumentation_channels": report["completeness"]["instrumentation_channel_count"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
