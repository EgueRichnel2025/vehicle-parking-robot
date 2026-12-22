# V8 — concept de selle enveloppante du RHS pour la retenue I1

**Date :** 14 décembre 2026  
**Statut :** variante CAO indépendante générée et validation géométrique locale réussie ; soudure et résistance locale du RHS non qualifiées.

## 1. Origine de la V8

Le dépistage V7 de la liaison joue–RHS a montré que la joue de 22 × 24 × 12 mm ne recouvrait la face plane latérale du RHS que sur 7 mm en hauteur. Le précédent calcul d'un cordon complet autour de 22 × 24 mm n'était donc pas justifié par la zone plane de contact. La V8 conserve la retenue et les vis V7, mais remplace les deux petites joues par une **selle en U** qui coiffe le toit et descend sur les deux flancs du RHS.

La scène V7 demeure inchangée. La scène V8 est dérivée comme nouvelle variante CAO afin de comparer les chemins d'attache sans écraser l'archive précédente.

## 2. Géométrie du sabot/selle

| Élément | V7 | V8 |
|---|---:|---:|
| Recouvrement latéral en hauteur | 7 mm | **26 mm** |
| Longueur X de la pièce | 22 mm | 22 mm |
| Épaisseur nominale | 12 mm | 12 mm |
| Largeur extérieure autour du RHS | joues séparées | **100 mm** |
| Couverture nominale du toit du RHS | non définie | **22 × 76 mm** |
| Surface nominale de contact flancs + toit | non définie | **2 816 mm²** |
| Masse estimée de la selle | — | **0,313 kg** à 7 850 kg/m³, avant détails de fabrication |

Le profil enveloppant a une section en U extrudée sur X=3 à25 mm : couronne supérieure de12 mm posée sur le toit àZ=44mm, deux jambes latérales de12mm descendant jusqu'àZ=18mm. Les deux alésages pilotes Ø4,2mm sont borgnes sur9,5mm pour représenter le taraudage M5 dans12mm de matière, avec2,5mm résiduels derrière le fond nominal. Les axes de vis restent àX=18mm etZ=44,5mm.

La selle est une seule forme volumique dans la CAO, mais son procédé de fabrication n'est pas choisi. Une pièce pliée de12mm, une pièce usinée et un assemblage soudé ne sont pas interchangeables : rayons de pliage, ouverture de la gorge, séquence, déformations et contrôle devront être dessinés en fonction du procédé retenu.

## 3. Validation géométrique

| Contrôle | Résultat |
|---|---:|
| Dimensions extérieures de selle | 22 × 100 × 38 mm |
| Dimensions du RHS représenté | 100 × 76 × 88 mm |
| Paires géométriques examinées | 9 |
| Candidats BVH | 246 |
| Pénétrations volumétriques détectées | **0** |
| Enveloppes d'accès hexagonal | 2 |
| Obstructions d'accès détectées | **0** |
| Volume mesh réel de la selle après alésages | 39 865 mm³ |
| Masse proxy calculée | 0,31294 kg |

Le contrôle confirme l'absence de pénétration dans les paires locales vérifiées et la conservation des enveloppes d'accès latérales. Le contact selle/RHS est tangentiel : il ne prouve pas la transmission d'effort. L'analyse est locale à la scène neutre ; les collisions avec le véhicule complet, le châssis robot et les autres modules ne sont pas recalculées.

## 4. Dépistage comparatif de l'attache

Une sensibilité distincte considère uniquement le groupe théorique rectangulaire 22 × 26 mm de la jambe latérale, avec une gorge efficace hypothétique de2mm. Elle inclut cisaillement direct, excentration dans le plan13,5mm et bras de levier extérieur16,75mm. Le cordon de la couronne supérieure et sa capacité à répartir la charge ne sont pas crédités.

| Sensibilité historique | V7 patch latéral22×7 | V8 patch latéral22×26 |
|---|---:|---:|
| 1,229 kN | 54,8 MPa | 28,1 MPa |
| 2,176 kN | 97,0 MPa | 49,8 MPa |

Cette baisse d'environ49% au scénario haut est un **indicateur géométrique de répartition**, pas une réduction garantie de contrainte réelle et surtout pas un calcul de capacité. Aucun admissible n'est appliqué et aucune ligne n'est déclarée conforme. La valeur haute de2,176kN reste une ancienne sensibilité d'actionnement, pas la poussée réelle ou la force de blocage mesurée.

## 5. Décision et prochaines vérifications

La V8 est préférable à la V7 pour poursuivre l'étude de l'attache, car elle engage davantage la paroi latérale et le toit du profil fermé. Elle est toutefois **non qualifiée**. Avant de dimensionner ou de fabriquer :

1. Définir le procédé réel de la selle et son assemblage au RHS, les cordons accessibles, la préparation, la nuance du métal d'apport, le WPS/PQR et l'inspection.
2. Obtenir les dimensions certifiées du RHS, son rayon de coin, sa couture longitudinale, sa nuance et son épaisseur réelle.
3. Construire un modèle coque/FEA local du RHS complet avec la selle, les cordons, la charge excentrée et les effets de coin ; vérifier plastification locale, flexion hors plan, voilement/crippling, transfert dans le toit, fatigue et déformations.
4. Mesurer la poussée maximale, la poussée de blocage et les efforts de butée de l'actionneur ; remplacer les anciennes sensibilités par une enveloppe d'efforts contrôlée.
5. Revalider les encombrements globaux du robot/véhicule : la selle descend maintenant àZ=18mm, soit plus bas que la joue V7.

AWS D1.1/D1.1M:2025 est une référence possible pour les exigences relatives aux assemblages soudés en acier, si ce code est retenu dans la spécification du projet. Aucun choix de code ni aucune conformité AWS/EN n'est revendiqué dans cette note. citeturn626015search0turn626015search39

**Aucune fabrication, aucun déplacement télescopique sous charge véhicule et aucun levage de véhicule ne sont autorisés sur la base de cette étude.**

## 6. Livrables

- Constructeur : `simulation/experiments/mechanical-design/build_front_arm_v8_rhs_wraparound_saddle_concept.py`
- Validateur : `simulation/experiments/mechanical-design/validate_front_arm_v8_rhs_wraparound_saddle_concept.py`
- Scène : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v8_rhs_wraparound_saddle_concept.blend`
- Rapports CAO/validation : `cad/reports/robot/front_arm_v8_rhs_wraparound_saddle_concept.json` et `_validation.json`
- Rendus : `assets/renders/front_arm_v8_rhs_wraparound_saddle_concept/`
- Dépistage : `simulation/experiments/mechanical-design/front_arm_v8_rhs_saddle_load_screen_v1.py`, JSON/CSV dans `simulation/results/`

## Addendum — 14 décembre 2026 : premier dépistage éléments finis local

Un modèle 3D hexaédrique de la selle et du RHS fermé est disponible dans `front-arm-v8-rhs-shell-fea-screen-v1.md`. Les interfaces selle/RHS y sont liées parfaitement par nœuds partagés, donc plus rigides qu'une vraie soudure. Au scénario historique2,176kN et avec100% de la charge sur un côté, le pic de von Mises du maillage affiné1,75mm est152,1MPa dans la selle près du patch d'effort, et76,4MPa dans le RHS près de la terminaison de la selle. Le déplacement maximal du modèle vaut0,01137mm. Le partage50/50 réduit le pic selle à76,0MPa.

Deux maillages (2,25 et1,75mm) donnent moins de1,1% de variation de déplacement, mais jusqu'à14,5% pour les percentiles locaux et14,4% pour les pics. Les contraintes locales ne sont donc pas convergées. Le calcul ne modélise ni cordons, ni vis/filet, ni contact ni plastification et ne qualifie pas le joint. La V8 reste un concept non libéré pour fabrication.
