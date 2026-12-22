<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Dépistage d'une protection anti-chute pleine course — module TR24×5 V1

Date : 20 décembre 2026  
Statut : **sensibilité énergétique et comparaison d'architecture ; aucun dispositif anti-chute n'est sélectionné ou dimensionné.**

## 1. Fonction recherchée

Le module TR24×5 a désormais un concept d'appuis de service pour maintenir le chariot en position haute. Ces chiens d'appui ne protègent pas le chariot pendant les 40 mm de course verticale. Une deuxième fonction est donc nécessaire : arrêter une descente incontrôlée à n'importe quelle position de la course, indépendamment des vis, de l'arbre de synchronisation, du moteur, du frein moteur et du logiciel.

Le dépistage distingue trois fonctions :

- retenue locale des composants de guidage si un élément de guidage se désolidarise ;
- protection anti-chute indépendante pendant toute la course ;
- chiens d'appui de service qui reprennent la charge à la position haute pour le maintien et la maintenance.

Ces fonctions ne sont pas interchangeables. Un arrêt de fin de course n'arrête pas une chute au milieu de la course ; les chiens de service ne sont pas une protection pleine course.

## 2. Base de calcul et limite de validité

La charge utilisée est 7 063,2 N, issue du scénario historique non vérifié :

1 600 kg × 60 % de charge avant ÷ 2 roues avant × facteur 1,5.

Le résultat ne repose pas sur une pesée, ni sur un GVWR/GAWR vérifié. La masse de 720 kg équivalente à une roue avant et le facteur dynamique 1,5 restent des hypothèses de scénario. Le cas réel devra être recalculé après identification du véhicule et mesure des charges.

## 3. Sensibilité pas de denture / jeu / déformation d'arrêt

Pour un cliquet à crémaillère, la chute libre maximale de premier ordre est estimée par :

chute libre maximale = pas de denture + jeu d'engagement.

L'énergie potentielle avant capture est estimée par :

E = charge verticale × chute libre.

Pour une déformation d'arrêt supposée constante, l'équilibre de travail donne une force moyenne totale d'arrêt :

F_moyenne = charge verticale × (1 + chute libre / déformation d'arrêt).

Cette dernière expression ne prédit pas la force de pointe. Elle sert uniquement à montrer l'effet du jeu et de la rigidité sur l'enveloppe de charge. Une analyse dynamique avec raideur, amortissement, contact des dents, jeu réel et flexibilité de la structure restera nécessaire.

### Comparaison à 0,5 mm de jeu et 1 mm de déformation d'arrêt

| Pas de denture | Chute libre max. | Énergie avant capture | Force moyenne totale d'arrêt | Positions dentées sur 40 mm |
|---:|---:|---:|---:|---:|
| 2,0 mm | 2,5 mm | 17,66 J | 24,72 kN | 21 |
| 2,5 mm | 3,0 mm | 21,19 J | 28,25 kN | 17 |
| 3,0 mm | 3,5 mm | 24,72 J | 31,78 kN | 15 |
| 4,0 mm | 4,5 mm | 31,78 J | 38,85 kN | 11 |
| 5,0 mm | 5,5 mm | 38,85 J | 45,91 kN | 9 |

### Sensibilité du cas 3 mm / 0,5 mm

| Déformation d'arrêt supposée | Force moyenne totale d'arrêt |
|---:|---:|
| 0,5 mm | 56,51 kN |
| 1,0 mm | 31,78 kN |
| 2,0 mm | 19,42 kN |
| 3,0 mm | 15,30 kN |

Si les deux côtés partagent parfaitement la charge, le cas de référence à 1 mm de déformation correspondrait à 15,89 kN par côté en moyenne. Mais une architecture sûre doit aussi analyser une défaillance d'un seul côté : le dépistage conserve donc 31,78 kN comme force moyenne à examiner pour un seul dispositif portant l'événement. Ce n'est pas une charge admissible ni une valeur de dimensionnement finale.

### Comparaison avec une retenue secondaire à câble

Un câble ou une sangle avec du mou n'est pas automatiquement plus doux ou plus sûr. Avec 10 mm de mou et seulement 0,5 mm d'arrêt, le même bilan de travail donne environ 70,63 J avant capture et 148,33 kN de force moyenne totale. Le mou, la déformation d'arrêt, les ancrages et le comportement dynamique doivent être définis ; un câble secondaire ne peut pas être choisi sur son seul diamètre nominal.

## 4. Architecture de concept à poursuivre en premier

Le candidat fonctionnel à approfondir est une paire de crémaillères verticales indépendantes du système de vis–cale, avec cliquets à engagement passif sur le chariot.

Fonctionnement conceptuel :

1. Chaque cliquet est rappelé mécaniquement vers la crémaillère ; l'état par défaut est engagé.
2. Pendant la montée, la face d'approche des dents permet le passage du cliquet sans alimentation nécessaire pour le maintenir ouvert.
3. En cas de perte de transmission, d'alimentation ou de commande, le cliquet doit venir en appui sur une face positive de retenue.
4. Pour descendre, l'entraînement principal doit d'abord reprendre la charge ; la libération des cliquets n'est autorisée qu'après preuve de soutien et avec une séquence contrôlée.
5. Après une capture d'urgence, le mécanisme doit rester bloqué jusqu'à une procédure d'inspection, de décharge et de réarmement.

Exigence de robustesse à examiner : chaque côté doit être vérifié pour l'événement complet en cas de non-engagement ou de rupture de l'autre côté. Une répartition 50/50 ne peut pas être supposée dans un cas de défaut.

Les dents, pivots, ressorts, butées, matériaux, ancrages, jeux et surfaces d'appui ne sont pas définis. La crémaillère/cliquet est un candidat fonctionnel, pas un choix de conception libéré.

## 5. Comparaison d'architectures

| Architecture | Atout fonctionnel | Risque / vérification déterminante | Décision de dépistage |
|---|---|---|---|
| Deux crémaillères + cliquets à ressort | Engagement géométrique discret sur toute la course | Impact, flexion de dent, arrachement, pas, jeu, engagement simultané, défaut d'un côté | Candidat principal à étudier |
| Frein de rail appliqué par ressort | Peut agir à toute position et se serrer sur perte d'énergie | Capacité fournisseur sur le rail exact, contamination, usure, distance d'arrêt et déformation | Candidat secondaire fournisseur-dépendant |
| Câble / sangle secondaire | Chaîne de retenue distincte possible | Mou, énergie d'impact, ancrage, fatigue, rebond et chemin de charge indépendant | Non retenu comme premier choix sans calcul de chute |
| Frein moteur ou vis supposée auto-freinante seuls | Maintien de la transmission | Dépend de la transmission ; ne couvre pas sa rupture, le désaccouplement ou la perte du support | Rejeté comme protection indépendante |

## 6. Exigences d'indépendance et de commande

- Le rack, ses ancrages et les supports du cliquet ne doivent pas partager les mêmes points faibles locaux que les vis, les cales, leurs paliers ou le synchroniseur.
- Les appuis de service en position haute restent séparés des cliquets de protection pleine course.
- Les cliquets doivent être engagés par défaut et rester engagés sans alimentation électrique.
- Une commande de rétraction doit être conditionnée par une reprise de charge vérifiée et une confirmation indépendante des deux côtés.
- Les capteurs servent à surveiller l'état, pas à créer l'engagement mécanique.
- Il faut analyser les défauts : un cliquet coincé ouvert, une dent cassée, ressort cassé, désalignement, débris, rupture d'ancrage, rebond, rupture d'un côté et défaillance commune du bâti.
- La retenue locale des guidages et les butées de fin de course restent des fonctions complémentaires ; elles ne remplacent pas le catch pleine course.

## 7. Prochaines vérifications avant une géométrie CAO

1. Obtenir la base de charge réelle du véhicule et les efforts dynamiques crédibles du module.
2. Définir la chute maximale acceptable et la déformation d'arrêt admissible, puis établir une exigence sur l'énergie à absorber.
3. Définir si un seul cliquet doit retenir le cas complet ; le dépistage actuel recommande de l'analyser ainsi.
4. Définir une structure d'ancrage secondaire distincte du chemin de charge des vis et des guides.
5. Établir la géométrie des dents, face de retenue, pivot, ressort, rétention, jeu et détection ; calculer flexion, cisaillement, matage, fatigue, arrachement et ancrages.
6. Simuler ensuite le contact dynamique multibody, puis faire vérifier les calculs et les procédures d'essai avant tout essai physique.

## 8. Livrables

- Script : simulation/experiments/mechanical-design/screen_tr24x5_full_stroke_fall_arrest_v1.py
- CSV : simulation/results/tr24x5_full_stroke_fall_arrest_screen_v1/tr24x5_full_stroke_fall_arrest_screen_v1.csv (60 combinaisons de pas, jeu et déformation)
- JSON : simulation/results/tr24x5_full_stroke_fall_arrest_screen_v1/tr24x5_full_stroke_fall_arrest_screen_v1.json
- Tests : tests/test_tr24x5_full_stroke_fall_arrest_screen_v1.py

**Limite absolue :** aucun cliquet, crémaillère, frein ou câble n'est dimensionné, sélectionné, fabriqué ou validé ici. Aucun mouvement chargé, levage réel ou exploitation n'est autorisé.