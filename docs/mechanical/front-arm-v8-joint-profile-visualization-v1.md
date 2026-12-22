<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V8 — générateur de profils mesurés pour revue CAO

**Date :** 15 décembre 2026  
**Statut :** générateur et porte de revue implémentés ; génération actuellement bloquée car aucune mesure réelle n'a été saisie.

## Périmètre exact

Le générateur Blender `build_front_arm_v8_joint_profile_scene_v1.py` construit une scène indépendante contenant uniquement :

- les contours extérieurs du RHS arrondis, section par section ;
- les lignes ouvertes de la poche intérieure de selle, section par section.

Ce ne sont pas des solides. Le générateur n'infère pas le contour intérieur du tube, l'épaisseur dans les coins, l'enveloppe extérieure de la selle, les cordons ou les surfaces de contact. Il ne crée aucune géométrie de fabrication et ne réalise aucune FEA.

Les fonctions géométriques indépendantes de Blender sont dans `front_arm_v8_joint_profile_geometry_v1.py`. Les profils arrondis conservent les quatre rayons RHS mesurés ; le contour en U conserve les deux rayons intérieurs mesurés de la poche.

## Porte d'entrée de revue

Le générateur exige les deux fichiers :

1. `cad/reports/robot/front_arm_v8_joint_parametric_geometry_v1.json`, issu de l'adaptateur métrologique et contenant 27/27 mesures complètes, un pré-vol géométrique réussi et l'empreinte SHA-256 de l'entrée ;
2. `cad/reports/robot/front_arm_v8_joint_geometry_review_gate_v1.json`, qui doit correspondre à cette empreinte et contenir un statut explicite `approved_for_profile_visualization_only`.

La porte exige le nom/ID, le rôle et la date ISO du relecteur, une coordonnée X unique par station dans le même ordre que le paquet, et une transformation RHS-vers-selle explicite (translation en mm et rotations en degrés). La transformation est appliquée au contour RHS ; le repère de la selle sert de repère de référence.

Le fichier fourni est volontairement en attente de revue. Il ne faut pas remplacer ses champs `null` par des valeurs supposées. La validation du fichier est un contrôle logiciel de cohérence, pas une signature cryptographique ni une qualification de la compétence du relecteur. L'approbation doit être donnée par une personne compétente disposant des plans, pièces et relevés réels.

## Exécution

Diagnostic sans Blender :

```bash
python3 simulation/experiments/mechanical-design/front_arm_v8_joint_profile_geometry_v1.py
```

Génération lorsque le paquet et la porte sont dûment renseignés :

```bash
blender -b --python simulation/experiments/mechanical-design/build_front_arm_v8_joint_profile_scene_v1.py -- \
  --package cad/reports/robot/front_arm_v8_joint_parametric_geometry_v1.json \
  --gate cad/reports/robot/front_arm_v8_joint_geometry_review_gate_v1.json
```

Sortie prévue : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_measured_profile_visualization_v1.blend` et rapport `cad/reports/robot/front_arm_v8_joint_profile_scene_v1.json`.

Le script part d'une scène Blender vide et n'ouvre ni ne modifie les scènes originales V7/V8. En cas de porte absente, incomplète ou non concordante avec le hash d'entrée, il s'arrête avant de créer ou sauvegarder la scène.

## Tests et limites

`tests/test_front_arm_v8_joint_profile_geometry.py` teste les arcs de contour, les rayons qui se chevauchent, les ouvertures de poche impossibles, le blocage de la porte et le paquet de courbes en mode synthétique. Les fixtures synthétiques sont uniquement des données de test ; elles ne sont pas des mesures de la pièce.

Même si la visualisation est générée, elle ne prouve ni le jeu réel, ni l'absence d'interférence sur toute la longueur, ni la fabricabilité. Aucune acceptation d'ajustement, autorisation FEA, qualification de soudure, libération de fabrication, opération télescopique sous charge véhicule ou levage ne découle de cette scène.
