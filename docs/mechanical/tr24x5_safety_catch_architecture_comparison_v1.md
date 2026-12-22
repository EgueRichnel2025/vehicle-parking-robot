<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Comparaison des architectures de retenue anti-chute TR24×5 — V1

Date : 20 décembre 2026  
Statut : **comparaison paramétrique préliminaire ; aucun principe ni composant n'est validé ou sélectionné.**

## 1. Objet

Comparer trois chemins de retenue indépendants de la vis TR24×5 :

1. crémaillère et cliquet à engagement positif ;
2. échelle perforée avec broche traversante ;
3. frein de rail serré par ressort et retenu par frottement.

L'objectif est d'écarter les concepts présentant une difficulté évidente avant de consacrer du temps à une nouvelle CAO. Les calculs sont des dépistages d'ordre de grandeur ; ils ne remplacent pas un dimensionnement suivant les normes applicables.

## 2. Base de charge — hypothèse non vérifiée

La charge utilisée pour le bilan énergétique est reprise de l'ancien dépistage :

- masse véhicule supposée : 1 600 kg ;
- fraction statique avant supposée : 60 % ;
- partage par deux roues avant ;
- facteur dynamique supposé : 1,50 ;
- charge équivalente de roue : **720 kg**, soit **7 063,2 N**.

Ces données ne sont pas une mesure ni une caractéristique garantie du véhicule réel. La masse, le PTAC, les charges par essieu et la répartition réelle restent à vérifier sur le véhicule cible.

Le pic de **34 234,805 N** du précédent modèle MuJoCo à un cliquet actif est conservé comme référence contextuelle seulement. Il n'est pas injecté dans le bilan énergétique de cette comparaison : le modèle de chute utilise explicitement la charge de roue hypothétique de 7 063,2 N.

## 3. Méthode commune de capture et d'arrêt

Pour un jeu de capture (s), une flèche moyenne d'arrêt supposée δ et une charge (P) :

- énergie potentielle avant prise : (E = P \, s) ;
- bilan de travail : (F_{moy} \, δ = P(s + δ)) ;
- effort moyen d'arrêt : (F_{moy} = P(1 + s/δ)).

L'effort obtenu est une **moyenne énergétique**, pas un pic d'impact. La rigidité des pièces, le temps de contact, l'amortissement, les jeux réels et la forme temporelle de l'impact ne sont pas modélisés.

Le cas de référence utilise 0,5 mm de jeu et 1 mm de flèche d'arrêt. Chaque voie de retenue est évaluée sans créditer un partage égal entre deux côtés : le canal restant doit supporter seul l'évènement dans le scénario de défaillance d'un autre canal.

## 4. Résultats de référence

| Principe | Cas étudié | Chute libre estimée | Énergie | Effort moyen d'arrêt ou précharge |
|---|---|---:|---:|---:|
| Crémaillère / cliquet | Pas 3 mm, jeu 0,5 mm, flèche 1 mm | 3,5 mm | 24,72 J | 31,78 kN |
| Broche / échelle perforée | Pas 20 mm, jeu 0,5 mm, un rail défaillant | 20,5 mm | 144,80 J | 151,86 kN |
| Broche / échelle perforée | Deux rangées décalées, cas géométrique idéal, pas 20 mm | 10,5 mm | 74,16 J | 81,23 kN |
| Frein à friction | μ = 0,12, facteur de maintien statique 3 | — | — | 176,58 kN de force normale par frein indépendant |

### 4.1 Crémaillère et cliquet

Le cas 3 mm reprend la géométrie visuelle existante : racine 32 × 2,2 mm et porte-à-faux 6 mm. Sous l'effort moyen énergétique de 31,78 kN, le modèle de poutre rectangulaire donne environ :

- flexion nominale à la racine : **7 388 MPa** ;
- cisaillement rectangulaire nominal : **677 MPa**.

Ces nombres ne sont pas des contraintes admissibles. Ils confirment surtout que la denture fine et la section représentées ne sont pas réutilisables comme dimensions de fabrication. Une géométrie de dent plus robuste, un chemin de charge mieux réparti ou un principe différent est nécessaire.

### 4.2 Broche traversante et échelle perforée

Référence illustrative : rail 80 × 8 mm, trous Ø12 mm, pas 20 mm, distance au bord supposée égale à 2 diamètres, jeu 0,5 mm et flèche 1 mm.

Quand les deux rangées sont décalées de manière idéale, le jeu géométrique maximal est modélisé à un demi-pas plus le jeu, soit 10,5 mm. Cela ne crédite **aucun partage de charge** : la broche qui prend en premier est considérée porter tout l'effort.

Si un rail est indisponible, le rail restant retrouve le pas complet : la chute libre passe à 20,5 mm et l'effort moyen monte à 151,86 kN. Pour cette référence, les moyennes nominales calculées sur le rail restant sont :

- cisaillement double idéal de la broche : **671 MPa** ;
- matage projeté du trou : **1 582 MPa** ;
- section nette du rail : **279 MPa** ;
- arrachement au bord : **527 MPa**.

Le cas décalé idéal donne environ 359 MPa de cisaillement de broche et 846 MPa de matage projeté. Ces valeurs montrent que le diamètre, l'épaisseur, le pas, les distances aux bords, la géométrie du support de broche et la course de capture sont fortement couplés.

La réduction à un demi-pas n'est valable que tant que les deux rangées sont fonctionnelles et correctement phasées. Le scénario de défaut d'un rail doit rester dimensionnant pour la tolérance aux défauts. Les contraintes de trou et de broche sont des moyennes élémentaires : flexion de broche, concentrations de contrainte, fatigue, usure, tolérances et rétention axiale ne sont pas calculées.

### 4.3 Frein de rail à serrage par ressort

Avec un coefficient de frottement hypothétique μ = 0,12 et un facteur statique 3, la force normale exigée par **un seul frein indépendant** est de 176,58 kN pour maintenir la charge de référence. Sur la plage μ = 0,08 à 0,35 et les facteurs 2 à 4, le besoin calculé varie de **40,36 à 353,16 kN par frein**.

Ce calcul est uniquement un bilan statique (F_f = μ N). Il ne démontre pas la capacité d'arrêter une chute. Huile, eau, poussière, corrosion, usure, température et matériau de garniture peuvent faire varier le frottement. Il faut des données fournisseur applicables, un temps d'application, une capacité thermique, une tenue en environnement et des essais dédiés.

## 5. Comparaison de l'architecture et des risques

| Critère | Crémaillère / cliquet | Broche / échelle perforée | Frein à friction |
|---|---|---|---|
| Type de retenue | Engagement géométrique positif | Engagement géométrique positif | Frottement |
| Jeu de capture | Potentiellement faible avec pas fin | Dépend du pas et du jeu des trous | Quasi continu en théorie |
| Risque dominant | Racine de dent, impact, pivot et contact | Chute libre plus importante si un rail échoue ; matage et cisaillement | Précharge élevée et coefficient de frottement incertain |
| Sensibilité à la contamination | Encrassement des dents et du pivot | Débris dans les trous, corrosion et grippage de broche | Très forte sensibilité possible des surfaces de friction |
| Inspection | Dents, ressort, pivot, usure | Trous ovalisés, broche, retenue axiale et fissures | Garniture, ressorts, usure et état de surface |
| Complexité de commande | Séquence de déverrouillage contrôlée | Alignement et insertion/retrait de la broche | Relâchement actif, application par ressort |
| Défaut d'un canal | Le canal restant doit prendre l'évènement complet | Le pas complet redevient le jeu de capture | Un frein restant doit maintenir seul la charge |
| Conclusion de cette étude | Géométrie visuelle actuelle écartée | À étudier seulement avec une capture plus courte et un dimensionnement complet | Non écarté, mais dépendance friction/précharge à justifier |

## 6. Conclusion provisoire

Aucune des trois voies ne passe aujourd'hui une revue de dimensionnement :

- la denture visuelle de 3 mm échoue très largement au dépistage de racine ;
- la broche traversante donne un verrouillage positif, mais le pas de capture pénalise fortement le cas un seul rail actif ; les moyennes de matage calculées sont déjà élevées ;
- le frein à friction évite un pas discret, mais demande une force normale importante et reste dépendant du frottement réel.

**Aucun gagnant n'est déclaré.** Pour avancer sans maquiller les limites, la prochaine étude doit d'abord fixer un objectif de chute maximale et de déformation admissible, puis comparer des géométries de capture qui respectent ce budget dans le cas d'un seul canal actif. Une broche à pas réduit et à support de cisaillement renforcé mérite une étude cinématique, mais pas encore une sélection. Un frein commercial fail-safe devra être comparé sur documentation fournisseur, non sur un coefficient théorique seul.

## 7. Limites et interdictions d'interprétation

- Charge véhicule et partage avant non vérifiés ; les résultats ne sont pas des charges certifiées.
- Les efforts d'arrêt sont des moyennes énergétiques, pas des pics.
- Le cas décalé à demi-pas est géométrique et suppose deux rangées actives ; le défaut d'un rail utilise le pas complet.
- Aucun partage 50/50 de la charge n'est crédité.
- Pas de matériau, limite admissible, facteur de sécurité structurel, traitement thermique, fournisseur, classe de boulonnerie ou garniture n'est choisi.
- Pas de calcul de flexion de broche, de fatigue, de flambement, de soudure, de groupe d'ancrage, de contact non linéaire ou d'analyse par éléments finis.
- Pas d'essai, de revue indépendante, ni de validation physique.
- Ce document n'autorise ni fabrication, ni levage de véhicule, ni déplacement chargé, ni mise en service.

## 8. Livrables reproductibles

- Script : `simulation/experiments/mechanical-design/screen_tr24x5_safety_catch_architecture_comparison_v1.py`
- Tableau CSV : `simulation/results/tr24x5_safety_catch_architecture_comparison_v1/tr24x5_safety_catch_architecture_comparison_v1.csv`
- Résumé JSON : `simulation/results/tr24x5_safety_catch_architecture_comparison_v1/tr24x5_safety_catch_architecture_comparison_v1.json`
- Tests : `tests/test_tr24x5_safety_catch_architecture_comparison_v1.py`
