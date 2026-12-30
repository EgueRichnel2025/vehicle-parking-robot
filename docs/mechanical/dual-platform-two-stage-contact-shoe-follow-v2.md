<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Suivi des patins V6 par le deuxième étage télescopique — V2

**Date :** 29 décembre 2026  
**Statut de l'étude :** `TWO_STAGE_CONTACT_SHOE_FOLLOW_KINEMATIC_STUDY_ONLY`  
**Décision :** `NOT_RELEASED`.

## 1. Défaut traité

Dans la scène d'intégration à deux étages précédente, le support distal était enfant du `TELESCOPE_STAGE2_INNER`, mais les quatre pièces de chaque ensemble de contact pneu V6 (caoutchouc, backing, tige de levage et siège sphérique) restaient enfants directs du rotor de lacet. Le déplacement axial du deuxième étage ne faisait donc pas suivre les patins : la géométrie de contact restait au datum de roue lorsque le support distal se rétractait.

## 2. Correction cinématique candidate

La variante V2 rattache les 32 maillages V6 aux huit objets `TELESCOPE_STAGE2_INNER` correspondants, quatre maillages par module. Leur transformation locale est décalée de **286 mm** vers la position repliée. Le cycle impose les positions suivantes dans le repère du rotor :

| Image | Stage 1 | Stage 2 | Patins V6 |
|---:|---:|---:|---|
| 1 | 0 mm | 0 mm | Reculés de 286 mm |
| 61 | 96 mm | 0 mm | Reculés de 286 mm |
| 121 | 96 mm | 286 mm | Datum de roue restauré |
| 181 | 96 mm | 0 mm | Reculés de 286 mm |
| 241 | 0 mm | 0 mm | Reculés de 286 mm |

Le placement des objets est recalculé depuis leur matrice monde et le datum du rotor au moment du reparentage. Le rapport du générateur conserve la matrice locale d'origine de chaque maillage afin que l'audit puisse vérifier le retour au datum de roue à l'image 121.

## 3. Vérification

L'audit `cad/vehicle/tools/audit_two_stage_contact_shoe_follow_v1.py` ouvre la scène sans l'enregistrer et contrôle :

- 8 modules et 32 maillages de contact ;
- le parent direct Stage 2 correspondant pour chacun des maillages ;
- les cinq images de la loi séquentielle ;
- la transformation de chaque maillage dans le repère de son rotor, avec tolérance numérique de 1 µm ;
- la restauration de la matrice locale V6 d'origine à l'image 121.

Le contrôle est une vérification de transformation et de parentage CAO. Il ne prouve ni la liaison mécanique réelle entre patin et étage, ni un chemin de charge.

## 4. Limites et autorisations

Les patins sont toujours construits à partir des pneus idéalisés de la scène V6. La pression de contact, la déformation du pneu, le frottement, les efforts latéraux, les retenues, les paliers, l'anti-rotation, l'actionneur et la tenue sous charge ne sont pas validés. Cette étude de parentage ne réalise pas non plus un audit de collision sous caisse ni un contrôle complet de collisions internes entre pièces mobiles.

Aucune approbation structurelle, FEA, opération en mouvement chargé, levage de véhicule ou fabrication n'est accordée.

## 5. Recalcul d'enveloppe avec les patins mobiles

Le contrôle V3 `cad/vehicle/tools/audit_dual_platform_underbody_contact_follow_sweep_v3.py` a été exécuté sur cette nouvelle hiérarchie. Il couvre 516 maillages, 25 composants proxy, 12 900 paires uniques, les 2 400 intervalles articulés et 11 520 000 évaluations d'intervalles/paires. Les 32 maillages V6 sont identifiés comme enfants directs de leur stage 2 correspondant ; aucun parentage incohérent n'est relevé.

Les 69 intervalles tubulaires AABB non positifs et les 9 684 intervalles positifs proches ont tous été raffinés. Le total est de 9 790 raffinements BVH, dont 37 adaptatifs ; aucun intervalle non positif ne reste non résolu. La borne inférieure minimale est **0,036580 mm**, entre `TELESCOPE_STAGE1_OUTER | Front | sx-1 sy+1` et le proxy `front_right_lower_arm_outer`, pendant `[166,2 ; 166,3]`. Elle est inférieure à 0,1 mm et ne constitue absolument pas un jeu mécanique acceptable. La correction de suivi des patins ne change donc pas l'alerte mécanique la plus sévère.

Les contrôles V3 passent tous, mais ils restent des bornes conservatrices sur les géométries proxy. Les intervalles positifs tube au-dessus de 1 mm, les obstacles non tubulaires et l'insertion rigide restent au niveau AABB ; il ne s'agit pas d'un calcul complet de volume balayé exact. La décision demeure `NOT_RELEASED`.

## 6. Reproductibilité

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.py
blender -b -t 2 --python cad/vehicle/tools/audit_two_stage_contact_shoe_follow_v1.py
blender -b -t 2 --python cad/vehicle/tools/audit_dual_platform_underbody_contact_follow_sweep_v3.py -- --near-zero-refinement-threshold-mm 1.0
python -m pytest -q tests/test_two_stage_contact_shoe_follow_audit_v1.py tests/test_dual_platform_underbody_contact_follow_sweep_v3.py
```

Sorties :
- Scène : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.blend`
- Rapport du générateur : `cad/reports/robot/compact_v2_mecanum_arm_two_stage_contact_follow_study_v2.json`
- Rapport de vérification : `cad/reports/robot/two_stage_contact_shoe_follow_audit_v1.json`
- Rapport de dégagement V3 : `cad/reports/vehicle/dual_platform_underbody_contact_follow_sweep_v3.json`
- Audit de dégagement V3 : `cad/vehicle/tools/audit_dual_platform_underbody_contact_follow_sweep_v3.py`
- Tests : `tests/test_two_stage_contact_shoe_follow_audit_v1.py`, `tests/test_dual_platform_underbody_contact_follow_sweep_v3.py`
