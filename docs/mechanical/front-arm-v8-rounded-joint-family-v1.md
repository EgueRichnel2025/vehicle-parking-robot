<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V8 — famille CAO paramétrique du joint RHS / selle / cordons

**Date :** 15 décembre 2026  
**Statut :** sept variantes Blender générées et contrôlées géométriquement ; étude purement numérique ; aucune mesure physique ni validation structurelle.

## Objectif

L'absence de pièce physique est traitée comme une absence de métrologie, pas comme une raison d'arrêter la conception ni d'inventer des dimensions. Cette étape construit une famille de scénarios à partir de l'enveloppe numérique historique V8. Elle corrige l'incohérence entre les coins vifs du précédent modèle RHS et la terminaison à `Z=39,5 mm` implicitement associée à un coin arrondi.

La scène est indépendante et construite depuis un fichier Blender vide. Elle n'ouvre ni ne modifie les scènes V7 ou V8 historiques.

## Références et paramètres conservés

Les paramètres dimensionnels de départ proviennent des rapports du concept V8, pas de plans certifiés ni de mesures :

- RHS extérieur nominal : `76 × 88 mm` ; paroi nominale : `4,5 mm` ;
- longueur de selle selon X : `22 mm`, de `X=3` à `X=25 mm` ;
- épaisseur nominale de la selle en U : `12 mm` ;
- limite basse des jambes : `Z=18 mm` ;
- patte de cordon utilisée par l'ancien screen : `3 mm` (hypothèse, non sélectionnée) ;
- scénario de jeu nominal : `0 mm` ;
- run-out longitudinal des cordons : `3 mm` à chaque extrémité de segment.

Le jeu nul impose une coïncidence mathématique des surfaces RHS/selle pour la comparaison de forme. Il ne signifie ni ajustement accepté, ni tolérance zéro réaliste, ni absence de contrainte d'assemblage. Le script accepte aussi un jeu de scénario `--interface-gap-mm` différent de zéro.

La face extérieure de la selle reste volontairement carrée : ses jambes latérales continuent jusqu'à `Z=56 mm` et son flanc vertical garde la zone du patch M5 historique (`Z=42,5..46,5 mm`, centre `Z=44,5 mm`). Le profil intérieur est arrondi, mais l'enveloppe extérieure n'est donc pas un simple décalage uniforme de 12 mm. La section s'épaissit autour du coin supérieur. Cette solution préserve la géométrie du plan de fixation historique en CAO ; les dégagements des vis, le filet réel, la tenue locale et le montage doivent encore être revérifiés.

## Géométrie produite

Chaque variante comprend :

1. un RHS creux de longueur de visualisation 100 mm, à quatre coins extérieurs arrondis ;
2. une selle monobloc en U dont le profil intérieur suit le profil extérieur arrondi du RHS avec le jeu de scénario déclaré, tout en conservant des faces extérieures latérales et une couronne planes ;
3. six segments de cordon triangulaire idéalisés, trois de chaque côté : un talon inférieur longitudinal et deux retours en bout ;
4. des run-outs effilés selon une loi semi-ellipsoïdale simplifiée sur la section triangulaire.

Le patch de fixation M5 historique est conservé sur le flanc externe vertical de la selle. Ce choix épaissit le matériau de selle au niveau du coin arrondi ; il faudra vérifier masse, usinabilité, dégagement des outils et concentration de contraintes.

Le rayon intérieur du RHS est approximé par `max(R_ext − t, 0)`. Pour les petits rayons où `R_ext < t`, cette règle produit un coin intérieur vif ; elle ne décrit pas avec précision l'épaisseur réelle dans le coin d'un profil creux industriel. Elle est explicitement un proxy géométrique.

Les variantes sont déplacées sur une grille dans la scène uniquement pour les rendre visibles côte à côte. Ces translations d'affichage ne sont pas des coordonnées d'assemblage.

## Résultats des sept scénarios

Le rayon est varié indépendamment, sans lui attribuer de probabilité ou de statut de valeur réelle. La longueur de chemin conserve la définition géométrique des deux groupes en C ; le volume ci-dessous inclut la réduction due aux run-outs de 3 mm sur chacun des six segments.

| Rayon extérieur scénario (mm) | Retour droit disponible par côté (mm) | Chemin total des deux C (mm) | Volume idéal des cordons avec run-outs (mm³) |
|---:|---:|---:|---:|
| 0,00 | 26,00 | 148,00 | 612,00 |
| 2,25 | 23,75 | 139,00 | 571,50 |
| 4,50 | 21,50 | 130,00 | 531,00 |
| 6,75 | 19,25 | 121,00 | 490,50 |
| 9,00 | 17,00 | 112,00 | 450,00 |
| 13,50 | 12,50 | 94,00 | 369,00 |
| 18,00 | 8,00 | 76,00 | 288,00 |

À rayon croissant, la portion plane de paroi latérale diminue. Le chemin droit disponible des retours se raccourcit donc progressivement. Ce résultat ne dit rien sur la résistance du joint : la trajectoire réelle d'un cordon autour d'un coin arrondi, son pied, sa racine, son run-out et ses raccordements doivent être définis séparément.

### Sensibilité des run-outs

Le rapport calcule également des variantes de run-out de `1,5` et `3,0 mm` pour chacun des sept rayons. Plus le run-out est long, plus le volume triangulaire idéal est réduit. Ces lois décrivent un effilement géométrique des solides de visualisation ; elles ne sont pas des profils de terminaison qualifiés de soudage.

## Contrôles logiciels de la scène

La génération a produit :

- 7 variantes ;
- 56 objets maillés : pour chaque variante, 1 RHS, 1 selle et 6 segments de cordon ;
- 0 arête non-manifold, 0 arête frontière et 0 arête filaire sur les 56 maillages ;
- erreur de correspondance du profil intérieur selle / profil RHS décalé : `0,0 mm` pour le jeu mathématique spécifié ;
- chaque variante comporte les six segments de cordon attendus.

Ces contrôles attestent uniquement que les maillages fermés et les profils paramétriques se sont générés comme prévu. Ils ne contrôlent pas l'interférence physique, la continuité métallurgique des cordons, leur accessibilité, le montage, la résistance ou la tenue en fatigue. Les intersections au raccord des six segments ne sont pas fusionnées en un cordon continu ni qualifiées.

## Fichiers et exécution

- Scène : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_rounded_joint_family_v1.blend`
- Rendu : `assets/renders/front_arm_v8_rounded_joint_family_v1/rounded_joint_family_gallery.png`
- Rapport JSON : `cad/reports/robot/front_arm_v8_rounded_joint_family_v1.json`
- Générateur Blender : `simulation/experiments/mechanical-design/build_front_arm_v8_rounded_joint_family_v1.py`
- Fonctions géométriques pures : `simulation/experiments/mechanical-design/front_arm_v8_rounded_joint_geometry_v1.py`
- Tests : `tests/test_front_arm_v8_rounded_joint_geometry.py` et `tests/test_front_arm_v8_rounded_joint_family.py`

Régénérer la galerie :

```bash
blender -b --python simulation/experiments/mechanical-design/build_front_arm_v8_rounded_joint_family_v1.py
```

Modifier les scénarios sans éditer le code :

```bash
blender -b --python simulation/experiments/mechanical-design/build_front_arm_v8_rounded_joint_family_v1.py -- \
  --radii-mm 0,2.25,4.5,6.75,9,13.5,18 \
  --runout-mm 3 \
  --interface-gap-mm 0.25
```

## Suite technique et limites

La prochaine étape de calcul n'est pas de relancer aveuglément le maillage précédent. Le FEA existant classifie des cellules d'après des intervalles rectangulaires à coins vifs ; il doit être adapté à ces géométries arrondies ou remplacé par un maillage conforme/importé, puis contrôlé sur le volume et l'interface de chaque pièce. Il faudra comparer au moins une paire de maillages appariés pour quantifier la stabilité numérique.

Aucune matière, nuance, épaisseur dans le coin, couture RHS, tolérance, qualité de soudure, procédé, WPS/PQR, HAZ, défaut, résiduel, contact, frottement ou appui châssis réel n'est établi. Aucun calcul FEM n'a été fait sur cette famille. Aucun admissible, pass/fail, libération de fabrication, mouvement télescopique sous charge véhicule ou levage n'est autorisé.
