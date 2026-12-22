# V8 — selle usinée monobloc et attache RHS par cordons en C

**Date :** 14 décembre 2026  
**Statut au 15 décembre 2026 :** variante de fabrication et tracé de soudure explicités ; deux cas FEA convergés numériquement avec volumes de cordon explicites ; convergence locale non réalisée, taille de soudure non sélectionnée. Aucune libération de fabrication.

## 1. Décision de conception candidate

Pour éviter un assemblage de trois plaques avec deux soudures internes supplémentaires dans la selle, la variante étudiée est une **selle monobloc usinée** dans un brut acier rectangulaire nominal de100×38×22mm. Une poche traversante ouverte depuis le dessous, de76×26×22mm, laisse une couronne et deux jambes nominales de12mm.

| Paramètre de brut/poche | Valeur candidate |
|---|---:|
| Brut nominal | 100×38×22mm |
| Poche ouverte depuis le dessous | 76×26×22mm |
| Épaisseur nominale couronne/jambes | 12mm |
| Volume brut | 83 600mm³ |
| Volume enlevé par la poche rectangulaire idéale | 43 472mm³ |
| Volume restant idéal avant les trous M5 | 40 128mm³ |

Cette route évite les soudures d'assemblage de la selle elle-même. Elle ne résout pas l'attache de la selle au RHS, qui reste la liaison structurale principale. Le rayon intérieur de la poche doit être déterminé à partir du rayon extérieur réel du RHS et du jeu de montage ; aucun rayon n'est supposé dans la scène actuelle. Le brut, les nuances d'acier, les tolérances, l'état de surface et la capacité d'usinage restent à confirmer.

## 2. Tracé de soudure retenu pour l'étude

Le modèle RHS précédent utilisait un recouvrement latéral théorique de22×26mm. Dans la géométrie à coins carrés, la face plane latérale du RHS s'arrête àZ=39,5mm ; la zone latérale plane exploitable par le tracé actuel est donc limitée àZ=18..39,5mm, soit21,5mm de hauteur. La portion Z=39,5..44mm correspond à la transition de coin et n'est pas créditée comme face plane.

Le candidat de soudure comporte deux groupes indépendants en forme de **C**, un par flanc :

| Segment | Longueur par côté | Emplacement nominal |
|---|---:|---|
| Talon inférieur continu | 22mm | X=3..25mm, Z=18mm |
| Retour avant | 21,5mm | X=3mm, Z=18..39,5mm |
| Retour arrière | 21,5mm | X=25mm, Z=18..39,5mm |
| **Total par côté** | **65mm** | 3 segments continus |
| **Deux côtés** | **130mm** | 6 segments au total |

Le bord supérieur de chaque jambe, au voisinage du raccord selle-couronne et du coin du RHS, n'est pas soudé dans cette variante. L'accès au coin et le rayon réel ne sont pas établis ; **aucune soudure de toit ni aucun effet de contact du toit n'est crédité**. L'accès des deux retours d'extrémité doit également être contrôlé avec les fermetures réelles du RHS et le châssis du robot.

La scène CAO dédiée contient six solides triangulaires correspondant à ce tracé. Le contrôle indépendant a vérifié six objets, une longueur totale reportée de130mm et un volume total de bead de585mm³ (légèrement arrondi par le maillage Blender). Cette validation porte uniquement sur la cohérence des solides et des métadonnées, pas sur l'accès atelier ni la qualité métallurgique.

## 3. Dimension de soudure : sensibilité seulement

La scène et le premier FEA utilisent une patte égale nominale de3mm comme scénario géométrique. Pour une soudure d'angle égale idéale, la gorge géométrique correspondante est `3/√2 = 2,121mm`. Cette valeur n'est ni une taille sélectionnée ni une prescription à souder.

Le dépistage de groupe de lignes balaie les pattes2,5 /3,0 /3,5mm, les deux répartitions de charge (un seul côté ou partage50/50) et deux excentricités hors-plan :

- 12mm : différence entre la face externe nominale de la selle àY=50mm et le flanc du RHS àY=38mm ;
- 16,75mm : ancienne excentricité de sensibilité, conservée comme cas de comparaison, mais non démontrée par la géométrie actuelle du patch de charge.

Le groupe de lignes utilise le centroïde et les seconds moments du tracé en C, le cisaillement direct, la torsion dans le plan due à l'écart Z entre le point de charge et le centroïde, et une force normale de ligne associée à l'excentricité hors-plan. Les résultats restent des indicateurs élastiques simplifiés ; ils n'incluent pas la flexibilité de la paroi, la concentration au pied du cordon, l'effet de terminaison, le transfert de charge non uniforme ni les coefficients d'un code de calcul.

Pour le cas haut historique2 175,532N, un seul côté reprenant100% de la charge :

| Patte égale hypothétique | Gorge géométrique | Indicateur VM, eY=12mm | Indicateur VM, eY=16,75mm |
|---:|---:|---:|---:|
| 2,5mm | 1,768mm | 84,34MPa | 88,25MPa |
| 3,0mm | 2,121mm | 70,28MPa | 73,54MPa |
| 3,5mm | 2,475mm | 60,24MPa | 63,03MPa |

Le point le plus sollicité par cette répartition simplifiée se trouve près du retour avant et du talon inférieur, vers(X=3 ; Z=18,03)mm. Ces indicateurs n'ont aucun admissible associé (`allowable_MPa=null`) et aucun pass/échec n'est attribué. La ligne de3,5mm ne constitue pas une recommandation : l'épaisseur du RHS n'est que4,5mm et un dimensionnement de soudure doit respecter le code, le métal de base, la préparation et le procédé réellement retenus.

La valeur haute de2,1755kN est une ancienne sensibilité d'actionnement, pas une poussée de blocage, nominale ou de butée mesurée. La valeur12mm dérive du placement géométrique de la selle ; le cas16,75mm est conservé pour montrer la sensibilité à cette incertitude.

## 4. FEA solide avec volumes de soudure explicites

Le modèle 3D distinct remplace la liaison parfaite par six volumes triangulaires de soudure égale de3mm :

- les nœuds selle/RHS sont séparés sur les surfaces qui se touchent mais ne sont pas soudées ;
- les solides de soudure partagent leurs faces de nœuds avec le RHS et la selle le long des six segments ;
- aucun lien direct n'est conservé entre la selle et le RHS hors des volumes de soudure ;
- aucun contact porteur, frottement, appui de toit, cordon supérieur, métal d'apport distinct ou HAZ n'est modélisé.

Cette topologie est plus représentative du tracé C que la liaison parfaite du premier dépistage, car l'effort doit passer par les six volumes de cordon. Elle reste une idéalisation : la fusion entre bead et pièces parentes est parfaite, et le module/ν du cordon sont les mêmes proxies que ceux des pièces. La résistance du métal d'apport, les contraintes résiduelles, les défauts, l'apport thermique, les déformations de soudage, la fatigue et les critères de code ne sont pas établis.

Le maillage utilise1mm dans les volumes de soudure (environ trois éléments sur la patte supposée),0,9mm au travers de la paroi nominale du RHS et1,4mm ailleurs. Les cellules hexaédriques coupées par l'hypoténuse triangulaire sont pondérées par leur fraction de section exacte sous hypothèse de déformation uniforme : le volume maillé retrouve585mm³, mais il ne s'agit pas d'un maillage tétraédrique conforme du cordon. Les contraintes de pied et de terminaison restent sujettes à une étude de convergence locale ; un maximum de Gauss près d'un angle vif ne doit pas être lu comme une contrainte nominale de dimensionnement.

Le solveur, les rapports JSON/CSV et l'issue numérique de ce calcul sont répertoriés dans `simulation/experiments/mechanical-design/front_arm_v8_rhs_explicit_weld_fea_screen_v1.py` et `simulation/results/front_arm_v8_rhs_explicit_weld_fea_screen_v1_leg3.*` dès que le calcul converge.

## 5. Ce qui reste obligatoire

1. Relever le RHS réel : nuance/certificat, épaisseur tolérancée, rayon extérieur des coins, couture longitudinale, revêtement et état de surface.
2. Confirmer la possibilité d'usinage et le rayon intérieur de la selle ; produire un plan coté et un plan de contrôle dimensionnel.
3. Choisir le code et le procédé de soudage, le métal d'apport, la taille et la longueur d'angle, la préparation, la séquence, les accès, le WPS/PQR, les qualifications et l'inspection.
4. Obtenir l'enveloppe d'effort réelle de l'actionneur : poussée nominale, poussée de blocage/limite courant, butée, impact et transitoires.
5. Raffiner localement les pieds/terminaisons, coins du RHS et zones de transfert ; vérifier paroi locale, plastification, voilement/crippling, fatigue et déformations avec un second solveur ou un essai instrumenté.
6. Revalider les collisions et accès d'outils dans l'assemblage robot/véhicule complet.

**Décision :** ce tracé C et la selle usinée sont des candidats de modélisation seulement. Pas de qualification de soudure, pas de libération fabrication, pas de déplacement télescopique sous charge véhicule et pas de levage.

## 6. Fichiers

- Constructeur CAO : `simulation/experiments/mechanical-design/build_front_arm_v8_machined_saddle_c_weld_concept.py`
- Validateur CAO : `simulation/experiments/mechanical-design/validate_front_arm_v8_machined_saddle_c_weld_concept.py`
- Scène séparée : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v8_machined_saddle_c_weld_concept.blend`
- Rendu : `assets/renders/front_arm_v8_machined_saddle_c_weld_concept/v8_c_weld_layout_isometric.png`
- Rapports CAO : `cad/reports/robot/front_arm_v8_machined_saddle_c_weld_concept.json` et `_validation.json`
- Groupe de lignes : `simulation/experiments/mechanical-design/front_arm_v8_c_weld_group_screen_v1.py` et `simulation/results/front_arm_v8_c_weld_group_screen_v1.*`
- FEA volumes de soudure : `simulation/experiments/mechanical-design/front_arm_v8_rhs_explicit_weld_fea_screen_v1.py`

## 7. Addendum du 15 décembre 2026 — FEA explicite et comparaison

Le calcul `front_arm_v8_rhs_explicit_weld_fea_screen_v1.py` a été exécuté avec un pas global maximal de1,4mm, un pas RHS de0,9mm, un pas de cordon de1,0mm et une patte égale hypothétique de3,0mm. Le maillage comporte116 580 éléments actifs (93 480 RHS,22 356 selle,744 cordon),140 602 nœuds et421 806 degrés de liberté. Cinq éléments traversent la paroi RHS nominale de4,5mm. Le volume de cordon intégré par fractions de cellules vaut585mm³, identique au volume nominal de la CAO ;372 cellules de bord sont pondérées.

Les deux résolutions CG ont convergé sans relâcher les tolérances :5 839 itérations et résidu relatif9,864×10⁻⁹ pour le côté plein ;4 242 itérations et9,963×10⁻⁹ pour le partage symétrique. L'erreur d'équilibre réaction/charge est respectivement1,528×10⁻⁶% et2,461×10⁻⁷%. Ces contrôles établissent la convergence numérique de ce système discret, pas l'exactitude physique du joint.

Au cas historique haut2 175,532N, côté unique reprenant100% : déplacement maximal0,015174mm ; RHS P95/P99/pic11,885/18,537/132,322MPa ; selle16,782/32,668/216,601MPa ; cordon58,470/109,056/157,592MPa. Le pic du cordon est vers(X=2,5 ; Y=38,5 ; Z=39,011)mm, près de la terminaison haute du retour avant. Au partage idéal50/50 : déplacement0,006100mm ; RHS P95/P99/pic6,108/10,423/65,031MPa ; selle10,603/23,151/104,622MPa ; cordon40,381/60,606/75,981MPa.

La ligne de région spécifique au cordon est désormais nommée `lower_toe_X3_to25_only` : elle ne couvre que le talon longitudinal, et non les retours situés entreX=0..3mm et25..28mm. Les valeurs « all » couvrent les six segments et sont celles utilisées pour signaler le pic global du cordon.

Une comparaison appariée avec le modèle à liaison parfaite (pas global1,4mm, RHS0,9mm, mêmes charges, appuis et patch4×4mm) donne une augmentation du déplacement maximal de31,69% lorsque le côté reprend toute la charge (0,011522→0,015174mm) et de36,62% au partage50/50 (0,004465→0,006100mm). Sur le cas unilatéral, les pics base métal augmentent également de37,87% dans le RHS et27,19% dans la selle. Ce comparatif mesure l'effet de la topologie de liaison idéalisée dans les modèles, et ne constitue pas une capacité admissible du joint.

**Important — interprétation :** les cordons sont fusionnés parfaitement aux pièces parentes avec le même E/ν proxy ; le métal d'apport, sa résistance, la HAZ, les contraintes résiduelles, les défauts, l'accès soudage, la séquence et le contact selle/RHS ne sont pas modélisés. Aucun allowable, taux d'utilisation ou pass/fail n'est attribué aux cordons. Le pic de157,59MPa près d'une terminaison vive est sensible au maillage et à l'approximation de cellules coupées ; il ne doit pas être comparé à l'admissible proxy S355 de177,5MPa.

Le statut reste `linear_elastic_explicit_weld_solid_screen_converged_mesh_convergence_pending`. Une convergence locale du pied/retour/terminaison, un modèle de contact et de fusion plus réaliste, une validation par second solveur ou essai instrumenté, les matières certifiées et les efforts réels d'actionneur sont encore requis. Aucun levage ni déplacement télescopique sous charge véhicule n'est autorisé.

## 8. Fichiers de l'extension explicite

- Solveur : `simulation/experiments/mechanical-design/front_arm_v8_rhs_explicit_weld_fea_screen_v1.py`
- Rapport/CSV : `simulation/results/front_arm_v8_rhs_explicit_weld_fea_screen_v1_leg3.json` et `.csv`
- Comparateur : `simulation/experiments/mechanical-design/front_arm_v8_explicit_weld_vs_perfect_bond_comparison_v1.py`
- Comparaison JSON/CSV : `simulation/results/front_arm_v8_explicit_weld_vs_perfect_bond_comparison_v1.json` et `.csv`
- Tests : `tests/test_front_arm_v8_machined_saddle_c_weld_concept.py` et `tests/test_front_arm_v8_rhs_explicit_weld_fea_screen.py`

## 9. Addendum du 15 décembre 2026 — raffinement local en trois niveaux

La sensibilité de maillage locale a été étendue à1,00/0,75/0,50mm dans tous les segments C et les sous-intervalles adjacents, en conservant1,40mm global et0,90mm au travers du RHS. Les maillages comptent126 516,166 498 et252 396 éléments ; les trois intègrent585mm³ de cordons. Les six résolutions CG convergent avec résidus relatifs entre9,73e-9 et1,00e-8 et équilibre des forces inférieur à2,1e-6%.

Les déplacements maximaux changent de moins de0,51% entre les deux derniers niveaux. En revanche, de0,75 à0,50mm, le pic du cordon augmente encore de36,05% (cas unilatéral) et36,41% (symétrique), et le pic de la selle de21,71/21,82%. Au cas unilatéral, le maximum du cordon atteint269,16MPa et celui de la selle324,09MPa près de la terminaison haute du retour avant/angle supérieur du RHS. Les pics locaux ne sont donc pas convergés ; aucun admissible ne doit leur être appliqué.

Le niveau0,35mm n'a pas été lancé : sans rayons réels de pied/terminaison, rayon RHS et détails de fabrication, raffiner davantage les arêtes vives risque d'affiner une concentration géométrique artificielle plutôt qu'une contrainte de conception. La suite exige une définition géométrique finie du cordon et des coins, puis un maillage local conforme et une nouvelle étude de convergence. Le détail complet est dans [l'étude de sensibilité de maillage locale](front-arm-v8-explicit-weld-local-mesh-convergence-v1.md).

