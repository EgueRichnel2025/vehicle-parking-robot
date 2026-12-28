# Stationnement lent dans la place nord centrale — scénario v1

**Date :** 28 décembre 2026  
**Statut :** `KINEMATIC_PATH_AND_SAMPLED_CONTACT_SCREEN_COMPLETE_DYNAMIC_PARKING_VALIDATION_PENDING`  
**Tâche :** `ENV-08` (partielle)

## 1. Scénario

Le script `simulation/experiments/parking/simulate_tight_bay_parking_maneuver_v1.py` utilise la scène existante `simulation/worlds/parking_surface_scene_v1.xml` en lecture seule. Il cible l'unique place centrale libre de la rangée nord : centre `(0,00 ; 3,70) m`, largeur `2,50 m`, profondeur `5,00 m`. Les 13 autres places de la scène sont occupées par des véhicules paramétriques.

L'enveloppe de référence provisoire de la voiture principale est `4,676 × 1,826 m`. La voiture part du point `(-5,80 ; -1,80) m`, cap `0 rad`, et rejoint le centre de la place avec un cap `π/2 rad`.

## 2. Construction de la trajectoire

La référence cinématique est composée de trois segments, tous avec une loi temporelle quintique C2 et vitesse nulle aux jonctions :

| Segment | Géométrie | Longueur | Vitesse maximale configurée | Durée |
|---|---|---:|---:|---:|
| `aisle_approach` | Ligne vers l'est | 3,80 m | 0,35 m/s | 20,36 s |
| `northbound_turn` | Quart de cercle, rayon 2,00 m | 3,14 m | 0,25 m/s | 23,56 s |
| `slow_bay_entry` | Ligne vers le nord | 3,50 m | 0,20 m/s | 32,81 s |

Durée totale : **76,73 s**. Les 1 536 états échantillonnés sont espacés de 0,05 s. Le CSV conserve position, orientation, vitesse, vitesse angulaire, courbure, segment, marge vis-à-vis des véhicules stationnés et compte de contacts MuJoCo.

Le virage circulaire est une géométrie de référence pour l'enveloppe et le chemin ; il ne représente pas un modèle de direction calibré ni le rayon de braquage réel de l'Elantra.

## 3. Marges géométriques

À la pose finale, l'enveloppe de référence est centrée et alignée dans la place :

| Bord | Marge calculée |
|---|---:|
| Côté gauche | 0,337 m |
| Côté droit | 0,337 m |
| Avant de la place | 0,162 m |
| Fond de la place | 0,162 m |

La marge minimale entre l'enveloppe de la voiture en mouvement et les rectangles de référence des 13 voitures stationnées est de **0,0737 m** sur un des états du virage. À la position finale, cette marge aux voitures voisines est de **0,724 m**.

La mesure entre véhicules est une marge de projection sur les axes SAT des rectangles orientés : elle permet de détecter un recouvrement ou de certifier une séparation positive sur un axe, mais ce n'est pas une distance euclidienne exacte entre arêtes.

## 4. Contrôle MuJoCo

À chaque instant échantillonné, le script fixe la pose du joint libre de la voiture dans un nouvel état `MjData` et appelle `mj_forward`. Les géométries de collision de la scène sont alors vérifiées à cet instant. Résultats :

- 1 536 états contrôlés ;
- 13 corps de véhicules stationnés ;
- 1 036 contacts attendus entre pneus et surface d'asphalte cumulés ;
- zéro contact de la voiture principale avec un obstacle ou une autre voiture ;
- aucune paire de contact interdite recensée.

Le contrôle ne compte pas un contact pneu-asphalte dans chacun des états : le nombre minimal observé sur un état isolé est nul. Il ne s'agit pas d'une intégration dynamique ni d'une preuve de contact continu.

## 5. Contrôles et fichiers

Les 12 vérifications automatiques passent : cohérence du hash source, unicité de la place libre, poses initiale/finale, cap, marges positives, absence de contact interdit, vitesse bornée et arrêts aux jonctions.

Artefacts :

- `simulation/experiments/parking/simulate_tight_bay_parking_maneuver_v1.py` : génération et audit ;
- `simulation/results/tight_bay_parking_maneuver_v1/tight_bay_parking_summary_v1.json` : paramètres et synthèse ;
- `simulation/results/tight_bay_parking_maneuver_v1/tight_bay_parking_trajectory_v1.csv` : 1 536 états ;
- `simulation/results/tight_bay_parking_maneuver_v1/tight_bay_parking_topdown_v1.png` : schéma de dessus ;
- `tests/test_tight_bay_parking_maneuver_v1.py` : régression du scénario.

Reproduction :

```bash
source /home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/activate
MUJOCO_GL=egl python simulation/experiments/parking/simulate_tight_bay_parking_maneuver_v1.py
MUJOCO_GL=egl python -m pytest -q \
  tests/test_parking_geometry.py \
  tests/test_slow_parking_path.py \
  tests/test_tight_bay_parking_maneuver_v1.py
```

SHA-256 du MJCF source avant et après l'expérience : `ecf49a4ff21f9afbebe20846dbfabe0302f6e77b8036bc44eda768e6e0bb9ca1` (identique).

## 6. Limites

- Les poses sont prescrites dans `MjData` à des instants discrets ; le véhicule n'est pas piloté par un contrôleur ni intégré sous l'effet des forces.
- Aucun angle de braquage, rapport de direction, couple moteur, freinage, dynamique latérale, pneus déformables ou réponse d'adhérence n'est simulé.
- Les contacts sont testés à des états discrets par `mj_forward` ; pas de détection continue entre deux états, ni preuve de trajectoire réellement suivie.
- Les dimensions voiture sont une enveloppe de référence provisoire, et non une CAO extérieure OEM exhaustive.
- Le SAT est un test de séparation de rectangles ; les géométries et véhicules voisins restent paramétriques.
- Aucune manœuvre physique, donnée de capteur réel ni validation de sûreté n'a été effectuée.

**Décision :** le scénario cinématique de stationnement lent et son écran de contact géométrique sont reproductibles. `ENV-08` reste `PARTIAL` jusqu'à l'ajout d'un modèle dynamique de direction/véhicule, d'un contrôleur suivi et de validations avec paramètres réels. Le reset/rejeu logiciel à deux passages comparables (`ENV-09`) est terminé ; voir `tight-bay-parking-replay-v1.md`.
