<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V5 Y100 — contrôle géométrique d'engagement des guidages V1

**Statut : PASS limité au maintien de l'enveloppe des blocs sur les rails. Aucun guidage fournisseur, rating ou architecture mécanique n'est validé.**

## 1. Question traitée

Le concept Y100 emploie deux rails verticaux fixes et deux blocs mobiles qui suivent le contrôleur `Front_Left_Lift_Control_V5`. Le but de ce contrôle est strictement de vérifier que les blocs restent intégralement dans l'étendue axiale des rails pendant la course nominale de 36 mm, et de quantifier les réserves géométriques aux extrémités.

Le script rouvre la scène `.blend` enregistrée, lit les limites monde des rails et des blocs, déplace uniquement le contrôleur dans la mémoire Blender de 0 à 36 mm par pas de 1 mm, puis restaure sa pose initiale. La scène Blender n'est jamais réenregistrée.

## 2. Dimensions nominales observées dans la scène sauvegardée

| Paramètre | Valeur mesurée dans la scène | Interprétation |
|---|---:|---|
| Longueur axiale de chaque rail | 84,000 mm | Enveloppe Z de 56 à 140 mm |
| Hauteur axiale de chaque bloc | 16,000 mm | Enveloppe mobile au repos Z66 à Z82 mm |
| Course du contrôleur | 36 mm | Translation pure le long de Z |
| Position bloc à course nulle | Z66 à Z82 mm | État rangé nominal |
| Position bloc à course maximale | Z102 à Z118 mm | État haut nominal |
| Section d'enveloppe rail | 20 × 20 mm | Proxy générique |
| Fenêtre carrée du bloc | 21 × 21 mm | Proxy géométrique, jeu nominal 0,5 mm par côté |
| Entraxe transversal des rails | 100 mm | Écartement Y des deux rails |

## 3. Résultats du balayage

| Indicateur | Résultat |
|---|---:|
| Positions vérifiées | 37 (0 à 36 mm inclus) |
| Blocs entièrement contenus dans leurs rails | 2/2 à chaque position |
| Engagement axial géométrique minimal | 16,000 mm par bloc |
| Marge minimale au bord inférieur du rail | 10,000 mm |
| Marge minimale au bord supérieur du rail | 22,000 mm |
| Longueur de rail non occupée par la course + hauteur du bloc | 32,000 mm |

La longueur libre restante de 32 mm est répartie par la position de départ : 10 mm sous le bloc à la position rangée et 22 mm au-dessus du bloc à la position haute. Les deux blocs conservent leur recouvrement axial géométrique complet de 16 mm sur l'ensemble de la course. Le rapport JSON contient chaque limite monde calculée pour les 37 positions et les deux côtés.

![Diagramme d'engagement géométrique](../../assets/diagrams/mechanical/front-arm-v5-y100-guide-engagement-screen-v1.svg)

## 4. Ce que le résultat démontre

Il démontre uniquement que, dans la scène Blender actuelle et selon la transformation rigide fournie par le contrôleur vertical, aucun des blocs conceptuels ne sort axialement de son rail proxy entre les deux butées. Pour ce mouvement purement translatif, les limites axiales varient linéairement avec la course ; les marges les plus faibles se trouvent donc aux extrémités échantillonnées.

Le résultat permet de conserver le ratio 84 mm de rail / 16 mm de hauteur de bloc comme référence de packaging à comparer plus tard à des composants réels et aux préconisations de leurs fabricants.

## 5. Ce que le résultat ne démontre pas

- Les blocs sont des enveloppes creuses 34 × 34 × 16 mm ; il n'y a ni billes, ni rouleaux, ni cages, ni zones de contact ou de recirculation.
- Le recouvrement de 16 mm n'est donc pas une longueur d'engagement admissible ni un rating statique/dynamique.
- Les rails 20 × 20 mm ne correspondent à aucun profil fournisseur sélectionné ; leur matériau, leur rigidité, leur rectitude et leur capacité sont inconnus.
- Le jeu nominal de 0,5 mm par côté ne constitue pas une chaîne de tolérances. Le parallélisme, les erreurs de montage, la déformation, l'usure, la poussière, la corrosion et la dilatation ne sont pas étudiés.
- Les marges de 10 mm et 22 mm ne sont comparées à aucune prescription de fabricant ; elles ne prouvent pas qu'un rail réel peut être utilisé jusqu'à ces extrémités.
- Le calcul ne traite pas la charge, la rigidité, les moments, le flambement, le couple de transmission, les fixations, les verrous positifs ou la protection anti-chute.

La séparation transversale de 100 mm ne donne pas à elle seule une capacité de reprise de moment. Il faut les ratings des blocs/rails réels, leur nombre et leur orientation, la géométrie des points de contact, la longueur de bloc, les conditions de montage et les cas de charge vérifiés.

## 6. Décision

**Conserver ce résultat comme contrôle de packaging uniquement. Ne pas figer les rails à 84 mm ni les blocs à 16 mm comme dimensions de conception.** À l'étape de sélection, chaque fournisseur devra confirmer la longueur minimale de rail, les marges de fin de rail, l'engagement minimal, les ratings dans les directions de charge, les moments admissibles, la fixation et les conditions de lubrification/protection. Il faudra ensuite vérifier le montage complet et refaire les contrôles avec les vraies géométries.

Aucun choix de composant, calcul de capacité, FEA, fabrication, mouvement sous charge ou levage de véhicule n'est autorisé par ce dépistage.

## 7. Fichiers

- Script indépendant Blender : `simulation/experiments/mechanical-design/audit_front_arm_v5_y100_guide_engagement_v1.py`.
- Rapport calculé : `cad/reports/robot/front_arm_v5_y100_guide_engagement_v1.json`.
- Schéma : `assets/diagrams/mechanical/front-arm-v5-y100-guide-engagement-screen-v1.svg`.
- Tests : `tests/test_front_arm_v5_y100_guide_engagement_v1.py`.
- Scène source contrôlée : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v5_y100_transverse_carriage_concept_v1.blend`.
