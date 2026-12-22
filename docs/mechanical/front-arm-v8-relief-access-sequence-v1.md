# V8 — contrôle d'accès aux cordons et séquences simples d'assemblage

## Objet

La famille de poches de dégagement `front_arm_v8_joint_relief_family_v1` rendait les volumes de selle et de cordon complémentaires dans leur position finale. Elle ne montrait toutefois pas comment déposer les cordons ni comment mettre la selle en place sans heurter les cordons déjà déposés.

Cette étape examine deux hypothèses :

1. poser la selle, puis souder le RHS ;
2. souder le RHS, puis installer la selle.

Le contrôle Blender porte sur le scénario représentatif de rayon de raccord central `R=2 mm`. Toutes les dimensions restent des hypothèses nominales héritées ; aucune pièce physique n'a été mesurée.

## 1. Accès latéral après montage de la selle

Un BVH est construit sur le solide de selle. Cinquante rayons droits sont émis depuis l'extérieur vers la zone de cordon : cinq positions longitudinales `X = 5, 10, 15, 20, 24 mm`, cinq hauteurs `Z = 20, 25, 30, 35, 39 mm`, sur les deux flancs.

| Contrôle | Résultat |
|---|---:|
| Rayons testés | 50 |
| Rayons touchant la selle | 50/50 |
| Rayons avec entrée et sortie du solide | 50/50 |
| Épaisseur traversée minimale | 11,998995 mm |
| Épaisseur traversée maximale | 11,999004 mm |

Le résultat confirme que l'approche directe normale au flanc traverse la paroi de selle nominale de 12 mm sur toute la grille testée. Le cordon est donc masqué pour cette direction d'approche lorsque la selle est déjà installée.

Ce test est volontairement limité à des rayons latéraux droits. Il ne modélise ni le corps de torche, ni la buse, ni les mains, ni un robot, un bridage ou une enveloppe de bain de fusion. Il ne prouve pas l'impossibilité de toutes les poses de torche obliques.

## 2. Selle installée après soudage du RHS

Le solide de selle avec ses poches est déplacé par translations rigides discrètes vers sa position finale. À chaque pose, des intersections booléennes exactes sont calculées entre la selle et le RHS, puis entre la selle et chacun des deux solides de cordon. Une intersection volumique supérieure à `1e-5 mm³` est classée comme collision.

Les trois trajectoires de translation échantillonnées sont :

| Approche testée | Premier échantillon en collision | Cause observée |
|---|---|---|
| Axiale depuis `-X` | `ΔX = -24 mm` | environ `9,304 mm³` avec chaque cordon ; pas d'intersection RHS à cette pose |
| Verticale depuis le bas | `ΔZ = -40 mm` | environ `2 569,210 mm³` avec le RHS et `10,483 mm³` avec chaque cordon |
| Latérale depuis `-Y` | `ΔY = -40 mm` | environ `1 284,603 mm³` avec le RHS |

Pour chacune des trois trajectoires, la position finale est sous le seuil d'intersection volumique. En revanche, au moins une pose intermédiaire échantillonnée rencontre le RHS ou les cordons. L'approche axiale est particulièrement instructive : la selle peut longer l'enveloppe extérieure du RHS dans le modèle, mais ses poches ne sont pas alignées avec les cordons préexistants avant d'atteindre la position finale ; les cordons bloquent donc le glissement.

Il s'agit d'un dépistage discret avec un pas maximal de 8 mm, pas d'un calcul de volume balayé continu. Les rotations et trajectoires 6 degrés de liberté n'ont pas été explorées. On ne peut donc pas conclure que toute pose ou séquence d'assemblage imaginable est impossible.

## Décision d'ingénierie

Aucune séquence n'est démontrée pour l'architecture actuelle :

- selle montée d'abord : l'accès latéral direct au cordon est occulté par le flanc de 12 mm ;
- RHS soudé d'abord : les trois translations rigides simples testées rencontrent des collisions avant la position finale.

La famille de poches reste une étude de complémentarité géométrique, pas une définition de joint fabricable. La prochaine conception doit modifier l'architecture d'attache pour que les cordons soient accessibles après assemblage, ou présenter une séquence différente dont le mouvement complet et les enveloppes réelles d'outillage sont vérifiés. Une selle fendue, des oreilles externes ou une attache déplacée peuvent être comparées comme concepts, sans présumer de leur résistance.

## Fichiers et reproduction

- Script : `simulation/experiments/mechanical-design/validate_front_arm_v8_relief_access_sequence_v1.py`
- Scène source en lecture : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_joint_relief_family_v1.blend`
- Rapport : `cad/reports/robot/front_arm_v8_relief_access_sequence_v1.json`
- Tests : `tests/test_front_arm_v8_relief_access_sequence.py`
- Exécution : `blender -b --python simulation/experiments/mechanical-design/validate_front_arm_v8_relief_access_sequence_v1.py`

Aucune scène source V7/V8 n'est écrasée. Le script ne lance pas de FEA.

## Limites et autorisations

Pas de relevé dimensionnel, tolérance de montage, balayage 6-DOF, gabarit de torche, vérification opérateur/robot, WPS/PQR, inspectabilité, fusion métallurgique, dimensionnement, fatigue, essai de preuve ou validation de charge. La patte de cordon de 3 mm et le run-out de 3 mm restent des hypothèses non sélectionnées.

**État :** ajustement non accepté ; taille de soudure non sélectionnée ; code de soudage non vérifié ; validation structurale et FEA non autorisées ; fabrication, mouvement télescopique chargé et levage de véhicule non autorisés.
