<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — modèle éléments finis 3D du portique et de son embase

**Date :** 22 décembre 2026  
**Statut :** PRELIMINARY_3D_SPACE_FRAME_SCREEN_NO_STRUCTURAL_RELEASE  
**Périmètre :** modèle de portique spatial linéaire avec éléments poutres 3D, six degrés de liberté par nœud, et grille de base rectangulaire répartissant les efforts sur quatre points d'appui.

> Il s'agit d'une analyse éléments finis de type portique spatial (éléments poutres Euler-Bernoulli), et non d'une FEA surfacique/volumique des assemblages. Elle ne vérifie pas les contraintes locales dans les tôles, les cordons de soudure, les boulons, les platines, les ancrages ou le sol. Aucune section n'est sélectionnée pour fabrication ; aucune charge admissible, charge de preuve ou autorisation de mise en charge n'est définie.

## 1. Pourquoi ce modèle 3D

Le précédent modèle 2D représentait les deux montants et la traverse, avec les pieds directement articulés ou encastrés. Il ne représentait pas la grille rectangulaire de l'embase ni le transfert des réactions vers les quatre pieds.

Cette version ajoute le chemin inférieur tel qu'il apparaît dans le générateur CAO :

- deux longerons de base dans la direction X ;
- deux traverses de base dans la direction Y, chacune connectée à son montant au milieu ;
- deux montants verticaux ;
- une traverse supérieure divisée à la ligne d'application de l'effort ;
- quatre points de support au sol, aux coins de la base.

Le modèle conserve deux portées indépendantes : 940 mm entre les axes des montants du portique et 280 mm entre les cellules qui soutiennent la pièce d'essai. La seconde ne sert pas de portée à la traverse du portique.

## 2. Géométrie interprétée depuis la CAO

| Paramètre de centreline | Valeur |
|---|---:|
| Axes des montants, X | −470 / +470 mm |
| Portée de traverse | 940 mm |
| Rails longitudinaux, Y | −270 / +270 mm |
| Profondeur de la grille de base | 540 mm |
| Centreline de la base, Z | 35 mm |
| Centreline de la traverse haute, Z | 1 100 mm |
| Longueur de centreline des montants | 1 065 mm |
| Position de la charge, X | −120 / 0 / +120 mm par rapport au milieu |

Ces centres de gravité géométriques sont interprétés à partir des volumes conceptuels de la maquette Blender. Ils ne sont pas des plans d'exécution : le décalage de 25 mm entre certains volumes de pieds/embase et les lignes de poutres, les détails de raccordement, les platines et les tolérances ne sont pas dessinés.

Le modèle de base comporte, au maillage initial, **9 nœuds et 10 éléments poutres** : deux longerons, quatre demi-traverses de base, deux montants et deux demi-traverses supérieures.

## 3. Formulation éléments finis

Chaque élément est une poutre spatiale Euler-Bernoulli à deux nœuds, avec six degrés de liberté à chaque nœud :

- translations Ux, Uy, Uz ;
- rotations Rx, Ry, Rz.

La matrice locale comporte les rigidités :

- effort axial EA ;
- torsion GJ ;
- flexion biaxiale EIy et EIz.

La transformation utilise un repère local direct et orthonormé pour chaque élément, y compris les membres verticaux. Les assemblages de membres au même nœud sont supposés parfaitement rigides, sans raideur de plaque, de soudure ou de boulon.

Deux conditions aux quatre pieds sont comparées :

1. **Articulée :** translations bloquées ; rotations libres.
2. **Encastrement idéal :** translations et rotations bloquées.

Ces limites encadrent deux idéalisations. Elles ne remplacent pas le calcul de la platine et du groupe d'ancrages, qui pourrait être semi-rigide et présenter des jeux ou une déformabilité.

## 4. Charges et balayages

La force de référence du vérin est celle du scénario 720 kg du modèle statique précédent : **7 063,2 N**. La masse réelle du bâti, la tare de l'actionneur, du siège, du plateau et des éléments mobiles ne sont pas ajoutées faute de répartition de masse définie.

Le balayage principal croise :

- 3 sections de traverse : RHS 80×60×4, 80×80×4, 100×80×5 ;
- 3 sections de montants : SHS 60×60×4, 80×80×5, 100×100×6 ;
- 3 sections de base : SHS 50×50×4, 60×60×4, 80×80×5 ;
- 2 conditions d'appui ;
- 3 positions X du vérin ;
- 3 multiplicateurs de sensibilité : 1,0 / 1,5 / 2,0.

Cela donne **486 cas**. Les multiplicateurs sont des sensibilités linéaires ; ils ne sont pas des facteurs de charge réglementaires, dynamiques ou de sécurité.

### Décalage transversal Y : sensibilité supplémentaire

Une série supplémentaire de 18 cas applique un décalage de ligne d'effort ey = −50, 0, +50 mm dans la direction Y, aux trois positions X, avec les deux conditions de pied et un jeu de sections de référence.

Le décalage est introduit comme un couple nodal équivalent Mx = −F × ey. Cette méthode examine la réaction globale du portique et de l'embase ; elle **ne modélise pas** le support physique du vérin, le chariot, le siège sphérique ou la plaque de contact. Les ±50 mm sont une sensibilité illustrative à l'intérieur de la demi-largeur du plateau conceptuel, pas une tolérance mesurée ni une position d'essai approuvée.

Pour le cas articulé centré avec cette section de référence, chaque pied reprend environ 1 765,8 N. Avec ey = +50 mm, la réaction par pied passe à environ 1 438,8 N à l'avant et 2 092,8 N à l'arrière ; le signe inverse inverse les deux valeurs. C'est le transfert attendu par le couple autour de X dans ce modèle.

## 5. Résultats de l'enveloppe de service

### Réponses maximales du balayage principal

| Grandeur | Résultat calculé |
|---|---:|
| Enveloppe maximale de contrainte de membre | 63,06 MPa |
| Déplacement maximal de la ligne de charge | 0,822 mm |
| Déplacement de sommet maximal | 0,822 mm |
| Réaction maximale sur un point de pied dans le balayage | environ 2,32 kN |

Le cas qui pilote l'enveloppe de contrainte utilise la traverse RHS 80×60×4, les montants SHS 100×100×6, la base SHS 50×50×4, des pieds articulés et ex = −120 mm. L'enveloppe de contrainte maximale apparaît dans la famille des traverses de base en Y. Le cas de déplacement maximal utilise également RHS 80×60×4 et SHS 60×60×4 avec base SHS 50×50×4, pieds articulés et charge centrée.

Ces chiffres sont des **enveloppes de contraintes de poutres**, pas des contraintes locales de raccordement. Le critère normal additionne les maxima absolus d'effort axial et des deux flexions ; ils ne sont pas nécessairement co-localisés ou de même signe. Le cisaillement de torsion est estimé par l'approximation de Bredt pour une section fermée mince. Les contraintes locales de cisaillement, le voilement, les rayons d'angle et les concentrations de contraintes ne sont pas traités.

### Répartition à quatre pieds

Au centre, le partage vertical est symétrique dans le modèle : environ 1,766 kN par pied. À ex = −120 mm, les pieds du côté gauche reprennent davantage de réaction que ceux du côté droit ; les réactions avant et arrière restent symétriques tant que le décalage Y est nul.

La valeur de réaction par pied est la réaction du point d'appui idéalisé au sol. Elle ne fournit pas l'effort de traction d'un ancrage ou la pression sous une platine réelle ; ces valeurs dépendent du détail de pied et du contact au sol.

## 6. Équilibre global et raffinement des poutres

Les 486 cas principaux respectent l'équilibre global, avec des résidus maximaux de :

| Résidu | Maximum absolu |
|---|---:|
| Force globale | 1,47 × 10⁻⁹ N |
| Moment global | 6,32 × 10⁻¹¹ N·m |

Un contrôle de subdivision compare 1, 2, 4 et 8 éléments sur chaque membre de la grille, pour deux excentricités X et les deux conditions de pied, soit **16 cas de raffinement**. Les écarts crête-à-crête du déplacement restent de l'ordre de 10⁻¹² mm ou moins et ceux de l'enveloppe de contrainte de l'ordre de 10⁻⁹ MPa ou moins pour les cas examinés.

Cette invariance est attendue pour des éléments poutres prismatiques Euler-Bernoulli avec fonctions d'interpolation exactes et charges nodales. Elle vérifie la cohérence de l'assemblage et de la segmentation ; ce n'est **pas** une convergence de maillage surfacique ou volumique et elle ne prouve rien sur les contraintes locales des joints.

## 7. Hypothèses de matériau et sections

Les propriétés de comparaison sont E = 210 GPa, ν = 0,30, G = 80,77 GPa et Fy = 355 MPa. Elles sont génériques et ne correspondent à aucun certificat matière ou profil commercial sélectionné.

Les RHS/SHS sont idéalisés à angles vifs et épaisseur uniforme. La constante de torsion est une approximation de section fermée mince ; les rayons d'angle, tolérances, coutures de fabrication et pertes locales sont ignorés.

Aucune contrainte admissible, classe de section, interaction réglementaire, capacité de flambement ou combinaison de charges selon un code n'est calculée. La comparaison à Fy est un repère descriptif, pas une vérification de conformité.

## 8. Limites et prochains calculs obligatoires

Ce modèle ne représente pas :

- les plaques d'assemblage, goussets, raidisseurs, cordons de soudure ou boulons ;
- les platines, tiges d'ancrage, scellements, béton, dalles ou capacité du sol ;
- la flexion locale des parois, les concentrations de contrainte, le voilement local/distorsionnel ;
- les imperfections, contraintes résiduelles, non-linéarités géométriques, effets du second ordre, plasticité et fatigue ;
- la flexibilité du chariot, des guidages, du verrouillage et de son support d'actionneur ;
- les sièges sphériques, piédestaux de cellules et contacts réels sous la pièce d'essai ;
- le poids propre, la tare complète, l'impact, le blocage de l'actionneur et l'énergie des butées.

Le prochain calcul local nécessite d'abord une géométrie cotée des raccordements traverse/montants, des platines de pied, des raidisseurs et des assemblages de la grille de base. Il faudra ensuite réaliser des modèles coque/solide indépendants pour les joints critiques, avec représentation des chemins de charge soudés/boulonnés, contact pertinent, convergence de maillage local et vérification manuelle des ancrages et du support de sol.

**Décision :** cette analyse 3D de type portique spatial améliore le bilan global et montre le transfert des charges vers les quatre pieds. Elle ne sélectionne aucune section et n'autorise ni fabrication ni mise en charge.

## 9. Fichiers et reproduction

- Solveur : simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v1.py
- Rapport JSON : simulation/results/tr24x5_bench_space_frame_v1/tr24x5_bench_space_frame_v1.json
- Balayage principal : simulation/results/tr24x5_bench_space_frame_v1/space_frame_case_sweep_v1.csv
- Subdivision poutres : simulation/results/tr24x5_bench_space_frame_v1/mesh_refinement_v1.csv
- Sensibilité au décalage Y : simulation/results/tr24x5_bench_space_frame_v1/out_of_plane_offset_sensitivity_v1.csv
- Tests : tests/test_tr24x5_bench_space_frame_v1.py

Depuis la racine du dépôt :

    python3 simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v1.py
    pytest -q tests/test_tr24x5_bench_space_frame_v1.py
