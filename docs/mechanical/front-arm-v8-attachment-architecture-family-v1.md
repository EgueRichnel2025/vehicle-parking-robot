# V8 — comparaison de trois architectures d'attache RHS / support

## Objet

Après le contrôle des poches de dégagement, aucune séquence simple n'était démontrée : la selle pleine masquait le joint latéral et les trois translations d'installation après soudage heurtaient le RHS ou les cordons. Cette étude compare trois réponses d'architecture, sur une scène CAO séparée :

1. selle fendue avec serrage mécanique ;
2. oreilles externes soudées ;
3. selle en U raccourcie avec cordon déplacé au pied.

Ce sont des enveloppes de conception destinées à comparer les accès et les interfaces. Aucun composant n'est dimensionné ni libéré.

## Hypothèses communes

| Paramètre | Valeur de scénario |
|---|---:|
| RHS extérieur | 76 × 88 mm |
| Épaisseur RHS | 4,5 mm |
| Rayon extérieur RHS | 4,5 mm |
| Longueur de référence RHS | 100 mm |
| Ancien pied de selle | Z = 18 mm |
| Épaisseur nominale héritée de selle | 12 mm |
| Centre historique de fixation | Z = 44,5 mm |
| Patte de cordon utilisée dans le proxy C | 3 mm, non sélectionnée |

Aucune de ces valeurs n'a été relevée sur une pièce physique. Les vis, trous M5, tolérances, jeux et interfaces avec la structure support ne sont pas modélisés dans le détail.

## A — Selle fendue à serrage mécanique

Deux joues latérales séparées prennent appui sur les flancs du RHS ; un pont supérieur démontable ferme le collier. Le joint soudé RHS/selle est supprimé dans ce concept et remplacé par une liaison mécanique.

Les contrôles de section échantillonnés à 0,1 mm ne détectent pas de recouvrement volumique positif entre RHS, joues et pont. Les solides restent fermés et manifold.

**Avantage géométrique :** pas de cordon RHS/selle à déposer derrière une joue. La fermeture et le démontage deviennent une opération mécanique.

**Point bloquant :** aucun boulon n'est dimensionné. Les cylindres affichés dans la scène sont des repères visuels, pas des références de vis. Il manque la définition du nombre et de la classe des fixations, des précharges, des distances aux bords, de la résistance au glissement/frottement, du matage, de l'écrasement local de la paroi mince RHS et de la liaison du pont aux joues. Ce concept n'est donc pas un collier de serrage vérifié.

## B — Oreilles externes

Deux oreilles nominales `22 × 8 × 24 mm` sont placées sur les parties planes des flancs, centrées à `Z = 25 mm`. Le chemin de soudure est esquissé autour du contour de chaque oreille, soit `92 mm` par oreille et `184 mm` au total.

Le centre d'interface descend de `Z = 44,5 mm` à `Z = 25 mm`, soit `−19,5 mm`. Le motif de fixation et la pièce support correspondante doivent donc être redessinés.

**Avantage géométrique :** le joint quitte la zone enveloppée par la selle et son périmètre est défini sur une frontière d'oreille visible dans la scène.

**Point bloquant :** la ligne de périmètre est une ligne de disposition à la limite de contact oreille/RHS ; les angles d'approche de la torche, la buse, les mors et l'inspection ne sont pas modélisés. La face de contact sous l'oreille reste masquée après pose. La tenue locale de la paroi latérale RHS et la distorsion de soudage sont inconnues. Les trous et le motif de fixation ne sont pas définis.

## C — Selle raccourcie et joint au pied

La selle en U est conservée, mais ses jambes latérales sont raccourcies : le pied passe du scénario historique `Z = 18 mm` au candidat `Z = 30 mm`. La joue continue à monter jusqu'à la zone de l'ancien centre de fixation `Z = 44,5 mm` ; le perçage M5 réel n'est pas représenté.

Les deux cordons sont déplacés sur les arêtes inférieures exposées des joues. Chaque chemin longitudinal s'étend nominalement de `X = 3` à `25 mm`, soit `22 mm` par côté et `44 mm` au total.

### Contrôles géométriques

- Échantillonnage des sections RHS/selle à `0,1 mm` : aucun échantillon à recouvrement surfacique positif.
- Échantillonnage des sections cordon/RHS et cordon/selle à `0,05 mm` : aucun échantillon à recouvrement surfacique positif.
- Intersection booléenne cordon/selle : volume nul dans le solveur exact pour les deux côtés.
- Contrôle d'accès latéral par BVH : `20/20` rayons normaux à la zone de cordon ne touchent pas la selle.
- Topologie : RHS creux, selle et deux proxies de cordon sont des solides fermés/manifold, connexes et de volume positif.

Les booléens exacts RHS/selle et RHS/cordon indiquent des volumes d'intersection non nuls parce que les interfaces sont coplanaires. Ces résultats sont conservés dans le rapport comme diagnostics ambigus ; ils ne sont ni interprétés comme pénétration ni utilisés comme acceptation. Les contrôles de section ci-dessus restent un dépistage discret, pas une preuve de contact 3D ou de tolérance.

### Contrepartie essentielle : longueur de cordon réduite

| Architecture de soudure | Longueur nominale totale dans le scénario |
|---|---:|
| Ancienne trajectoire C | 130 mm |
| Deux cordons au pied | 44 mm |
| Réduction | 66,15 % |

L'amélioration d'accès ne démontre donc pas l'équivalence de transfert d'effort. Le chemin disponible est fortement plus court et le pied de selle déplacé réduit de 12 mm l'engagement latéral de la selle. La résistance du RHS, la flexibilité locale de paroi, les effets de pelage, les extrémités, les retours, la soudabilité et la taille réelle du cordon restent à déterminer.

## Comparaison

| Critère | A — Selle fendue | B — Oreilles externes | C — Cordon au pied |
|---|---|---|---|
| Liaison RHS/support | Serrage mécanique | Oreilles soudées | Selle en U soudée sur son pied |
| Joint RHS caché sous joue | Supprimé en tant que soudure | Périmètre défini, accès réel non prouvé | Déplacé sous le bord inférieur |
| Accès géométrique testé | Pas de soudure RHS/selle | Pas de test d'enveloppe torche | 20/20 rayons latéraux dégagés de la selle |
| Modification interface existante | Importante : serrage à concevoir | Centre abaissé de 19,5 mm | Pied remonté de 12 mm ; hauteur de joue supérieure conservée |
| Risque principal | Précharge, glissement et écrasement RHS | Soudure locale et refonte du support | Chemin de soudure beaucoup plus court, section d'engagement réduite |
| Statut | Concept non dimensionné | Concept non dimensionné | Candidat géométrique pour étude détaillée, non sélectionné |

## Orientation provisoire

Le candidat C est retenu uniquement comme **meilleure base pour la prochaine étude d'accès et d'interface** : il conserve la forme générale en U et déplace le cordon hors de la zone masquée. Il n'est pas retenu comme solution structurelle. La réduction de longueur de soudure de 66,15 % est un risque majeur qui doit être traité avant toute décision.

Le candidat A reste une alternative pertinente si un assemblage mécanique avec précharge et contrôle du glissement devient préférable. Le candidat B implique une modification plus forte du motif de montage et une validation locale de la paroi RHS.

## Fichiers et reproduction

- Générateur Blender : `simulation/experiments/mechanical-design/build_front_arm_v8_attachment_architecture_family_v1.py`
- Validateur Blender indépendant : `simulation/experiments/mechanical-design/validate_front_arm_v8_attachment_architecture_family_v1.py`
- Scène comparative : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_attachment_architecture_family_v1.blend`
- Rendu : `assets/renders/front_arm_v8_attachment_architecture_family_v1/attachment_architectures.png`
- Rapport : `cad/reports/robot/front_arm_v8_attachment_architecture_family_v1.json`
- Validation : `cad/reports/robot/front_arm_v8_attachment_architecture_family_v1_validation.json`
- Tests : `tests/test_front_arm_v8_attachment_architecture_family.py`

Commandes :

```bash
blender -b --python simulation/experiments/mechanical-design/build_front_arm_v8_attachment_architecture_family_v1.py
blender -b --python simulation/experiments/mechanical-design/validate_front_arm_v8_attachment_architecture_family_v1.py
pytest -q tests/test_front_arm_v8_attachment_architecture_family.py
```

## Limites et autorisations

Pas de relevé métrologique, calcul de tolérance, recherche d'insertion 6-DOF, enveloppe de torche/nozzle/robot/bridage, dimensionnement des fixations, précharge, frottement, WPS/PQR, contrôle code de soudage, taille de cordon sélectionnée, résistance locale, calcul de structure, fatigue, FEA ou essai de preuve.

**État :** aucune architecture sélectionnée ; ajustement non accepté ; soudure non dimensionnée ; validation structurale et FEA non autorisées ; aucune libération fabrication, aucun mouvement télescopique chargé et aucun levage de véhicule autorisés.
