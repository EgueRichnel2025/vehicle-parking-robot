<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Optimisation géométrique préliminaire d'une échelle à broches traversantes — V1

Date : 20 décembre 2026  
Statut : **étude paramétrique de géométrie et de contraintes nominales ; aucune broche, aucun rail et aucune dimension ne sont sélectionnés ou libérés.**

## 1. Objectif

L'étude précédente a montré qu'un pas de 20 mm laisse tomber le chariot d'environ 20,5 mm lorsqu'un seul rail reste disponible. Cette itération explore un pas plus court et ajoute un dépistage de flexion de broche, absent de la première comparaison.

Le système conceptuel reste une échelle de trous dans un rail fixe et une broche traversante portée en double cisaillement par une chape mobile. Deux canaux séparés sont envisagés, mais **le cas dimensionnant de la grille suppose qu'un seul canal reprend tout l'évènement**. Aucun partage 50/50 entre les deux côtés n'est crédité.

## 2. Base de charge

La charge énergétique reste le scénario historique non vérifié :

- véhicule supposé : 1 600 kg ;
- fraction statique avant : 60 % ;
- deux roues avant ;
- facteur dynamique supposé : 1,50 ;
- masse équivalente par roue : 720 kg ;
- charge de roue calculée : **7 063,2 N**.

Le pic de 34 234,805 N issu du prototype MuJoCo à un cliquet actif est conservé uniquement comme contexte. Il n'est pas substitué à la charge de roue dans le bilan énergétique. La masse et la répartition réelle du véhicule cible doivent être vérifiées.

## 3. Paramètres balayés

| Paramètre | Valeurs |
|---|---|
| Pas entre trous | 6, 8, 10, 12, 16, 20 mm |
| Perte de mouvement d'engagement cumulée | 0,10 ; 0,25 ; 0,50 ; 1,00 mm |
| Déformation supposée à l'arrêt | 0,5 ; 1 ; 2 ; 5 mm |
| Diamètre de broche | 4, 5, 6, 8, 10, 12, 16 mm |
| Épaisseur de rail | 6, 8, 10, 12, 16 mm |
| Largeur de rail | 40, 60, 80 mm |
| Jeu latéral broche / joues de chape pour le modèle de flexion | 0,5 mm par côté |

Le balayage compte **12 960 cas**, dont 6 480 cas de défaut d'un rail.

La « perte de mouvement d'engagement » est un budget global de battement et de déclenchement. Ce n'est pas le jeu diamétral entre le trou et la broche. Le jeu diamétral réel influe sur le contact local et doit être défini séparément par une étude de tolérances et de fabrication.

## 4. Capture et énergie d'arrêt

Dans le cas d'un rail défaillant, le canal restant doit attendre le prochain trou de son propre rail. La chute libre maximale est donc modélisée comme :

[
s = p + c
]

où (p) est le pas des trous et (c) la perte de mouvement d'engagement cumulée.

Pour deux rangées décalées et toutes deux disponibles, le meilleur intervalle géométrique idéal est modélisé par :

[
s = p/2 + c
]

Cette demi-course ne vaut pas en défaut d'un rail : le pas complet revient alors.

L'énergie potentielle et la force moyenne de freinage sont calculées par :

[
E = P s
]

[
F_{moy} = Pleft(1 + rac{s}{delta}ight)
]

avec (P=7,063,2,N) et (delta) la déformation supposée de l'arrêt. (F_{moy}) est une force moyenne issue d'un bilan de travail ; ce n'est pas le pic d'impact.

## 5. Modèles de dépistage mécanique ajoutés

Le rail survivant et sa broche prennent la totalité de l'effort moyen du cas de défaut.

| Mode | Dépistage nominal |
|---|---|
| Cisaillement broche | Deux plans idéaux de cisaillement |
| Flexion broche | Poutre simplement appuyée entre deux joues, charge centrale distribuée sur l'épaisseur du rail |
| Matage du trou | Force complète divisée par diamètre de broche × épaisseur du rail |
| Section nette du rail | Force divisée par (largeur − diamètre du trou) × épaisseur |
| Arrachement entre trous | Deux ligaments de cisaillement nominaux de longueur (pas − diamètre) |

La flexion de broche est une approximation de premier ordre : le moment retenu vaut (F(t+4g)/8), avec (t) l'épaisseur du rail et (g) le jeu latéral d'un côté. Elle représente un chargement central réparti entre les faces intérieures des joues. La géométrie réelle du pivot, les contacts, les déformations et les réactions locales doivent être analysés en 3D avant toute décision.

Un filtre géométrique exploratoire signale les cas où le ligament entre trous est inférieur à 0,5 diamètre de broche ou le ligament latéral inférieur à un diamètre. Ce filtre n'est ni une norme, ni une règle de conception, ni une preuve de résistance.

## 6. Résultats globaux

| Indicateur, cas un rail actif | Résultat |
|---|---:|
| Nombre de cas | 6 480 |
| Configurations satisfaisant le filtre géométrique exploratoire | 5 040 |
| Chute libre balayée | 6,1 à 21,0 mm |
| Effort moyen d'arrêt balayé | 15,68 à 303,72 kN |

La plage très large provient du pas, de la perte d'engagement et de la déformation d'arrêt supposée. Une déformation plus grande diminue la force moyenne au prix d'une course d'arrêt plus importante. Il ne faut pas choisir arbitrairement 5 mm de déformation sans vérifier l'enveloppe disponible, la stabilité du chariot et les conséquences sur le véhicule.

## 7. Deux cas de référence à comparer

### 7.1 Géométrie précédemment étudiée

Pas 20 mm, broche Ø12 mm, rail 80 × 8 mm, perte d'engagement 0,5 mm, déformation d'arrêt 1 mm :

| Grandeur | Résultat |
|---|---:|
| Chute libre | 20,5 mm |
| Énergie | 144,80 J |
| Force moyenne d'arrêt | 151,86 kN |
| Cisaillement moyen de broche | 671 MPa |
| Flexion nominale de broche | 1 119 MPa |
| Matage moyen du trou | 1 582 MPa |
| Section nette du rail | 279 MPa |
| Arrachement moyen entre trous | 1 186 MPa |

L'ajout de la flexion fait apparaître un mode de sollicitation supplémentaire ; il ne réduit pas les problèmes de matage et d'arrachement déjà visibles.

### 7.2 Exemple à pas réduit

Pas 8 mm, broche Ø5 mm, rail 60 × 12 mm, perte d'engagement 0,25 mm, déformation d'arrêt 1 mm :

| Grandeur | Résultat |
|---|---:|
| Chute libre | 8,25 mm |
| Énergie | 58,27 J |
| Force moyenne d'arrêt | 65,33 kN |
| Cisaillement moyen de broche | 1 664 MPa |
| Flexion nominale de broche | 9 317 MPa |
| Matage moyen du trou | 1 089 MPa |
| Section nette du rail | 99 MPa |
| Arrachement moyen entre trous | 907 MPa |

Ce cas réduit sensiblement la chute, mais la petite broche devient très fortement sollicitée en flexion et cisaillement. Il **n'est pas un candidat dimensionné**. Il illustre pourquoi réduire seulement le pas peut déplacer le problème vers la broche et les surfaces de contact.

## 8. Lecture du front de compromis

Pour une comparaison commune à 0,25 mm de perte d'engagement et 1 mm de déformation, l'étude conserve les cas non dominés entre chute libre et contrainte nominale maximale des cinq dépistages.

Le front obtenu met en évidence le compromis suivant :

- pas 6 mm, broche Ø4 mm, rail 6 mm : chute 6,25 mm, flexion nominale de broche autour de 8 150 MPa ;
- pas 8 mm, broche Ø5 mm, rail 6 mm : chute 8,25 mm, flexion autour de 5 324 MPa ;
- pas 12 mm, broche Ø8 mm, rail 6 mm : chute 12,25 mm, contrainte nominale maximale autour de 1 950 MPa ;
- pas 20 mm, broche Ø12 mm, rail 10 mm : chute 20,25 mm, contrainte nominale maximale autour de 1 327 MPa.

Ces exemples ne sont pas des recommandations. Aucun matériau ni aucune contrainte admissible n'est défini ; ces valeurs ne permettent donc pas de déclarer un cas conforme ou non conforme à une norme de résistance. Le classement ne fait que montrer le compromis géométrique entre course de capture et sollicitations nominales.

## 9. Conclusion technique provisoire

La broche traversante reste un principe positif intéressant sur le plan cinématique, mais la version « petite broche + trous rapprochés » n'est pas automatiquement favorable. Le gain de course augmente la force moyenne d'arrêt si la déformation disponible reste faible, puis cette force se répercute sur la flexion de broche, le cisaillement, le matage et les ligaments du rail.

La prochaine étape ne doit donc pas être de figer le diamètre d'une broche. Elle doit d'abord établir :
1. la chute maximale acceptable en défaut d'un rail ;
2. la course d'arrêt réellement disponible ;
3. le chemin de charge et le jeu de la broche dans sa chape ;
4. la manière d'absorber l'énergie d'arrêt sans reporter tout le choc sur un axe court.

Une broche accompagnée d'un élément d'absorption d'énergie ou d'une retenue progressive pourrait être étudiée comme architecture hybride, mais il faut concevoir et simuler ce mécanisme avant d'affirmer qu'il améliore la sécurité.

## 10. Limites

- Charge de roue héritée d'hypothèses non vérifiées.
- Force d'arrêt moyenne énergétique, pas de prédiction de pic.
- Demi-pas décalé seulement dans le cas idéal où les deux rails sont disponibles.
- Aucun partage de charge entre rails dans le cas de défaut.
- Flexion de broche approchée par un modèle poutre ; la répartition réelle de contact n'est pas calculée.
- Pas de concentration de contrainte, plasticité locale, fatigue, usure, rupture, tolérances, flambement, soudure, boulonnerie ou analyse du bâti.
- Aucun matériau, traitement thermique, contrainte admissible ou facteur de sécurité structurel sélectionné.
- Pas de FEA, essai de preuve, essai destructif ni revue indépendante.
- Aucun composant n'est dimensionné, fabriqué ou autorisé à lever un véhicule.

## 11. Livrables

- Script : `simulation/experiments/mechanical-design/screen_tr24x5_pin_ladder_capture_optimization_v1.py`
- Résultats CSV : `simulation/results/tr24x5_pin_ladder_capture_optimization_v1/tr24x5_pin_ladder_capture_optimization_v1.csv`
- Résumé JSON : `simulation/results/tr24x5_pin_ladder_capture_optimization_v1/tr24x5_pin_ladder_capture_optimization_v1.json`
- Tests : `tests/test_tr24x5_pin_ladder_capture_optimization_v1.py`
