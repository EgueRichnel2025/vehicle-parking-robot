<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V8 — premier écran FEM sur joint arrondi RHS / selle / cordons explicites

**Date :** 15 décembre 2026  
**Statut :** trois niveaux de maillage calculés ; convergence des déplacements encourageante ; pics locaux de contraintes non convergés ; étude exploratoire uniquement.

## Objet et géométrie calculée

Cette étape transpose le scénario `R_ext = 4,5 mm` de la famille CAO arrondie dans un calcul élastique tridimensionnel avec trois domaines : RHS creux arrondi, selle en U et six segments de soudure explicites. La selle conserve son flanc externe plat et sa couronne plane pour préserver la zone du patch de charge M5 historique à `Y = ±50 mm`, `X=16..20 mm`, `Z=42,5..46,5 mm` (centre `Z=44,5 mm`). Le profil intérieur suit le RHS arrondi au jeu nominal numérique de zéro.

Les hypothèses reprises du dossier historique sont : RHS nominal `76 × 88 × 4,5 mm`, rayon extérieur de scénario `4,5 mm`, longueur de selle selon X `22 mm` (`X=3..25 mm`), patte de soudure `3 mm` non sélectionnée, talon `Z=18 mm`, run-out de scénario `3 mm` par extrémité. Aucune dimension n'est une mesure physique ou une spécification certifiée.

## Formulation et limites numériques

Le calcul réutilise le solveur élastique hexaédrique 8 nœuds du dossier V8 : intégration de Gauss 2×2×2, matrice creuse SciPy, conjugate gradient avec préconditionnement Jacobi diagonal. Les trois corps emploient le même proxy isotrope acier `E=210 000 MPa`, `ν=0,30`. Le RHS et la selle ont des nœuds distincts ; la liaison directe de contact n'est ni collée ni créditée. Seuls les six segments de cordon relient localement les solides.

Les sections de cordons triangulaires utilisent une fraction d'aire exacte pour les cellules coupées par l'hypoténuse, appliquée comme pondération uniforme de rigidité. Les run-outs réduisent continûment la taille de section suivant la loi semi-ellipsoïdale paramétrée de la géométrie. Ce n'est pas un maillage conforme des cordons en tétraèdres.

Point important : le RHS arrondi et la poche de selle sont classés par position du centre des cellules cartésiennes. Les surfaces courbes sont donc approchées par des frontières en escalier ; il ne s'agit pas d'un maillage surfacique conforme au CAD. L'erreur de volume contrôlée ne prouve ni exactitude des courbures, ni qualité des interfaces, ni précision locale des contraintes.

Conditions aux limites : section proximale du RHS bloquée en translation à `X=-40 mm`, extrémité distale libre. Deux répartitions de charge en X sont analysées : toute la charge sur une face latérale (`one_side_full`) et une moitié sur chaque côté (`symmetric_half_each`). La charge élevée historique vaut `2 175,532 N` ; elle est une sensibilité héritée du modèle d'actionneur, pas une poussée nominale, limite, de décrochage ou de choc vérifiée.

## Niveaux de maillage et contrôle des volumes

| Niveau | Taille globale max. | RHS paroi max. | Cordon max. | Éléments actifs | Nœuds | Erreur volume RHS | Selle | Cordons |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| M0 | 2,80 mm | 1,50 mm | 1,50 mm | 29 296 | 38 454 | +0,608 % | −0,234 % | +2,576 % |
| M1 | 2,25 mm | 1,50 mm | 1,00 mm | 54 472 | 69 286 | +0,608 % | −0,234 % | +1,421 % |
| M2 local | 2,25 mm | 1,00 mm | 0,75 mm | 112 898 | 133 966 | +0,086 % | −0,037 % | +0,539 % |

Les erreurs de volume sont comparées aux volumes analytiques des scénarios, y compris les run-outs. Toutes sont inférieures à 5 %. Elles restent un contrôle de comptabilité géométrique, pas un critère de convergence des contraintes.

Une tentative initiale plus fine (taille globale 1,4 mm, paroi 0,9 mm, cordon 0,75 mm ; 180 904 éléments actifs) a été pré-vérifiée mais interrompue pendant l'assemblage lent de la matrice après plus de 23 minutes, sans calcul ni résultat exploitable. L'assembleur a ensuite été optimisé par regroupement unique des tailles d'éléments ; les niveaux M0–M2 ci-dessus utilisent cet assembleur.

## Convergence numérique des deux cas

Tous les cas calculés ont atteint le critère de résidu imposé (`1×10⁻⁸`) et un très faible défaut d'équilibre des forces.

| Niveau | Répartition | Itérations CG | Résidu relatif | Défaut équilibre | Déplacement max. |
|---|---|---:|---:|---:|---:|
| M0 | Un côté plein | 3 630 | 9,99×10⁻⁹ | 6,20×10⁻⁷ % | 0,015130 mm |
| M0 | Symétrique moitié/moitié | 2 776 | 9,99×10⁻⁹ | 1,28×10⁻⁷ % | 0,006035 mm |
| M1 | Un côté plein | 4 214 | 9,58×10⁻⁹ | 2,09×10⁻⁷ % | 0,015367 mm |
| M1 | Symétrique moitié/moitié | 3 133 | 9,86×10⁻⁹ | 1,28×10⁻⁷ % | 0,006179 mm |
| M2 local | Un côté plein | 6 323 | 9,59×10⁻⁹ | 1,22×10⁻⁷ % | 0,015691 mm |
| M2 local | Symétrique moitié/moitié | 4 493 | 9,93×10⁻⁹ | 1,73×10⁻⁷ % | 0,006307 mm |

Entre M1 et M2 local, le déplacement maximal ne varie que de `2,11 %` (un côté) et `2,06 %` (symétrique). Sur ce critère, le comportement global paraît numériquement plus stable que les pics locaux.

## Sensibilité des contraintes

Quelques résultats de référence (contraintes de Von Mises aux points de Gauss, MPa) :

| Niveau / charge | RHS P95 / P99 / max | Selle P95 / P99 / max | Cordon P95 / P99 / max |
|---|---:|---:|---:|
| M0, un côté | 12,60 / 19,90 / 91,87 | 17,60 / 36,77 / 175,76 | 61,80 / 119,90 / 147,90 |
| M1, un côté | 12,83 / 20,67 / 94,43 | 17,35 / 34,72 / 217,01 | 58,50 / 113,71 / 185,52 |
| M2 local, un côté | 13,16 / 21,64 / 137,49 | 17,27 / 33,54 / 244,72 | 58,51 / 112,65 / 225,53 |
| M0, symétrique | 6,92 / 11,97 / 45,07 | 11,52 / 26,29 / 86,20 | 45,24 / 68,67 / 70,22 |
| M1, symétrique | 7,05 / 12,51 / 46,43 | 10,97 / 24,94 / 104,67 | 39,01 / 70,68 / 89,26 |
| M2 local, symétrique | 7,37 / 13,38 / 65,98 | 10,86 / 24,05 / 117,93 | 40,77 / 72,71 / 108,55 |

Le comparateur S355 `355 MPa` et sa division par deux ne sont pas utilisés ici comme admissible de soudure ni comme critère de réussite. Aucun pass/fail n'est calculé ; aucune résistance admissible de cordon n'est attribuée.

### Décision sur la convergence

Entre M1 et M2 local :

- déplacement maximum : variation absolue maximale `2,11 %` ;
- P95 : variation absolue maximale `5,38 %` ;
- P99 : variation absolue maximale `10,38 %` ;
- pic de contrainte : variation absolue maximale `45,60 %`.

Le pic RHS du cas un côté passe de `94,43` à `137,49 MPa`; le pic de cordon de `185,52` à `225,53 MPa`; le pic de selle de `217,01` à `244,72 MPa`. La zone critique se rapproche de l'intersection entre le retour avant, la tangence supérieure du flanc RHS et la zone de transition (`X≈2,6..3,4 mm`, `|Y|≈38,4 mm`, `Z≈39,1..40,3 mm`).

**Conclusion : les maxima locaux ne convergent pas.** Leur croissance est compatible avec une concentration très localisée ou une singularité due à la terminaison/tangence du cordon et à la frontière arrondie en escalier. Il serait trompeur de multiplier les raffinements de la même topologie et de présenter le plus grand pic comme une contrainte physique fiable.

La suite correcte est de définir un rayon réel fini de pied/arrêt du cordon et un raccord continu des trois branches de chaque C, puis de construire un maillage conforme aux surfaces arrondies (ou une formulation de coupe courbe vérifiée). Une comparaison indépendante des interfaces et des volumes de cordon devra précéder un nouveau calcul local. Le rayon du RHS, le jeu, les propriétés de coin et les dimensions réelles restent à sourcer.

## Fichiers et reproduction

- Solveur : `simulation/experiments/mechanical-design/front_arm_v8_rounded_joint_fea_screen_v1.py`
- Comparateur : `simulation/experiments/mechanical-design/compare_front_arm_v8_rounded_joint_fea_meshes_v1.py`
- Résultats M0 : `simulation/results/front_arm_v8_rounded_joint_fea_screen_v1_r4p5_mesh28.json` et `.csv`
- Résultats M1 : `simulation/results/front_arm_v8_rounded_joint_fea_screen_v1_r4p5_mesh225.json` et `.csv`
- Résultats M2 local : `simulation/results/front_arm_v8_rounded_joint_fea_screen_v1_r4p5_mesh225_localfine.json` et `.csv`
- Comparaison : `simulation/results/front_arm_v8_rounded_joint_fea_mesh_comparison_v1.json`
- Pré-vol du maillage fin M1.4 interrompu avant assemblage/solve : `simulation/results/front_arm_v8_rounded_joint_fea_screen_v1_r4p5_mesh14_preflight.json`
- Tests : `tests/test_front_arm_v8_rounded_joint_fea_screen.py`, `tests/test_front_arm_v8_rounded_joint_fea_mesh_comparison.py`

Exemple pour reproduire M0 :

```bash
V8_FEA_MAX_SIZE_MM=2.8 \
V8_FEA_RHS_WALL_MAX_SIZE_MM=1.5 \
V8_FEA_WELD_MAX_SIZE_MM=1.5 \
V8_FEA_CG_MAXITER=12000 \
V8_FEA_CG_RTOL=1e-8 \
V8_FEA_CG_ATOL=1e-9 \
V8_ROUNDED_FEA_OUTPUT_TAG=r4p5_mesh28 \
V8_ROUNDED_FEA_RADIUS_MM=4.5 \
python3 simulation/experiments/mechanical-design/front_arm_v8_rounded_joint_fea_screen_v1.py
```

## Limites et autorisations

La représentation en escalier des profils arrondis, le proxy de rayon intérieur `max(R_ext − t, 0)`, la selle à flancs externes carrés, le jeu nul, la rigidité de liaison parfaite dans les cellules de cordon, l'approximation uniforme des cellules triangulaires, les run-outs idéalisés et les conditions de support sont des simplifications. Les trous/filets M5, boulons, précharge, contact, frottement, jeu réel, HAZ, défauts, contraintes résiduelles, plasticité, flambement local, fatigue, vibration, impact, essai de preuve et second solveur ne sont pas modélisés.

Il s'agit d'un écran numérique exploratoire, non d'un calcul certifié. Le matériau S355 est un proxy ; le chargement de 2,176 kN reste une sensibilité historique. Aucun dimensionnement de soudure, validation structurelle, fabrication, levage de véhicule ou déplacement télescopique sous charge n'est autorisé.
