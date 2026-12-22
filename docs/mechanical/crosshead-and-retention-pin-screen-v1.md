# Dépistage traverse distale et broche de retenue — V1

Date : 14 décembre 2026

## Base de calcul

Charge de comparaison : 6.178 kN, portée transversale 80 mm. Acier S355, E=210 GPa, Fy=355 MPa, FOS comparatif 2 : repère normal 177.5 MPa. Repère indicatif cisaillement broche 0,30 Fy/FOS = 53.25 MPa. Ces valeurs ne sont pas des admissibles normatifs.

## Traverse RHS — poutre simplement appuyée

| Section (mm) | Contrainte (MPa) | Utilisation | Flèche (mm) | Masse 80 mm (kg) |
|---|---:|---:|---:|---:|
| 20x20x2 | 157.0 | 88.4% | 0.0399 | 0.090 |
| 25x24x3 | 75.8 | 42.7% | 0.0160 | 0.162 |
| 30x25x3 | 60.9 | 34.3% | 0.0124 | 0.185 |
| 35x30x3 | 40.9 | 23.0% | 0.0069 | 0.222 |
| 40x30x3 | 36.5 | 20.5% | 0.0062 | 0.241 |
| 40x35x3 | 29.3 | 16.5% | 0.0043 | 0.260 |

Le 25x24x3 mm reste candidat au niveau de la poutre isolée uniquement. Les raccords, charges locales, soudures et torsion ne sont pas vérifiés.

## Sensibilité de la broche de retenue

La poussée maximale de l’actionneur est inconnue. Les efforts ci-dessous sont un balayage paramétrique, pas des charges choisies. Le calcul suppose un double cisaillement idéal et montre aussi le matage sur une seule paroi de 4,5 mm.

| Effort (kN) | Ø (mm) | Cisaillement double (MPa) | Matage 1 paroi (MPa) |
|---:|---:|---:|---:|
| 2.000 | 8 | 19.9 | 55.6 |
| 2.000 | 10 | 12.7 | 44.4 |
| 2.000 | 12 | 8.8 | 37.0 |
| 5.000 | 8 | 49.7 | 138.9 |
| 5.000 | 10 | 31.8 | 111.1 |
| 5.000 | 12 | 22.1 | 92.6 |
| 6.178 | 8 | 61.5 | 171.6 |
| 6.178 | 10 | 39.3 | 137.3 |
| 6.178 | 12 | 27.3 | 114.4 |
| 10.000 | 8 | 99.5 | 277.8 |
| 10.000 | 10 | 63.7 | 222.2 |
| 10.000 | 12 | 44.2 | 185.2 |
| 15.000 | 8 | 149.2 | 416.7 |
| 15.000 | 10 | 95.5 | 333.3 |
| 15.000 | 12 | 66.3 | 277.8 |
| 20.000 | 8 | 198.9 | 555.6 |
| 20.000 | 10 | 127.3 | 444.4 |
| 20.000 | 12 | 88.4 | 370.4 |

## Décision et prochaine porte

Aucun diamètre de broche n’est retenu. Il faut relever la poussée maximale/stall de l’actionneur et définir si la broche traverse deux joues porteuses. L’étude suivante devra intégrer flexion de broche, matage, arrachement au bord, section nette, jeu, choc et énergie cinétique de fin de course.

La traverse 25x24x3 mm reste un candidat, mais ses raccords aux rails et le transfert local des efforts ne sont pas dimensionnés. Pas de fabrication ni de levage de véhicule.

## Fichiers

- Script : simulation/experiments/mechanical-design/crosshead_and_retention_pin_screen_v1.py
- JSON : simulation/results/crosshead_and_retention_pin_screen_v1.json
- CSV : simulation/results/crosshead_and_retention_pin_screen_v1.csv
