<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Rejeu de l'insertion des deux plateformes et alignement des repères — v1

**Date :** 28 décembre 2026  
**Statut :** DISCRETE_KINEMATIC_INSERTION_REPLAY_PASSES_BOTH_REAR_YAW_CONVENTIONS_NOT_CONTINUOUS_INSERTION_VALIDATION  
**Tâches liées :** P0-02, ROB-01, VEH-04, INT-02, ROB-02, MOB-01

## 1. Question examinée

L'audit compare le rejeu de la trajectoire historique d'insertion avec deux conventions de lacet de la plateforme arrière : le repère du scénario MJCF historique (Rear yaw = 0) et le repère candidat récupéré depuis la CAO (Rear yaw = π). La plateforme avant conserve yaw = π dans les deux configurations. Aucun point de la trajectoire analytique n'est réoptimisé ; seule l'orientation arrière est changée dans la configuration candidate.

L'audit utilise les états de la trajectoire archivée de 361 lignes, couvrant 12 secondes à 30 Hz, et la fonction analytique Sim.state(t) du scénario. Le maximum d'écart entre les 361 états CSV et leurs reconstructions analytiques est de 0 m pour les coordonnées longitudinales contrôlées.

## 2. Méthode d'échantillonnage

Chaque configuration est rejouée à **180 Hz**, soit six sous-intervalles par intervalle de la trajectoire 30 Hz et un pas maximal de 5,555556 ms : **2 161 configurations par rejeu**, endpoints 0 et 12 s inclus. À chaque configuration, le monde MuJoCo est mis à jour et les manifolds de contact robot/véhicule/soubassement sont examinés. Les contacts intentionnels rouleau–pneu sont exclus du compteur de contacts parasites.

Les distances signées sont interrogées séparément à **10 Hz**, soit 121 échantillons par configuration. Le calcul confronte 58 géométries robot de collision à 53 géométries véhicule/soubassement. Les couples rouleau–pneu intentionnels sont écartés ; il reste en moyenne **2 978 paires par échantillon**, soit **360 338 évaluations de distance par configuration**.

Les scènes sont construites temporairement à partir de simulation/worlds/parking_robot_approach_scene_v1.xml. Les fichiers XML temporaires sont supprimés après chaque rejeu. Le script ne modifie pas le scénario MJCF source, la trajectoire CSV historique, la CAO Blender ou les médias.

## 3. Résultats

| Mesure | Scénario historique (Rear yaw 0) | Repère CAO candidat (Rear yaw π) |
|---|---:|---:|
| Configurations contrôlées | 2 161 | 2 161 |
| Fréquence de contrôle des manifolds | 180 Hz | 180 Hz |
| Échantillons avec contact robot/soubassement non intentionnel | 0 | 0 |
| Requêtes de distance | 121 à 10 Hz | 121 à 10 Hz |
| Paires de distance évaluées | 360 338 | 360 338 |
| Distance signée minimale échantillonnée | 15,945942 mm | 15,945942 mm |
| Contacts rouleaux–pneus finaux | 6 par pneu | 6 par pneu |

Dans les deux configurations, le premier contact géométrique rouleau–pneu est détecté à 9,616667 s pour chaque pneu ; le seuil de six contacts est atteint à 10,077778 s. Dans la configuration candidate, les poses finales avant et arrière concordent avec les cibles issues des repères candidats à ±0,0001 mm en X dans ce modèle, et à zéro résiduel affiché en Y/Z. Les deux plateformes ont un lacet final de π.

La distance minimale candidate est atteinte à 10,8 s entre robot_F01_arm_-1_-1_tel et main_vehicle_elantra_se_2025_tire_1_1.36. Le minimum arrière est également positif ; il est atteint à 10,8 s dans la configuration candidate. Ces valeurs sont des distances entre géométries de collision MuJoCo proxy, pas des jeux garantis entre pièces physiques.

Les neuf contrôles de l'audit passent, notamment l'alignement des états historiques, l'absence de contact parasite aux échantillons de 180 Hz, le lacet arrière candidat, les contacts finaux et les résiduels de position.

## 4. Interprétation

Le rejeu étaye la cohérence cinématique discrète du changement de repère arrière : l'orientation candidate Rz(π) ne produit pas de manifold de contact parasite aux 2 161 états contrôlés et conserve les six marqueurs de contact rouleau–pneu par pneu à la fin de la trajectoire. Le scénario historique Rear yaw = 0 passe lui aussi ce même écran discret.

Cette comparaison ne démontre pas que l'une des orientations est physiquement correcte par simple absence de collision dans ce modèle. Le lien avec la CAO provient du rapport séparé de récupération des repères candidats ; le rejeu vérifie seulement les conséquences de cette convention dans les géométries MuJoCo actuellement disponibles.

## 5. Limites et décision d'ingénierie

- Un échantillonnage à 180 Hz reste un ensemble fini d'états. Il ne prouve pas l'absence d'interférence entre deux échantillons et ne constitue pas une preuve de volume balayé continu.
- Les requêtes mj_geomDistance sont à 10 Hz et reposent sur les boîtes, capsules et cylindres simplifiés du monde MuJoCo ; les géométries OEM sous caisse ne sont pas relevées.
- Les six contacts par pneu sont des marqueurs de contact géométrique, pas une démonstration de force de serrage, de frottement, de déformation du pneu, de résistance ou de capacité de levage.
- Le modèle est cinématique. Il n'inclut pas la dynamique des actionneurs, une commande en boucle fermée, la suspension en charge, l'incertitude de sol, les tolérances, la perception réelle ou un essai physique.
- L'écran statique CAO de 508 maillages contre 25 enveloppes underbody reste une preuve distincte ; il ne se combine pas avec le présent rejeu en une validation continue.

**Décision :** le rejeu cinématique discret passe pour les deux conventions de lacet arrière. VEH-04 reste BLOCKED car le corridor d'insertion continu et les véritables géométries sous caisse ne sont pas validés. INT-02 reste PARTIAL : l'alignement cinématique n'est pas une démonstration de synchronisation de mission. ROB-02 et MOB-01 restent BLOCKED ; P0-02 et ROB-01 restent PARTIAL. Aucune libération mécanique, fabrication, opération chargée ou autorisation de levage n'est accordée.

## 6. Artefacts et reproductibilité

- Script : simulation/experiments/mission-scenarios/audit_dual_platform_insertion_frame_alignment_v1.py.
- Rapport : simulation/results/dual_platform_insertion_frame_alignment_v1.json.
- Test : tests/test_dual_platform_insertion_frame_alignment_v1.py.
- Sources : simulation/experiments/mission-scenarios/simulate_underbody_insertion_v1.py, simulation/worlds/parking_robot_approach_scene_v1.xml, simulation/results/robot_underbody_insertion_trajectory_v1.csv et cad/reports/vehicle/dual_platform_base_frames_v1.json.
- Commande : source /home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/activate && MUJOCO_GL=egl python simulation/experiments/mission-scenarios/audit_dual_platform_insertion_frame_alignment_v1.py.
