<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Collision proxy CAO du module de levage — V1

Date : 2026-12-10

## Objet

Exporter la géométrie levée du module depuis le générateur CAO. Le générateur
reste la source des dimensions. Les unités CAO (mm) sont converties en mètres
avec le facteur 0,001.

## Géométrie exportée

- 108 primitives : 77 boîtes,
  29 cylindres et
  2 cales maillées.
- Modèle MuJoCo compilé : 110 géométries, sol et pneu compris.
- Centre du pneu : Y=796.5 mm, Z=357.25 mm ;
  rayon=317.25 mm ; largeur=195.0 mm.

Les pièces sont conservées comme géométries distinctes. Les cales sont des
prismes triangulaires maillés et non des boîtes englobantes.

## Contrôles de distance

Distances calculées par mj_geomDistance en configuration statique :

- Six contacts pneu–galets, tolérance ±0.10 mm :
  True.
- Quatre contacts cale–rail de chariot, tolérance ±0.50 mm :
  True.
- Interférences imprévues avec le pneu supérieures à 0,01 mm :
  0.

Résultat global : **PASS**.

### Pneu–galets
- tread_support_roller_1_0_0 : -0.047824 mm
- tread_support_roller_1_0_1 : 0.000001 mm
- tread_support_roller_1_0_2 : -0.047824 mm
- tread_support_roller_1_1_0 : -0.047824 mm
- tread_support_roller_1_1_1 : 0.000001 mm
- tread_support_roller_1_1_2 : -0.047824 mm

### Cales–rails
- lift_wedge_1_0 / wedge_follower_pad_1_0_-40 : -0.000001 mm
- lift_wedge_1_0 / wedge_follower_pad_1_0_40 : -0.000001 mm
- lift_wedge_1_1 / wedge_follower_pad_1_1_-40 : -0.000001 mm
- lift_wedge_1_1 / wedge_follower_pad_1_1_40 : -0.000001 mm

## Écart de repère avec le modèle physique V3

La CAO et le V3 ne peuvent pas encore être fusionnés directement :

- CAO : deux cales à X=±220 mm, translation le long de Y.
- V3 : deux cales à Y=±140 mm, translation le long de X.
- CAO : centre de roue à Y=796,5 mm depuis l'origine du châssis.
- V3 : centre du pneu et origine du châssis au même point.

Le V3 a validé un principe physique simplifié, pas encore la cinématique dans
le repère de l'assemblage CAO. Il faut réaligner le modèle dynamique avant de
revendiquer une validation complète.

## Limites

Proxy géométrique statique uniquement : pas de masses/inerties, articulations,
actionneurs, frottement de filetage détaillé, déformation du pneu ou validation
des contraintes mécaniques. Les boîtiers d'engrenages restent conceptuels.
Les cotes CAO et la voie du véhicule restent des hypothèses.

## Fichiers

- simulation/experiments/dynamics/export_wheel_lift_cad_collision_proxy_v1.py
- simulation/models/wheel_lift_cad_collision_proxy_v1.xml
- simulation/models/assets/wheel_lift_cad_collision_proxy_v1/
- simulation/results/wheel_lift_cad_collision_proxy_summary_v1.json
