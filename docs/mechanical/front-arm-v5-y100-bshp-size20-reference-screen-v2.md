<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V5 Y100 — correction des axes et nouvel écran BSHP SNS taille 20 V2

**Statut : dimensions catalogue réinterprétées correctement ; incompatibilité du yoke/rail actuel confirmée au niveau de l'enveloppe ; interface de montage et nouvelle architecture toujours non définies.**

> **Erratum V1 :** le premier écran a inversé les cotes A et B. Pour le SNS taille 20, A = 44 mm est la largeur transversale du bloc, tandis que B+0,5 = 75 mm est sa longueur axiale. Les conclusions V1 portant sur les 175 mm de largeur de paire, les 80 mm de course balayée, les réserves de rail de 4/36 mm et le décalage vertical +6 mm sont invalides. Le rapport V1 est conservé uniquement pour traçabilité et marqué `SUPERSEDED_DIMENSION_AXIS_MAPPING_ERROR`.

## 1. Source et conventions de dessin

Référence documentaire : Bosch Rexroth AG, *Ball rail systems — High Precision BSHP*, **R999000485/2025-11**, chapitre SNS — Slimline, normal, standard height, pages 56–57. La page 57 fournit le dessin dimensionnel orthographique et le tableau de dimensions du bloc SNS acier R1622 taille 20.

- Catalogue (copie de consultation) : <https://www.scribd.com/document/1050067054/BSHP-R999000485-2025-11-EN>.
- Recherche CAD officielle Bosch Rexroth par numéro de matériel : <https://www.boschrexroth.com/en/tr/downloads/cad-files/>.
- Page officielle Linear Motion Technology et configurateurs de blocs/rails : <https://www.boschrexroth.com/en/tr/c/linear-motion-technology/>.
- Le dessin orthographique a également été visuellement recoupé avec la page 55 d'un ancien catalogue BSHP, où la même convention A/B/H est explicitement représentée. Les valeurs utilisées ici sont celles du tableau 2025-11.

Le configurateur fabricant demande une configuration ou un numéro de matériel pour obtenir les fichiers CAD. Aucun code complet n'est choisi ici : classe de précharge, précision, joints et options de chaîne ne sont pas fixés.

Le portail Bosch a fourni un fichier de famille générique `R1622_size20.stp` (STEP product definition `1622-8XX-2X`, 262 174 octets, un `MANIFOLD_SOLID_BREP` déclaré). Son SHA-256 est `a6873ebb7c57633ba944ea45e6bab0622d2370743557a72363db9622bdad6197`. Il a été téléchargé dans `/tmp/vehicle-parking-robot-bosch-reference/`, jamais ajouté au dépôt. **Le B-Rep n'a pas été réouvert par un noyau géométrique** ; aucun bounding box solide, plan de montage, motif de trous ou géométrie de face n'a donc été extrait/validé. Ce téléchargement générique n'est ni un code de commande complet, ni une sélection de variante.

## 2. Dimensions et orientation corrigées

| Symbole du catalogue | Valeur SNS taille 20 | Sens dans le dessin | Correspondance provisoire Y100 |
|---|---:|---|---|
| A | 44 mm | Largeur totale dans la vue d'extrémité | Axe transversal Y, hypothèse d'implantation |
| B+0,5 | 75 mm | Longueur totale du bloc dans la vue latérale | Axe de course Z ; enveloppe de packaging conservatrice 75,5 mm |
| H | 30 mm | Hauteur normale à la face de montage | Axe X, si les deux rails sont montés sur un plan commun normal à X |
| m | 0,35 kg | Masse du bloc | Donnée catalogue, non utilisée pour les charges projet |
| S2 | M5 | Filetage d'attache du bloc dans le tableau dimensionnel | Donnée d'interface à confirmer dans le CAD de la variante |

La correspondance A→Y, B→Z, H→X est un repère de travail pour comparer l'enveloppe des deux rails espacés suivant Y. Elle ne remplace pas la transformation et le modèle d'assemblage officiels. Le dessin fournisseur montre A comme largeur transversale, B comme longueur axiale et H comme hauteur normale à la face de montage ; ces axes ne doivent plus être permutés.

### Ratings catalogués — par bloc SNS taille 20, sans chaîne de billes

| Grandeur | Valeur |
|---|---:|
| C dynamique | 23 400 N |
| C₀ statique | 29 800 N |
| Mt dynamique / statique | 300 / 380 N·m |
| ML dynamique / statique | 200 / 260 N·m |
| Base de durée de vie dynamique | 100 000 m |

Ces valeurs sont des ratings de référence du fabricant par bloc. Elles ne sont pas les charges de calcul du robot et ne doivent pas être additionnées ou multipliées par deux sans calcul de la répartition, des moments combinés, de la rigidité du montage et du facteur de sécurité statique.

## 3. Recalcul d'enveloppe transversale

Le pas entre rails du concept actuel est 100 mm. Si A=44 mm est placé dans la direction de la paire, l'enveloppe extérieure des deux blocs vaut :

`100 + 44 = 144 mm`.

Le yoke V1 ne mesure que 128 mm en Y. Il manque donc **16 mm**, soit un dépassement d'enveloppe de **8 mm par côté** si les blocs sont centrés sur le yoke.

Ce chiffre n'autorise pas à fixer la nouvelle largeur du yoke à 144 mm. Le plan d'attache réel du bloc, les filetages M5, les entraxes de fixation et l'orientation du bloc sur le rail doivent être repris du modèle CAD exact. L'enveloppe de paire n'est qu'un premier contrôle de place.

## 4. Recalcul de course axiale et longueur de rail

La cote B+0,5 est 75 mm ; pour un écran conservateur on utilise une enveloppe axiale maximale de **75,5 mm**. Avec la course nominale de 36 mm :

`75,5 + 36 = 111,5 mm` de longueur balayée par le bloc.

Le rail proxy actuel ne mesure que 84 mm (Z56–140 mm). Il est donc **27,5 mm plus court que l'enveloppe balayée**, avant même d'ajouter des réserves de fin de course.

En conservant le centre axial du bloc proxy à Z=74 mm, le bloc SNS comparateur occuperait :

| État | Enveloppe Z du bloc | État des extrémités du rail proxy Z56–140 |
|---|---:|---|
| Rangé, course 0 mm | Z36,25 à 111,75 mm | Dépassement inférieur de 19,75 mm |
| Levé, course 36 mm | Z72,25 à 147,75 mm | Dépassement supérieur de 7,75 mm |

### Longueur de rail issue de la formule fabricant

Pour le rail standard SNS/SNO taille 20, le catalogue indique un pas de trous T=60 mm et la formule de longueur recommandée `L = nB × T − 4 mm`. Avec deux trous (`nB=2`) :

`L = 2 × 60 − 4 = 116 mm`.

Un rail de 116 mm ne laisse que **4,5 mm de réserve totale** après le balayage bloc+course de 111,5 mm, soit 2,25 mm par extrémité si l'ensemble est centré idéalement. C'est une marge géométrique très faible ; elle n'est pas approuvée par une prescription d'extrémité du fabricant et n'intègre ni butées, ni surcourse, ni tolérances, ni besoin de support.

En centrant mathématiquement l'enveloppe de course actuelle dans un rail de 116 mm, celui-ci couvrirait Z34–150 mm. Cela déplace son centre nominal de 98 à 92 mm et exige d'allonger le support longitudinal tout en redéfinissant ses fixations. Ce n'est **pas** une modification CAD autorisée ou validée.

Le catalogue donne également T1 min=13 mm, T1 préféré=28 mm et T1 max=50 mm pour le rail taille 20. T1 décrit la position des trous de fixation par rapport aux extrémités du rail ; ce n'est pas le jeu libre de déplacement du bloc. Il ne faut pas confondre ces deux marges.

## 5. Découverte de l'interface : le yoke horizontal V1 n'est pas une face de montage vérifiée

Le yoke V1 est une plaque horizontale XY, de normale Z. Sous la correspondance provisoire A→Y, B→Z, H→X, la face de montage du bloc est un plan YZ, de normale X. Ces plans ne sont pas parallèles : l'interface supposée du V1 n'est donc pas une représentation vérifiée de l'attache d'un SNS taille 20.

Conséquences :

- ne pas simplement élargir la plaque horizontale de 128 à 144 mm ;
- redéfinir le plan de montage commun des deux rails et la face d'appui des blocs ;
- obtenir le CAD officiel pour placer les quatre filetages et les surfaces de contact de chaque bloc ;
- concevoir ensuite une plaque mobile/équerres qui relient les faces réelles des blocs au porte-pivot, en contrôlant l'interférence avec la plaque porte-pivot, le bossage, le longeron, la traverse et le bras télescopique ;
- revoir le support fixe des rails sur toute leur longueur : les deux petits pieds d'extrémité du concept précédent ne constituent pas un motif de fixation longitudinal de rail.

Le V2 est donc volontairement un **écran d'incompatibilité et d'orientation**, pas un yoke de remplacement.

![Correction des axes A/B et des marges de course](../../assets/diagrams/mechanical/front-arm-v5-y100-bshp-size20-reference-screen-v2.svg)

## 6. Portes qui bloquent la géométrie finale

1. Obtenir et ouvrir le fichier CAD/STEP fournisseur correspondant à un code complet avec un noyau B-Rep, puis vérifier directement les vues, le plan de montage, les filetages et l'orientation A/B/H. Le STEP générique téléchargé n'a pas été géométriquement réouvert.
2. Choisir le plan de montage des deux rails et vérifier qu'ils sont coplanaires, parallèles et soutenus sur la longueur nécessaire.
3. Reconstituer l'interface mobile des deux blocs, les adaptateurs et l'attache au porte-pivot ; refaire les contrôles de collision et les dégagements du soubassement.
4. Revoir la longueur de rail et la course avec les exigences de butées et les marges constructeur, pas seulement la formule de longueur recommandée.
5. Obtenir les charges vérifiées et faire les calculs de charges équivalentes, durée de vie, facteur statique, moments, rigidité et fixation selon les règles du fabricant et les normes applicables.
6. Conserver séparément le verrou positif de service et la protection anti-chute sur toute la course. Les guidages ne sont pas des verrous.
7. Mesurer le châssis physique et confirmer les zones d'attache permises avant de modéliser un berceau ou une plaque de support finale.

La documentation Bosch indique que les systèmes à billes sont destinés au guidage et au positionnement dans une machine ; une utilisation critique pour la sécurité n'est permise que si elle est expressément spécifiée et autorisée dans la documentation produit. Le présent projet n'a reçu aucune telle autorisation.

## 7. Décision

**Ne pas construire ni valider le yoke V2 à partir de la seule enveloppe catalogue.** La correction montre que le bloc est plus long axialement que dans l'étude V1, que la paire est plus étroite en plan que le calcul V1 ne l'indiquait, et surtout que la face de montage doit être redéfinie. La suite correcte est d'obtenir le CAD fabricant exact, d'établir l'orientation et le plan de montage, puis de faire une nouvelle conception d'adaptateur.

Aucun produit n'est sélectionné, aucun rating n'est déclaré admissible, et aucune FEA, fabrication, mouvement sous charge ou opération de levage du véhicule n'est autorisée.

## 8. Fichiers

- Calcul V2 : `simulation/experiments/mechanical-design/screen_front_arm_v5_y100_bshp_size20_reference_v2.py`.
- Rapport V2 : `cad/reports/robot/front_arm_v5_y100_bshp_size20_reference_v2.json`.
- Schéma : `assets/diagrams/mechanical/front-arm-v5-y100-bshp-size20-reference-screen-v2.svg`.
- Tests : `tests/test_front_arm_v5_y100_bshp_size20_reference_v2.py`.
- Rapport V1 obsolète conservé avec marqueur d'erratum : `cad/reports/robot/front_arm_v5_y100_bshp_size20_reference_v1.json`.


## Erratum complémentaire — datum H1 et hauteur rail H2

La lecture topologique du STEP a donné une étendue verticale du corps de 25,35 mm. La table dimensionnelle du catalogue R999000485/2025-11 distingue H=30 mm, H1=25,35 mm et H2=20,75 mm avec bande / 20,55 mm sans bande. L'étendue STEP égale donc exactement H1 ; elle ne contredit pas H. La hauteur globale H se rapporte au système bloc + rail. Pour un placement du bloc par rapport au rail sans bande, la distance entre la face M5 du bloc et le centre du rail vaut `H − H2/2 = 19,725 mm`. Cette relation est désormais la base du nouveau concept d'adaptateur Y100.
