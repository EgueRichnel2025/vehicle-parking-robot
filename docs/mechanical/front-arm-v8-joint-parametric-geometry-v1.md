<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V8 — préparation des profils géométriques paramétriques à partir des mesures

**Date :** 15 décembre 2026  
**Statut :** adaptateur de données et pré-vol géométrique implémentés ; formulaire physique vide ; aucune CAO paramétrique générée.

## Rôle

`front_arm_v8_joint_parametric_adapter_v1.py` transforme le contrat métrologique V8 en paquet de paramètres stationnels pour préparer une future reconstruction CAO. Il ne crée ni solide Blender, ni maillage, ni plan d'usinage et n'utilise aucune cote nominale de l'ancienne CAO comme valeur de secours. Sans relevés complets, les profils restent `null`.

## Données transmises

Le RHS conserve, à chaque station nommée, largeur et hauteur extérieures, les quatre épaisseurs de paroi et les quatre rayons extérieurs. La selle conserve l'ouverture, la profondeur et les deux rayons intérieurs par station. Les cinq jeux d'interface et les sept caractéristiques du profil de cordon sont conservés avec leurs observations, méthode, instrument et incertitude.

Les champs d'une même section doivent partager exactement les mêmes noms de stations. Les mesures locales ne sont pas moyennées ; les bornes `valeur ± incertitude élargie` sont conservées. Aucun `X` longitudinal n'est déduit des chaînes `front`, `mid` ou `rear`.

## Pré-vol géométrique

L'outil contrôle des conditions nécessaires à une section RHS arrondie non auto-intersectée : sommes des rayons adjacents comparées aux dimensions extérieures, et sommes des épaisseurs opposées laissant une dimension intérieure positive. Les bornes supérieures d'incertitude des rayons/épaisseurs sont comparées aux bornes inférieures des dimensions extérieures.

Ces contrôles ne valident pas une CAO complète. Ils ne déterminent pas l'épaisseur dans les coins, les transitions plat/coin, les rayons intérieurs du tube, le profil de fabrication, les déformations ou les jeux acceptables. Les rayons de poche ne sont pas inférés automatiquement à partir des rayons RHS.

Une provenance de pièce, une identification matière, le contexte de mesure, l'opérateur et une date ISO sont requis. Le paquet `geometry_parameters_ready_for_engineering_review` n'autorise toujours pas la génération CAO : `geometry_build_authorized` reste `false` jusqu'à revue des datums, correspondances stationnelles, coordonnées X, profils et jeux.

## Exécution

```bash
python3 simulation/experiments/mechanical-design/front_arm_v8_joint_parametric_adapter_v1.py
```

Entrée : `cad/reports/robot/front_arm_v8_joint_metrology_input_v1.json`  
Rapport : `cad/reports/robot/front_arm_v8_joint_parametric_geometry_v1.json`  
Tests : `tests/test_front_arm_v8_joint_parametric_adapter.py`

Le rapport courant attend les mesures physiques. Les données synthétiques des tests restent confinées aux tests et ne sont jamais injectées dans le formulaire réel.

## Suite

Après saisie des mesures, revue des datums et attribution des coordonnées X, un générateur Blender séparé pourra être construit pour les profils approuvés. Il faudra vérifier la CAO obtenue par rapport aux relevés, photographies et assemblage à blanc avant une nouvelle étude FEM. Aucun dimensionnement, pass/fail, libération de fabrication, mouvement télescopique sous charge véhicule ou levage n'est autorisé par cette étape.
