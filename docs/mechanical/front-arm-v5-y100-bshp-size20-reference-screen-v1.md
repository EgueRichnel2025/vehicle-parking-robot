<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V5 Y100 — confrontation à une référence de guidage industriel BSHP taille 20 V1

> **ERRATUM — DOCUMENT OBSOLÈTE.** Le dépistage V1 a inversé les axes A et B du dessin fabricant. Pour le bloc SNS taille 20, A=44mm est la largeur transversale et B+0,5=75mm est la longueur axiale. Les calculs V1 de débord, de course balayée et de réserve de rail sont invalides. Consulter exclusivement `front-arm-v5-y100-bshp-size20-reference-screen-v2.md` et le rapport V2.

**Statut : incompatibilité d'enveloppe détectée. La référence Bosch Rexroth SNS taille 20 est un comparateur documentaire uniquement ; elle n'est ni commandée, ni sélectionnée, ni approuvée pour un appareil de levage de véhicule.**

## 1. Objet et source examinée

Cette étude confronte les enveloppes génériques du concept transversal Y100 à une géométrie et à des données catalogue industrielles. La référence choisie pour l'exercice est le bloc à billes Bosch Rexroth BSHP **SNS, taille 20, référence de famille R1622**, avec rail standard taille 20 de famille R1605.

Document examiné : Bosch Rexroth AG, *Ball rail systems — High Precision BSHP*, catalogue **R999000485/2025-11**. La page produit officielle BSHP donne accès à la gamme et à ses ressources. Les dimensions et ratings ci-dessous sont transcrits du tableau constructeur de la taille 20 et non calculés à partir du modèle Y100.

- Page produit fabricant : <https://www.boschrexroth.com/en/us/c/high-precision-ball-rail-systems-bshp/>.
- Copie du catalogue examiné : <https://img.margo24.com/media/knowledge/files/BSHP_R999000485_2025_11_EN_Ball_rail_systems_High_Precision_BSHP.pdf>.
- Pages de référence : généralités et usage (p. 8–12), dimensions/ratings SNS taille 20 (p. 56–57), longueurs et perçages des rails (p. 113).

`R1622` identifie une famille de bloc taille 20, pas un code complet de commande. Le choix final dépend notamment de la variante exacte, du niveau de précision, de la classe de précharge et des joints. La géométrie devra être vérifiée dans le fichier CAO officiel correspondant au code exact avant toute évolution du modèle.

## 2. Données fabricant retenues pour le comparateur

### Dimensions de l'enveloppe de bloc SNS taille 20

| Cote catalogue | Sens retenu dans l'écran Y100 | Valeur |
|---|---|---:|
| A | Longueur axiale du bloc, le long de la course Z | 44 mm |
| B + 0,5 | Largeur transversale du bloc, suivant Y | 75 mm |
| H | Hauteur normale à la face de montage, suivant X dans cette orientation | 30 mm |
| Masse | Masse catalogue par bloc | 0,35 kg |

L'orientation A/Z, B/Y, H/X est une correspondance de travail pour le packaging Y100. Elle devra être confirmée directement sur le dessin coté et le modèle CAD de la variante commandable ; aucune géométrie réelle n'est construite à partir de cette simple table.

### Ratings publiés — par bloc individuel

| Grandeur | Symbole catalogue | Valeur taille 20 |
|---|---|---:|
| Charge dynamique | C | 23 400 N |
| Charge statique | C₀ | 29 800 N |
| Moment dynamique autour de Mt | Mt | 300 N·m |
| Moment statique autour de Mt | Mt₀ | 380 N·m |
| Moment dynamique autour de ML | ML | 200 N·m |
| Moment statique autour de ML | ML₀ | 260 N·m |

Les ratings dynamiques listés sont établis sur la base de durée de vie de référence de **100 000 m** indiquée par le catalogue. Ce sont des capacités de référence du produit dans les conditions de calcul du fabricant, pas des charges admissibles directement utilisables comme charges de projet. Aucun facteur de sécurité n'est calculé ici. Les ratings sont par bloc ; ils ne sont pas multipliés par deux pour former artificiellement un rating de paire. La distribution de charge, les directions des moments, la rigidité du montage, les charges combinées et les états d'exploitation doivent d'abord être calculés.

### Rail et interface de montage

Pour le rail standard taille 20 de famille R1605, le catalogue présente un pas de trous **T = 60 mm** et des vis de rail **M6**. La formule de longueur publiée est `L = n_B × T − 4 mm`. Pour deux trous (`n_B = 2`), le résultat arithmétique est **116 mm**. La cote d'extrémité T1 préférée indiquée est 28 mm, avec les limites catalogue de 10 à 50 mm.

Cette formule sert à comparer l'enveloppe, pas à concevoir ou percer une pièce. La géométrie des trous, les distances aux extrémités, les vis, l'épaisseur et la rigidité de la surface d'appui doivent être vérifiées sur le dessin fabricant complet et selon sa notice de montage.

## 3. Confrontation avec le modèle Y100 actuel

### Enveloppe transversale : le yoke actuel est trop étroit pour contenir la paire complète

Dans le modèle Y100, les axes des deux rails sont séparés de 100 mm. Avec un bloc de largeur transversale 75 mm, l'enveloppe extérieure de la paire devient :

`100 + 75 = 175 mm`.

Le yoke mobile actuel ne fait que 128 mm de largeur suivant Y. En centrant les deux enveloppes de bloc sur le yoke, leur dépassement nominal est donc `(175 − 128) / 2 = 23,5 mm` par côté. Cela identifie une incompatibilité d'enveloppe de 47 mm au total.

Ce constat ne dit pas encore quelle largeur de plaque ou quel motif de vis il faudrait : la fixation d'un véritable bloc doit reprendre les interfaces et perçages réels du plan fabricant, qui ne sont pas encore importés dans la CAO. Il interdit en revanche de conserver le bloc proxy 34 × 34 × 16 mm comme s'il représentait un SNS taille 20.

### Enveloppe axiale : le rail actuel est trop court et le bloc dépasse au repos

Le rail proxy actuel couvre Z56 à Z140 mm, soit 84 mm. Le centre axial du bloc proxy actuel est à Z74 mm. En remplaçant uniquement sa longueur axiale par A=44 mm, sans déplacer son centre :

| État | Enveloppe axiale du bloc comparateur | Marge au bas du rail | Marge au haut du rail |
|---|---:|---:|---:|
| Rangé, course 0 mm | Z52 à Z96 mm | **−4 mm** (dépassement) | +44 mm |
| Levé, course 36 mm | Z88 à Z132 mm | +32 mm | +8 mm |

La référence réelle de 44 mm sortirait donc de 4 mm du rail actuel à la position rangée. À la fin de course, il ne resterait que 8 mm à l'extrémité haute.

La longueur balayée par un bloc de 44 mm et une course de 36 mm vaut 80 mm. Dans le rail proxy de 84 mm, il ne reste que 4 mm de réserve géométrique totale, soit 2 mm par extrémité si l'ensemble était centré idéalement. Ce centrage idéal ne décrit pas le placement actuel.

Une translation pure de l'ensemble mobile de **+6 mm en Z** égaliserait arithmétiquement les deux marges minimales à 2 mm dans le rail de 84 mm : le bloc serait Z58–102 mm au repos et Z94–138 mm en fin de course. Ce décalage n'est **pas une correction approuvée** : il déplace le porte-pivot et le bras entier, et consommerait des jeux ailleurs. Il faudrait reconstruire puis revalider toute la cinématique, les collisions, le dégagement sous caisse, les interfaces racine, la hauteur de prise et les positions des verrous.

Le rail de 116 mm issu de la formule catalogue à deux trous laisse 36 mm au-delà de l'enveloppe balayée de 80 mm, soit 18 mm par extrémité si le bloc était centré. Ce chiffre reste une comparaison dimensionnelle ; il ne remplace pas les limites d'extrémité, butées et instructions d'installation propres au fabricant.

![Comparaison d'enveloppe fournisseur et Y100](../../assets/diagrams/mechanical/front-arm-v5-y100-bshp-size20-reference-screen-v1.svg)

## 4. Précharge, précision, joints et lubrification : aucune option n'est choisie

Le catalogue distingue des classes de précharge C0, C1, C2 et C3. Elles ne sont pas interchangeables : une précharge plus élevée peut augmenter la rigidité mais aussi réduire la durée de vie et augmenter la résistance au mouvement. Le choix dépend des charges, des défauts d'alignement, de la rigidité et de l'exactitude exigée. Il serait prématuré de choisir C2/C3 pour « rigidifier » le robot sans calcul et sans vérifier l'alignement des deux rails.

Le catalogue présente plusieurs options de joints. À titre de principe, le joint standard SS vise l'usage général ; DS (double lèvre) améliore l'essuyage dans les environnements plus contaminés mais augmente la friction et peut raccourcir l'intervalle de relubrification ; LS vise une friction réduite. Le bon choix dépendra de la poussière, boue, projections, eau, particules métalliques et produits réellement rencontrés. Il faut documenter le lubrifiant, le montage initial, les points d'accès et la maintenance conformément à la notice fabricant.

## 5. Dossier de sélection requis avant de choisir un guidage

1. **Charges et cas d'utilisation :** faire approuver les charges verticales et latérales, accélérations, chocs, blocages, déséquilibres et combinaisons. Les masses et hypothèses anciennes ne valent pas base de calcul vérifiée.
2. **Répartition par bloc :** calculer les forces et moments appliqués à chacun des blocs, avec les axes du catalogue correctement mis en correspondance avec l'orientation du système. Ne pas partager uniformément la charge sans démonstration de la rigidité et de la géométrie.
3. **Vie et sécurité statique :** déterminer les charges équivalentes et la durée de vie selon les méthodes/standards cités par le fabricant (DIN 637, ISO 14728-1 et ISO 14728-2), puis le facteur de sécurité statique. Cela n'a pas été fait ici.
4. **Rigidité et précision :** étudier la déformation des rails, du yoke, des plaques et du bâti ; fixer une classe de précision et les tolérances de parallélisme/planéité compatibles avec le montage.
5. **Configuration de guidage :** choisir le bloc exact, le rail compatible, classe de précharge, joints, lubrification et protection contre la corrosion/contamination à partir du besoin réel.
6. **Fixation :** importer le modèle CAD correspondant au code de commande exact ; vérifier les motifs de trous, M6, les surfaces de montage, l'épaisseur, les vis, accès d'outils et distances de bord. Reconcevoir le yoke, les supports de rail et l'interface réelle de la traverse.
7. **Sécurité indépendante :** traiter séparément le verrou positif statique de service et la protection anti-chute sur toute la course. Les blocs de guidage ne deviennent pas des verrous. Un frein moteur n'est pas un dispositif indépendant de retenue.
8. **Intégration :** après confirmation de la section physique de traverse et des autorisations de montage, refaire les études de packaging, collision, course, fatigue et calcul structurel avec les vrais modèles et conditions d'appui.

Le catalogue décrit les guidages à billes comme composants de guidage/positionnement dans une machine ; il ne faut pas présumer qu'ils conviennent à une fonction de sécurité. Toute utilisation critique doit être explicitement permise dans la documentation applicable. Ce dossier ne donne pas cette permission.

## 6. Décision et état des portes

**Décision : rejeter l'équivalence entre les proxies Y100 actuels et un bloc industriel de taille 20. Conserver le BSHP SNS R1622 comme simple candidat comparatif, sans sélectionner ni commander de composant.**

Les écarts principaux à traiter sont :

- yoke 128 mm contre une enveloppe de paire 175 mm ;
- rail proxy 84 mm contre un bloc axial de 44 mm et une course de 36 mm ;
- dépassement inférieur nominal de 4 mm au repos pour le bloc comparateur ;
- absence de motif de fixation réel, de surface d'appui mesurée et de CAO fournisseur.

Toutes les portes de charge, durée de vie, facteur statique, moments, rigidité, précharge, précision, contamination, lubrification, fixation, CAD exact, métrologie physique, verrous et anti-chute restent fermées.

Aucun rating n'est utilisé pour déclarer le mécanisme sûr. Aucun calcul de capacité n'est fourni ; aucune architecture, sélection fournisseur, FEA, fabrication, mouvement sous charge ou opération de levage de véhicule n'est autorisée.

## 7. Fichiers du dossier

- Écran calculé : `simulation/experiments/mechanical-design/screen_front_arm_v5_y100_bshp_size20_reference_v1.py`.
- Rapport machine : `cad/reports/robot/front_arm_v5_y100_bshp_size20_reference_v1.json`.
- Schéma : `assets/diagrams/mechanical/front-arm-v5-y100-bshp-size20-reference-screen-v1.svg`.
- Tests : `tests/test_front_arm_v5_y100_bshp_size20_reference_v1.py`.
- Concept Y100 confronté : `docs/mechanical/front-arm-v5-y100-transverse-carriage-concept-v1.md`.
- Protocole de relevé physique de la traverse : `docs/mechanical/front-arm-v5-y100-crossmember-survey-plan-v1.md`.
