<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# CAO — Vehicle Parking Robot

Ce répertoire regroupe les scripts de génération, les modèles géométriques exportés, les assemblages véhicule–robot, les paramètres et les rapports de validation du projet.

## Organisation actuelle

- `robot/builders/` : générateurs des composants et configurations du robot.
- `robot/tools/` : outils d'inspection et de rendu spécialisés.
- `robot/specifications/` : paramètres de conception du robot.
- `robot/mechanisms/` : emplacement réservé aux sources et définitions mécaniques natives (CAO paramétrique), lorsqu'elles seront disponibles.
- `vehicle/builders/` et `vehicle/tools/` : générateurs et outils liés au véhicule.
- `vehicle/specifications/` : paramètres du véhicule, enveloppes et références OEM.
- `vehicle/references/` : éléments de traçabilité et preuves documentaires.
- `exports/robot/` et `exports/vehicle/` : géométries exportées (glTF, STL), classées par domaine et mécanisme.
- `assemblies/vehicle-robot/` : scènes d'intégration complètes.
- `reports/robot/` et `reports/vehicle/` : rapports JSON ; les tableaux associés sont rangés dans `reports/robot/data/`.
- `tools/` : outils transversaux, notamment le visualiseur glTF et le convertisseur.

## Visualiser un modèle

Depuis la racine du dépôt :

```bash
python3 cad/tools/view_model.py --help
python3 cad/tools/view_model.py system
python3 cad/tools/view_model.py robot-compact-v2
python3 cad/tools/view_model.py underbody-components
```

Le visualiseur VTK propose des vues interactives. Les modèles disponibles et leurs chemins sont définis dans `cad/tools/view_model.py`.

## Générer des modèles

Exemples depuis la racine du dépôt :

```bash
python3 cad/vehicle/builders/build_vehicle_reference.py
python3 cad/robot/builders/build_robot_retracted.py
python3 cad/robot/builders/build_robot_compact_v2.py
python3 cad/vehicle/builders/build_underbody_component_scene_v1.py
```

Les générateurs doivent respecter la séparation suivante :

- géométrie exportée → `cad/exports/` ou `cad/assemblies/` ;
- paramètres → `cad/robot/specifications/` ou `cad/vehicle/specifications/` ;
- rapports et tableaux → `cad/reports/` ;
- rendus visuels → `assets/renders/`.

Ne pas déposer les nouveaux rapports ou exports directement à la racine de `cad/robot/` ou `cad/vehicle/`.

## Catalogue, unités et limites de validation

Le catalogue et l'inventaire datés dans `docs/mechanical/cad/` constituent des instantanés historiques de l'état antérieur à la migration. Pour connaître les emplacements courants, utiliser l'arborescence ci-dessus, le visualiseur et la matrice `docs/REPOSITORY_MIGRATION_MAP_2026-12-11.csv`.

Les générateurs historiques travaillent généralement dans le repère mécanique du projet (X longitudinal, Y transversal, Z vertical) et en millimètres. Les exports glTF ne sont pas tous convertis vers le repère standard glTF (+Y vertical, distances en mètres). Vérifier le rapport et les métadonnées avant import dans un viewer ou moteur externe. Les STL n'embarquent pas d'unité.

Un rapport `PASS` ou `checks_passed` valide uniquement les contrôles explicitement codés. Il ne prouve pas la résistance, la fatigue, la durée de vie, le dimensionnement moteur, les tolérances de fabrication, la sécurité ni la compatibilité réelle avec un véhicule. Aucun modèle ne doit être considéré comme prêt à fabriquer sans revue et validation d'ingénierie indépendantes.

## Calibrage photo du soubassement

```bash
python3 cad/vehicle/tools/underbody_photo_calibrator.py --self-test
python3 cad/vehicle/tools/underbody_photo_calibrator.py
```

Les mesures enregistrées par l'outil sont proposées par défaut dans `cad/vehicle/measurements/`. La projection XY est approximative ; une seule photo ne permet pas de déduire les hauteurs Z.
