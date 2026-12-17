<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V5 Y100 — faisabilité du support fixe des rails BSHP20

**Statut : aucun support fixe n'est encore retenu. Les enveloppes de rails actuelles pénètrent la traverse proxy ; les deux familles de faces extérieures candidates ne fournissent pas à elles seules deux points de fixation par rail.**

## 1. Objet de l'audit

Cette étude vérifie si les deux rails verticaux R1605 taille 20 utilisés dans la scène d'adaptateur Y100 peuvent être repris par les éléments fixes déjà visibles dans la CAO. Elle ne crée aucune pièce et ne modifie pas la scène. Le contrôle est fait à partir des boîtes englobantes des objets de présentation Blender ; ce n'est pas une métrologie du véhicule physique.

## 2. Données catalogue du rail

Pour la famille de rail standard SNS R1605 taille 20, le catalogue Bosch Rexroth BSHP R999000485/2025-11 distingue plusieurs options :

- `R1605 .3. ..` : fixation par le dessus, bande de protection et brides de bande ;
- `R1605 .6. ..` : fixation par le dessus, bande de protection et capuchons de protection ;
- d'autres versions existent avec capuchons plastiques ou fixation par le dessous.

La table de la version avec bande et brides donne, en taille 20 : A2=20 mm, D=9,4 mm, S5=6,0 mm, T=60 mm, T1 min=13 mm, T1S préféré=28 mm, T1 max=50 mm et H2=20,75 mm avec bande. Le corps nu du rail est représenté dans notre enveloppe actuelle à H2=20,55 mm ; l'écart de 0,20 mm dû à la bande doit être appliqué lorsque la variante sera choisie. La masse de catalogue est 2,4 kg/m.

Avec deux trous et T=60 mm, la longueur recommandée est `L = nB × T − 4 = 2 × 60 − 4 = 116 mm`. Si T1S=28 mm est utilisé, les axes des deux trous se trouvent à 28 et 88 mm depuis l'extrémité du rail. Pour l'enveloppe actuelle Z=34–150 mm, les axes de perçage sont donc à Z=62 et Z=122 mm. T1 est un positionnement de perçage aux extrémités, pas la course disponible du patin.

## 3. Conflit de la disposition actuelle

La scène place les deux rails (enveloppes 20,55 × 20 × 116 mm) à X=−1099 mm, Y=−170 et −70 mm, Z=34–150 mm. La traverse `Front_Compact_v2_deployed_06` occupe X=[−1110 ; −1050], Y=[−185 ; +185], Z=[12 ; 48] mm.

Les deux enveloppes de rail sont entièrement dans l'emprise X/Y de cette traverse sur 14 mm suivant Z :

| Rail | Recouvrement X | Recouvrement Y | Recouvrement Z | Volume d'intersection des boîtes |
|---|---:|---:|---:|---:|
| A | 20,55 mm | 20 mm | 14 mm | ≈ 5 754 mm³ |
| B | 20,55 mm | 20 mm | 14 mm | ≈ 5 754 mm³ |

Il s'agit d'une intersection réelle des boîtes de packaging rail/traverse dans la scène actuelle, pas d'un test des surfaces exactes d'un rail fournisseur. Les enveloppes filaires des patins croisent également la boîte de la traverse ; comme elles ne sont pas des solides fournisseur importés, cette deuxième mesure reste un indicateur d'encombrement, pas une collision B-Rep certifiée.

Le plan de fixation théorique du rail déduit de H=30 mm et H2 nu=20,55 mm se trouve à X=−1088,725 mm. Ce plan tombe à l'intérieur de la traverse X=[−1110 ; −1050] : il n'est pas une surface d'appui extérieure disponible.

## 4. Deux familles de faces candidates

### A. Face extérieure de la traverse

La face extérieure à X≈−1110 mm pourrait recevoir le rail à condition de le déplacer vers l'extérieur. Avec H2 nu=20,55 mm, le centre du rail serait X≈−1120,275 mm et le plan de fixation du bloc X≈−1140 mm.

Cette translation évite que le rail soit enfoui dans la traverse, mais le volume de bloc passe alors dans les longerons latéraux proxy : intersection d'enveloppe de 5 mm avec `Front_Compact_v2_deployed_13` côté A et de 2,5 mm avec `Front_Compact_v2_deployed_15` côté B. Surtout, la traverse ne monte que jusqu'à Z=48 mm, alors que les deux trous du rail sont à Z=62 et 122 mm : elle n'appuie aucun des deux trous. Cette face seule ne peut donc pas porter le rail complet.

### B. Faces extérieures des longerons latéraux

Les faces extérieures candidates sont X≈−1225 mm côté A (`Front_Compact_v2_deployed_13`) et X≈−1222,5 mm côté B (`Front_Compact_v2_deployed_15`). En plaçant le rail à l'extérieur de ces faces, l'enveloppe du bloc garde environ 4,65 mm de jeu nominal vis-à-vis de la boîte du longeron correspondant.

Mais les hauteurs disponibles sont différentes :

| Côté | Plage Z de l'élément support proxy | Trou Z=62 | Trou Z=122 | Nombre de trous dans la plage |
|---|---:|---|---|---:|
| A | 0–90 mm | dans la plage | hors plage | 1/2 |
| B | 15–53 mm | hors plage | hors plage | 0/2 |

Le longeron A pourrait reprendre un seul trou du rail ; le longeron B ne reprend aucun des deux. Le pont d'adaptateur actuel traverse également la zone du longeron côté A à Z=82–90 mm. Il faudrait une architecture de contournement au-dessus des longerons, et un point d'ancrage supérieur continu qui n'existe pas dans la scène actuelle.

## 5. Décision d'ingénierie

**Ne pas dessiner ni valider les supports longitudinaux sur les surfaces actuelles.** Aucune des interfaces candidates visibles ne fournit une surface extérieure continue et deux points d'ancrage par rail sans nouveau chemin de charge.

Deux voies restent possibles, à traiter après métrologie :

1. Concevoir un cadre auxiliaire en U/pont qui contourne les longerons et reprend les deux trous du rail à Z=62 et 122 mm ; sa liaison supérieure doit s'accrocher à un élément réel mesuré au-dessus de Z=90 mm.
2. Revoir l'implantation du système de levage et des rails autour de surfaces de châssis réellement accessibles, au lieu de conserver les coordonnées de packaging actuelles.

La décision entre ces voies exige les mesures physiques de la traverse et des longerons, l'identification de leurs matériaux et sections, ainsi que l'autorisation de percer, tarauder, brider ou souder. Le fichier CAO actuel ne donne aucune de ces informations.

## 6. Portes avant reprise

- Mesurer les sections et épaisseurs réelles des éléments `03`, `06`, `13`, `15`, `16` et `17` ; compléter le dossier de métrologie.
- Identifier au moins deux zones de fixation par rail, sur un chemin de charge continu et accessible.
- Choisir une version complète du rail R1605 et son mode de fixation ; récupérer son CAD exact et les instructions de montage.
- Définir le cadre fixe et le contrôle des contacts rail/support/blocs ; refaire ensuite le balayage complet avec les rails et leur support inclus.
- Dimensionner les vis, taraudages, épaisseurs, matériaux, assemblages et déformations avant FEA.

Les rails BSHP sont des guidages pour des tâches de guidage et de positionnement. Le catalogue ne les autorise pas à eux seuls comme dispositif de retenue ou de levage de véhicule. Verrou positif et protection anti-chute indépendante restent requis pour toute suite de conception de service.

## 7. Artefacts

- Audit Blender : `simulation/experiments/mechanical-design/audit_front_arm_v5_y100_bshp_rail_support_feasibility_v1.py`.
- Rapport JSON : `cad/reports/robot/front_arm_v5_y100_bshp_rail_support_feasibility_v1.json`.
- Schéma : `assets/diagrams/mechanical/front-arm-v5-y100-bshp-rail-support-feasibility-v1.svg`.
- Tests : `tests/test_front_arm_v5_y100_bshp_rail_support_feasibility_v1.py`.
