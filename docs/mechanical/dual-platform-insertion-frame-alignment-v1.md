<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Rejeu de l'insertion des deux plateformes et alignement des repères — v1

**Date :** 28 décembre 2026  
**Statut :** CONTINUOUS_MUJOCO_PROXY_SWEPT_CLEARANCE_PASSES_NOT_OEM_OR_PHYSICAL_INSERTION_VALIDATION  
**Tâches liées :** P0-02, ROB-01, VEH-04, INT-02, ROB-02, MOB-01

## 1. Question examinée

L'audit compare le rejeu de la trajectoire historique d'insertion avec deux conventions de lacet de la plateforme arrière : le repère du scénario MJCF historique (Rear yaw = 0) et le repère candidat récupéré depuis la CAO (Rear yaw = π). La plateforme avant conserve yaw = π dans les deux configurations. Aucun point de la trajectoire analytique n'est réoptimisé ; seule l'orientation arrière est changée dans la configuration candidate.

L'audit utilise les états de la trajectoire archivée de 361 lignes, couvrant 12 secondes à 30 Hz, et la fonction analytique Sim.state(t) du scénario. Le maximum d'écart entre les 361 états CSV et leurs reconstructions analytiques est de 0 m pour les coordonnées longitudinales contrôlées.

## 2. Méthode d'échantillonnage

Chaque configuration est rejouée à **180 Hz**, soit six sous-intervalles par intervalle de la trajectoire 30 Hz et un pas maximal de 5,555556 ms : **2 161 configurations par rejeu**, endpoints 0 et 12 s inclus. À chaque configuration, le monde MuJoCo est mis à jour et les manifolds de contact robot/véhicule/soubassement sont examinés. Les contacts intentionnels rouleau–pneu sont exclus du compteur de contacts parasites.

Les distances signées sont interrogées séparément à **10 Hz**, soit 121 échantillons par configuration. Le calcul confronte 58 géométries robot de collision à 53 géométries véhicule/soubassement. Seuls les **24 couples rouleau–pneu affectés** (six par pneu, selon la plateforme, le côté et le lacet) sont exclus ; les **72 couples rouleau–pneu croisés** restent testés. Il reste ainsi **3 050 paires par échantillon**, soit **369 050 évaluations de distance par configuration** (dont 2 904 exclusions intentionnelles et 8 712 évaluations des couples croisés sur les 121 échantillons).

Les scènes sont construites temporairement à partir de simulation/worlds/parking_robot_approach_scene_v1.xml. Les fichiers XML temporaires sont supprimés après chaque rejeu. Le script ne modifie pas le scénario MJCF source, la trajectoire CSV historique, la CAO Blender ou les médias.

## 3. Résultats

| Mesure | Scénario historique (Rear yaw 0) | Repère CAO candidat (Rear yaw π) |
|---|---:|---:|
| Configurations contrôlées | 2 161 | 2 161 |
| Fréquence de contrôle des manifolds | 180 Hz | 180 Hz |
| Échantillons avec contact robot/soubassement non intentionnel | 0 | 0 |
| Requêtes de distance | 121 à 10 Hz | 121 à 10 Hz |
| Paires de distance évaluées | 369 050 | 369 050 |
| Distance signée minimale échantillonnée | 15,945942 mm | 15,945942 mm |
| Contacts rouleaux–pneus finaux | 6 par pneu | 6 par pneu |

Dans les deux configurations, le premier contact géométrique rouleau–pneu est détecté à 9,616667 s pour chaque pneu ; le seuil de six contacts est atteint à 10,077778 s. Dans la configuration candidate, les poses finales avant et arrière concordent avec les cibles issues des repères candidats à ±0,0001 mm en X dans ce modèle, et à zéro résiduel affiché en Y/Z. Les deux plateformes ont un lacet final de π.

La distance minimale candidate est atteinte à 10,8 s entre robot_F01_arm_-1_-1_tel et main_vehicle_elantra_se_2025_tire_1_1.36. Le minimum arrière est également positif ; il est atteint à 10,8 s dans la configuration candidate. Ces valeurs sont des distances entre géométries de collision MuJoCo proxy, pas des jeux garantis entre pièces physiques.

Les dix contrôles de l'audit passent, notamment l'alignement des états historiques, l'absence de contact parasite aux échantillons de 180 Hz, le lacet arrière candidat, les contacts finaux, les résiduels de position et le certificat conservatif d'intervalle continu sur les proxies MuJoCo.

## 4. Interprétation

Le rejeu établit la cohérence cinématique du changement de repère arrière dans le modèle : l'orientation candidate Rz(π) ne produit pas de manifold de contact parasite aux 2 161 états contrôlés et conserve les six marqueurs de contact rouleau–pneu par pneu à la fin de la trajectoire. Le scénario historique Rear yaw = 0 passe lui aussi ces contrôles.

En complément de l'échantillonnage, un écran d'intervalle adaptatif fournit une borne inférieure strictement positive pour chaque couple géométrique collisionnable robot/soubassement/véhicule proxy et pour chaque intervalle de temps couvert. La borne minimale conservatrice est **5,085795 mm** dans les deux conventions. Cette borne est inférieure à la distance minimale échantillonnée (15,945942 mm), car elle soustrait le déplacement maximal admissible de chaque géométrie entre le milieu de l'intervalle et ses extrémités. Elle constitue un certificat continu pour le mouvement analytique et les géométries collision MuJoCo simplifiées seulement.

Cette comparaison ne démontre pas que l'une des orientations est physiquement correcte sur le matériel réel. Le lien avec la CAO provient du rapport séparé de récupération des repères candidats ; le présent certificat ne couvre pas la CAO détaillée des 508 maillages ni la géométrie OEM du véhicule.

## 5. Limites et décision d'ingénierie

- Le certificat continu porte exclusivement sur les géométries de collision MuJoCo simplifiées et le mouvement cinématique analytique spécifié. Il ne couvre pas le volume balayé continu de la CAO détaillée des 508 maillages ni les composants OEM réels.
- Les distances mj_geomDistance du rapport échantillonné restent à 10 Hz ; le certificat distinct utilise des milieux d'intervalles adaptatifs et une borne de déplacement de Hausdorff dérivée des vitesses analytiques maximales par intervalle. Seuls les 24 couples rouleau–pneu affectés sont exclus ; les 72 couples croisés restent vérifiés.
- Les six contacts par pneu sont des marqueurs de contact géométrique, pas une démonstration de force de serrage, de frottement, de déformation du pneu, de résistance ou de capacité de levage.
- Le modèle est cinématique. Il n'inclut pas la dynamique des actionneurs, une commande en boucle fermée, la suspension en charge, l'incertitude de sol, les tolérances, la perception réelle ou un essai physique.
- L'écran statique CAO de 508 maillages contre 25 enveloppes underbody reste une preuve distincte ; il ne se combine pas avec le présent rejeu en une validation continue.

**Décision :** le rejeu discret et le certificat d'intervalle continu sur proxies MuJoCo passent pour les deux conventions de lacet arrière. VEH-04 reste BLOCKED car la CAO complète, le corridor réel sous caisse et la géométrie OEM ne sont pas validés. INT-02 reste PARTIAL : l'alignement cinématique ne démontre pas la synchronisation complète de mission. ROB-02 et MOB-01 restent BLOCKED ; P0-02 et ROB-01 restent PARTIAL. Aucune libération mécanique, fabrication, opération chargée ou autorisation de levage n'est accordée.

## 6. Certificat conservatif de dégagement continu sur proxies MuJoCo

### 6.1. Principe mathématique

Pour chaque couple géométrique et chaque intervalle temporel I = [t0, t1], le script évalue la distance signée d(tm) au milieu tm = (t0+t1)/2. Si la vitesse maximale d'un point quelconque de la géométrie robot est bornée par V_pair(I) sur cet intervalle et que l'obstacle est immobile, alors tout point de la géométrie robot se déplace d'au plus V_pair(I) × (t1-t0)/2 par rapport à sa position au milieu. Le calcul utilise donc la borne inférieure :

    clearance_lower_bound(I) = d(tm) - V_pair(I) × (t1-t0)/2

Un intervalle est certifié seulement si cette borne est strictement positive. Si elle ne dépasse pas le seuil de raffinement de 5 mm, l'intervalle est subdivisé ; si le nombre maximal de subdivisions est atteint sans borne positive, l'intervalle reste non certifié et l'audit échoue. Une collision observée à un milieu est également un échec.

### 6.2. Bornes de mouvement

Les trois progressions utilisent le quintique 10u³ - 15u⁴ + 6u⁵, dont la dérivée maximale est 1,875. Le script calcule le maximum exact de cette dérivée sur chaque intervalle, plutôt que d'utiliser le maximum global partout.

| Contribution | Borne maximale globale |
|---|---:|
| Translation du châssis | 0,744643 m/s |
| Vitesse angulaire des bras autour du pivot | 1,732496 rad/s |
| Translation télescopique | 0,306522 m/s |
| Déplacement du centre + changement de demi-dimension du bras principal | 0,178676 m/s |
| Rayon articulé retenu pour la borne | 1,000000 m |
| Vitesse maximale d'un point d'une géométrie articulée | 2,962337 m/s |

Le rayon articulé de 1 m est vérifié contre les 56 géométries articulées compilées : la plus grande borne centre-pivot + rayon de géométrie (avec l'allocation de croissance du bras principal) est de **0,789503 m**. La translation de base et l'orientation de lacet sont également prises en compte ; l'obstacle véhicule/soubassement est statique dans ce rejeu.

### 6.3. Résultats du certificat

| Mesure par convention de lacet arrière | Valeur |
|---|---:|
| Couples robot/obstacle vérifiés (hors 24 rouleaux–pneus affectés) | 3 050 |
| Couples rouleau–pneu croisés contrôlés | 72 |
| Intervalles initiaux par couple | 120 × 0,1 s |
| Évaluations de distance adaptatives | 366 768 |
| Intervalles certifiés | 366 384 |
| Intervalles subdivisés | 384 |
| Profondeur maximale atteinte | 1 |
| Collisions observées au milieu d'un intervalle | 0 |
| Intervalles non résolus | 0 |
| Intervalles positifs encore sous l'objectif de 5 mm | 0 |
| Borne inférieure continue minimale | **5,085795 mm** |

Le cas limitant se trouve sur [7,4 s ; 7,5 s], pour robot_F01_arm_-1_-1_roller_2 contre underbody_front_subframe_center_brace_1 : distance signée au milieu 94,785342 mm moins une borne de déplacement de 89,699547 mm, soit 5,085795 mm sur l'intervalle entier.

Les deux orientations (Rear yaw 0 et Rear yaw π) donnent le même compte, la même borne minimale et aucun intervalle non résolu. Le contrôle de collision 180 Hz reste exécuté en parallèle ; le certificat intervalle s'ajoute au rejeu et ne s'y substitue pas.

### 6.4. Portée et interprétation

Ce résultat est plus fort qu'un simple contrôle à 180 Hz : sous les hypothèses énoncées, il borne le dégagement pour tous les instants des 12 secondes dans le monde proxy MuJoCo. Il ne devient pas pour autant une preuve de dégagement physique : la collision de la CAO détaillée, les maillages de base non utilisés comme collision, les sections/positions OEM incertaines, la suspension, les tolérances, les déformations et les efforts ne sont pas inclus. La borne minimale de 5,086 mm est une borne mathématique de proxy, pas une marge de conception ou de fabrication.

## 7. Artefacts et reproductibilité

- Script : simulation/experiments/mission-scenarios/audit_dual_platform_insertion_frame_alignment_v1.py.
- Rapport : simulation/results/dual_platform_insertion_frame_alignment_v1.json.
- Test : tests/test_dual_platform_insertion_frame_alignment_v1.py.
- Sources : simulation/experiments/mission-scenarios/simulate_underbody_insertion_v1.py, simulation/worlds/parking_robot_approach_scene_v1.xml, simulation/results/robot_underbody_insertion_trajectory_v1.csv et cad/reports/vehicle/dual_platform_base_frames_v1.json.
- Commande : source /home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/activate && MUJOCO_GL=egl python simulation/experiments/mission-scenarios/audit_dual_platform_insertion_frame_alignment_v1.py.
