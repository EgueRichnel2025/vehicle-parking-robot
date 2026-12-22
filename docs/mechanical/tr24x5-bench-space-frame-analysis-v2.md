<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — portique spatial 3D avec déports rigides explicites

**Date :** 22 décembre 2026  
**Statut :** PRELIMINARY_3D_SPACE_FRAME_SCREEN_WITH_RIGID_OFFSETS_NO_STRUCTURAL_RELEASE  
**Modèle :** éléments poutres spatiaux Euler–Bernoulli, 6 ddl par nœud de référence, avec cinématique exacte de bras rigides aux interfaces entre centreline et plans physiques.

> Cette version corrige le positionnement des extrémités de membres et des appuis par rapport à la maquette. Les bras déportés sont supposés parfaitement rigides : ils ne représentent pas la raideur réelle d'une platine, d'une soudure, d'un boulon ou d'un ancrage. Ce n'est toujours pas une FEA coque/solide des assemblages. Aucune section ni charge admissible n'est approuvée et le banc n'est pas libéré pour fabrication ou mise en charge.

## 1. Géométrie réellement représentée

La version précédente plaçait les nœuds directement sur les lignes de centreline des membres, y compris au sol et au raccord montant–base. Or, les plans de contact visibles dans la CAO sont décalés par rapport à ces lignes.

La version 2 place les nœuds de référence aux plans de contact/appui et relie les extrémités physiques des poutres par des transformations rigides.

| Interface | Nœud de référence | Extrémité physique de la poutre | Déport appliqué |
|---|---:|---:|---:|
| Pied vers longeron de base X | X = ±470, Z = 5 mm | X = ±500, Z = 35 mm | X = ±30 ; Z = +30 mm |
| Pied vers traverse de base Y | Y = ±270, Z = 5 mm | Y = ±295, Z = 35 mm | Y = ±25 ; Z = +30 mm |
| Traverse Y vers pied de montant | Z = 60 mm | centreline de la traverse de base Z = 35 mm | Z = −25 mm |
| Extrémité haute du montant | Z = 1 100 mm | extrémité physique du montant Z = 1 140 mm | Z = +40 mm |
| Extrémité de traverse haute | X = ±470 mm | X = ±500 mm | X = ±30 mm |

Les dimensions physiques obtenues pour la grille de base sont donc 1 000 × 590 mm, tandis que les axes du portique restent espacés de 940 mm et les axes des appuis de 540 mm. Le montant physique représenté s'étend de Z = 60 à Z = 1 140 mm, soit 1 080 mm.

Les quatre nœuds de référence au sol sont maintenant placés à Z = 5 mm, au même niveau que le dessous de l'enveloppe de platine de pied. Les nœuds de raccord montant–base sont placés à Z = 60 mm, au plan de contact inférieur du montant.

## 2. Formulation des bras rigides

Pour un vecteur de déport r entre un nœud de référence et l'extrémité physique d'une poutre :

- la translation physique vérifie u_physique = u_reference + theta × r ;
- la rotation est identique aux deux points.

La matrice de transformation à un bout de poutre est construite avec les blocs I, −S(r), 0 et I, où S(r) est la matrice antisymétrique associée au produit vectoriel par r. Pour l'élément complet, les transformations des deux extrémités sont assemblées dans une matrice 12 × 12, puis combinées avec la transformation locale de la poutre.

La rigidité assemblée est calculée par K_element_global = T_total transposée × K_local × T_total, avec T_total = T_local × B.

Les efforts d'extrémité sont conservés sous deux formes :

1. le torseur exprimé au point physique de l'extrémité de poutre ;
2. le torseur équivalent transporté au nœud de référence par la transposée de B.

Pour les moments, le transport donne M_reference = M_physique + r × F. C'est ce transport qui permet de conserver l'équilibre au nœud de référence tout en gardant la position physique de l'extrémité de poutre dans les résultats.

## 3. Hypothèses conservées

Le modèle reste un portique spatial linéaire, avec poutres Euler–Bernoulli, effort axial EA, torsion GJ et flexion biaxiale EIy/EIz. Les profils sont des RHS/SHS idéalisés à angles vifs. Les valeurs E = 210 GPa, ν = 0,30 et Fy = 355 MPa restent des hypothèses génériques de comparaison ; aucune nuance d'acier n'est sélectionnée.

Deux idéalisations d'appui au sol sont conservées :

- articulée : translations bloquées, rotations libres ;
- encastrée idéale : translations et rotations bloquées.

Les bras rigides ont une raideur infinie dans ce modèle. Ils ne capturent ni flexion locale de platine, ni contact, ni glissement, ni jeu, ni déformabilité d'ancrage.

## 4. Cas calculés et vérification numérique

Le balayage principal comprend toujours **486 cas** :

- 3 profils de traverse ;
- 3 profils de montants ;
- 3 profils de base ;
- 2 conditions d'appui ;
- 3 positions X du vérin ;
- 3 multiplicateurs de sensibilité (1,0 / 1,5 / 2,0).

Une étude complémentaire comporte 18 cas de sensibilité au décalage transversal ey = −50, 0, +50 mm. Ce décalage demeure un couple nodal équivalent, et non un support physique de vérin modélisé.

Le contrôle de subdivision des poutres comporte 16 cas avec 1, 2, 4 et 8 éléments par membre. L'écart crête-à-crête reste inférieur à 5 × 10⁻¹³ mm pour le déplacement et à 4 × 10⁻¹¹ MPa pour l'enveloppe de contrainte dans les cas testés. Il s'agit uniquement d'une vérification de segmentation d'éléments poutres, pas d'une convergence coque/solide.

Les résidus d'équilibre des 486 cas principaux sont :

| Contrôle | Maximum absolu |
|---|---:|
| Résidu global de force | 4,91 × 10⁻¹⁰ N |
| Résidu global de moment | 1,06 × 10⁻¹⁰ N·m |

Les actions des membres transportées aux nœuds de référence se compensent aux jonctions internes et reproduisent les réactions calculées aux quatre appuis.

## 5. Résultats de l'enveloppe de service

Pour la force de référence de 7 063,2 N :

| Grandeur | Résultat |
|---|---:|
| Enveloppe maximale de Von Mises de membre | 63,75 MPa |
| Déplacement maximal du vérin | 0,753 mm |
| Déplacement maximal au sommet | 0,753 mm |

Le cas de contrainte et de déplacement maximal utilise RHS 80×60×4 pour la traverse, SHS 60×60×4 pour les montants, SHS 50×50×4 pour la base, appuis articulés et charge centrée. Il s'agit d'une enveloppe de contraintes de membres poutres et non d'une contrainte locale d'assemblage.

### Sensibilité des réactions aux bras rigides

Pour le cas central de 7 063,2 N avec appuis articulés, les quatre composantes verticales sont de 1 765,8 N chacune. Les réactions comprennent aussi des composantes horizontales opposées, notamment environ ±4,55 kN suivant Y dans le cas de référence calculé. Elles se compensent globalement mais augmentent le résultant à chaque point d'appui.

Cette redistribution découle de la cinématique des bras rigides, des déports de hauteur et des appuis idéalisés avec rotations libres. Elle constitue un signal important : les efforts de pied sont sensibles à la représentation du chemin de charge entre le membre, la platine et le sol. **Ces résultantes ne sont pas des efforts admissibles d'ancrage ni des charges à appliquer à des boulons existants.** Une modélisation locale de la platine et du groupe d'ancrages est nécessaire pour répartir correctement traction, cisaillement et moment.

### Comparaison avec la version 1

Pour les mêmes profils de référence, la même charge centrée et le même appui articulé, le déplacement calculé passe de 0,720 mm à 0,705 mm. En revanche, le résultant de réaction par pied passe d'environ 1,78 kN à 4,98 kN en raison des bras rigides et des réactions horizontales qui en résultent.

Cette comparaison illustre pourquoi il ne faut pas utiliser les réactions de la première géométrie comme données de dimensionnement des pieds. Elle ne prouve pas que les réactions de la version 2 représentent exactement une platine réelle : la raideur de cette platine et des ancrages n'est pas encore modélisée.

## 6. Limites et prochaine validation

Le modèle ne représente toujours pas :

- plaques d'assemblage, goussets, diaphragmes, raidisseurs ou cordons ;
- platines flexibles, boulons, tiges d'ancrage, scellement, coulis ou béton ;
- contact, précharge, glissement, prying, arrachement ou rupture du support ;
- contraintes locales, voilement des parois, concentrations de contraintes et flambement local ;
- poids propre, tare, impacts, blocage de l'actionneur, fatigue et effets non linéaires.

Les sections plus grandes des balayages ne tiennent pas toutes dans les enveloppes graphiques actuelles de la CAO. Les profils restent donc des sensibilités analytiques, pas une sélection de profils pour la maquette.

La prochaine étape est de préciser les composants physiques de chaque raccordement, puis de construire des modèles locaux coques/solides avec contact et chemins de charge réels. Les déports rigides de cette version devront alors être remplacés par les géométries et rigidités locales effectivement retenues.

**Décision :** modèle poutre 3D avec déports rigides explicites, utile pour un premier bilan global révisé. Aucune connexion, platine ou ancre n'est dimensionnée. Ne pas fabriquer ni mettre en charge le banc.

## 7. Fichiers

- Solveur : simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v2.py
- Rapport : simulation/results/tr24x5_bench_space_frame_v2/tr24x5_bench_space_frame_v2.json
- Balayage : simulation/results/tr24x5_bench_space_frame_v2/space_frame_case_sweep_v2.csv
- Subdivision poutres : simulation/results/tr24x5_bench_space_frame_v2/mesh_refinement_v2.csv
- Sensibilité transversale : simulation/results/tr24x5_bench_space_frame_v2/out_of_plane_offset_sensitivity_v2.csv
- Tests : tests/test_tr24x5_bench_space_frame_v2.py
- Atlas schématique des déports : cad/assemblies/test-benches/tr24x5_bench_rigid_offset_atlas_v2/ (BLEND, GLB et rendu PNG). Les bras orange représentent des transformations cinématiques, pas des pièces physiques.

Reproduction :

    python3 simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v2.py
    pytest -q tests/test_tr24x5_bench_space_frame_v2.py
