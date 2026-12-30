<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Dépistage des intersections entre modules mobiles — Compact V2, V1

**Date :** 30 décembre 2026  
**Variante :** `compact_v2_mecanum_arm_two_stage_contact_follow_study_v2`  
**Décision :** `NOT_RELEASED` — des intersections de surfaces entre modules distincts sont détectées.

## 1. Question contrôlée

Les audits précédents vérifiaient le suivi cinématique des 32 maillages de patins V6 et leur enveloppe par rapport aux proxies du soubassement. Ils ne vérifiaient pas les intersections entre les huit modules mobiles eux-mêmes. Ce dépistage V1 traite ce manque, sans prétendre couvrir toutes les interfaces mécaniques du robot.

## 2. Périmètre et méthode

Le script `cad/vehicle/tools/audit_compact_v2_intermodule_self_collision_v1.py` identifie les maillages descendants des huit `YAW_ROTOR_ROOT` et des huit `PIVOT_LIFT_MONOLITHIC_CARRIAGE_YOKE` correspondants : 120 maillages côté rotor, 48 côté chariot, soit 168 maillages et 21 par module.

Pour chacune des 241 images entières du cycle (1 à 241), il énumère les 12 348 paires appartenant à deux modules différents. Les boîtes englobantes AABB sont utilisées comme filtre large ; chaque paire dont les AABB se chevauchent reçoit ensuite une recherche d'intersection de surfaces triangulaires par BVH Blender en coordonnées monde. Les objets ne sont pas déplacés ni enregistrés dans la scène source.

## 3. Résultat du dépistage

| Indicateur | Résultat |
|---|---:|
| Modules mobiles | 8 |
| Maillages examinés | 168 |
| Paires inter-modules par image | 12 348 |
| Images entières échantillonnées | 241 |
| Événements de candidats AABB | 10 012 |
| Tests de surfaces BVH | 10 012 |
| Paires uniques avec intersection de surfaces détectée | **190** |
| Occurrences paire-image avec intersection | **6 462** |
| Images comportant au moins une intersection | 119 |

Des intersections sont déjà présentes à l'image **1**, lorsque les mécanismes sont repliés. Elles ne peuvent donc pas toutes être attribuées au seul mouvement de déploiement. Les résultats incluent des recouvrements entre pièces de bras/télescope de modules voisins ainsi que des recouvrements entre maillages de contact de modules différents. Les paires détaillées et leurs images sont archivées dans `cad/reports/robot/compact_v2_intermodule_self_collision_v1.json`.

Ces résultats sont des candidats d'interférence géométrique de surfaces et doivent être traités comme bloquants pour la variante CAO. Il faut d'abord vérifier les correspondances module/roue, les repères et les positions de repli avant d'apporter une correction dimensionnelle ou cinématique. Aucune géométrie n'a été déplacée automatiquement dans ce chantier.

## 4. Limites

- Seules les images entières 1 à 241 sont échantillonnées. Les intersections entre deux images ne sont pas exclues ; aucun volume balayé continu n'est démontré.
- Les 168 maillages descendants des groupes rotor/chariot sont inclus. Les éléments du châssis, de la transmission, des roues Mecanum, des rails, du soubassement et de l'environnement sont exclus.
- Les paires appartenant au même module sont exclues. Les jeux télescopiques, paliers, assemblages boulonnés et contacts internes demandent un dépistage distinct qui doit distinguer les interfaces prévues des collisions.
- Le BVH détecte les intersections de surfaces triangulaires. La containment volumique sans croisement de surfaces et les jeux minimaux/tolérances ne sont pas qualifiés.
- Les géométries sont des candidats CAO et non un relevé OEM ou une validation physique. Les charges, déformations, tolérances de fabrication et retenues ne sont pas modélisées.

L'audit ne vaut donc ni validation structurelle, ni autorisation de mouvement chargé, de levage ou de fabrication. Le statut reste `NOT_RELEASED`.

## 5. Reproductibilité

```bash
blender -b -t 2 --python cad/vehicle/tools/audit_compact_v2_intermodule_self_collision_v1.py
python -m pytest -q tests/test_compact_v2_intermodule_self_collision_v1.py
```
