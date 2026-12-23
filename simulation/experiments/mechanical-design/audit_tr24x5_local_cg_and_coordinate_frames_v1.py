#!/usr/bin/env python3
"""Audit local CGs and coordinate-frame compatibility for the TR24x5 test rig."""
from __future__ import annotations
import csv, json, math, xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MJCF = ROOT / "simulation/models/tr24x5_wedge_lift_mujoco_v3.xml"
SHAFT_META = ROOT / "cad/assemblies/vehicle-robot/tr24x5_shaft_bearing_detail_v1/tr24x5_shaft_bearing_detail_v1.json"
SHAFT_GEOMETRY = ROOT / "simulation/results/tr24x5_nut_travel_buckling_v1/bearing_detail_scene_geometry.json"
MODULE_V2 = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.json"
MODULE_V3_BUILDER = ROOT / "cad/robot/builders/build_tr24x5_dual_support_module_v3.py"
PORTAL_BUILDER = ROOT / "cad/robot/builders/build_tr24x5_dual_screw_bench_portal_concept_v1.py"
PORTAL_MANIFEST = ROOT / "cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v2/tr24x5_dual_screw_bench_portal_concept_v2.json"
INVENTORY = ROOT / "simulation/results/tr24x5_component_mass_inventory_v1/tr24x5_component_mass_inventory_v1.json"
OUT = ROOT / "simulation/results/tr24x5_local_cg_coordinate_audit_v1"
RHO = 7850.0


def vec(text: str | None) -> list[float]:
    return [float(x) for x in (text or "0 0 0").split()]


def _walk_bodies(parent: ET.Element, parent_pos: list[float], found: dict[str, dict]) -> None:
    for body in parent.findall("body"):
        pos = vec(body.get("pos"))
        world = [parent_pos[i] + pos[i] for i in range(3)]
        name = body.get("name", "")
        inertial = body.find("inertial")
        if inertial is not None and (name == "lift_carriage" or name.startswith("wedge_follower_") or name.startswith("tire_roller_")):
            ipos = vec(inertial.get("pos"))
            if body.get("quat") is not None:
                q = vec(body.get("quat"))
                if len(q) != 4 or abs(q[0] - 1.0) > 1e-9 or any(abs(x) > 1e-9 for x in q[1:]):
                    raise ValueError(f"Non-identity body quaternion not supported for {name}")
            found[name] = {"mass_kg": float(inertial.get("mass")), "cg_xyz_m": [world[i] + ipos[i] for i in range(3)]}
        _walk_bodies(body, world, found)


def _lift_mechanism_cg() -> dict:
    root = ET.parse(MJCF).getroot()
    worldbody = root.find("worldbody")
    found: dict[str, dict] = {}
    if worldbody is None:
        raise ValueError("MJCF worldbody not found")
    _walk_bodies(worldbody, [0.0, 0.0, 0.0], found)
    expected = {"lift_carriage", "wedge_follower_left", "wedge_follower_right"} | {f"tire_roller_{side}_{i}" for side in ("left", "right") for i in range(3)}
    if set(found) != expected:
        raise ValueError(f"Unexpected moving-mechanism inertial bodies: missing={sorted(expected-set(found))}; extra={sorted(set(found)-expected)}")
    total = sum(x["mass_kg"] for x in found.values())
    cg = [sum(x["mass_kg"] * x["cg_xyz_m"][axis] for x in found.values()) / total for axis in range(3)]
    if abs(total - 17.1) > 1e-9:
        raise ValueError(f"Moving mechanism mass no longer matches 17.1 kg: {total}")
    return {
        "item_id": "TESTED_LIFT_MECHANISM_MOBILE_GROUP",
        "mass_kg": total,
        "cg_xyz_mm_at_lift_q0": [1000.0 * x for x in cg],
        "cg_xyz_mm_at_lift_q40": [1000.0 * cg[i] + (40.0 if i == 2 else 0.0) for i in range(3)],
        "coordinate_frame": "MUJOCO_MODEL_WORLD_XYZ_MM",
        "source_reference": str(MJCF.relative_to(ROOT)),
        "body_inertials": [{"name": k, "mass_kg": v["mass_kg"], "cg_xyz_mm_at_q0": [1000.0*x for x in v["cg_xyz_m"]]} for k,v in sorted(found.items())],
        "evidence_status": "MODEL_INERTIAL_MASS_AND_POSITION_ASSUMPTION_NOT_PHYSICALLY_MEASURED",
        "limitations": ["CG au niveau de référence q=0 du coulisseau; toute la grappe mobile se translate de 40 mm à la pleine course.", "Le groupe n'inclut pas les deux cales de 4 kg, les vis, l'arbre, les paliers ni le banc.", "Ce repère appartient au modèle du mécanisme testé et n'est pas encore rattaché au repère du portique d'essai."],
    }


def _screw_pair_cg() -> dict:
    meta = json.loads(SHAFT_META.read_text())
    geo = json.loads(SHAFT_GEOMETRY.read_text())
    bounds = [float(x) for x in geo["shaft_root_core"]["world_y_bounds_mm"]]
    threaded = [float(x) for x in geo["threaded_section_y_mm"]]
    d_root = float(geo["root_diameter_mm"])
    d_major = float(meta["screw_shafts"]["thread_major_diameter_mm_assumed"])
    segments = [(bounds[0], threaded[0], d_root), (threaded[0], threaded[1], d_major), (threaded[1], bounds[1], d_root)]
    masses, centroids = [], []
    for a,b,d in segments:
        mass = RHO * math.pi * (d/1000.0)**2 / 4.0 * ((b-a)/1000.0)
        masses.append(mass); centroids.append((a+b)/2.0)
    unit_mass = sum(masses)
    y_cg = sum(m*c for m,c in zip(masses,centroids))/unit_mass
    x_positions = [float(x) for x in meta["screw_shafts"]["axis_x_mm"]]
    z = float(geo["shaft_root_core"]["world_location_mm"][2])
    x_cg = sum(x_positions)/len(x_positions)
    return {
        "item_id": "SCREW_PAIR",
        "mass_per_screw_kg": unit_mass,
        "pair_mass_kg": unit_mass*len(x_positions),
        "cg_xyz_mm": [x_cg, y_cg, z],
        "coordinate_frame": "SHAFT_BEARING_DETAIL_SCENE_GLOBAL_XYZ_MM",
        "source_reference": [str(SHAFT_META.relative_to(ROOT)), str(SHAFT_GEOMETRY.relative_to(ROOT))],
        "axial_mass_segments": [{"y_bounds_mm": [a,b], "diameter_mm": d, "mass_kg": m, "segment_cg_y_mm": c} for (a,b,d),m,c in zip(segments,masses,centroids)],
        "evidence_status": "GEOMETRY_DERIVED_SOLID_ENVELOPE_CG_NOT_PURCHASED_PART_CG",
        "limitations": ["Enveloppe pleine simplifiée: noyau Ø18,5 mm hors filetage et cylindre Ø24 mm sur toute la longueur filetée.", "Le filet hélicoïdal, les épaulements réels, rainures, écrous et accessoires ne sont pas modélisés dans cette masse.", "Le repère du shaft detail n'est pas aligné rigidement avec le repère du portique d'essai."],
    }


def build() -> dict:
    portal = json.loads(PORTAL_MANIFEST.read_text())
    shaft_meta = json.loads(SHAFT_META.read_text())
    module = json.loads(MODULE_V2.read_text())
    transform = portal["geometry"]["module_to_portal_transform"]
    rotation = transform["rotation_matrix"]
    translation = transform["translation_xyz_mm"]

    def to_portal(point):
        return [sum(float(rotation[i][j]) * float(point[j]) for j in range(3)) + float(translation[i]) for i in range(3)]

    lift = _lift_mechanism_cg()
    screws = _screw_pair_cg()
    screw_global = to_portal(screws["cg_xyz_mm"])
    cross_bounds = [float(x) for x in module["geometry_audit_v3"]["cross_shaft_world_bounds_mm"]["x"]]
    cross_local = [(cross_bounds[0] + cross_bounds[1]) / 2.0, float(module["geometry_audit_v3"]["cross_shaft_world_bounds_mm"]["y"][0] + module["geometry_audit_v3"]["cross_shaft_world_bounds_mm"]["y"][1]) / 2.0, 12.0]
    cross_global = to_portal(cross_local)
    cross_length = float(module["updated_drive_geometry"]["cross_shaft_length_mm"])
    cross_mass = RHO * math.pi * (18.0 / 1000.0) ** 2 / 4.0 * (cross_length / 1000.0)
    motor_bounds = [float(x) for x in module["updated_drive_geometry"]["input_shaft_envelope_y_bounds_mm"]]
    motor_local = [-220.0, sum(motor_bounds) / 2.0, 12.0]
    motor_global = to_portal(motor_local)
    portal_geometry = portal["geometry"]
    discrepancies = {
        "screw_axis_direction": {"shaft_detail": shaft_meta["screw_shafts"]["axis"], "portal_v2": portal_geometry["screw_axis_direction_portal"], "rigid_transform_status": "MAPPED_BY_RZ_PLUS_90_DEG"},
        "measurement_support_span_mm": {"value": float(portal_geometry["support_span_mm"]), "axis": "X"},
        "screw_axis_spacing_mm": {"value": float(portal_geometry["screw_axis_spacing_mm"]), "axis": "Y"},
        "axes_are_orthogonal": bool(portal_geometry["screw_and_support_axes_orthogonal"]),
        "screw_physical_length_mm": {"portal_v2": float(portal_geometry["screw_axis_length_mm"]), "shaft_detail_root_core": 620.0, "difference_mm": 0.0},
        "source_shaft_coordinate_system": shaft_meta["coordinate_system"],
        "portal_coordinate_system": "CAD concept X transverse, Y depth, Z vertical",
        "module_to_portal_transform": transform,
        "portal_test_carriage": {"centre_of_envelope_xyz_mm": [0.0, 0.0, 965.0], "mass_kg": None, "physical_cg_xyz_mm": None, "status": "PACKAGING_ENVELOPE_ONLY"},
    }
    return {
        "case": "tr24x5_local_cg_coordinate_audit_v1",
        "status": "LOCAL_CGS_ESTABLISHED_CANDIDATE_PORTAL_TRANSFORM_FOUND_ASSEMBLY_CG_OPEN",
        "units": {"mass": "kg", "coordinates": "mm"},
        "tested_lift_mechanism_mobile_group": lift,
        "screw_pair": screws,
        "cross_shaft": {"mass_kg_from_v3_516_5mm_bar": cross_mass, "cg_xyz_mm": cross_local, "cg_xyz_mm_portal_candidate": cross_global, "coordinate_frame": "SHAFT_BEARING_DETAIL_SCENE_GLOBAL_XYZ_MM", "portal_coordinate_frame": "PORTAL_GLOBAL_XYZ_MM_CANDIDATE_V2", "axis": "X", "evidence_status": "GEOMETRY_DERIVED_SOLID_CYLINDER_CG"},
        "motor_input_shaft_proxy": {"mass_kg_screen_v3": 0.36992253496019817, "cg_xyz_mm_proxy": motor_local, "cg_xyz_mm_portal_candidate": motor_global, "coordinate_frame": "SHAFT_BEARING_DETAIL_SCENE_GLOBAL_XYZ_MM", "portal_coordinate_frame": "PORTAL_GLOBAL_XYZ_MM_CANDIDATE_V2", "axis": "Y", "evidence_status": "150MM_D20_SCREEN_ENVELOPE_CENTROID_NOT_STEPPED_PART_CG", "source_reference": "simulation/experiments/mechanical-design/screen_tr24x5_bearing_load_screen_v3.py"},
        "portal_frame_component_cg_candidates": {"screw_pair_cg_xyz_mm": screw_global, "cross_shaft_cg_xyz_mm": cross_global, "motor_input_shaft_proxy_cg_xyz_mm": motor_global, "coordinate_frame": "PORTAL_GLOBAL_XYZ_MM_CANDIDATE_V2", "status": "TRANSFORMED_LOCAL_CENTROIDS_NOT_COMPLETE_ASSEMBLY_CG"},
        "portal_to_drive_geometry_reconciliation": discrepancies,
        "global_portal_cg": {"xyz_mm": None, "status": "NOT_ESTABLISHED", "reason": "La transformation géométrique candidate existe, mais les masses/CG des carters, engrenages, paliers, actionneur, chariot de réglage, instrumentation, platines, protections, câbles et outillage restent incomplets. La plaque du module déborde aussi de 15 mm par côté au-delà de l'enveloppe nominale du portique."},
        "decision": "USE_CANDIDATE_RIGID_TRANSFORM_FOR_PACKAGING_REVIEW; KEEP_COMPLETE_ASSEMBLY_CG_UNRESOLVED",
    }


def write(data: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/"tr24x5_local_cg_coordinate_audit_v1.json").write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    rows=[]
    for section,key in (("MECHANISM","tested_lift_mechanism_mobile_group"),("TRANSMISSION","screw_pair"),("TRANSMISSION","cross_shaft"),("TRANSMISSION","motor_input_shaft_proxy")):
        item=data[key]
        coord=item.get("cg_xyz_mm",item.get("cg_xyz_mm_at_lift_q0",item.get("cg_xyz_mm_proxy")))
        rows.append({"subsystem":section,"item_id":item["item_id"] if "item_id" in item else key.upper(),"mass_kg":item.get("pair_mass_kg",item.get("mass_kg",item.get("mass_kg_screen_v3"))),"cg_xyz_mm":coord,"coordinate_frame":item.get("coordinate_frame"),"evidence_status":item.get("evidence_status")})
    with (OUT/"tr24x5_local_cg_coordinate_audit_v1.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader()
        for row in rows:w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in row.items()})
    lift=data["tested_lift_mechanism_mobile_group"]; screw=data["screw_pair"]; rec=data["portal_to_drive_geometry_reconciliation"]
    md=["# TR24×5 — audit des CG locaux et des repères V1","",f"Statut : `{data['status']}`","","## CG local du mécanisme de levage testé","",f"Masse de groupe issue des inerties MJCF : **{lift['mass_kg']:.2f} kg**.",f"- Position au niveau de levée q=0 : `{[round(x,3) for x in lift['cg_xyz_mm_at_lift_q0']]}` mm.",f"- Position à q=40 mm : `{[round(x,3) for x in lift['cg_xyz_mm_at_lift_q40']]}` mm.","","Ce groupe comprend le corps `lift_carriage` (15 kg), six rouleaux (0,20 kg chacun) et deux suiveurs (0,45 kg chacun). C'est le sous-ensemble mobile du mécanisme simulé, pas le chariot horizontal de réglage excentré du banc.","","## CG local du couple de vis","",f"Masse d'enveloppe par vis : {screw['mass_per_screw_kg']:.6f} kg; paire : {screw['pair_mass_kg']:.6f} kg.",f"CG calculé dans le repère `SHAFT_BEARING_DETAIL_SCENE_GLOBAL_XYZ_MM` : `{[round(x,3) for x in screw['cg_xyz_mm']]}` mm.","","La coordonnée axiale est une moyenne pondérée des volumes du noyau Ø18,5 mm et de la partie filetée représentée par un cylindre Ø24 mm.","","## Intégration géométrique candidate dans le portique","",f"- Portée des appuis métrologiques : **{rec['measurement_support_span_mm']['value']:.0f} mm**, axe X.",f"- Entraxe des vis du module : **{rec['screw_axis_spacing_mm']['value']:.0f} mm**, axe Y.","- Les deux dimensions sont perpendiculaires et coexistent après une rotation de 90° autour de Z.",f"- Axe des vis transformé vers le portique : `{rec['screw_axis_direction']['portal_v2']}`; longueur 620 mm.","","Transformation candidate : rotation Z +90°, translation (-100, +220, +128) mm. Les CG locaux des vis, de l'arbre transversal et de l'arbre d'entrée ont des coordonnées candidates dans le repère du portique; elles ne constituent pas un CG global d'assemblage.","","## Éléments encore sans CG de banc","","Le chariot de réglage horizontal de la CAO du banc est une enveloppe de 170×190×64 mm, sans masse ni position de CG physique. Les CG des vis et de l'arbre sont transférés comme coordonnées candidates de packaging via la transformation nominale V2. La plaque du module déborde de 15 mm par côté en profondeur; le chemin d'effort détaillé entre les appuis des cellules et les cassettes n'est pas encore clos. Le CG global du portique assemblé reste inconnu.","","## Décision","",data["decision"],"","Générateur : `simulation/experiments/mechanical-design/audit_tr24x5_local_cg_and_coordinate_frames_v1.py`.","Résultats : `simulation/results/tr24x5_local_cg_coordinate_audit_v1/`.",""]
    (OUT/"tr24x5_local_cg_coordinate_audit_v1.md").write_text("\n".join(md),encoding="utf-8")

if __name__ == "__main__":
    result=build();write(result)
    print(json.dumps({"status":result["status"],"lift_group_mass_kg":result["tested_lift_mechanism_mobile_group"]["mass_kg"],"lift_cg_q0_mm":result["tested_lift_mechanism_mobile_group"]["cg_xyz_mm_at_lift_q0"],"lift_cg_q40_mm":result["tested_lift_mechanism_mobile_group"]["cg_xyz_mm_at_lift_q40"],"screw_pair_mass_kg":result["screw_pair"]["pair_mass_kg"],"screw_pair_cg_mm":result["screw_pair"]["cg_xyz_mm"],"portal_axis_spacing_mm":result["portal_to_drive_geometry_reconciliation"]["screw_axis_spacing_mm"]},indent=2,ensure_ascii=False))
