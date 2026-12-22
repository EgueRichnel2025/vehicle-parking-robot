<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V5 Y100 — faisabilité du support fixe des rails BSHP20

**Statut : interface fixe non résolue ; correspondance des pièces robot corrigée le 17 décembre 2026.** Les rails croisent la traverse avant proxy. La face extérieure de la traverse évite ce croisement seulement en déplaçant le bloc dans les volumes de la roue et du motoréducteur. Les véritables longerons du robot sont les objets `00` et `03`, pas `13` et `15`.

## 1. Objet et correction de correspondance

L'audit précédent avait interprété les objets Blender `Front_Compact_v2_deployed_13` et `..._15` comme des longerons latéraux. Cette interprétation était fausse. La vérification du code source `cad/robot/builders/build_robot_compact_v2.py`, de l'ordre d'ajout des acteurs dans `add_robot()` et des dimensions mesurées après réouverture de la scène établit :

| Objet Blender | Pièce source | Dimensions CAO approximatives | Rôle réel |
|---|---|---:|---|
| `00` | `side_rail_R` | 560 × 40 × 42 mm | Longeron longitudinal robot |
| `03` | `side_rail_L` | 560 × 40 × 42 mm | Longeron longitudinal robot |
| `06` | `end_cross_tie_-1` | 60 × 370 × 36 mm | Traverse avant du châssis robot |
| `07` | `end_cross_tie_+1` | 60 × 370 × 36 mm | Traverse arrière du châssis robot |
| `13` | `drive_wheel_-1_+1` | Ø90 × 44 mm | Roue motrice, obstacle de dégagement |
| `15` | `motor_gearbox_-1_+1` | 85 × 42 × 38 mm | Motoréducteur, obstacle de dégagement |

Les objets `00`, `03` et `06` restent des blocs de présentation `vtkCubeSource`, non des profilés fabriqués caractérisés. Les objets `13` et `15` ne sont pas des supports et ne doivent jamais être réutilisés comme surfaces de fixation. Les résultats précédents de support « 1/2 trous » et « 0/2 trous » calculés sur `13` et `15` sont retirés.

## 2. Données catalogue du rail

Pour la famille de rail standard SNS R1605 taille 20, le catalogue Bosch Rexroth BSHP R999000485/2025-11 distingue plusieurs options :

- `R1605 .3. ..` : fixation par le dessus, bande de protection et brides de bande ;
- `R1605 .6. ..` : fixation par le dessus, bande de protection et capuchons de protection ;
- d'autres versions existent avec capuchons plastiques ou fixation par le dessous.

La table de la version avec bande et brides donne, en taille 20 : A2=20 mm, D=9,4 mm, S5=6,0 mm, T=60 mm, T1 min=13 mm, T1S préféré=28 mm, T1 max=50 mm et H2=20,75 mm avec bande. Le corps nu du rail est représenté dans notre enveloppe actuelle à H2=20,55 mm ; l'écart de 0,20 mm dû à la bande doit être appliqué lorsque la variante sera choisie. La masse de catalogue est 2,4 kg/m.

Avec deux trous et T=60 mm, la longueur recommandée est `L = nB × T − 4 = 2 × 60 − 4 = 116 mm`. Si T1S=28 mm est utilisé, les axes des deux trous se trouvent à 28 et 88 mm depuis l'extrémité du rail. Pour l'enveloppe actuelle Z=34–150 mm, les axes de perçage sont donc à Z=62 et Z=122 mm. T1 est un positionnement de perçage aux extrémités, pas la course disponible du patin.

## 3. Conflit de la disposition actuelle

La scène place les deux rails (enveloppes 20,55 × 20 × 116 mm) à X≈−1099 mm, Y=−170 et −70 mm, Z=34–150 mm. La traverse avant `06` occupe X≈[−1110 ; −1050], Y≈[−185 ; +185], Z≈[12 ; 48] mm.

Les deux enveloppes de rail se trouvent entièrement dans l'emprise X/Y de la traverse sur 14 mm suivant Z. Chaque intersection de boîtes vaut environ 5 754 mm³. Ce résultat confirme un conflit de packaging entre enveloppes, mais ne remplace pas une analyse des surfaces exactes du rail fournisseur.

## 4. Face extérieure de la traverse avant : conflit identifié

En plaçant les rails à l'extérieur de la face X≈−1110 mm, les blocs se déplacent eux aussi vers −X. Les tests d'enveloppe corrigés donnent :

| Candidat | Obstacle réel | Recouvrement X | Recouvrement Y | Recouvrement Z | Volume AABB |
|---|---|---:|---:|---:|---:|
| Rail A / bloc A | Roue motrice `13` | 5,00 mm | 44,00 mm | 53,50 mm | ≈11 770 mm³ |
| Rail B / bloc B | Motoréducteur `15` | 2,50 mm | 31,00 mm | 16,50 mm | ≈1 279 mm³ |

Ce sont des intersections entre enveloppes de bloc et véritables composants du robot identifiés correctement. Ce sont des conflits d'encombrement, pas des calculs de résistance. La traverse elle-même ne s'étend que jusqu'à Z=48 mm, alors que les trous du rail sont à Z=62 et Z=122 mm : elle ne reprend directement aucun des deux niveaux de fixation. Une plaque verticale ou un pont pourrait être étudié, mais sa géométrie et sa liaison doivent faire l'objet d'un concept séparé.

## 5. Véritables longerons longitudinaux du robot

Les longerons source sont les objets `00` et `03`. Le longeron côté Y négatif (`03`) occupe approximativement X=[−1640 ; −1080], Y=[−148 ; −108], Z=[12 ; 54] mm. Le longeron opposé (`00`) occupe Y=[108 ; 148] mm et la même plage de hauteur.

Les centres des rails Y100 actuels, Y=−170 et −70 mm, flanquent le longeron `03` : les jeux latéraux nominaux aux limites de ses enveloppes sont respectivement 12 et 28 mm. Le sommet du longeron est à Z≈54 mm ; les deux trous du rail Z=62 et Z=122 mm sont donc au-dessus de son enveloppe. Le longeron `03` est un élément structurel candidat pour une future liaison en pont, mais il ne fournit pas directement les deux points de fixation du rail. Le longeron `00` est de l'autre côté du châssis et ne constitue pas une interface directe pour cette paire Y100.

La traverse avant `06` se raccorde aux longerons à l'extrémité du robot, mais elle ne monte qu'à Z≈48 mm. Il faut donc concevoir une interface qui soutienne les deux trous de chaque rail, évite la roue et le motoréducteur, et établisse un chemin de charge réel vers le cadre. Aucune géométrie actuelle ne démontre ce chemin.

## 6. Décision et prochaine piste

**Ne pas valider le support fixe actuel.** L'analyse antérieure des faces extérieures de prétendus longerons `13` et `15` est supprimée. Les seuls hôtes de cadre identifiés sont les longerons `00`/`03` et les traverses `06`/`07`, encore représentés par des blocs CAO.

La prochaine piste de packaging à étudier est un pont de fixation lié au vrai longeron `03` et/ou à la traverse `06`, avec une plaque verticale supportant les deux trous de chaque rail. Elle devra être examinée séparément sur les faces intérieure et extérieure de la traverse, en incluant la roue `13`, le motoréducteur `15`, le mouvement de la poutre et les accès de montage. Cette piste n'est pas encore un support retenu.

La suite exige :

- section réelle, épaisseur, matériau et géométrie des assemblages longeron/traverse du châssis robot ;
- mesure des trous existants et des surfaces réellement accessibles ;
- permission écrite de percer, tarauder, brider ou souder ;
- référence complète du rail et instructions fournisseur ;
- chemin de charge continu, calculs de joints et rigidité, puis vérification indépendante des verrouillages et de l'anti-chute.

## 7. Artefacts

- Audit Blender corrigé : `simulation/experiments/mechanical-design/audit_front_arm_v5_y100_bshp_rail_support_feasibility_v1.py`.
- Rapport JSON corrigé : `cad/reports/robot/front_arm_v5_y100_bshp_rail_support_feasibility_v1.json`.
- Protocole de relevé des ancrages : `docs/mechanical/front-arm-v5-y100-bshp-rail-anchorage-survey-v1.md`.
- Diagramme de correspondance : `assets/diagrams/mechanical/front-arm-v5-y100-bshp-rail-anchorage-survey-v1.svg`.
- Tests : `tests/test_front_arm_v5_y100_bshp_rail_support_feasibility_v1.py`.

Aucun support fixe, matériau, boulon, soudure, capacité, FEA, fabrication, mouvement chargé ou levage n'est approuvé par cette étude.
