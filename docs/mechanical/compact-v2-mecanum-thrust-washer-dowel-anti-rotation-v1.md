<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 Mecanum — écran conceptuel des goupilles anti-rotation de rondelle de poussée V1

**Date :** 31 décembre 2026  
**Statut :** GEOMETRY_ONLY_ANTI_ROTATION_CONCEPT_SCREEN_NOT_SELECTED  
**Décision :** aucun matériel, support, épaulement, goupille ou motif de perçage n'est sélectionné. Un épaulement théorique OD 12,10 mm apporte 0,025 mm de marge radiale nominale autour de la rondelle OD 12,05 mm. Cinq enveloppes de goupilles/trous franchissent les seuils géométriques idéalisés de recouvrement sur les 144 extrémités, mais leur résistance et leur intégration ne sont pas établies.

## 1. Objet et architecture étudiée

L'étude prolonge l'écran des faces de support V1. Elle examine une immobilisation positive de la rondelle stationnaire par de petites goupilles cylindriques qui émergent de la face du support fixe et entrent dans des trous correspondants de la rondelle. Le modèle conceptuel comporte :

- une rondelle annulaire théorique ID 8,10 / OD 12,05 mm ;
- une ou plusieurs goupilles sur un cercle de position de rayon 5,10 mm ;
- des trous traversants de rondelle avec 0,10 mm de jeu diamétral par rapport aux goupilles ;
- une hauteur de goupille de 0,06 mm ;
- un épaulement annulaire de support dont l'OD est comparé à 12,00 / 12,05 / 12,10 mm.

Ce concept vise seulement à empêcher une rotation continue de la rondelle autour de l'axe du galet. Il ne constitue ni une retenue axiale de la bague tournante dans le galet, ni une retenue du pin fixe, ni une définition du porte-roue.

L'audit est calculé à partir des 144 sites déjà reconstruits dans simulation/results/compact_v2_mecanum_thrust_washer_support_face_envelope_v1.csv. Il ne modifie ni ne réexporte la scène Blender.

## 2. Base et hypothèses

| Paramètre | Valeur / origine |
|---|---:|
| Galets / pins / extrémités de support | 72 / 72 / 144 |
| Ensembles de roues | 8 |
| Jeu galet-face interne du support mesuré | 0,249915–0,249989 mm |
| Alésage de face du support proxy | 8,08853045 mm |
| OD actuel de face du support proxy | 12,00 mm |
| Rondelle théorique | ID 8,10 / OD 12,05 mm |
| Épaisseurs examinées | 0,10 / 0,125 mm |
| Tolérance d'épaisseur hypothétique | ±0,02 mm |
| Tolérance de jeu par extrémité héritée | ±0,05 mm |
| Rayon de position des goupilles | 5,10 mm |
| Hauteur de goupille hypothétique | 0,06 mm |
| Jeu diamétral trou/goupille | 0,10 mm |

Les dimensions de la rondelle, les tolérances et la hauteur des goupilles sont des paramètres d'étude hérités ou choisis pour le dépistage ; ils ne proviennent pas d'un plan de fabrication. Les dimensions de bague utilisées pour la couverture de face restent les extrêmes catalogue précédemment référencés : OD minimum 12,05 mm et ID maximum 8,025 mm.

## 3. Motifs paramétriques

| Motif | Goupilles | Trous | Marge radiale minimale du trou au bord annulaire de rondelle |
|---|---:|---:|---:|
| SINGLE_DOWEL_0.40_0.50 | 1 × Ø0,40 | 1 × Ø0,50 | 0,675 mm |
| SINGLE_DOWEL_0.50_0.60 | 1 × Ø0,50 | 1 × Ø0,60 | 0,625 mm |
| DUAL_DOWEL_0.35_0.45 | 2 × Ø0,35 | 2 × Ø0,45 | 0,700 mm |
| DUAL_DOWEL_0.40_0.50 | 2 × Ø0,40 | 2 × Ø0,50 | 0,675 mm |
| TRIPLE_DOWEL_0.20_0.30 | 3 × Ø0,20 | 3 × Ø0,30 | 0,775 mm |
| TRIPLE_DOWEL_0.25_0.35 | 3 × Ø0,25 | 3 × Ø0,35 | 0,750 mm |
| TRIPLE_DOWEL_0.30_0.40 | 3 × Ø0,30 | 3 × Ø0,40 | 0,725 mm |

Les motifs à deux et trois goupilles sont uniformément répartis sur le cercle de rayon 5,10 mm. Le calcul soustrait l'aire cumulée des trous aux aires idéales de recouvrement entre rondelle, support et face de bague. Les trous sont tous placés dans l'anneau de contact théorique ; aucune tolérance de position ou erreur d'assemblage n'est appliquée.

## 4. Écran des épaulements

| OD théorique de l'épaulement | Marge radiale par rapport à la rondelle OD 12,05 | Résultat d'enveloppe |
|---:|---:|---|
| 12,00 mm | −0,025 mm | La rondelle dépasse du support ; aucun motif ne passe l'écran complet |
| 12,05 mm | 0,000 mm | Pas de débord nominal ; cinq motifs passent |
| 12,10 mm | +0,025 mm | Marge positive de 0,025 mm ; cinq motifs passent |

L'OD 12,10 mm est donc requis pour obtenir la marge radiale positive de 0,025 mm étudiée. Ce diamètre est une hypothèse de modification du support, pas une cote déjà présente dans la scène ou une décision de conception.

## 5. Résultats de couverture avec l'OD 12,10 mm

La couverture est calculée après déduction des trous de rondelle. Les pourcentages ci-dessous sont des intersections d'aires idéales, pas des surfaces de contact sous charge.

| Motif | Rondelle soutenue par la face du support | Face minimale de bague couverte | Seuils géométriques de 98 % |
|---|---:|---:|---|
| SINGLE_DOWEL_0.40_0.50 | 99,686 % | 98,194 % | Passe |
| SINGLE_DOWEL_0.50_0.60 | 99,548 % | 98,058 % | Passe |
| DUAL_DOWEL_0.35_0.45 | 99,491 % | 98,002 % | Passe de très peu |
| DUAL_DOWEL_0.40_0.50 | 99,372 % | 97,884 % | Échoue sur la face de bague |
| TRIPLE_DOWEL_0.20_0.30 | 99,661 % | 98,169 % | Passe |
| TRIPLE_DOWEL_0.25_0.35 | 99,538 % | 98,048 % | Passe |
| TRIPLE_DOWEL_0.30_0.40 | 99,397 % | 97,909 % | Échoue sur la face de bague |

Les cinq motifs qui passent sont identiques pour les deux épaisseurs examinées et sur les 144 sites. La configuration duale Ø0,35 / trous Ø0,45 mm se situe à peine au-dessus du seuil de couverture de bague de 98 % ; ce résultat est particulièrement sensible à des tolérances géométriques qui ne sont pas modélisées.

Le rayon des trous et le jeu diamétral de 0,10 mm donnent un jeu radial théorique de 0,05 mm et une liberté angulaire unilatérale d'environ 0,562° autour de l'axe du galet, soit environ 1,123° crête-à-crête. Ce jeu est une estimation cinématique simple ; les vibrations, bruits, impacts, fretting, usure et déformations ne sont pas étudiés.

## 6. Jeux axiaux et sensibilité de cisaillement

La hauteur de goupille de 0,06 mm reste sous l'épaisseur minimale illustrative de la rondelle :

| Épaisseur nominale | Épaisseur minimale après −0,02 mm | Dégagement nominal de l'extrémité de goupille au-dessus de la face supérieure minimale |
|---:|---:|---:|
| 0,10 mm | 0,08 mm | 0,02 mm |
| 0,125 mm | 0,105 mm | 0,045 mm |

Avec les tolérances de jeu héritées, le jeu axial résiduel minimal par extrémité demeure positif dans le modèle : environ 0,0799 mm pour l'épaisseur 0,10 mm et 0,0549 mm pour 0,125 mm. Ces valeurs ne remplacent pas une chaîne de cotes contrôlée incluant planéité, faux-rond, position des goupilles, épaisseur réelle et déformation.

Une sensibilité de cisaillement a été calculée pour des couples arbitraires de 0,01 / 0,05 / 0,10 N·m. À 0,10 N·m :

| Motif | Cisaillement nominal par goupille si partage égal | Borne illustrative si une seule goupille prend tout le couple |
|---|---:|---:|
| SINGLE_DOWEL_0.40_0.50 | 156 MPa | 156 MPa |
| SINGLE_DOWEL_0.50_0.60 | 99,9 MPa | 99,9 MPa |
| DUAL_DOWEL_0.35_0.45 | 101,9 MPa | 203,8 MPa |
| DUAL_DOWEL_0.40_0.50 | 78,0 MPa | 156,0 MPa |
| TRIPLE_DOWEL_0.20_0.30 | 208,0 MPa | 624,1 MPa |
| TRIPLE_DOWEL_0.25_0.35 | 133,1 MPa | 399,4 MPa |
| TRIPLE_DOWEL_0.30_0.40 | 92,5 MPa | 277,4 MPa |

Ces contraintes sont des rapports force/section nominale simplifiés, pas des admissibles ni des facteurs de sécurité. Le partage égal entre plusieurs goupilles est une hypothèse ; la borne « une seule goupille prend tout » met en évidence la sensibilité au jeu et aux erreurs de position. Les valeurs de couple sont arbitraires et ne correspondent à aucun effort de service mesuré ou approuvé. Aucun choix ne peut être fait sur la seule base de ces chiffres.

## 7. Décision et portes ouvertes

Le dépistage montre qu'un concept à goupille(s) peut théoriquement empêcher la rotation continue d'une rondelle, avec cinq enveloppes qui respectent les seuils géométriques idéalisés lorsque l'OD de support est au moins 12,05 mm. L'OD 12,10 mm procure en plus la marge radiale nominale positive de 0,025 mm recherchée.

Cependant, le support actuel reste un proxy de face annulaire OD 12,00 mm ; il n'est pas un porte-roue structurel connecté. Augmenter le diamètre de l'épaulement et y intégrer des bossages/goupilles impose une géométrie réelle, des transitions de matière et un chemin de charge jusqu'au châssis. Rien de cela n'a été démontré. Les trous et goupilles n'ont pas été construits en solides ni vérifiés par booléens, tolérances, accès d'assemblage ou essai.

Avant toute sélection, il faut notamment établir :

1. un porte-support stationnaire connecté et son ancrage au châssis ;
2. les dessins contrôlés de l'épaulement, des goupilles et de la rondelle, avec tolérances de position ;
3. la matière, la dureté, l'état de surface et les tolérances réelles de la rondelle et des goupilles ;
4. le couple résistant réel, le cisaillement, la flexion des goupilles, la pression de matage dans les trous et la fatigue ;
5. la retenue positive de la bague tournante dans le galet dans les deux directions ;
6. la lubrification, l'usure, la température, les débris et la stratégie d'inspection/remplacement ;
7. l'accès des outils, la séquence de montage et le contrôle physique des 144 emplacements.

**ROB-02 et MOB-01 restent BLOCKED.** Aucun support, rondelle, matériau, goupille ou motif de trous n'est sélectionné. Aucune FEA, capacité de poussée, durée de vie, fabrication ou opération chargée n'est autorisée par cet écran.

## 8. Reproduction et artefacts

Commande de reproduction :

    python3 simulation/experiments/mechanical-design/screen_compact_v2_mecanum_thrust_washer_dowel_anti_rotation_v1.py
    python3 -m pytest -q tests/test_mecanum_thrust_washer_dowel_anti_rotation_v1.py

- Script : simulation/experiments/mechanical-design/screen_compact_v2_mecanum_thrust_washer_dowel_anti_rotation_v1.py
- JSON : simulation/results/compact_v2_mecanum_thrust_washer_dowel_anti_rotation_v1.json
- CSV : simulation/results/compact_v2_mecanum_thrust_washer_dowel_anti_rotation_v1.csv
- Tests : tests/test_mecanum_thrust_washer_dowel_anti_rotation_v1.py
- Source géométrique amont : docs/mechanical/compact-v2-mecanum-thrust-washer-support-face-envelope-v1.md
- Source des cotes de poussée/bague : simulation/results/compact_v2_mecanum_pin_axial_retention_thrust_screen_v1.json

