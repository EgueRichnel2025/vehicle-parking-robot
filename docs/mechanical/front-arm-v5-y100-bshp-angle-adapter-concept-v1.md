<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V5 Y100 — adaptateurs d'angle 90° pour guidages BSHP SNS taille 20

**Statut : géométrie paramétrique de packaging construite ; épaisseurs provisoires ; résistance, visserie, support des rails et collisions globales non validés.**

## 1. Correction du datum H / H1 / H2

Le contrôle du STEP a trouvé une enveloppe native de corps de 44 × 25,35 × 75 mm. La valeur 25,35 mm n'est pas une contradiction avec H=30 mm : elle correspond exactement à **H1=25,35 mm** au catalogue Bosch Rexroth R999000485/2025-11. Le catalogue distingue H=30 mm pour l'ensemble bloc + rail, H1=25,35 mm pour le datum du bloc, et H2=20,55 mm sans bande de protection ou 20,75 mm avec bande. Le rail R1605 taille 20 a A2=20 mm et une hauteur H2 de 20,55 mm sans bande, cohérente avec le bloc. La valeur STEP est donc réconciliée avec H1 ; elle ne doit pas être étiquetée H.

Autres recoupements directs : largeur A=44 mm, longueur B=75 mm (tolérance supérieure +0,5), face d'appui B1=49,6 mm, entraxes de fixation E1=32 mm et E2=36 mm. Le motif de trous extrait du STEP est bien X=±16 mm et Z=±18 mm.

## 2. Placement du bloc par rapport au rail

Le repère de travail conserve l'axe rail vertical Z :

`(X_robot, Y_robot, Z_robot) = (−Y_STEP, X_STEP, Z_STEP)`.

La face de fixation M5 native Y=0 devient une face YZ normale à −X_robot. L'axe de hauteur du système est X_robot. Avec le rail size20 sans bande, H=30 mm et H2=20,55 mm, le centre du rail est à :

`30 − 20,55/2 = 19,725 mm`

de la face M5 du bloc. Pour le rail proxy centré à X=−1099 mm, le plan de fixation du bloc est donc X=−1118,725 mm. Le corps du bloc s'étend de ce plan jusqu'à X=−1093,375 mm (H1=25,35 mm) ; le rail size20 enveloppe X=[−1109,275 ; −1088,725] mm. Ces enveloppes se recouvrent, comme attendu pour un bloc qui enveloppe le rail ; le bloc est affiché en filaire et exclu des tests de collision en tant que simple boîte englobante.

## 3. Architecture de l'équerre

Deux adaptateurs en L, un par bloc, tournent l'interface verticale YZ du bloc vers une semelle horizontale XY qui vient sous le nouveau yoke. Les dimensions sont des valeurs d'implantation, pas des dimensions calculées en résistance :

| Élément | Valeur de concept |
|---|---:|
| Âme verticale | 6 × 56 × 66 mm |
| 4 trous de passage vers le bloc | Ø5,5 mm ; entraxes 32 × 36 mm |
| Semelle horizontale | 36 × 56 × 6 mm |
| 2 trous de semelle par adaptateur | Ø6,6 mm, entraxe Y 32 mm |
| Yoke mobile | 36 × 156 × 8 mm |
| Entraxe des rails | 100 mm |
| Centres Y des rails révisés | −162 et −62 mm |

Le déplacement des deux centres de rail de +8 mm vers le centre du gabarit permet de garder les plaques de 56 mm dans l'enveloppe nominale Y=[−192 ; +192] mm avec une réserve géométrique nominale de 2 mm côté extérieur. Cette réserve est serrée et doit être testée contre la scène et le châssis mesuré.

Le yoke est reculé du côté extérieur des blocs : ses bornes X sont [−1160,725 ; −1124,725] mm ; les faces M5 des blocs sont à X=−1118,725 mm. Ce découpage évite que la plaque horizontale traverse le volume de la boîte englobante du patin. Les deux semelles et le yoke possèdent quatre axes Ø6,6 mm alignés (deux par adaptateur) ; aucune vis n'est sélectionnée.

## 4. Longueur de rail et course

Le concept utilise une enveloppe de rail 116 mm, Z=34–150 mm. Pour le bloc, B+0,5=75,5 mm et la course de 36 mm donnent une enveloppe balayée de 111,5 mm. La réserve axiale idéale est donc 4,5 mm au total, soit 2,25 mm par extrémité si parfaitement centrée. Cette marge est faible et n'inclut pas les butées, surcourses, tolérances ni le montage.

Le catalogue présente différentes versions de rails R1605. Le rail à bande et brides possède une hauteur H2=20,75 mm et T1 min=13 mm ; la version à capuchons plastiques possède H2=20,55 mm et T1 min=10 mm. Les deux ont T=60 mm et T1S préféré=28 mm. Aucune version commerciale n'est encore choisie. La formule L=nB×T−4 donne 116 mm pour deux trous. La cote T1 est la position des trous près des extrémités, pas la marge de déplacement du patin.

## 5. Ce qui est créé et ce qui ne l'est pas

La scène Blender dérivée contient deux enveloppes rail R1605, deux boîtes filaires de bloc R1622, deux adaptateurs en L percés, et un yoke mobile avec les trous d'assemblage de principe. La scène source Y100 V1 est conservée intacte. Les dimensions des pièces d'angle (6 mm) et du yoke (8 mm) servent uniquement à tester l'espace ; aucun alliage, état métallurgique, traitement, rayon intérieur, cordon de soudure, boulon, couple ou engagement fileté n'est défini.

Le support longitudinal des rails de 116 mm reste absent : les pieds d'extrémité précédents ne soutiennent pas toute la longueur. La métrologie du châssis est toujours manquante. Le dépistage complet des 412 poses et des collisions entre états continus n'a pas été exécuté sur cette nouvelle architecture.

## 6. Portes restantes

1. Obtenir le CAD exact d'une référence complète R1622 et le rail R1605 dans sa version retenue ; valider les solides avec un noyau B-Rep.
2. Vérifier la gorge du bloc, la section du rail, les datums d'assise et les surfaces de contact avec le modèle configuré.
3. Réaliser le balayage Blender indépendant des 412 états, incluant les deux nouveaux angles, le yoke et les supports fixes.
4. Concevoir le support longitudinal réel des rails et ses attaches au châssis mesuré.
5. Dimensionner les âmes, semelles, yoke, trous, boulons, joints, déformations et efforts de guidage ; réaliser les calculs et la FEA après validation des charges.
6. Concevoir séparément le verrou mécanique positif et la protection anti-chute indépendante.

Aucune FEA, fabrication, opération chargée ou levage de véhicule n'est autorisé par ce concept.

## 7. Artefacts

- Constructeur Blender : `simulation/experiments/mechanical-design/build_front_arm_v5_y100_bshp_angle_adapter_concept_v1.py`.
- Rapport JSON : `cad/reports/robot/front_arm_v5_y100_bshp_angle_adapter_concept_v1.json`.
- Scène : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v5_y100_bshp_angle_adapter_concept_v1.blend`.
- Tests : `tests/test_front_arm_v5_y100_bshp_angle_adapter_concept_v1.py`.
