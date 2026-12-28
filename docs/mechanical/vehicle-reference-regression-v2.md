<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Régression complète — référence véhicule et mapping plateformes v2

**Date :** 28 décembre 2026  
**Commit de tête au moment du test :** cd46fe6  
**Résultat :** PASS — 2 524 tests

## Environnement

| Élément | Version |
|---|---|
| Python | 3.14.4 |
| pytest | 9.0.2 |
| MuJoCo | 4.1.0 |
| Rendu | MUJOCO_GL=egl |
| Profil | /home/richnel/.venvs/vehicle-parking-robot-mujoco |

Commande exécutée depuis la racine du dépôt :

    MUJOCO_GL=egl python -m pytest -q tests

Résultat observé :

    2 524 passed in 44.51s
    exit code 0

## Couverture ajoutée par les derniers travaux

La campagne complète inclut notamment les tests d'audit initial des axes du véhicule, de la version Blender dérivée alignée, de l'export GLB, de la conversion glTF +Y-up vers le repère projet +Z-up pour MuJoCo, ainsi que du mapping candidat des huit centres de sièges des deux plateformes.

Les tests dédiés de ces cinq composants avaient également passé séparément : 5 passed in 3.40s.

## Limites conservées

Le statut logiciel PASS ne vaut pas validation de mécanique ni d'usage sur véhicule. La référence Elantra demeure un proxy visuel simplifié ; le GLB importé dans MuJoCo est non collidable ; la transformation des centres de sièges est une proposition de repère seulement. ROB-02 et MOB-01 restent BLOCKED, VEH-04 reste BLOCKED, et P0-02 / P0-04 / VEH-01 restent PARTIAL.

Aucune tolérance de fabrication, charge, pression de contact, dynamique réelle, sécurité, corridor d'insertion ou validation physique n'est approuvée par cette campagne.

## Régression après l'audit des écarts patins ↔ pneus

**Commit de tête au moment du test :** 0a5b77c

La suite complète a été relancée après l'ajout de l'audit des huit centres de sièges :

    MUJOCO_GL=egl python -m pytest -q tests
    2 524 passed in 41.75s
    exit code 0

Les cinq CSV historiques TR24×5 régénérés par cette campagne ont été restaurés exactement depuis Git. Les rapports nouveaux de géométrie véhicule et de mapping ne sont pas inclus dans ces cinq fichiers historiques. Aucun test ne revendique une preuve de fit mécanique ou de contact réel.
