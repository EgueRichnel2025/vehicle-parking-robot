#!/usr/bin/env python3
"""Extract simultaneous four-foot reactions from the integrated portal V3 model.

Unlike the V1 payload-only extraction, this V3 uses the relocated longitudinal
rails (Y=+/-300 mm) and the frame-member self-weight already present in the
V3 space-frame cases. Results remain preliminary beam-model reactions.
"""
from __future__ import annotations
import csv, json, math
from pathlib import Path
from typing import Any
ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/"simulation/results/tr24x5_bench_self_weight_v3/tr24x5_bench_self_weight_v3.json"
OUT=ROOT/"simulation/results/tr24x5_support_reaction_envelope_v3"
FOOT_POSITIONS={
 "front_left":[-470.0,-300.0,5.0],
 "front_right":[470.0,-300.0,5.0],
 "rear_right":[470.0,300.0,5.0],
 "rear_left":[-470.0,300.0,5.0],
}
FORCE_KEYS=("Fx","Fy","Fz")
MOMENT_KEYS=("Mx","My","Mz")
def finite_vec(values, n):
 v=[float(x) for x in values]
 if len(v)!=n or not all(math.isfinite(x) for x in v):raise ValueError(f"invalid vector {values}")
 return v
def build()->dict[str,Any]:
 source=json.loads(SOURCE.read_text(encoding="utf-8"));cases=[]
 for raw in source["candidate_cases"]:
  supports={};sum_fz=0.0;sum_force=[0.0,0.0,0.0]
  for name,position in FOOT_POSITIONS.items():
   rec=raw["supports"][name]
   force=finite_vec(rec["combined_force_global_N"],3)
   moment=finite_vec(rec["combined_moment_global_Nm"],3)
   sum_fz+=force[2]
   for i in range(3):sum_force[i]+=force[i]
   supports[name]={
    "position_xyz_mm":position,
    "reaction_force_global_N":dict(zip(FORCE_KEYS,force)),
    "reaction_moment_global_Nm":dict(zip(MOMENT_KEYS,moment)),
    "force_resultant_N":math.sqrt(sum(x*x for x in force)),
    "moment_resultant_Nm":math.sqrt(sum(x*x for x in moment)),
   }
  expected=raw["payload_reference_N"]+raw["member_self_weight_N"]
  err=sum_fz-expected
  if abs(err)>1e-5:raise RuntimeError(f"vertical equilibrium fail {raw['case_id']}: {err}")
  cases.append({
   "case_id":raw["case_id"],"boundary_condition":raw["boundary_condition"],
   "load_line_eccentricity_x_mm":raw["load_line_eccentricity_x_mm"],
   "payload_reference_N":raw["payload_reference_N"],
   "frame_member_mass_kg":raw["member_total_mass_kg"],
   "frame_member_self_weight_N":raw["member_self_weight_N"],
   "total_applied_vertical_load_N":expected,
   "candidate_sections":{"crosshead":raw["crosshead_candidate"],"columns":raw["column_candidate"],"base":raw["base_candidate"]},
   "supports":supports,"sum_four_vertical_reactions_N":sum_fz,
   "vertical_equilibrium_error_N":err,"sum_four_force_components_N":sum_force,
   "global_force_residual_max_N":raw["global_force_residual_max_N"],
   "global_moment_residual_max_Nm":raw["global_moment_residual_max_Nm"],
  })
 if len(cases)!=162:raise RuntimeError(f"expected 162 cases, got {len(cases)}")
 extrema={}
 for boundary in ("pinned","fixed"):
  extrema[boundary]={}
  for foot in FOOT_POSITIONS:
   subset=[c for c in cases if c["boundary_condition"]==boundary]
   extrema[boundary][foot]={}
   for key in (*FORCE_KEYS,*MOMENT_KEYS):
    metric="reaction_force_global_N" if key in FORCE_KEYS else "reaction_moment_global_Nm"
    vals=[(c["supports"][foot][metric][key],c) for c in subset]
    lo,hi=min(vals,key=lambda x:x[0]),max(vals,key=lambda x:x[0])
    extrema[boundary][foot][key]={"minimum":{"value":lo[0],"case_id":lo[1]["case_id"]},"maximum":{"value":hi[0],"case_id":hi[1]["case_id"]}}
   peak=max(((c["supports"][foot]["force_resultant_N"],c) for c in subset),key=lambda x:x[0])
   mpeak=max(((c["supports"][foot]["moment_resultant_Nm"],c) for c in subset),key=lambda x:x[0])
   extrema[boundary][foot]["force_resultant_maximum"]={"value":peak[0],"case_id":peak[1]["case_id"]}
   extrema[boundary][foot]["moment_resultant_maximum"]={"value":mpeak[0],"case_id":mpeak[1]["case_id"]}
 all_fz=[c["supports"][foot]["reaction_force_global_N"]["Fz"] for c in cases for foot in FOOT_POSITIONS]
 all_force=[c["supports"][foot]["force_resultant_N"] for c in cases for foot in FOOT_POSITIONS]
 return {
  "case":"tr24x5_support_reaction_envelope_v3",
  "status":"INTEGRATED_PORTAL_V3_SIMULTANEOUS_REACTIONS_WITH_MEMBER_SELF_WEIGHT_NO_ANCHOR_RELEASE",
  "model_source":str(SOURCE.relative_to(ROOT)),
  "geometry":{"portal_longitudinal_rail_centres_y_mm":[-300.0,300.0],"crossmember_physical_span_y_mm":650.0,"support_positions_xyz_mm":FOOT_POSITIONS},
  "load_basis":{"payload_reference_N":7063.2,"payload_interpretation":"historical 720kg reference; not an approved rated load or test load","frame_self_weight_included":True,"steel_density_kg_m3":7850.0,"gravity_m_s2":9.80665},
  "case_count":len(cases),"section_combinations":27,"boundary_conditions":{"pinned":81,"fixed":81},
  "support_state_rows":len(cases)*4,
  "equilibrium":{"maximum_absolute_vertical_error_N":max(abs(c["vertical_equilibrium_error_N"]) for c in cases),"all_vertical_equilibria_pass":True,"maximum_global_force_residual_N":max(c["global_force_residual_max_N"] for c in cases),"maximum_global_moment_residual_Nm":max(c["global_moment_residual_max_Nm"] for c in cases)},
  "summary":{"vertical_reaction_range_N":{"minimum":min(all_fz),"maximum":max(all_fz)},"foot_force_resultant_range_N":{"minimum":min(all_force),"maximum":max(all_force)},"extrema_by_boundary_and_foot":extrema},
  "cases":cases,
  "limitations":["Seuls les membres RHS/SHS idéalisés du portique ont leur poids propre inclus; le module, l'entraînement, l'actionneur, le chariot de réglage, les cellules, plaques de base, soudures, boulons, ancrages, éprouvette et câbles sont exclus.","La charge appliquée reste la référence historique de 7063,2 N; ce n'est ni une charge d'essai approuvée ni une charge de service admissible.","Les quatre réactions sont des sorties simultanées du modèle poutres; ne pas recombiner les extrema indépendants des composantes en un cas fictif.","Les conditions pinned/fixed sont idéalisées. Le contact de plaque, les groupes d'ancrages, le béton, la raideur des assemblages, le flambement local et la conception des liaisons ne sont pas étudiés.","La plaque du module V3 déborde de 15 mm au-delà de l'empreinte nominale du bâti de chaque côté; l'ajustage physique et le chemin d'effort restent à revoir. L'enveloppe du réducteur central pénètre aussi de 4 mm dans la plaque.","Aucune capacité structurelle, libération de fabrication, conception d'ancrage ou autorisation de mise en charge n'est délivrée."] ,
  "decision":"USE_AS_PRELIMINARY_V3_FOUR_FOOT_REACTION_REFERENCE_ONLY; NO_STRUCTURAL_OR_TEST_RELEASE",
 }
def write(d):
 OUT.mkdir(parents=True,exist_ok=True)
 (OUT/"tr24x5_support_reaction_envelope_v3.json").write_text(json.dumps(d,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
 rows=[]
 for case in d["cases"]:
  for foot,rec in case["supports"].items():
   row={"case_id":case["case_id"],"boundary_condition":case["boundary_condition"],"eccentricity_x_mm":case["load_line_eccentricity_x_mm"],"foot":foot,"frame_member_mass_kg":case["frame_member_mass_kg"],"payload_reference_N":case["payload_reference_N"],"frame_member_self_weight_N":case["frame_member_self_weight_N"],"total_applied_vertical_load_N":case["total_applied_vertical_load_N"],"x_mm":rec["position_xyz_mm"][0],"y_mm":rec["position_xyz_mm"][1],"z_mm":rec["position_xyz_mm"][2],"force_resultant_N":rec["force_resultant_N"],"moment_resultant_Nm":rec["moment_resultant_Nm"]}
   row.update(rec["reaction_force_global_N"]);row.update(rec["reaction_moment_global_Nm"]);rows.append(row)
 with (OUT/"tr24x5_support_reaction_envelope_v3.csv").open("w",newline="",encoding="utf-8") as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 s=d["summary"]["vertical_reaction_range_N"]
 lines=["# TR24×5 — réactions simultanées aux quatre pieds V3","",f"Statut : `{d['status']}`","", "## Modèle","", "162 cas : 27 combinaisons de sections × deux conditions d'appui × trois excentricités. La nouvelle implantation V3 place les longerons à Y=±300 mm et porte la plaque du module sur quatre pieds transformés. Le poids propre des seuls membres du portique est inclus.","",f"Positions des pieds : `{d['geometry']['support_positions_xyz_mm']}` mm.",f"Réactions verticales : {s['minimum']:.1f} à {s['maximum']:.1f} N.",f"Équilibre vertical maximal : {d['equilibrium']['maximum_absolute_vertical_error_N']:.3e} N.",f"Résidu force global maximal : {d['equilibrium']['maximum_global_force_residual_N']:.3e} N.",f"Résidu moment global maximal : {d['equilibrium']['maximum_global_moment_residual_Nm']:.3e} N·m.","", "## Extrêmes par pied et par condition","", "Les vecteurs de réaction complets restent disponibles dans le JSON/CSV avec leurs identifiants de cas; ne pas recombiner les extrêmes composante par composante.","", "## Limites","",* [f"- {x}" for x in d['limitations']],"", "Générateur : `simulation/experiments/mechanical-design/extract_tr24x5_support_reaction_envelope_v3.py`.","Résultats : `simulation/results/tr24x5_support_reaction_envelope_v3/`.",""]
 (OUT/"tr24x5_support_reaction_envelope_v3.md").write_text("\n".join(lines),encoding="utf-8")
if __name__=="__main__":
 d=build();write(d);print(json.dumps({"status":d["status"],"case_count":d["case_count"],"support_state_rows":d["support_state_rows"],"vertical_reaction_range_N":d["summary"]["vertical_reaction_range_N"],"equilibrium":d["equilibrium"]},indent=2))
