<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V8 — sensibilité géométrique au rayon extérieur du RHS

**Date :** 15 décembre 2026  
**Statut :** étude paramétrique numérique terminée ; aucune mesure physique ; aucune validation du joint.

## Pourquoi cette étude existe

Aucune pièce physique n'est disponible pour relever le rayon extérieur du RHS. Le travail ne doit donc ni remplir artificiellement le formulaire métrologique, ni bloquer toute progression. Cette étude isole une conséquence géométrique de cette inconnue : la hauteur de paroi latérale droite restant disponible pour les retours avant et arrière du cordon en C.

Les valeurs de référence sont reprises des rapports historiques V8 : RHS nominal **76 × 88 × 4,5 mm**, largeur/hauteur/épaisseur de paroi, et patte inférieure de **22 mm** commençant à **Z = 18 mm**. Ce sont des hypothèses de la CAO existante, pas des mesures ou des certificats matière.

## Méthode et équations

Le modèle de sensibilité utilise un profil extérieur rectangulaire à quatre coins arrondis, avec un rayon unique `R` identique aux quatre coins. Pour une hauteur nominale `H = 88 mm` :

- tangence supérieure de la paroi latérale : `Z_t = H/2 − R` ;
- longueur disponible d'un retour vertical : `L_r = max(0, Z_t − 18)` ;
- longueur du chemin total des deux groupes en C : `L_total = 2 × (22 + 2 × L_r)` ;
- volume idéal des cordons triangulaires : `V = L_total × (a²/2)`, avec `a = 3 mm` conservé uniquement comme entrée de l'ancienne étude FEM.

Le balayage explore `R/t = 0 ; 0,5 ; 1 ; 1,5 ; 2 ; 3 ; 4`, où `t = 4,5 mm` est l'épaisseur de paroi nominale héritée du modèle. Ces rapports servent uniquement à répartir des scénarios numériques ; ils ne représentent ni une norme, ni une tolérance, ni une distribution statistique, ni une estimation du rayon réel.

## Résultats

| Rayon extérieur scénario (mm) | Retour vertical disponible par extrémité (mm) | Chemin total des deux groupes (mm) | Volume triangulaire idéal (mm³) |
|---:|---:|---:|---:|
| 0,00 | 26,00 | 148,00 | 666,00 |
| 2,25 | 23,75 | 139,00 | 625,50 |
| 4,50 | 21,50 | 130,00 | 585,00 |
| 6,75 | 19,25 | 121,00 | 544,50 |
| 9,00 | 17,00 | 112,00 | 504,00 |
| 13,50 | 12,50 | 94,00 | 423,00 |
| 18,00 | 8,00 | 76,00 | 342,00 |

À rayon croissant, la partie verticale plane diminue et le chemin géométrique disponible pour les deux retours se raccourcit. Le volume est uniquement une conséquence du produit « longueur × aire triangulaire idéale » ; il ne renseigne pas sur la résistance, la qualité ou l'acceptabilité d'une soudure.

## Incohérence héritée mise en évidence

Le rapport du concept C-weld place le haut des retours à `Z = 39,5 mm`. Pour le RHS de hauteur nominale 88 mm, cette coordonnée implique une tangence à `R = 44 − 39,5 = 4,5 mm`. Elle reproduit exactement les 21,5 mm de longueur de retour, les 130 mm de chemin total et les 585 mm³ de volume idéal du rapport historique.

Cette valeur implicite de 4,5 mm est numériquement égale à l'épaisseur de paroi héritée, mais rien ne démontre que le rayon extérieur réel vaut 4,5 mm. De plus, le modèle RHS du FEA explicite historique utilise des coins vifs et non un profil arrondi conforme à cette tangence. Le chemin C-weld et le modèle FEA ne partagent donc pas une géométrie de coin démontrée équivalente.

**Décision :** ne pas interpréter le cas 4,5 mm comme la géométrie réelle et ne pas relancer le FEA local sur cette base. Il faut d'abord définir une famille de géométries arrondies cohérentes (RHS, selle, cordons et terminaisons), avec chaque rayon clairement identifié comme scénario, puis comparer la convergence des modèles appariés.

## Exécution et fichiers

```bash
python3 simulation/experiments/mechanical-design/front_arm_v8_corner_radius_sweep_v1.py
pytest -q tests/test_front_arm_v8_corner_radius_sweep.py
```

- Calcul : `simulation/experiments/mechanical-design/front_arm_v8_corner_radius_sweep_v1.py`
- Rapport détaillé : `cad/reports/robot/front_arm_v8_corner_radius_sweep_v1.json`
- Tableau CSV : `cad/reports/robot/front_arm_v8_corner_radius_sweep_v1.csv`
- Tests : `tests/test_front_arm_v8_corner_radius_sweep.py`

Le rapport conserve les hypothèses sources, les scénarios, les limites et des drapeaux d'autorisation tous à `false`.

## Limites explicites

L'étude ne construit pas la courbure du cordon sur le coin, ne calcule pas le jeu de poche, la surface de contact, l'accès torche, l'épaisseur locale du coin, la couture du RHS, les profils de pied/racine ou les terminaisons finies. Elle ne calcule aucune contrainte ni aucun déplacement et ne constitue pas une FEA. La patte de 3 mm n'est pas une recommandation de soudage. Aucun dimensionnement, pass/fail, autorisation de fabrication, mouvement télescopique sous charge véhicule ou levage n'en découle.
