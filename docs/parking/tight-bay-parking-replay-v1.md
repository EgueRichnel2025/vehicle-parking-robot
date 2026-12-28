# Rejeu déterministe du stationnement lent — v1

**Date :** 28 décembre 2026  
**Tâche :** `ENV-09`  
**Statut :** `DONE` pour le critère de deux passages logiciels comparables ; `ENV-08` reste `PARTIAL`.

## 1. Objectif et méthode de reset

Le script `simulation/experiments/parking/replay_tight_bay_parking_maneuver_v1.py` exécute deux fois le scénario `tight_north_bay_slow_forward_parking_v1` dans deux répertoires distincts (`pass_01` et `pass_02`). Chaque passage appelle indépendamment `run_scenario()`. Cette fonction recharge le MJCF source dans un nouvel objet `mujoco.MjModel` et alloue un nouveau `mujoco.MjData` : aucun état `qpos`, `qvel`, contact ou accumulateur de la première exécution n'est réutilisé pour la seconde.

Le MJCF `simulation/worlds/parking_surface_scene_v1.xml` est ouvert en lecture seule. Les résultats sont générés uniquement sous `simulation/results/tight_bay_parking_replay_v1/`.

## 2. Résultat de la campagne

Paramètres identiques pour les deux passages : pas de 0,05 s, durée de 76,731587759 s et 1 536 états échantillonnés par passage. Les contrôles propres au scénario passent dans les deux exécutions.

| Contrôle de rejeu | Résultat |
|---|---|
| Deux répertoires de sortie distincts | PASS |
| Nouveau `MjModel` et nouveau `MjData` à chaque passage | PASS — garanti par les appels indépendants à `run_scenario()` |
| Hash source identique avant/après | PASS |
| Même hash de scène dans les deux passages | PASS |
| Contrôles internes du scénario réussis dans les deux passages | PASS |
| Même durée et même nombre d'états | PASS |
| JSON de synthèse identique octet pour octet | PASS |
| CSV de trajectoire identique octet pour octet | PASS |
| Rendu PNG identique octet pour octet | PASS |

Les huit contrôles agrégés du rapport de rejeu sont vrais. Le SHA-256 source avant et après est `ecf49a4ff21f9afbebe20846dbfabe0302f6e77b8036bc44eda768e6e0bb9ca1`.

Les empreintes des fichiers comparés sont identiques pour `pass_01` et `pass_02` :

| Artefact | SHA-256 |
|---|---|
| `tight_bay_parking_summary_v1.json` | `f4bade418728018a927b097919ad7d09bf32970cb21a1ebc14a44f50e34ff25c` |
| `tight_bay_parking_trajectory_v1.csv` | `a995ab18dac9caa4dcc911386b2d3581fbbae12e37e55947ad0aab9edae59bd2` |
| `tight_bay_parking_topdown_v1.png` | `2f56566ad065c08df96e576032e69d32806fe02cc45aebac7f53ae691f93e55b` |

Le rapport machine-readable complet est `simulation/results/tight_bay_parking_replay_v1/tight_bay_parking_replay_audit_v1.json`.

## 3. Reproduction

```bash
source /home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/activate
MUJOCO_GL=egl python simulation/experiments/parking/replay_tight_bay_parking_maneuver_v1.py
MUJOCO_GL=egl python -m pytest -q tests/test_tight_bay_parking_replay_v1.py
```

Le dossier par défaut est `simulation/results/tight_bay_parking_replay_v1/`. Pour utiliser un dossier différent ou un pas d'échantillonnage de test :

```bash
MUJOCO_GL=egl python simulation/experiments/parking/replay_tight_bay_parking_maneuver_v1.py \
  --output-dir /tmp/tight-bay-replay-check --sample-period-s 0.10
```

Le test automatisé vérifie l'égalité des trois artefacts, l'intégrité de la scène source, la séparation des dossiers et la préservation d'un fichier utilisateur sans rapport dans le dossier parent.

## 4. Portée et limites

Ce résultat démontre un reset logiciel reproductible et deux exécutions déterministes du même scénario dans l'environnement MuJoCo utilisé. Il ne démontre pas une répétabilité mécanique ou physique.

Les poses de la voiture restent prescrites cinématiquement aux instants échantillonnés. Il n'y a ni modèle dynamique du véhicule, ni braquage réel, ni contrôleur de suivi, ni détection continue des collisions entre échantillons, ni essai physique. Les limites détaillées du scénario de stationnement restent celles du rapport `tight-bay-slow-parking-scenario-v1.md`.

**Décision :** le critère `ENV-09` — deux passages logiciels comparables avec reset d'état — est satisfait et passe à `DONE`. `ENV-08` reste `PARTIAL` jusqu'à la validation dynamique et physique qui lui manque.
