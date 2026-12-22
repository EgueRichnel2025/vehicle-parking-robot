# V8 — comparaison du transfert d'efforts : retours courts et oreilles externes

**Date :** 15 décembre 2026  
**Statut :** comparaison géométrique, accès par outils génériques et dépistage élastique de groupes de lignes ; aucun dimensionnement de code, aucune taille de soudure sélectionnée, aucune approbation structurale.  
**Décision :** conserver deux concepts pour la prochaine revue d'interface. Les oreilles externes donnent le plus faible indicateur de groupe uniquement si le point de fixation descend à `Z=25 mm`; les retours courts préservent la position haute historique mais ne rétablissent pas la performance de l'ancien groupe C dans ce modèle de soudure seule.

## 1. Pourquoi comparer ces deux variantes ?

Le cordon longitudinal au pied seul (`Z=30 mm`, `22 mm` par côté) avait un indicateur de groupe très sensible sous l'hypothèse où le cordon reprend toute la charge. L'accès latéral était meilleur, mais la longueur totale des deux côtés tombait à44mm. Deux réponses sont étudiées : réintroduire des retours aux deux extrémités de la selle courte, ou supprimer la selle et déplacer l'attache sur deux oreilles externes.

Les cotes ci-dessous restent des scénarios nominaux. Le RHS, les rayons, les jeux et les matériaux n'ont pas été mesurés sur une pièce physique.

| Hypothèse commune | Valeur |
|---|---:|
| RHS extérieur / paroi | 76×88 / 4,5mm |
| Rayon extérieur RHS | 4,5mm |
| Bande latérale plane nominale | `Z=−39,5..+39,5mm` |
| Longueur locale de selle / oreilles selon X | `X=3..25mm` (22mm) |
| Ligne de charge historique | `X=18mm`, `Z=44,5mm` |
| Face RHS / face extérieure de selle | `Y=±38mm` / `Y=±50mm` |
| Pattes de cordon balayées | 2,5 / 3,0 / 3,5mm, hypothèses non retenues |

## 2. A — Selle courte avec retours de 6mm

La selle U conserve son enveloppe haute et son point de fixation historique. Les pieds descendent à `Z=30mm`. Chaque côté possède un cordon longitudinal de22mm au pied et deux retours verticaux de6mm aux extrémités :

- longueur par côté : `22 + 6 + 6 = 34mm` ;
- longueur totale des deux côtés :68mm ;
- haut du retour :`Z=36mm` ;
- réserve nominale jusqu'à la tangence du coin RHS (`Z=39,5mm`) :3,5mm.

Le balayage compare aussi des retours de4 et8mm. Les retours de8mm portent le haut du chemin àZ=38mm, ne laissant que1,5mm avant la transition de coin nominale. Ils augmentent la longueur totale à76mm, mais l'accès au coin réel, le rayon réel et les tolérances ne sont pas encore connus. La variante6mm est donc gardée comme candidat de géométrie pour la suite, pas comme dimension de soudure choisie.

### Dépistage du groupe de lignes

Cas de comparaison : charge haute historique2 175,532N ; un côté reprend100% de la charge ; patte égale proxy3mm ; excentricité hors plan `eY=12mm`. Les groupes utilisent des lignes droites uniformes dans le même modèle élastique simplifié, sans run-out, sans admissible ni facteur de code.

| Chemin de soudure | Longueur totale | Indicateur von Mises du groupe |
|---|---:|---:|
| Cordon au pied seul | 44mm | 362,28MPa |
| Pied + retours4mm | 60mm | 174,82MPa |
| **Pied + retours6mm** | **68mm** | **137,09MPa** |
| Pied + retours8mm | 76mm | 111,88MPa |
| Ancien groupe en C | 130mm | 70,30MPa |

Le retour6mm abaisse l'indicateur par rapport au pied seul, mais ne retrouve pas l'indicateur de l'ancien groupe C. Les retours de8mm abaissent encore la valeur, au prix d'une réserve nominale de seulement1,5mm par rapport à la tangence RHS.

**Limite importante :** ces nombres proviennent d'un groupe de lignes de soudure supposant que tout l'effort du côté considéré passe par les cordons. Aucun effort axial n'est crédité au contact selle/RHS. Les faces de flanc ont une normaleY et la couronne une normaleZ, alors que la charge étudiée agit suivantX ; la charge axiale est donc tangentielle aux plans de contact nominal. Une contribution par friction exigerait une précharge/serrage et un coefficient d'interface définis et vérifiés. Aucun n'est disponible.

## 3. B — Oreilles externes de12mm

Deux oreilles externes de `22×12×24mm` sont posées sur les flancs latéraux plans du RHS :

- étendue nominale `X=3..25mm`, `Z=13..37mm` ;
- épaisseur12mm suivantY ;
- centre de fixation candidat `Z=25mm` ;
- périmètre de ligne de soudure92mm par oreille,184mm total.

L'épaisseur de8mm retenue dans la première esquisse ne permettait pas de conserver les9,5mm d'engagement M5 historiques. La variante12mm permet géométriquement de représenter9,5mm d'engagement avec2,5mm de fond nominal résiduel dans le modèle borgne. Les distances nominales du cercle pilote au bord supérieur/inférieur valent9,9mm ; la distance minimale au bord X vaut4,9mm après prise en compte du rayon du trou. Ces distances ne sont ni des vérifications de déchirure ni des valeurs tolérancées de filetage.

### Déplacement du motif de fixation

Le point de fixation passe de `Z=44,5mm` à `Z=25mm`, soit un déplacement de−19,5mm. Il faut donc déplacer l'interface correspondante du support/du capot et revérifier la cinématique, les dégagements, la course, les outils de maintenance et les collisions dans l'assemblage véhicule.

Si la ligne de charge suit le nouveau centre Z=25mm, l'indicateur de groupe de ligne au cas haut, patte3mm, excentricité `eY=12mm`, est26,30MPa. Si la charge reste sur l'ancienne ligne Z=44,5mm, l'indicateur monte à53,72MPa. L'amélioration apparente dépend donc du déplacement réel de l'interface de montage ; elle n'est pas obtenue gratuitement en ajoutant une oreille.

Aucune capacité de contact porteur ou de friction n'est créditée à l'interface oreille/RHS. La soudure périphérique reprend toute la charge dans ce modèle. La flexion locale de la paroi RHS de4,5mm, le matage, le pelage, les effets de bord, la distorsion et la fatigue ne sont pas calculés.

## 4. Accès géométrique par outil générique

La scène contient19 solides principaux (RHS, selle, oreilles et volumes de cordon proxy) et quatre marqueurs visuels de pilote M5. Le validateur Blender indépendant confirme pour les19 solides : maillage fermé/manifold, volume positif et une seule composante.

Les contrôles de pose utilisent des cylindres génériques, pas une torche industrielle :

| Variante | Poses au milieu de segments | Poses sans collision et avec au moins2mm d'écart échantillonné |
|---|---:|---:|
| Selle + retours6mm | 6 | 6/6 |
| Oreilles externes12mm | 8 | 8/8 |

Pour la selle, les échantillons couvrent les deux retours d'extrémité et les deux cordons au pied (un côté à la fois, approche de35° pour le pied). Pour les oreilles, ils couvrent les quatre arêtes du périmètre sur les deux côtés avec des directions d'approche obliques/axiales.

Ce résultat signifie seulement que ces poses de cylindres ne touchent pas les solides CAO selon le calcul de distance échantillonné. Il ne prouve pas le balayage continu de la buse, le corps de torche, les câbles, les gants, les brides, le robot, le gaz, le bain, l'ordre de soudage ou l'inspection du pied/racine. Aucun outil réel n'a été choisi.

## 5. Comparaison d'ingénierie

| Critère | Selle + retours6mm | Oreilles externes12mm |
|---|---|---|
| Point de montage | conserve le centre historique Z44,5 | déplacement à Z25, soit−19,5mm |
| Longueur de cordon totale du scénario | 68mm | 184mm |
| Indicateur de groupe, charge haute / côté plein | 137,09MPa | 26,30MPa si charge déplacée àZ25 ; 53,72MPa si ligne Z44,5 conservée |
| Accès proxy | 6/6 poses génériques | 8/8 poses génériques |
| Contrôle M5 | marqueurs seulement ; géométrie de selle historique à revoir | 12mm d'épaisseur conceptuelle, engagement9,5mm scénarisé, fond2,5mm |
| Risque majeur | groupe court et retours aux extrémités ; contact axial non démontré | déport du motif, paroi RHS locale et charge entièrement transférée par périmètre soudé |

Les indicateurs ne sont pas directement un classement de résistance : ils ne possèdent aucun admissible et ne modélisent ni la paroi locale ni les contacts. Ils montrent seulement la sensibilité des groupes sous les hypothèses posées.

## 6. Décision et prochaine porte de validation

Aucune architecture n'est sélectionnée.

- La selle avec retours6mm est le candidat qui préserve le mieux l'interface haute existante. Son groupe de lignes reste plus sollicité que l'ancien C dans ce modèle de soudure seule ; il faut définir un chemin d'effort plus complet avant toute FEM.
- Les oreilles12mm donnent l'indicateur de groupe le plus bas si le point de montage descend effectivement àZ25mm. Ce changement impose une refonte et une vérification de l'interface mobile et de la cinématique. Leur paroi RHS de4,5mm doit être vérifiée localement avant toute conclusion.

La suite est une revue de l'intégration système du déplacement de19,5mm : enveloppes de mouvement, chargeur, capot/retient, outils de maintenance et encombrement véhicule. Ensuite seulement, avec les efforts de l'actionneur confirmés et les matériaux/mesures réels, on pourra choisir un chemin de charge et préparer un modèle FEM spécifique de l'architecture retenue.

**Aucune FEM de cette nouvelle géométrie n'a été exécutée.** Les résultats FEM historiques du joint C ne sont pas transférables. Aucune soudure n'est dimensionnée ni qualifiée ; aucun fastener M5 n'est sélectionné ou certifié ; aucun ajustement n'est accepté ; aucune libération de fabrication, aucun mouvement télescopique chargé et aucun levage de véhicule ne sont autorisés.

## 7. Fichiers

- Calcul de groupe de lignes : `simulation/experiments/mechanical-design/front_arm_v8_attachment_alternative_transfer_screen_v1.py`
- Rapport JSON/CSV : `simulation/results/front_arm_v8_attachment_alternative_transfer_screen_v1.json` et `.csv`
- Constructeur CAO : `simulation/experiments/mechanical-design/build_front_arm_v8_attachment_alternative_family_v1.py`
- Validateur indépendant : `simulation/experiments/mechanical-design/validate_front_arm_v8_attachment_alternative_family_v1.py`
- Scène : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_attachment_alternative_family_v1.blend`
- Rendu : `assets/renders/front_arm_v8_attachment_alternative_family_v1/attachment_alternatives.png`
- Rapports CAO et validation : `cad/reports/robot/front_arm_v8_attachment_alternative_family_v1.json` et `_validation.json`
- Tests : `tests/test_front_arm_v8_attachment_alternative_transfer_screen.py`

Reproduction :

```bash
python3 simulation/experiments/mechanical-design/front_arm_v8_attachment_alternative_transfer_screen_v1.py
blender -b --python simulation/experiments/mechanical-design/build_front_arm_v8_attachment_alternative_family_v1.py
blender -b --python simulation/experiments/mechanical-design/validate_front_arm_v8_attachment_alternative_family_v1.py
pytest -q tests/test_front_arm_v8_attachment_alternative_transfer_screen.py
```

## 8. Autorisations

`architecture_selected=false`, `weld_leg_selected=false`, `weld_code_checked=false`, `M5_fastener_selected=false`, `fit_accepted=false`, `structural_design_approved=false`, `FEA_authorized=false`, `manufacturing_release_authorized=false`, `vehicle_lifting_authorized=false`.
