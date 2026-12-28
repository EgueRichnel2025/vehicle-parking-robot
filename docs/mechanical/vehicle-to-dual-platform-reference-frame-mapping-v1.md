<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Mapping de référence véhicule ↔ deux plateformes Compact V2 — v1

**Date :** 28 décembre 2026  
**Tâches liées :** P0-02, ROB-01, ROB-02, MOB-01, INT-02  
**Statut :** PARTIAL_PROVISIONAL_COORDINATE_MAPPING_ONLY_NOT_MECHANICAL_FIT

## 1. But

Les scènes historiques du véhicule et des deux plateformes employaient des signes de coordonnées incompatibles. Le véhicule détaillé v1 nommait l'avant sur X négatif, alors que le repère projet map fixe +X à l'avant et +Y à gauche. L'étude statique de reach Compact V2 plaçait aussi ses modules avant à X négatif et ses centres de patins gauche à Y négatif.

Le dérivé véhicule v2 (docs/mechanical/vehicle-reference-coordinate-alignment-v2.md) corrige l'orientation visuelle du véhicule. Ce document propose un mapping de repère à appliquer aux points de référence des huit sièges de patins. Aucun assemblage robot source n'est transformé ici.

## 2. Transformation candidate

Pour les coordonnées natives rapportées par cad/reports/robot/compact_v2_mecanum_arm_reach_integration_study_v2.json, le mapping candidat est une rotation de 180° autour de Z, autour d'une origine supposée commune :

    T_vehicle_map_robot_native =
    [-1  0  0  0]
    [ 0 -1  0  0]
    [ 0  0  1  0]
    [ 0  0  0  1]

Donc p_map = T · p_native, soit (x, y, z) → (−x, −y, z). C'est une rotation propre (déterminant +1), pas une réflexion. Le mapping ne comprend aucune translation, correction de hauteur ou ajustement de pose de base.

## 3. Cibles véhicule utilisées

Les cibles sont les centres des quatre meshes de pneus du dérivé Blender v2, exprimés dans le repère du véhicule et convertis en millimètres :

| Roue | Centre X (mm) | Centre Y (mm) | Centre Z (mm) |
|---|---:|---:|---:|
| Avant gauche | +1 360,170 | +796,290 | 317,250 |
| Avant droite | +1 360,170 | −796,290 | 317,250 |
| Arrière gauche | −1 360,170 | +801,370 | 317,250 |
| Arrière droite | −1 360,170 | −801,370 | 317,250 |

Ces points sont les centres des boîtes englobantes des pneus du proxy visuel. Ils ne sont pas des datums OEM mesurés sur véhicule et ne décrivent pas les surfaces de contact.

## 4. Huit centres de sièges issus de l'étude statique

Le rapport V2 fournit huit centres de sièges de patins dans son repère natif. La transformation candidate donne bien quatre enregistrements de station avant à X positif et quatre arrière à X négatif ; les enregistrements gauche se retrouvent à Y positif et les droits à Y négatif. Les huit points, leurs cibles pneu et leurs différences vectorielles sont archivés dans :

cad/reports/vehicle/vehicle_dual_platform_reference_frame_mapping_v1.json

Le générateur est cad/vehicle/tools/audit_vehicle_platform_frame_mapping_v1.py, le test est tests/test_vehicle_platform_frame_mapping_v1.py. Résultat : 9/9 contrôles de cohérence de mapping passent.

Les différences entre centres de siège et centres de pneu restent des différences entre points de référence, pas des jeux de surface. En particulier, elles ne prouvent pas que le patin touche le flanc du pneu, que sa face est correctement orientée, qu'il n'interfère pas avec la suspension, ni que la base est dans la bonne pose.

## 5. Portée et décisions non prises

Le mapping est une réconciliation de convention à appliquer lorsque les transformations de scène native seront revues. Les points de sièges ne suffisent pas pour en déduire les origines des bases, les positions des roues Mecanum, les poses des châssis, les hauteurs d'insertion, ou une trajectoire d'approche. Aucun fichier .blend d'assemblage robot, aucun MJCF de plateforme et aucun mesh source n'est modifié par ce travail.

Les statuts et blocages restent :

- ROB-01 PARTIAL : les chaînes détaillées et la complétude d'assemblage restent incomplètes ;
- ROB-02 BLOCKED : contact galets/sol et architecture de roue Mecanum non résolus ;
- MOB-01 BLOCKED : la mobilité reste dépendante de ROB-02 ;
- VEH-04 BLOCKED : les corridors d'insertion sous caisse reposent sur des enveloppes locales hypothétiques ;
- portes P1 de métrologie/charges non satisfaites.

**Décision :** le mapping Rz(pi) devient une hypothèse de transformation documentée et testée pour les centres de sièges du rapport d'étude. Il n'est pas une libération de la géométrie robot/véhicule ni un résultat de fitment mécanique.

## 6. Écart entre centres des sièges et centres des axes de pneus

L'audit dédié cad/vehicle/tools/audit_vehicle_platform_seat_reference_offsets_v1.py reprend les huit lignes du mapping et publie leurs différences vectorielles, sans modifier les hypothèses d'origine. Résumé mesuré :

| Composante du vecteur siège − axe pneu | Minimum | Maximum | Moyenne |
|---|---:|---:|---:|
| X signé | −100,000 mm | +100,000 mm | 0,000 mm |
| |X| | 99,9999 mm | 100,0001 mm | 100,000 mm |
| |Y| transversal | 118,3668 mm | 119,0352 mm | 118,6840 mm |
| Z signé | −232,3320 mm | −232,3190 mm | −232,3255 mm |
| Distance 3D entre centres de référence | 279,254 mm | 279,549 mm | 279,394 mm |

Chaque roue possède deux centres de sièges rapportés, l'un à environ 100 mm de chaque côté du centre d'essieu selon X. Les sièges se trouvent, dans ce mapping candidat, à l'intérieur du côté latéral correspondant par rapport au centre du pneu. L'écart vertical de 232,3 mm est remarquablement répétable dans l'étude statique ; il doit cependant être compris comme un écart entre les centres rapportés, et non comme la hauteur d'un contact.

Le rapport machine-readable est cad/reports/vehicle/vehicle_platform_seat_reference_offsets_v1.json. Test : tests/test_vehicle_platform_seat_reference_offsets_v1.py, 1 passed ; les sept contrôles de structure/signe/cohérence passent.

**Point de vigilance :** une distance entre deux centres de référence n'est pas une distance entre surfaces. La géométrie du pad, de son backing, du stem et du siège sphérique, leur orientation réelle, ainsi que les repères d'origine doivent être suivis dans l'assemblage avant toute conclusion sur la zone de contact. L'écran ne calcule ni jeu de surface ni pression de contact.


## 7. Audit géométrique des patins et écart vertical des sièges

L'audit read-only `cad/vehicle/tools/audit_vehicle_platform_shoe_tyre_clearance_v1.py` compare les huit ensembles de patins de la scène d'intégration statique à leurs maillages de pneus correspondants dans le véhicule v2. La rotation candidate Rz(π) est appliquée uniquement à des copies géométriques temporaires pour l'évaluation. Aucun `.blend` source, assemblage robot, MJCF ou mesh du véhicule n'est modifié ni sauvegardé. Les hashes des deux scènes sources concordent avec leurs rapports.

Les 32 objets de contact référencés (huit caoutchoucs, huit platines, huit tiges et huit sièges sphériques) sont présents et restent chacun parentés au rotor correspondant. Les origines des huit sièges sphériques reproduisent les centres déclarés par l'étude d'intégration avec un résiduel maximal inférieur à 0,001 mm. Les sièges sont des sphères de 20 mm ; les tiges mesurent 16×16×26 mm et leur axe local/world est vertical (+Z).

Le mesh caoutchouc porte un quadrillage actif 121×89, soit 10 769 sommets et 10 560 quadrilatères sur la face orientée vers le pneu. Pour chaque roue, l'échantillonnage BVH de ces sommets retrouve le profil du prototype V6 :

| Mesure de la face active caoutchouc → surface pneu | Résultat sur les huit patins |
|---|---:|
| Minimum échantillonné | 1,9997 à 2,0002 mm |
| 95e percentile | 5,7397 à 5,7401 mm |
| Maximum échantillonné | 5,9999 à 6,0003 mm |
| Minimum échantillonné platine → pneu | 5,9997 à 6,0002 mm |
| Paires de triangles signalées en recouvrement par BVH (caoutchouc/platine) | 0 / 0 sur les huit modules |

La face mince du caoutchouc est globalement dans le plan XZ : ses dimensions englobantes sont environ 70,7–71,9 × 14,6–16,4 × 54,9–57,2 mm (X×Y×Z). Les platines sont environ 71,9–73,8 × 22,8–24,6 × 64,8–66,9 mm. Après mapping, le produit scalaire médian des normales des quadrilatères de face avec l'axe latéral extérieur du pneu est de 0,973 environ (axe +Y côté gauche, −Y côté droit). Les normales aux bords varient davantage ; ce résultat médian ne remplace pas une vérification complète de toutes les normales ni une mesure de contact.

Cette géométrie explique la cohérence du décalage vertical précédent : le siège se trouve environ 232,3 mm sous le centre d'axe, tandis que le caoutchouc est une semelle courbe placée sur la partie inférieure du flanc intérieur du pneu. Sous le mapping candidat, sa face active retrouve le jeu géométrique de prototype 2–6 mm sur le pneu visuel. Le décalage entre centres de siège et d'axe n'était donc pas, dans cette géométrie, une preuve d'une erreur d'origine.

Le rapport machine-readable est `cad/reports/vehicle/vehicle_platform_shoe_tyre_clearance_v1.json` ; le test `tests/test_vehicle_platform_shoe_tyre_clearance_v1.py` vérifie le profil, la hiérarchie des objets, les sièges/tiges, l'orientation médiane et les limites de statut. Les huit contrôles du générateur et les deux tests passent.

**Limites importantes :** les 2–6 mm sont des distances échantillonnées sur les sommets de la face avant du prototype, pas un minimum continu exact triangle-à-triangle. Le BVH ne signale aucune paire de triangles qui se recouvre dans ces proxies, mais cela ne valide ni contact chargé, ni pression, frottement, déformation du pneu, tolérances, géométrie OEM, pose des bases ou corridors d'insertion. Le mapping conserve l'hypothèse d'une origine commune ; il s'agit d'une comparaison conditionnelle, pas d'une intégration mécanique libérée. P0-02 reste PARTIAL ; ROB-02 et MOB-01 restent BLOCKED ; VEH-04 reste BLOCKED.
