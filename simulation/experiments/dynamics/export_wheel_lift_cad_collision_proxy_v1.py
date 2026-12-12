#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Export the raised CAD module as an auditable MuJoCo collision proxy."""
from __future__ import annotations
import importlib.util
import json
import math
from pathlib import Path
import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
CAD_BUILDER = ROOT / "cad/robot/builders/build_tire_lift_mechanism_v1.py"
MODEL_DIR = ROOT / "simulation/models"
ASSET_DIR = MODEL_DIR / "assets/wheel_lift_cad_collision_proxy_v1"
RESULT_DIR = ROOT / "simulation/results"
DOC_DIR = ROOT / "docs/mechanical"
XML_PATH = MODEL_DIR / "wheel_lift_cad_collision_proxy_v1.xml"
SUMMARY_PATH = RESULT_DIR / "wheel_lift_cad_collision_proxy_summary_v1.json"
DOC_PATH = DOC_DIR / "wheel-lift-cad-collision-proxy-v1.md"
for directory in (ASSET_DIR, RESULT_DIR, DOC_DIR):
    directory.mkdir(parents=True, exist_ok=True)

spec = importlib.util.spec_from_file_location("wheel_lift_cad_builder", CAD_BUILDER)
if spec is None or spec.loader is None:
    raise RuntimeError(f"Cannot load CAD builder: {CAD_BUILDER}")
cad = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cad)

parts = []
original_add_box = cad.add_box
original_add_cylinder = cad.add_cylinder
original_add_wedge = cad.add_wedge

def capture_box(renderer, name, center, size, color, opacity=1.0, metallic=0.0):
    parts.append({"kind":"box","name":name,
                  "center_mm":[float(v) for v in center],
                  "size_mm":[float(v) for v in size]})
    return original_add_box(renderer,name,center,size,color,opacity,metallic)

def capture_cylinder(renderer,name,center,radius,length,axis,color,opacity=1.0,metallic=0.0):
    parts.append({"kind":"cylinder","name":name,
                  "center_mm":[float(v) for v in center],
                  "radius_mm":float(radius),"length_mm":float(length),"axis":str(axis)})
    return original_add_cylinder(renderer,name,center,radius,length,axis,color,opacity,metallic)

def capture_wedge(renderer,name,x_center,inner_y,outer_y,z0,rise,width,side,color,opacity=1.0):
    parts.append({"kind":"wedge","name":name,
                  "x_center_mm":float(x_center),"inner_y_mm":float(inner_y),
                  "outer_y_mm":float(outer_y),"z0_mm":float(z0),
                  "rise_mm":float(rise),"width_mm":float(width),"side":int(side)})
    return original_add_wedge(renderer,name,x_center,inner_y,outer_y,z0,rise,width,side,color,opacity)

cad.add_box = capture_box
cad.add_cylinder = capture_cylinder
cad.add_wedge = capture_wedge
cad.add_tire = lambda *args, **kwargs: None
window, renderer = cad.add_module_scene("raised", show_tire=False, inspection=True)
window.Finalize()
if len(parts) != 108:
    raise AssertionError(f"Expected 108 CAD primitives, captured {len(parts)}")

def fmt(value):
    return f"{value:.9f}".rstrip("0").rstrip(".") or "0"

def safe_name(value):
    return "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in value)

def wedge_mesh(part):
    xc, yi, yo = part["x_center_mm"], part["inner_y_mm"], part["outer_y_mm"]
    z0, rise, half_width = part["z0_mm"], part["rise_mm"], part["width_mm"]/2
    origin = [xc, (yi+yo)/2, z0+rise/2]
    vertices = [
        (xc-half_width,yi,z0),(xc-half_width,yo,z0),(xc-half_width,yo,z0+rise),
        (xc+half_width,yi,z0),(xc+half_width,yo,z0),(xc+half_width,yo,z0+rise),
    ]
    faces = [(1,2,3),(4,6,5),(1,4,5,2),(2,5,6,3),(1,3,6,4)]
    path = ASSET_DIR / f"{safe_name(part['name'])}.obj"
    lines = ["# Wedge collision mesh; coordinates in millimetres"]
    lines += ["v "+" ".join(fmt(v[i]-origin[i]) for i in range(3)) for v in vertices]
    lines += ["f "+" ".join(map(str,face)) for face in faces]
    path.write_text("\n".join(lines)+"\n",encoding="utf-8")
    return path, [v/1000 for v in origin]

mesh_assets, geoms = [], []
bounds = [[math.inf,-math.inf] for _ in range(3)]
def update_bounds(center, half):
    for i in range(3):
        bounds[i][0] = min(bounds[i][0],center[i]-half[i])
        bounds[i][1] = max(bounds[i][1],center[i]+half[i])

for part in parts:
    name = safe_name(part["name"])
    if part["kind"] == "box":
        center = [v/1000 for v in part["center_mm"]]
        half = [v/2000 for v in part["size_mm"]]
        update_bounds(center,half)
        geoms.append(
            f'<geom name="{name}" type="box" pos="{" ".join(map(fmt,center))}" '
            f'size="{" ".join(map(fmt,half))}" rgba="0.38 0.48 0.57 1" '
            'friction="1.2 0.01 0.001" condim="4"/>'
        )
    elif part["kind"] == "cylinder":
        center = [v/1000 for v in part["center_mm"]]
        radius, half_length = part["radius_mm"]/1000, part["length_mm"]/2000
        axis = part["axis"]
        if axis == "x":
            quat, half = ' quat="0.707106781 0 0.707106781 0"', [half_length,radius,radius]
        elif axis == "y":
            quat, half = ' quat="0.707106781 0.707106781 0 0"', [radius,half_length,radius]
        elif axis == "z":
            quat, half = "", [radius,radius,half_length]
        else:
            raise ValueError(f"Unsupported cylinder axis: {part}")
        update_bounds(center,half)
        geoms.append(
            f'<geom name="{name}" type="cylinder" pos="{" ".join(map(fmt,center))}" '
            f'size="{fmt(radius)} {fmt(half_length)}"{quat} rgba="0.48 0.53 0.58 1" '
            'friction="1.2 0.01 0.001" condim="4"/>'
        )
    elif part["kind"] == "wedge":
        mesh_path, origin = wedge_mesh(part)
        mesh_name = f"mesh_{name}"
        mesh_assets.append(
            f'<mesh name="{mesh_name}" file="{mesh_path.name}" scale="0.001 0.001 0.001"/>'
        )
        center_mm = [part["x_center_mm"],
                     (part["inner_y_mm"]+part["outer_y_mm"])/2,
                     part["z0_mm"]+part["rise_mm"]/2]
        half_mm = [part["width_mm"]/2,
                   abs(part["outer_y_mm"]-part["inner_y_mm"])/2,
                   part["rise_mm"]/2]
        update_bounds([v/1000 for v in center_mm],[v/1000 for v in half_mm])
        geoms.append(
            f'<geom name="{name}" type="mesh" mesh="{mesh_name}" '
            f'pos="{" ".join(map(fmt,origin))}" rgba="0.80 0.34 0.18 1" '
            'friction="0.12 0.005 0.0001" condim="4"/>'
        )
    else:
        raise ValueError(f"Unknown primitive: {part}")

tire_y = cad.FRONT_TRACK_MM/2000
tire_z = (cad.TYRE_CENTRE_Z+cad.LIFT_STROKE_MM)/1000
tire_radius = cad.TYRE_RADIUS_MM/1000
tire_half_width = cad.TYRE_WIDTH_MM/2000
xml = f'''<mujoco model="wheel_lift_cad_collision_proxy_v1">
  <compiler angle="radian" autolimits="true" meshdir="assets/wheel_lift_cad_collision_proxy_v1"/>
  <option timestep="0.001" gravity="0 0 -9.81" integrator="implicitfast"/>
  <visual><global offwidth="1100" offheight="800"/></visual>
  <asset>{' '.join(mesh_assets)}</asset>
  <worldbody>
    <light pos="1 -2 3" dir="-0.2 0.3 -1" diffuse="0.8 0.8 0.8"/>
    <geom name="ground" type="plane" size="3 3 0.1" friction="1.2 0.01 0.001" condim="4" rgba="0.82 0.85 0.88 1"/>
    <body name="cad_wheel_lift_module">{' '.join(geoms)}</body>
    <body name="reference_tire" pos="0 {fmt(tire_y)} {fmt(tire_z)}">
      <geom name="reference_tire_geom" type="cylinder" size="{fmt(tire_radius)} {fmt(tire_half_width)}"
            quat="0.707106781 -0.707106781 0 0" rgba="0.06 0.08 0.10 1"
            friction="1.2 0.01 0.001" condim="4"/>
    </body>
  </worldbody>
</mujoco>
'''
XML_PATH.write_text(xml,encoding="utf-8")
model = mujoco.MjModel.from_xml_path(str(XML_PATH))
data = mujoco.MjData(model)
mujoco.mj_forward(model,data)

def geom_id(name):
    idx = mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_GEOM,safe_name(name))
    if idx < 0:
        raise KeyError(f"Missing MuJoCo geom: {name}")
    return idx

def distance(name_a,name_b):
    return float(mujoco.mj_geomDistance(model,data,geom_id(name_a),geom_id(name_b),2.0,np.zeros(6)))

roller_names = sorted(p["name"] for p in parts if p["name"].startswith("tread_support_roller_"))
roller_contacts = [
    {"roller":n,"distance_mm":distance(n,"reference_tire_geom")*1000} for n in roller_names
]
wedge_pad_contacts = []
for arm in (0,1):
    for dx in (-40,40):
        pad_name=f"wedge_follower_pad_1_{arm}_{dx}"
        wedge_pad_contacts.append({
            "wedge":f"lift_wedge_1_{arm}",
            "follower_pad":pad_name,
            "distance_mm":distance(f"lift_wedge_1_{arm}",pad_name)*1000,
        })
roller_set = set(roller_names)
tire_interferences, near_tire = [], []
for part in parts:
    name = part["name"]
    if name in roller_set:
        continue
    d_mm = distance(name,"reference_tire_geom")*1000
    if d_mm < -0.01:
        tire_interferences.append({"part":name,"penetration_mm":-d_mm})
    elif d_mm < 5:
        near_tire.append({"part":name,"distance_mm":d_mm})

roller_tol, wedge_tol = 0.10, 0.50
checks = {
    "captured_108_CAD_primitives":len(parts)==108,
    "MuJoCo_model_compiles":model.ngeom==len(parts)+2,
    "six_tire_roller_pairs_within_0_10mm":len(roller_contacts)==6 and all(abs(v["distance_mm"])<=roller_tol for v in roller_contacts),
    "four_wedge_follower_pad_pairs_within_0_50mm":len(wedge_pad_contacts)==4 and all(abs(v["distance_mm"])<=wedge_tol for v in wedge_pad_contacts),
    "no_unexpected_tire_penetration_over_0_01mm":len(tire_interferences)==0,
}
all_pass = all(checks.values())
summary = {
    "model":"wheel_lift_cad_collision_proxy_v1",
    "cad_state":"raised",
    "source":"cad/robot/builders/build_tire_lift_mechanism_v1.py::add_module_scene",
    "unit_conversion":"CAD mm to MuJoCo m: factor 0.001",
    "captured_geometry":{
        "total_primitives":len(parts),
        "boxes":sum(p["kind"]=="box" for p in parts),
        "cylinders":sum(p["kind"]=="cylinder" for p in parts),
        "wedge_meshes":sum(p["kind"]=="wedge" for p in parts),
        "mujoco_geoms_including_ground_and_tire":model.ngeom,
    },
    "reference_tire":{"center_m":[0.0,tire_y,tire_z],"radius_m":tire_radius,"width_m":2*tire_half_width},
    "cad_bounds_m":{"x":bounds[0],"y":bounds[1],"z":bounds[2]},
    "intended_contacts":{"tire_to_rollers":roller_contacts,"wedge_to_follower_pads":wedge_pad_contacts},
    "tire_interferences_over_0_01mm":tire_interferences,
    "other_parts_within_5mm_of_tire":near_tire,
    "tolerances_mm":{"tire_roller_abs_distance":roller_tol,"wedge_follower_pad_abs_distance":wedge_tol,"unexpected_tire_penetration":0.01},
    "checks":checks,
    "all_checks_passed":all_pass,
    "integration_readiness":{
        "collision_proxy_exported":True,
        "dynamic_integration_with_tr24x5_v3":False,
        "reason":"CAD wedges are at x=+/-220 mm and translate along Y; V3 wedges are at y=+/-140 mm and translate along X. CAD wheel centre is 796.5 mm from chassis origin; V3 places the tyre at the chassis origin.",
        "next_step":"Create a CAD-aligned dynamic model with two wedge sliders along Y, the two arm-end carriages, common transverse synchronizing shaft, and wheel centre at the CAD track offset."
    },
    "limitations":[
        "Static collision proxy only; no time integration.",
        "No masses, inertias, joints, actuators, bearings, or detailed physical thread contact.",
        "Raised CAD configuration only.",
        "Gearbox housings remain conceptual envelope geometry.",
        "No structural stress, fatigue, deformation, or manufacturing tolerance validation.",
        "CAD dimensions and vehicle track remain provisional assumptions."
    ],
    "files":{
        "script":str(Path(__file__).relative_to(ROOT)),
        "mjcf":str(XML_PATH.relative_to(ROOT)),
        "mesh_assets_dir":str(ASSET_DIR.relative_to(ROOT)),
        "summary":str(SUMMARY_PATH.relative_to(ROOT)),
        "documentation":str(DOC_PATH.relative_to(ROOT)),
    }
}
SUMMARY_PATH.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")

doc = f"""# Collision proxy CAO du module de levage — V1

Date : 2026-12-10

## Objet

Exporter la géométrie levée du module depuis le générateur CAO. Le générateur
reste la source des dimensions. Les unités CAO (mm) sont converties en mètres
avec le facteur 0,001.

## Géométrie exportée

- {len(parts)} primitives : {summary['captured_geometry']['boxes']} boîtes,
  {summary['captured_geometry']['cylinders']} cylindres et
  {summary['captured_geometry']['wedge_meshes']} cales maillées.
- Modèle MuJoCo compilé : {model.ngeom} géométries, sol et pneu compris.
- Centre du pneu : Y={tire_y*1000:.1f} mm, Z={tire_z*1000:.2f} mm ;
  rayon={tire_radius*1000:.2f} mm ; largeur={2*tire_half_width*1000:.1f} mm.

Les pièces sont conservées comme géométries distinctes. Les cales sont des
prismes triangulaires maillés et non des boîtes englobantes.

## Contrôles de distance

Distances calculées par mj_geomDistance en configuration statique :

- Six contacts pneu–galets, tolérance ±{roller_tol:.2f} mm :
  {checks['six_tire_roller_pairs_within_0_10mm']}.
- Quatre contacts cale–rail de chariot, tolérance ±{wedge_tol:.2f} mm :
  {checks['four_wedge_follower_pad_pairs_within_0_50mm']}.
- Interférences imprévues avec le pneu supérieures à 0,01 mm :
  {len(tire_interferences)}.

Résultat global : **{'PASS' if all_pass else 'À INVESTIGUER'}**.

### Pneu–galets
{chr(10).join(f"- {v['roller']} : {v['distance_mm']:.6f} mm" for v in roller_contacts)}

### Cales–rails
{chr(10).join(f"- {v['wedge']} / {v['follower_pad']} : {v['distance_mm']:.6f} mm" for v in wedge_pad_contacts)}

"""
if tire_interferences:
    doc += "### Interférences pneu–CAO\n"
    doc += "\n".join(f"- {v['part']} : {v['penetration_mm']:.6f} mm" for v in tire_interferences)+"\n"

doc += """## Écart de repère avec le modèle physique V3

La CAO et le V3 ne peuvent pas encore être fusionnés directement :

- CAO : deux cales à X=±220 mm, translation le long de Y.
- V3 : deux cales à Y=±140 mm, translation le long de X.
- CAO : centre de roue à Y=796,5 mm depuis l'origine du châssis.
- V3 : centre du pneu et origine du châssis au même point.

Le V3 a validé un principe physique simplifié, pas encore la cinématique dans
le repère de l'assemblage CAO. Il faut réaligner le modèle dynamique avant de
revendiquer une validation complète.

## Limites

Proxy géométrique statique uniquement : pas de masses/inerties, articulations,
actionneurs, frottement de filetage détaillé, déformation du pneu ou validation
des contraintes mécaniques. Les boîtiers d'engrenages restent conceptuels.
Les cotes CAO et la voie du véhicule restent des hypothèses.

## Fichiers

- simulation/experiments/dynamics/export_wheel_lift_cad_collision_proxy_v1.py
- simulation/models/wheel_lift_cad_collision_proxy_v1.xml
- simulation/models/assets/wheel_lift_cad_collision_proxy_v1/
- simulation/results/wheel_lift_cad_collision_proxy_summary_v1.json
"""
DOC_PATH.write_text(doc,encoding="utf-8")

print(json.dumps({
    "all_checks_passed":all_pass,
    "model_ngeom":model.ngeom,
    "captured_geometry":summary["captured_geometry"],
    "roller_contacts_mm":[round(v["distance_mm"],6) for v in roller_contacts],
    "wedge_follower_pad_contacts_mm":[round(v["distance_mm"],6) for v in wedge_pad_contacts],
    "tire_interferences":tire_interferences,
    "checks":checks,
    "files":summary["files"],
},indent=2,ensure_ascii=False))
if not all_pass:
    raise SystemExit(2)
