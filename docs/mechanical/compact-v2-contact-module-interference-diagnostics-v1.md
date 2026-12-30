<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Diagnostic des correspondances patins/modules et des interférences — Compact V2, V1

**Date :** 30 décembre 2026  
**Variante :** `compact_v2_mecanum_arm_two_stage_contact_follow_study_v2`  
**Décision :** `NOT_RELEASED` — les interférences de surfaces entre modules mobiles restent présentes.

## 1. Objectif

Après la détection de 190 paires d'intersection par l'audit BVH inter-modules V1, il fallait distinguer une erreur générale de correspondance roue/patin d'un problème d'implantation ou de trajectoire des bras sur une plateforme. Ce diagnostic réconcilie les huit modules du générateur, les huit définitions de patins V6 et l'audit indépendant du suivi par Stage 2, puis classe les 190 paires BVH déjà archivées. Il ne recalcule pas la CAO et ne la modifie pas.

## 2. Réconciliation des correspondances

Les huit modules sont tous associés à un patin V6 distinct :

- le côté de roue est déterminé par `sy` (`sy-1` : gauche ; `sy+1` : droite) ;
- le signe du patin V6 longitudinal est l'opposé de `sx` (`shoe_sx = -sx`) ;
- chacun des quatre maillages de contact (caoutchouc, backing, tige et siège sphérique) est rattaché au Stage 2 correspondant.

Résultat : **8 modules, 8 patins V6 uniques, 32 maillages**, aucune erreur de correspondance détectée. Cela ne prouve pas que les dimensions ou positions de stockage sont bonnes ; seulement que les identifiants et la hiérarchie concordent entre les rapports de génération et d'audit.

## 3. Localisation des intersections

| Relation entre modules | Paires d'objets avec intersection | Occurrences paire-image |
|---|---:|---:|
| Même plateforme, même côté de roue, deux stations longitudinales différentes | **160** | 4 133 |
| Même plateforme, même station longitudinale, côtés de roue opposés | **30** | 2 329 |
| Modules avant/arrière | **0** | **0** |
| Total | **190** | **6 462** |

Répartition par plateforme : 94 paires côté Front et 96 côté Rear. Les intersections sont déjà présentes à l'image 1 : 60 paires distinctes touchent la pose repliée. Au moins une intersection est rapportée sur 119 des 241 images entières contrôlées.

Les sept paires de modules impliquées et les détails par familles de pièces (Stage 1, Stage 2, brackets, raised paths, patins, etc.) sont disponibles dans `cad/reports/robot/compact_v2_contact_module_interference_diagnostics_v1.json`.

## 4. Interprétation

Les identifiants des huit patins sont cohérents ; une inversion globale gauche/droite n'est donc pas étayée par les rapports. Les intersections se concentrent entre modules d'un même essieu : surtout entre les deux stations longitudinales d'un même côté, puis entre les deux côtés à une station donnée. La priorité de conception est donc l'implantation des pivots, les longueurs/enveloppes des membres télescopiques, les angles de repli et les trajectoires simultanées propres à chaque plateforme.

Ces diagnostics ne suffisent pas à choisir une correction mécanique. Un changement d'angle de repli seul pourrait résoudre un chevauchement et en créer d'autres sur les étapes intermédiaires. Il faudra comparer des variantes sous les mêmes contraintes de roue, de course, de recouvrement des étages, de dégagement sous caisse et d'accès de montage. Aucune géométrie n'est déplacée automatiquement dans ce chantier.

## 5. Limites et statut

- Le diagnostic classe le rapport V1 ; il n'effectue pas un nouveau calcul Blender.
- Il hérite du contrôle BVH échantillonné aux images entières, pas d'une preuve continue entre images.
- Les paires d'un même module, les structures statiques, les jeux d'assemblage, les déformations sous charge et les tolérances ne sont pas validés.
- Les pneus et le soubassement restent des proxies, pas des relevés OEM/atelier.

Le statut reste `NOT_RELEASED`. Aucun mouvement chargé, levage du véhicule, approbation structurelle ou lancement en fabrication n'est autorisé.

## 6. Reproductibilité

```bash
python cad/vehicle/tools/analyze_compact_v2_contact_module_interference_v1.py
python -m pytest -q tests/test_compact_v2_contact_module_interference_diagnostics_v1.py
```
