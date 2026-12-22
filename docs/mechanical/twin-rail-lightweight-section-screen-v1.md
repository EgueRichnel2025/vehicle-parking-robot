# Pré-dépistage d'allègement des profils twin-rail V1

Date : 14 décembre 2026

Statut : calcul analytique de comparaison uniquement, pas une validation structurelle.

## Base de charge et critères

- Charge de dépistage sur une semelle : 6178.2 N (420 kg provisoires par coin × g × 1,5). Non mesurée.
- Référence : S355, E=210 GPa, Fy=355 MPa, contrainte de comparaison 177.5 MPa (FOS de comparaison 2).
- Flèche comparée à L/250 comme critère interne, non comme exigence réglementaire.
- Flambement local estimé par plaque plate simplement appuyée, k=4 ; non équivalent à une classification normative.

## Résumé

- Configurations examinées : 625.
- Configurations répondant aux critères de dépistage et aux doublures : 36.
- Masse de référence : 16.546 kg par bras pour les huit profils.

| Configuration | Épaisseurs Base / S1 / S2 / S3 (mm) | Masse profils/bras | Gain vs référence | Dépistage |
|---|---:|---:|---:|---|
| Référence | 5.0, 4.5, 4.5, 5.0 | 16.546 kg | 0 % | PASS |
| 4p5_3p5_4p0_4p0 | 4.5, 3.5, 4.0, 4.0 | 14.233 kg | 14.0 % | PASS |

## Variante la plus légère satisfaisant le dépistage

Épaisseurs Base / Stage 1 / Stage 2 / Stage 3 = 4.5, 3.5, 4.0, 4.0 mm.
Masse des huit profils par bras : 14.233 kg, gain 14.0 %.

| Section | Contrainte flexion (MPa) | Flèche (mm) | L/250 (mm) | Flambement flange élastique (MPa) |
|---|---:|---:|---:|---:|
| Base | 115.3 | 1.419 | 2.256 | 4132 |
| Stage_1 | 170.2 | 1.523 | 1.752 | 3873 |
| Stage_2 | 165.6 | 0.897 | 1.248 | 8873 |
| Stage_3 | 168.4 | 0.402 | 0.744 | 17969 |

| Interface | Doublure requise (mm) | Jeu visé (mm) |
|---|---:|---:|
| I1 | 2.00 | 0.50 |
| I2 | 1.70 | 0.30 |
| I3 | 1.20 | 0.30 |

## Limites

La recherche optimise uniquement la masse théorique des profils. Elle ne vérifie pas la torsion, le cisaillement combiné, le flambement normatif, la stabilité de l'assemblage, les joints, les soudures, les crossheads, les butées, les actionneurs, la fatigue, le contact réel des doublures ou le véhicule complet. Le résultat ne constitue ni une charge admissible, ni une autorisation de fabrication ou de levage.

Fichiers générés :
- simulation/results/twin_rail_lightweight_section_screen_v1.json
- simulation/results/twin_rail_lightweight_section_screen_v1.csv


## Arbitrage de variante pour la suite CAO

Le classement brut a identifié une variante minimale de 14,233 kg par bras (−13,98 %), mais son utilisation maximale en flexion atteint 95,9 % de la contrainte de comparaison S355/FOS2. Elle n'est pas retenue pour la CAO suivante.

Un second classement applique un seuil interne de préférence de 90 % d'utilisation en flexion (ce seuil n'est ni une norme ni un admissible de conception). Le candidat le plus léger sous ce seuil utilise des parois Base/Stage1/Stage2/Stage3 de 4,5/4,0/4,5/4,5 mm, pèse 15,298 kg par bras et économise 7,54 % des masses de profils. L'utilisation maximale est 87,4 % et la flèche maximale reste sous le critère interne L/250. Les doublures géométriques requises pour conserver les jeux nominaux sont 2,0 / 1,2 / 0,7 mm aux interfaces I1/I2/I3.

Ce compromis est proposé pour une révision CAO indépendante uniquement. Le seuil de 90 % est un filtre de présélection; le calcul reste celui de membres isolés. Les parois amincies et doublures plus épaisses n'ont pas été réintégrées dans la scène V1, ni qualifiées en torsion, flambement, contact, joints, fatigue ou assemblage multi-étages.

Voir docs/mechanical/twin-rail-lightweight-tradeoff-v1.md et simulation/results/twin_rail_lightweight_tradeoff_v1.json. Aucun changement à la scène V1, aucun commit/push.
