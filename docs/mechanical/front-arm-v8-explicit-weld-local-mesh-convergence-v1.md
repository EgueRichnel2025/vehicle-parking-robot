<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V8 — sensibilité de maillage locale du joint à cordons explicites

**Date :** 15 décembre 2026  
**Statut :** trois niveaux de raffinement calculés et numériquement convergés ; les déplacements globaux sont stables, mais les pics locaux du cordon et de la selle ne sont pas convergés.  
**Décision :** ne pas poursuivre un raffinement aveugle des arêtes vives ; définir d'abord la géométrie réelle des pieds et des terminaisons de cordon.

## 1. Objet et base de comparaison

Cette étude prolonge le modèle V8 à six volumes de soudure triangulaires en C. Elle compare trois tailles maximales d'élément dans les sous-intervalles associés aux six cordons :1,00 ;0,75 ;0,50mm. Le pas global hors régions de soudure reste1,40mm et le pas au travers des parois RHS reste0,90mm. Le tracé, la patte égale hypothétique de3mm, les matériaux élastiques proxies, les appuis, les patches de charge et les distributions sont identiques entre les trois niveaux.

Les intervalles raffinés sont les six segments C et les sous-intervalles adjacents en X/Y/Z, y compris les quatre sous-intervalles longitudinaux du talon inférieur. Le volume représenté de cordon reste585mm³ à tous les niveaux. Les cellules coupées par l'hypoténuse triangulaire sont pondérées par leur fraction de section exacte, sous hypothèse de déformation uniforme. Cette méthode retrouve le volume, mais ce n'est pas un maillage conforme tétraédrique/prismatique du cordon.

La charge haute2 175,532N est toujours l'ancienne sensibilité d'actionnement ; elle n'est ni une poussée nominale mesurée ni une poussée de blocage/butée certifiée. Deux répartitions restent comparées : un seul côté reprend100% de la charge, ou les deux côtés se partagent50/50.

## 2. Tailles et contrôles numériques

| Taille dans les cordons | Éléments actifs | Nœuds | DDL | Éléments de cordon | Volume cordon |
|---:|---:|---:|---:|---:|---:|
|1,00mm|126 516|152 082|456 246|792|585mm³|
|0,75mm|166 498|198 316|594 948|1 780|585mm³|
|0,50mm|252 396|296 330|888 990|5 460|585mm³|

Les six cas de résolution (deux répartitions × trois niveaux) ont convergé avec les tolérances CG `rtol=1e-8`, `atol=1e-9`. Les résidus relatifs sont compris entre9,73×10⁻⁹ et1,00×10⁻⁸ ; l'erreur d'équilibre réaction/charge reste inférieure à2,1×10⁻⁶%. La résolution du système linéaire et l'équilibre global sont donc satisfaisants pour chacun des maillages ; cela ne garantit pas l'exactitude des contraintes locales.

## 3. Déplacements globaux

| Transition | Déplacement max, côté plein | Déplacement max, partage50/50 |
|---|---:|---:|
|1,00→0,75mm|+0,512%|+0,465%|
|0,75→0,50mm|+0,454%|+0,505%|

Au niveau0,50mm, le déplacement maximal est0,015355mm pour le cas unilatéral et0,006174mm pour le cas symétrique. La rigidité globale de ce modèle local est donc relativement stable entre ces deux derniers niveaux.

## 4. Contraintes locales et non-convergence des pics

Variation entre0,75 et0,50mm :

| Pièce / mesure | Un côté reprend100% | Partage50/50 |
|---|---:|---:|
|RHS — pic von Mises|+1,72%|+1,60%|
|Selle — pic von Mises|+21,71%|+21,82%|
|Cordon — pic von Mises|+36,05%|+36,41%|

Pour le cas unilatéral, les maxima évoluent ainsi :

| Région |1,00mm|0,75mm|0,50mm|
|---|---:|---:|---:|
|RHS hôte|136,24MPa|140,11MPa|142,52MPa|
|Selle V8|230,17MPa|266,28MPa|324,09MPa|
|Solides de cordon|158,90MPa|197,85MPa|269,16MPa|

Pour le cas symétrique, le maximum du cordon passe de76,64 à95,65 puis130,48MPa ; celui de la selle passe de111,12 à128,63 puis156,69MPa. Les percentiles P95/P99 sont sensiblement plus stables que les maxima, notamment dans le métal de cordon. Ils sont toutefois calculés à partir d'échantillons par élément, sans pondération par le volume des cellules partielles ; ils ne remplacent donc pas une mesure volumique ou une contrainte nominale de code.

Au maillage0,50mm, les maxima du cas unilatéral se situent vers :

- cordon : (X=2,75 ; Y=38,25 ; Z=39,25)mm ;
- selle : (X=3,25 ; Y=38,25 ; Z=40,00)mm ;
- RHS : (X=3,25 ; Y=37,55 ; Z=40,00)mm.

Ces points restent regroupés près de la terminaison haute du retour avant et de l'angle supérieur du profil RHS idéal à coins carrés. Le pic dans le cordon augmente de façon monotone avec le raffinement ; le pic de selle progresse également nettement. **Le pic local du joint n'est donc pas convergé.** Cette évolution est compatible avec une concentration très forte — voire une singularité numérique — aux arêtes idéalisées. L'étude ne permet pas de distinguer quantitativement cette possibilité de l'effet de l'approximation cut-cell sans rayon réel et sans maillage conforme local.

## 5. Pourquoi le niveau0,35mm n'a pas été lancé

Un quatrième niveau plus fin sur la même géométrie à coins et terminaisons vives ne résoudrait pas la principale incertitude : les rayons de pied/retour, le profil réel du cordon, la géométrie de terminaison, le rayon extérieur du RHS et le jeu de selle ne sont pas connus. La répétition de maillages plus fins sur ces arêtes pourrait simplement augmenter encore un maximum non physique ou non représentatif de fabrication. Le raffinement supplémentaire est donc suspendu jusqu'à l'introduction de géométries réelles et mesurées.

## 6. Limites qui restent déterminantes

- la patte égale3mm est un cas géométrique de sensibilité, pas une taille sélectionnée ni une prescription de soudage ;
- l'hypoténuse est représentée par des hexaèdres coupés pondérés, avec hypothèse de déformation uniforme au sein de la cellule ;
- le métal d'apport et la HAZ n'ont pas de propriétés distinctes ; aucune contrainte résiduelle, déformation de soudage, porosité, défaut de fusion, manque de pénétration ou défaut géométrique n'est modélisé ;
- les cordons sont parfaitement fusionnés aux pièces parentes ; le contact, le frottement, le matage, le M5, la précharge et le comportement non linéaire sont absents ;
- les percentiles sont échantillonnés par élément, pas pondérés par volume ;
- aucune limite admissible, aucun taux d'utilisation et aucun verdict pass/fail n'est attribué au métal de soudure ;
- les nuances et dimensions réelles du RHS et de la selle, les rayons, la couture de fabrication, le procédé, le métal d'apport, le WPS/PQR et l'inspection restent inconnus ;
- aucun benchmark second solveur ni essai physique n'a été réalisé.

## 7. Étapes requises avant un nouveau calcul local

1. Mesurer le rayon extérieur réel du RHS, son épaisseur tolérancée, sa couture et ses dimensions ; déterminer le jeu réel de la poche usinée.
2. Définir avec le procédé de soudage le profil du cordon, sa gorge et ses dimensions, les rayons de pied et de racine, la terminaison/run-out et les détails d'accès.
3. Reconstruire une géométrie locale avec rayons finis et transitions représentatives de fabrication ; préserver les discontinuités réellement présentes, mais supprimer les arêtes artificielles.
4. Construire un maillage conforme local (prismes/tétraèdres ou éléments adaptés) et comparer des métriques nominales/structurales avec les maxima de Gauss ; contrôler l'effet des éléments cut-cell.
5. Vérifier la sensibilité au maillage après géométrie réelle, puis confronter à un second solveur ou à un essai instrumenté.
6. Obtenir les efforts réels de l'actionneur, notamment blocage, butée, impacts et transitoires, puis refaire les cas de charge.

**Décision :** déplacement global stable, contraintes locales RHS proches d'une stabilité entre0,75 et0,50mm, mais pics de selle et de cordon non convergés. Aucun dimensionnement de soudure, aucune qualification, aucune libération fabrication, aucun mouvement télescopique sous charge véhicule et aucun levage ne sont autorisés.

## 8. Fichiers

- Solveur : `simulation/experiments/mechanical-design/front_arm_v8_rhs_explicit_weld_fea_screen_v1.py`
- Comparaison trois maillages : `simulation/experiments/mechanical-design/front_arm_v8_explicit_weld_local_mesh_convergence_v1.py`
- Rapports de convergence : `simulation/results/front_arm_v8_explicit_weld_local_mesh_convergence_v1.json` et `.csv`
- Rapports FEA0,50/0,75/1,00mm : `simulation/results/front_arm_v8_rhs_explicit_weld_fea_screen_v1_leg3_weld0p5_fullrefine.*`, `_weld0p75_fullrefine.*` et `_weld1p0_fullrefine.*`
- Tests : `tests/test_front_arm_v8_explicit_weld_local_mesh_convergence.py`
- Étude du joint : `docs/mechanical/front-arm-v8-machined-saddle-c-weld-study-v1.md`
