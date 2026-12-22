<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V8 — contrôle de cohérence dimensionnelle du joint

**Date :** 15 décembre 2026  
**Statut :** outil préparé ; aucune mesure réelle disponible ; comparaison actuellement indéterminée.

## Objectif

Ce contrôle constitue une étape de lecture des relevés métrologiques avant revue d'ingénierie. Il ne génère pas de CAO et ne relance pas le FEM. Il compare uniquement deux dimensions directement correspondantes dans le contrat de mesure : la largeur extérieure du RHS et l'ouverture de poche de la selle.

La différence calculée est :

`ouverture de poche moyenne − largeur extérieure RHS moyenne`

Les trois observations minimum par dimension sont reprises du validateur métrologique. L'intervalle présenté ajoute de façon conservative les deux incertitudes élargies déclarées :

`différence centrale ± (U_poche + U_RHS)`

Cette addition ne constitue pas un budget complet d'incertitude ni une analyse de tolérances. Elle ne prend pas en compte les datums, la forme locale, les rayons, l'orientation, les déformations, les covariances ou les conditions d'assemblage.

## Interprétation des statuts

- `insufficient_measurements` : au moins une des deux dimensions ne dispose pas de trois observations valides et de ses métadonnées.
- `positive_dimensional_difference_interval` : l'intervalle de différence est entièrement positif.
- `negative_dimensional_difference_interval` : l'intervalle est entièrement négatif.
- `dimensional_difference_interval_crosses_zero` : l'intervalle recoupe zéro ; le signe de la différence n'est pas établi au regard des incertitudes déclarées.
- `invalid_input` : le validateur métrologique a détecté des erreurs.

Même un intervalle entièrement positif ne prouve pas un jeu physique : il s'agit seulement d'une comparaison unidimensionnelle de moyennes. Le contrôle n'attribue aucune tolérance, aucun ajustement acceptable et aucun verdict de conformité.

## Exécution

Depuis la racine du dépôt :

```bash
python3 simulation/experiments/mechanical-design/front_arm_v8_joint_geometry_consistency_v1.py
```

Entrée : `cad/reports/robot/front_arm_v8_joint_metrology_input_v1.json`  
Rapport : `cad/reports/robot/front_arm_v8_joint_geometry_consistency_v1.json`  
Tests : `tests/test_front_arm_v8_joint_geometry_consistency.py`

Le rapport initial attendu est `insufficient_measurements`, puisque le formulaire physique est vide. Les résultats synthétiques des tests ne sont jamais écrits dans le formulaire réel.

## Limites et porte d'entrée

Le contrôle ne compare pas encore les rayons RHS/selle : leurs correspondances géométriques exactes et les datums doivent être établis pendant la revue. Il ne vérifie pas non plus les jeux latéraux, de couronne ou d'extrémité comme critères d'acceptation.

Après saisie des mesures réelles, une personne compétente doit confirmer les références, les correspondances géométriques, la qualité des mesures et l'interprétation des incertitudes. La reconstruction CAO finie, le maillage conforme et une éventuelle nouvelle étude FEM restent des décisions ultérieures.

`fit_acceptance` reste `null`, `fea_restart_authorized` reste `false` et `manufacturing_release_authorized` reste `false` dans tous les rapports. Aucun mouvement télescopique sous charge véhicule et aucun levage ne sont autorisés par cette étude.
