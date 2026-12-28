<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Zones de prise en charge et de destination du parking V1

**Date :** 28 décembre 2026  
**Tâche :** `ENV-07`  
**Statut :** `DONE_FOR_SPATIAL_ZONE_DEFINITION_NOT_MISSION_EXECUTION`

## 1. Deux zones distinctes

La scène extérieure distingue désormais une zone de transfert/prise en charge et une place de destination pour la mission de stationnement.

| Zone | ID stable | Centre `(x, y)` | Encombrement | Fonction |
|---|---|---:|---:|---|
| Prise en charge | `PICKUP_EAST_01` | `(7,15 ; -1,80) m` | `4,90 × 2,70 m` | Zone de staging et transfert du véhicule à l'est de l'allée. |
| Destination | `DESTINATION_NORTH_CENTER_01` | `(0,00 ; 3,70) m` | `2,36 × 4,72 m` | Place libre centrale de la rangée nord, entre deux véhicules stationnés. |

Les dimensions sont des paramètres de la scène de démonstration. Elles ne constituent pas une norme de conception de parking ni une preuve de conformité réglementaire.

## 2. Destination dans la scène MuJoCo

La destination correspond à la seule place vacante du plan : index `3`, centre X=`0`, centre Y=`3,70 m`, dans la rangée nord. La taille libre nominale de la place est 2,50 × 5,00 m ; la zone de destination intérieure de 2,36 × 4,72 m laisse une marge visuelle de 0,07 m sur chaque côté et 0,14 m sur chaque extrémité par rapport aux lignes de place.

L'orientation de référence du véhicule est `yaw = π/2 rad`, afin que son axe longitudinal soit aligné avec la profondeur de la place. Cela décrit une pose cible nominale ; ce n'est pas une commande envoyée à un véhicule ni une trajectoire planifiée.

Sept géométries nommées rendent la destination identifiable :

- `destination_zone_pad` : surface intérieure visuelle ;
- `destination_border_x_left`, `destination_border_x_right` ;
- `destination_border_y_front`, `destination_border_y_rear` ;
- `destination_center_marker_x`, `destination_center_marker_y` : croix de référence au centre.

Toutes ces géométries ont `contype=0` et `conaffinity=0`. Elles n'entrent donc pas dans les collisions physiques MuJoCo et ne changent pas l'espace de manœuvre. La zone de prise en charge conserve également des marquages visuels non collidables.

## 3. Configuration et reproductibilité

Les deux zones sont déclarées dans `simulation/scenarios/parking_layout_v1.json`, avec un ID, un centre, une taille et une fonction. La zone destination inclut aussi le rang, l'index de place, l'orientation de référence et les sept noms des géométries visuelles.

Le constructeur `simulation/experiments/scenes/build_parking_scene_v1.py` produit :

- la scène `simulation/worlds/parking_surface_scene_v1.xml` ;
- la configuration `simulation/scenarios/parking_layout_v1.json` ;
- le rapport `simulation/results/parking_scene_validation_v1.json` ;
- le plan PNG versionné `simulation/results/parking_destination_zone_v1/parking_destination_layout_v1.png`.

Reproduction et tests :

```bash
source /home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/activate
MUJOCO_GL=egl python simulation/experiments/scenes/build_parking_scene_v1.py
MUJOCO_GL=egl python -m pytest -q tests/test_parking_destination_zone_v1.py
```

Les trois tests vérifient les coordonnées/identifiants de configuration, l'intégration des géométries dans les limites de la place, l'absence de masques de collision et la compilation de la scène dans MuJoCo.

Résultats : 12/12 contrôles de génération de scène réussis ; 3 tests ciblés réussis.

## 4. Limites

`ENV-07` couvre la définition spatiale des deux zones. Le système ne planifie pas encore le déplacement de l'Elantra entre sa pose initiale, la zone de prise en charge et la destination. Aucun contrôleur de navigation, état de mission, détection d'occupation en temps réel, synchronisation des plateformes, contrôle de levage ni vérification de sûreté n'est validé par ces repères.

Les véhicules voisins restent des modèles paramétriques ; la scène est une référence de démonstration. `ENV-08` reste `PARTIAL` et `NAV-01/02` restent soumis à leurs dépendances ; la présence d'un repère destination ne lève pas le blocage mécanique `ROB-02`.

**Décision :** `ENV-07` passe à `DONE` pour la définition des emplacements de prise en charge et de destination. L'exécution complète de mission et la planification restent des tâches séparées.
