<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Plan 17 V2 — implantation de la liaison double écrou

Date : 10 décembre 2026

## Objectif

Corriger l'implantation du mécanisme double écrou et des deux biellettes afin de conserver le mouvement cinématique du Plan 17 tout en dégageant le rail latéral du châssis. La V1 reste conservée comme preuve cinématique antérieure ; les fichiers V2 sont distincts.

## Géométrie de référence V2

Toutes les dimensions ci-dessous sont des hypothèses de conception en millimètres.

| Élément | Coordonnées / dimension |
|---|---:|
| Axes des pivots gauche/droit X | -220 / +220 |
| Axe des pivots Y | 168 |
| Hauteur des pivots Z | 25 |
| Centres des écrous déployés X | -90 / +90 |
| Axe commun des écrous Y | 165 |
| Hauteur de la vis et des écrous Z | 90 |
| Rayon du point d'attache sur le bras | 45 |
| Rehausse du point d'attache de bras | 65 |
| Plan des deux biellettes Z | 90 |
| Pas de vis utilisé dans le test | 10 mm/tr (provisoire) |

En position déployée, les points d'attache des biellettes sont à (-220, 213, 90) et (+220, 213, 90). Les centres d'écrous sont à (-90, 165, 90) et (+90, 165, 90).

La longueur calculée d'une biellette est :

L = sqrt((220 - 90)^2 + (213 - 165)^2) = 138,5785 mm.

Pour la position repliée, le point d'attache du bras gauche est à (-175, 168, 90). La fermeture géométrique conduit à un centre d'écrou gauche à environ -36,454 mm, et à la position symétrique +36,454 mm à droite. Chaque écrou parcourt donc environ 53,546 mm vers le centre. La distance entre centres d'écrous repliés est d'environ 72,914 mm ; avec des boîtiers d'écrou de 44 mm dans l'axe X, le jeu nominal entre faces est d'environ 28,914 mm.

## Vérification d'encombrement

L'enveloppe de rail utilisée pour le contrôle est : X = +/-280 mm, Y = 108 à 148 mm, Z = 24 à 70 mm.

| Paire géométrique | Jeu d'enveloppe estimé |
|---|---:|
| Vis / face extérieure du rail (Y) | 9 mm |
| Boîtier d'écrou / face extérieure du rail (Y) | 2 mm |
| Boîtier d'écrou / sommet du rail (Z) | 6 mm |
| Biellettes / sommet du rail (Z) | 14 mm |
| Pivot / face extérieure du rail (Y) | 2 mm |
| Début du bras / face extérieure du rail (Y) | 20 mm |

Les supports de pivot commencent à la face extérieure du rail (Y = 148 mm) et s'étendent vers l'extérieur jusqu'au pivot (Y = 168 mm). Il s'agit d'une interface structurelle conceptuelle, pas d'une validation de soudure, boulonnage ou renfort local. Les jeux sont des contrôles d'enveloppes statiques ; ils ne constituent pas une analyse de tolérances ni une détection continue de collisions.

## Résultats de la simulation V2

Simulation isolée d'une paire de bras dans MuJoCo :

- Les bras atteignent -89,844° et +89,844°.
- Erreur maximale de fermeture d'extrémité de biellette : 0,000480 mm.
- Erreur maximale de couplage hélicoïdal vis/écrous : 0,032294 mm.
- Écart angulaire gauche/droite : inférieur à 1e-12 degré dans cet essai.
- Couple maximal de l'actionneur idéal : 1,335 N.m ; ce résultat ne constitue pas un dimensionnement moteur.
- Espacement final des centres d'écrous : 72,914 mm.
- Les 13 contrôles cinématiques et géométriques passent.
- Le rendu MP4 a été relu : 197 images, 30 images/s, 1280 × 720, 6,567 s. Le contrôle de décodage passe également, soit 14 contrôles au total.

## Livrables

- simulation/experiments/integration/simulate_double_nut_arm_link_plan17_v2.py
- simulation/models/double_nut_arm_link_plan17_v2.xml
- simulation/results/double_nut_arm_link_plan17_v2.csv
- simulation/results/double_nut_arm_link_plan17_v2_summary.json
- simulation/results/double_nut_arm_link_plan17_v2_states.npz
- assets/animations/double_nut_arm_link_plan17_v2.mp4
- assets/renders/double_nut_arm_link_plan17_board_v2.png
- cad/robot/builders/build_double_nut_arm_linkage_v2.py
- cad/exports/robot/mechanisms/double-nut/double_nut_arm_linkage_v2.gltf
- assets/renders/double_nut_arm_linkage_v2.png
- assets/renders/double_nut_arm_linkage_v2_board.png
- cad/reports/robot/double_nut_arm_linkage_v2_report.json

## Limites et suite

Cette étape valide la fermeture cinématique et une première enveloppe d'encombrement pour une paire de bras, pas le mécanisme complet sous le véhicule.

À faire avant intégration :
1. définir et dimensionner les supports de pivot (platines, boulons/soudures, renfort des rails) ;
2. reconcevoir le montage moteur/réducteur et le chemin de transmission vers la vis déplacée ;
3. choisir une vis/écrou réel et confirmer son pas, son rendement, son jeu et ses charges admissibles ;
4. effectuer une analyse de collision sur toute la course avec les tolérances de fabrication ;
5. intégrer quatre modules et réévaluer la cinématique et le partage des efforts.

Aucun calcul de résistance, fatigue, durée de vie de roulement, usure, fabrication ou essai physique n'est couvert par cette preuve. Le véhicule complet et les plateformes ne sont pas modifiés par ce modèle isolé.
