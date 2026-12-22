# Dépistage de l'actionnement télescopique V2 — V1

Date : 14 décembre 2026

## 1. Règle de fonctionnement

Le télescope doit se déployer et se rétracter à vide. La charge du véhicule est reprise uniquement après confirmation du positionnement et engagement de verrous mécaniques indépendants. L'actionneur n'est ni un support de levage ni un verrou de maintien.

Le modèle compare trois canaux d'actionnement indépendants, un par interface I1/I2/I3, avec déploiement séquentiel. Il ne sélectionne aucun vérin commercial.

## 2. Masses mobiles estimées

| Interface | Sous-ensemble déplacé | Masse acier-proxy estimée (kg) |
|---|---|---:|
| I1 | Stage_1, Stage_2, Stage_3 | 11.335 |
| I2 | Stage_2, Stage_3 | 7.014 |
| I3 | Stage_3 | 3.071 |

Ces masses sont reconstruites à partir des profils, traverses, tie-webs, bossages et cages de la V2. Elles omettent doublures, visserie, actionneurs, câbles, soudures et accessoires non définis.

## 3. Hypothèses de calcul

- Course relative par étage : 88.632 mm.
- Profil de mouvement : quintique, vitesse et accélération nulles aux deux extrémités.
- Frottement de glissement : μ = 0,05 à 0,30 (sensibilité, non mesuré).
- Inclinaison de l'axe : 0° et 5° (sensibilité).
- Charge latérale parasite à l'extrémité : 0 à 500 N (balayage arbitraire, non spécification).
- Durée de course : 2, 4, 6, 8 ou 10 s.
- Facteur appliqué à la poussée calculée pour former une cible de poussée nominale : 2,0 (filtre interne, pas exigence normative).

Les réactions de guidage proviennent d'un modèle statique simplifié à deux stations, alimenté par les poids propres des pièces et les charges latérales de sensibilité. Les coefficients de frottement ne sont pas attribués à une matière réelle.

## 4. Efforts de poussée — scénarios représentatifs

| Interface | μ | Inclinaison | Charge latérale (N) | Durée (s) | Poussée estimée (N) | Cible avec facteur 2 (N) |
|---|---:|---:|---:|---:|---:|---:|
| I1 | 0.15 | 0° | 0 | 6 | 44.8 | 89.6 |
| I2 | 0.15 | 0° | 0 | 6 | 19.4 | 38.7 |
| I3 | 0.15 | 0° | 0 | 6 | 5.0 | 10.0 |

Cas avec réserve d'alignement (μ=0,15, axe à 5°, charge latérale de sensibilité 100 N, durée 6 s) :

| Interface | Poussée estimée (N) | Cible facteur 2 (N) |
|---|---:|---:|
| I1 | 126.4 | 252.8 |
| I2 | 88.4 | 176.8 |
| I3 | 55.3 | 110.6 |

Scénario conservateur de sensibilité (μ=0,30, axe à 5°, charge latérale 500 N, durée 2 s) :

| Interface | Poussée estimée (N) | Cible facteur 2 (N) | Puissance entrée à la poussée estimée (W) | Puissance entrée à la cible ×2 (W) |
|---|---:|---:|---:|---:|
| I1 | 1087.8 | 2175.5 | 129.12 | 258.24 |
| I2 | 805.8 | 1611.6 | 95.65 | 191.30 |
| I3 | 526.1 | 1052.2 | 62.45 | 124.90 |

La puissance est bornée en multipliant séparément la poussée de pointe et la vitesse de pointe (elles ne coïncident pas nécessairement dans le profil réel). La colonne de droite applique aussi le facteur de service 2 à la force ; elle représente donc une enveloppe très conservatrice de dimensionnement de puissance, pas une puissance mesurée.

## 5. Mouvement sous charge véhicule : interdit

Le rapport de réactions de guidage V2 permet d'illustrer pourquoi l'actionnement est bloqué lorsque le pneu charge le bras. En prenant les réactions aux deux stations comme deux normales opposées, le frottement théorique par interface sous 6,178 kN au patin atteint :

| Interface | μ=0,15 | μ=0,30 |
|---|---:|---:|
| I1 | 10.45 kN | 20.90 kN |
| I2 | 8.12 kN | 16.23 kN |
| I3 | 5.78 kN | 11.56 kN |

Ces valeurs sont uniquement une illustration de frottement sous charge ; elles ne constituent pas des efforts de vérin ni une validation de contact. Elles justifient un interverrouillage indépendant : la séquence ne doit autoriser le déplacement télescopique que lorsque la charge sur le bras est relâchée et confirmée par mesure.

## 6. Énergie cinétique aux butées

La matrice de résultats balaie des distances d'arrêt de 1, 2 et 5 mm aux vitesses de pointe du profil quintique. Ces valeurs représentent l'énergie cinétique de l'ensemble mobile à absorber si une butée était atteinte à la vitesse de pointe. Le principe de commande doit au contraire ralentir et arrêter l'étage avant le contact avec la butée mécanique. La butée reste un secours et doit être dimensionnée pour un défaut de commande, pas à partir de ce seul calcul cinématique.

## 7. Décision provisoire

Conserver trois canaux d'actionnement indépendants comme architecture de calcul, avec extension séquentielle. Viser provisoirement au moins 100 mm de course utile par canal (88,632 mm de déplacement plus une marge géométrique), sous réserve des interfaces de montage et de la course réellement nécessaire.

Ne pas commander de vérin maintenant. Le choix devra comparer poussée nominale, limite de poussée/stall, force-vitesse, course, vitesse, cycle thermique, facteur de service, maintien hors tension, longueur rétractée, diamètre de tige, flambement en compression, articulations de fixation et protection environnementale.

Le courant ou la poussée maximale doivent être limités à une valeur inférieure à la capacité vérifiée des butées et des verrous. Les verrous mécaniques indépendants reprennent les charges en service ; l'actionneur ne doit pas servir de verrou de sécurité.

## 8. Limites

Le modèle de poids propre suppose que les pièces sont à l'horizontale et que leur réaction normale se répartit sur deux stations idéales. Le contact réel des patins, la flexibilité des rails, la torsion, le désalignement, le coincement, le frottement de décollement, les tolérances, la contamination et les pertes de transmission ne sont pas modélisés.

La poussée de levage véhicule (6,178 kN par patin) n'est volontairement pas incluse dans l'effort de déploiement : la séquence impose une extension à vide puis un verrouillage indépendant. Tout mouvement sous charge du véhicule est interdit par cette hypothèse de fonctionnement.

Aucune qualification structurelle, sélection catalogue, fabrication ou utilisation pour lever un véhicule n'est autorisée par cette étude.

## 9. Fichiers

- Script : simulation/experiments/mechanical-design/twin_rail_v2_actuator_force_screen_v1.py
- CSV : simulation/results/twin_rail_v2_actuator_force_screen_v1.csv
- JSON : simulation/results/twin_rail_v2_actuator_force_screen_v1.json
