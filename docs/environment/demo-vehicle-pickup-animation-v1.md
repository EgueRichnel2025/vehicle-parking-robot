<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Animation du véhicule de démonstration vers la zone de prise en charge — v1

**Date :** 28 décembre 2026  
**Tâche :** `ENV-05`  
**Statut :** `PARTIAL_KINEMATIC_PICKUP_ARRIVAL_DEMONSTRATED`

## Objet

La scène de parking disposait déjà d'une enveloppe Elantra de référence et d'un corps libre MuJoCo, mais pas d'une séquence animée d'arrivée du véhicule à sa zone de prise en charge. Cette expérience ajoute un passage cinématique rejouable entre la pose initiale de la scène et le centre de `PICKUP_EAST_01`.

Le script `simulation/experiments/visualization/animate_demo_vehicle_pickup_v1.py` lit `simulation/worlds/parking_surface_scene_v1.xml`, construit un MJCF temporaire et y ajoute quatre pivots de roue à l'aide de charnières. Les quatre assemblages roue/jante/moyeu reçoivent également six rayons visuels chacun. Le MJCF temporaire est supprimé après compilation ; ni la scène suivie, ni les maillages OBJ, ni les exports CAO ne sont réécrits.

## Trajectoire et animation

| Paramètre | Valeur |
|---|---:|
| Pose de départ | (−5,80 ; −1,80 ; 0) m/rad |
| Centre de la zone PICKUP_EAST_01 | (7,15 ; −1,80) m |
| Distance parcourue | 12,95 m |
| Loi temporelle | interpolation quintique C2, translation rectiligne |
| Durée | 37,3558 s |
| Échantillonnage | 0,10 s, 375 états |
| Vitesse maximale déclarée / observée | 0,65 / 0,6500 m·s⁻¹ |
| Roues animées | 4 charnières indépendantes |
| Loi de rotation | `theta = -distance / 0,317 m` |

La vitesse est nulle aux deux extrémités de la trajectoire. Les quatre angles de roue sont synchronisés avec la distance de roulement nominale ; le rayon de 0,317 m est dérivé de la dimension théorique 195/65 R15, sans déformation ni glissement.

## Écrans géométriques et contacts

| Contrôle | Résultat |
|---|---:|
| Corps de véhicules stationnés conservés | 13 |
| Marge SAT minimale aux enveloppes stationnées | 2,249 m |
| États MuJoCo échantillonnés | 375 |
| Contacts pneu/asphalte cumulés | 1 473 |
| Contacts pneu/asphalte minimum dans un état | 0 |
| Contacts principaux interdits maximum dans un état | 0 |
| Contrôles automatisés | 14/14 PASS |

La marge est une marge de projection par axes séparateurs (SAT), et non une distance euclidienne exacte. Pour cet écran conservateur, chaque voiture stationnée est représentée par le même rectangle de berline 4,676 × 1,826 m, plus grand que certaines silhouettes de la scène. Le compteur de contacts pneu/asphalte est cumulé : il ne garantit pas un contact de chaque pneu à chaque état.

La zone de prise en charge mesure 4,90 × 2,70 m. L'enveloppe de référence de 4,676 × 1,826 m conserve une marge nominale de 0,112 m dans le sens longitudinal et 0,437 m dans le sens transversal. Il s'agit d'un contrôle des dimensions d'entrée de la scène, pas d'une tolérance de stationnement certifiée.

## Rendus et reproduction

Les sorties versionnées sont dans `simulation/results/demo_vehicle_pickup_animation_v1/` :

- `vehicle_pickup_cam_side_v1.gif` et `vehicle_pickup_cam_top_v1.gif` : deux animations de 12 images ;
- `demo_vehicle_pickup_storyboard_v1.png` : planche des deux vues ;
- `frames/CAM_SIDE/` et `frames/CAM_TOP/` : 24 captures RGB PNG ;
- `demo_vehicle_pickup_trajectory_v1.csv` : 375 lignes de trajectoire, vitesses et angles de roues ;
- `demo_vehicle_pickup_summary_v1.json` : contrôles, dimensions, hashes et limites.

Reproduction :

```bash
source /home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/activate
MUJOCO_GL=egl python simulation/experiments/visualization/animate_demo_vehicle_pickup_v1.py
MUJOCO_GL=egl python -m pytest -q tests/test_demo_vehicle_pickup_animation_v1.py
```

La scène source conserve le SHA-256 `ecf49a4ff21f9afbebe20846dbfabe0302f6e77b8036bc44eda768e6e0bb9ca1` avant et après l'expérience.

## Limites et décision

- La racine du véhicule et les angles de roues sont prescrits directement dans `MjData`. Il n'y a ni intégration dynamique force/mouvement, ni modèle de direction, ni contrôleur en boucle fermée, ni suivi de trajectoire mesuré.
- Les collisions sont vérifiées sur des états discrets de 0,10 s ; aucune détection continue entre états n'est revendiquée.
- Le rayon de roue est nominal, les pneus sont rigides ; suspension, transfert de charge, adhérence et glissement ne sont pas modélisés.
- La carrosserie demeure l'enveloppe paramétrique simplifiée du projet, pas une carrosserie OEM complète de Hyundai Elantra SE 2025. Les proxies de collision ne qualifient pas le véhicule réel.
- La scène montre l'arrivée dans la zone de prise en charge, pas le transfert avec un opérateur, le contact avec les plateformes, le levage ni une mission complète.

**Décision :** la séquence d'arrivée et la rotation visuelle des quatre roues sont démontrées cinématiquement. `ENV-05` reste `PARTIAL` jusqu'à l'obtention d'une carrosserie de référence détaillée et d'une animation intégrée avec dynamique/commande validées.
