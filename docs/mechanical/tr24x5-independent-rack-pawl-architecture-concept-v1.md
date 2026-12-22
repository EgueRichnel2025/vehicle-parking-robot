<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Architecture conceptuelle d'une retenue indépendante TR24×5 — V1

Date : 20 décembre 2026  
Statut : **étude d'architecture visuelle et de chemin de charge ; ni CAO de fabrication, ni dimensionnement, ni validation de sécurité.**

## 1. Décision de conception à ce stade

Les précédents dépistages ont montré que la petite bille de cliquet et la denture miniature du prototype de contact ne peuvent pas être reprises comme des composants réels. La présente itération déplace donc l'étude vers le chemin de charge complet et la séparation avec l'entraînement TR24×5.

L'architecture dessinée est une candidate à poursuivre en calcul, pas un choix définitif :

- côté fixe : un dosseret/crémaillère continu, une bride arrière, deux renforts triangulaires et une traverse de sécurité dédiée ;
- côté mobile : un cliquet pivotant dans une chape à double cisaillement, rappelé par ressort, avec un patin plan large et remplaçable ;
- entraînement : la vis TR24×5 apparaît à côté comme référence d'actionnement, sans être intégrée au chemin de retenue anti-chute.

## 2. Chemin de charge recherché

En cas de perte de l'entraînement, le chemin de retenue recherché est :

**charge mobile → patin plat → levier de cliquet → axe de pivot → oreilles de chape → plaque du chariot mobile**

La réaction opposée passe par :

**face de retenue → dent de crémaillère → dosseret continu → renforts triangulaires → bride arrière → ancrages → traverse de sécurité dédiée**

L'objectif est de ne pas demander à la vis TR24×5, à son écrou ou à ses supports de tenir le véhicule après la défaillance de l'entraînement. Le modèle montre la vis et l'écrou séparément pour clarifier cette intention ; il ne prouve pas que les futures attaches du chariot ou de la traverse soient capables de transmettre les efforts.

## 3. Éléments représentés

| Élément | Représentation dans Blender | Statut |
|---|---|---|
| Dosseret de crémaillère | Enveloppe 38 × 30 × 100 mm | Dimension d'étude visuelle |
| Denture | 18 prismes visuels, pas 3 mm, hauteur 2,2 mm, projection 6 mm, largeur 32 mm | Géométrie de contact simplifiée, non dimensionnée |
| Bride arrière | Enveloppe 68 × 10 × 110 mm | Enveloppe de packaging |
| Renforts arrière | Deux prismes triangulaires | Topologie de renfort seulement |
| Traverse fixe dédiée | Enveloppe 100 × 12 × 116 mm | Interface générique non mesurée |
| Ancrages | Quatre cylindres génériques | Aucun diamètre/classe/précharge sélectionné |
| Chape mobile | Deux oreilles, épaisseur visuelle 6 mm | Non vérifiées en matage/arrachement |
| Axe de pivot | Ø8 mm visuel, portée 44 mm | Non dimensionné |
| Levier de cliquet | Barre inclinée | Géométrie illustrative |
| Patin de retenue | 28 × 10 × 5 mm | Aire projetée de comparaison uniquement |
| Ressort | Ressort de torsion schématique | Ni raideur, ni précharge, ni durée de vie sélectionnée |
| Vis/écrou TR24×5 | Référence graphique adjacente | Hors chemin de retenue |

Attention : les dents sont des maillages distincts qui se chevauchent visuellement avec le dosseret. Elles ne sont pas fusionnées booléennement dans un solide monobloc. La mention « denture intégrée » décrit l'intention d'usinage de l'architecture, pas la topologie réelle du fichier STL/OBJ.

## 4. Dépistage nominal du chemin de charge

La charge d'entrée est le pic de 34 234,805 N issu du cas MuJoCo où un seul cliquet reste actif. Ce chiffre est une sortie d'un modèle simplifié et repose sur le scénario historique non vérifié de 720 kg. Il n'est ni mesuré ni homologué.

Les dimensions visuelles actuelles donnent :

| Sous-ensemble | Grandeur nominale calculée | Résultat |
|---|---|---:|
| Racine de dent, console rectangulaire 32 × 2,2 mm, porte-à-faux 6 mm | Flexion nominale | **7 957 MPa** |
| Même racine | Cisaillement rectangulaire nominal | **729 MPa** |
| Axe Ø8 mm en double cisaillement idéal | Cisaillement moyen nominal | **341 MPa** |
| Deux oreilles de 6 mm autour de l'axe Ø8 | Pression projetée moyenne de matage | **357 MPa** |
| Patin 28 × 10 mm | Pression moyenne sur aire projetée | **122 MPa** |
| Quatre ancrages en partage égal purement arithmétique | Référence par ancrage | **8,56 kN** |

Ces calculs ne sont pas des contraintes admissibles. Ils simplifient la répartition de charge et ignorent les concentrations, les excentricités, la souplesse des pièces, le jeu, le contact réel, le matage local, le flambement, la fatigue, les soudures, les boulons et le comportement du bâti.

La racine de dent visuelle échoue clairement au dépistage de poutre. L'architecture du rail monobloc ne résout donc pas encore la question de la denture fine : le pas de 3 mm limite la hauteur disponible de dent, tandis que le pic d'effort exige une section racine et une aire de contact beaucoup plus importantes. Il faudra revoir la cinématique de prise, le partage de charge ou le principe même de la retenue avant de figer une forme.

## 5. Comparaison qualitative des voies possibles

| Voie | Avantage architectural | Risque principal à lever | Statut |
|---|---|---|---|
| Bande dentée soudée sur un plat | Fabrication simple et bande remplaçable | Racine de dent et cordon de soudure dans le chemin de charge ; fatigue/qualité de soudure | Pas retenue pour la prochaine étude |
| Segments dentés boulonnés | Remplacement local possible | Cisaillement/prying des fixations, matage, glissement et répartition de charge | À comparer seulement après calcul du groupe de fixations |
| Dosseret continu avec denture usinée et bride/renforts dédiés | Évite une liaison soudée ou boulonnée entre chaque dent et le dosseret ; chemin de charge visible | La dent elle-même, la bride, les ancrages, la traverse et la chape restent à dimensionner | **Candidate retenue pour la prochaine étude structurelle**, pas pour fabrication |
| Frein de rail à serrage par ressort | Retenue potentiellement continue sans pas de denture | Dépendance au frottement, à la précharge, à la contamination et à l'application fabricant | À réévaluer si la denture fine ne peut pas être rendue robuste |

Cette sélection est seulement une priorité d'étude : le dosseret continu offre un chemin de charge plus simple à analyser. Elle ne signifie pas que ses dimensions actuelles sont suffisantes.

## 6. Livrables CAO

- Script : `cad/robot/builders/build_tr24x5_independent_rack_pawl_architecture_concept_v1.py`
- Scène Blender éditable : `cad/exports/robot/tr24x5_independent_rack_pawl_architecture_concept_v1/tr24x5_independent_rack_pawl_architecture_concept_v1.blend`
- Assemblage OBJ : `cad/exports/robot/tr24x5_independent_rack_pawl_architecture_concept_v1/tr24x5_independent_rack_pawl_architecture_concept_v1_assembly.obj`
- Assemblage STL : `cad/exports/robot/tr24x5_independent_rack_pawl_architecture_concept_v1/tr24x5_independent_rack_pawl_architecture_concept_v1_assembly.stl`
- Métadonnées : `cad/exports/robot/tr24x5_independent_rack_pawl_architecture_concept_v1/tr24x5_independent_rack_pawl_architecture_concept_v1.json`
- Rendu : `assets/renders/tr24x5_independent_rack_pawl_architecture_concept_v1.png`
- Dépistage : `simulation/experiments/mechanical-design/screen_tr24x5_pawl_architecture_load_path_v1.py`
- Résultats : `simulation/results/tr24x5_pawl_architecture_load_path_screen_v1/`
- Tests : `tests/test_tr24x5_pawl_architecture_load_path_screen_v1.py`

Les unités des exports maillés sont interprétées en millimètres par convention ; STL et OBJ n'encodent pas d'unité physique.

## 7. Prochaines vérifications obligatoires

1. Revoir le pas de capture et la géométrie de dent : le profil actuel de 3 mm ne passe pas le dépistage de racine.
2. Revoir l'axe et les oreilles de chape avec flexion de l'axe, matage, arrachement, excentricité et usure.
3. Définir les attaches de la bride arrière à une vraie traverse mesurée du robot et analyser le groupe d'ancrage.
4. Coupler le rail et le patin avec une étude de contact non linéaire ; réaliser une analyse structurelle 3D du rail, des renforts, de la chape, du pivot et de la traverse.
5. Vérifier le cas un seul côté actif, le défaut de l'autre côté, le défaut commun, la dissymétrie, les jeux et la contamination.
6. Faire vérifier les hypothèses et les résultats indépendamment, puis seulement prévoir un essai physique instrumenté sans véhicule.

**Conclusion :** le concept clarifie un chemin de charge indépendant de la vis TR24×5 et fournit une base CAO de discussion. Le dépistage nominal montre cependant que la denture, l'axe et les oreilles dessinés ne peuvent pas être repris comme pièces réelles. Aucun composant n'est dimensionné, choisi, fabriqué ou autorisé pour lever un véhicule.
