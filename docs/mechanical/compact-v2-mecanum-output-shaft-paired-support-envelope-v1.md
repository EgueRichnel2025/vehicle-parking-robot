<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 Mecanum — enveloppes de supports jumelés des arbres de sortie V1

**Date :** 31 décembre 2026  
**Statut :** `PAIRED_OUTPUT_SHAFT_SUPPORT_ENVELOPES_GEOMETRICALLY_SCREENED_ATTACHMENT_AND_BEARING_SELECTION_OPEN`  
**Décision :** candidat géométrique de packaging seulement ; la retenue, l'appui complet des bagues et l'ancrage au châssis restent ouverts. `ROB-02` et `MOB-01` restent `BLOCKED`.

## 1. Objet et scène de référence

Cette étude poursuit l'examen du chemin de charge entre les arbres de sortie et le châssis sur la scène non décalée du mécanisme Mecanum à axes traversants. Elle construit une scène candidate dérivée, sans écraser la scène source.

Scène source en lecture seule :

`cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_welded_base_solids_candidate_v1.blend`

La scène comporte huit enveloppes d'arbres de sortie nominalement Ø22 mm, quatre longerons principaux simplifiés (deux à l'avant et deux à l'arrière), huit enveloppes de réducteur, huit manchons de moyeu, seize carriers latéraux Mecanum et les autres géométries de l'assemblage. Les longerons sont des solides cuboïdes proxy issus de la géométrie courante ; ils ne constituent pas un profil de châssis de production vérifié.

Un travail de passage d'arbre antérieur avait été fait sur une autre révision de module roue. Il est cité comme contexte uniquement. Le présent script repart du repère et des objets de la scène actuelle non décalée.

## 2. Passage des arbres dans les longerons

Les huit enveloppes d'arbres traversent nominalement quatre longerons de section proxy 40 × 42 mm. Le candidat ajoute sur chaque longeron deux encoches ouvertes côté supérieur :

| Paramètre | Valeur de l'écran |
|---|---:|
| Diamètre nominal de l'arbre | 22,0 mm |
| Diamètre des passages ouverts | 24,0 mm |
| Jeu radial nominal arbre/passage | 1,0 mm |
| Longueur X de chaque renfort local | 50 mm |
| Épaisseur Z du renfort | 6 mm |
| Recouvrement géométrique dans le longeron | 1 mm |
| Projection sous le longeron | 5 mm |
| Nombre de passages contrôlés | 8 |

Un renfort inférieur local est booléenné à chaque encoche. Les quatre maillages de longeron modifiés sont réouverts et contrôlés comme composants uniques fermés/manifold. Les huit booléens exacts arbre/longeron ne montrent plus d'intersection volumique positive.

La variation de volume des longerons est d'environ −13 568,86 mm³ par longeron. Ce delta décrit uniquement les encoches et les renforts numériques. Il ne mesure pas la résistance de la section restante.

Le renfort n'est ni une soudure, ni une liaison boulonnée qualifiée. Aucune préparation de joint, longueur/gorge de soudure, classe de fatigue, matière, zone affectée thermiquement, précharge ou tenue n'est définie.

## 3. Enveloppes annulaires jumelées

Pour chacun des huit arbres, deux enveloppes annulaires sont placées de part et d'autre du longeron : une côté réducteur et une côté moyeu/carrier.

| Paramètre | Valeur |
|---|---:|
| Nombre d'anneaux | 16 (8 paires) |
| Diamètre extérieur | 32,0 mm |
| Diamètre intérieur | 22,4 mm |
| Largeur axiale | 4,0 mm |
| Épaisseur radiale géométrique | 4,8 mm |
| Jeu radial nominal autour de l'arbre Ø22 | 0,2 mm |
| Entraxe des centres des deux anneaux | environ 44,0 mm |

Le jeu radial de 0,2 mm est uniquement celui d'une enveloppe rigide autour de l'arbre Ø22. Ce n'est pas un ajustement de roulement ou de bague, ni une spécification de jeu fonctionnel.

### Fenêtres axiales

Sur les huit positions, les enveloppes annulaires conservent nominalement :

- environ 1,00 mm entre l'anneau intérieur et l'enveloppe de réducteur ;
- environ 3,13 mm entre l'anneau extérieur et l'enveloppe de manchon de moyeu.

L'anneau extérieur chevauche la boîte englobante axiale du carrier le plus proche jusqu'à environ **2,37 mm**. Ce chevauchement d'enveloppes rectangulaires ne signifie pas un conflit solide : le booléen exact vérifie que l'anneau reste dans l'ouverture centrale du carrier et ne croise pas son maillage. Le contrôle est aussi répété avec le second carrier de la même roue.

La géométrie booléenne n'a trouvé aucune intersection volumique positive sur les 64 comparaisons exactes anneau/arbre, anneau/longeron, anneau/carrier, anneau/moyeu et anneau/réducteur. Cela ne prouve pas le chemin d'insertion, l'accessibilité au montage, un jeu de tolérance continu ou l'aptitude à l'entretien.

## 4. Limite déterminante : face annulaire partiellement soutenue

La géométrie de passage Ø24 enlève une partie de la matière de la face latérale du longeron ; le diamètre extérieur Ø32 de l'anneau dépasse également le bord supérieur du longeron.

Le calcul de recouvrement projeté de la face annulaire (OD32 / ID22,4) avec la matière restante de la face du longeron, en tenant compte du passage ouvert Ø24 et de la limite supérieure de la section, donne :

| Mesure | Résultat |
|---|---:|
| Fraction de face annulaire projetée soutenue | environ 62,016 % |
| Fraction de face annulaire projetée non adossée | environ 37,984 % |
| Débord de l'enveloppe OD32 au-dessus du longeron | environ 7,00 mm |

Cette mesure est une intersection géométrique projetée de surfaces nominales. Elle n'est pas une mesure de pression de contact, de rigidité, de planéité physique, de déformation ou de partage de charge. Elle suffit toutefois à montrer que l'anneau proposé **n'est pas entièrement soutenu** par le longeron actuel.

Il faut donc concevoir un berceau, une selle, un pont supérieur ou un bossage intégré qui reprenne l'anneau sur une zone suffisante, ferme le chemin d'effort et prévoie sa retenue axiale. L'enveloppe annulaire actuelle ne doit pas être traitée comme un siège de roulement fini.

## 5. Implantations de fixations — filtre 2D seulement

Six motifs de trous ont été comparés sur les faces rectangulaires proxy des longerons. Le dépistage vérifie les marges géométriques par rapport aux bords de la face, au passage Ø24, au contour de l'anneau OD32 et aux trous voisins.

| Motif d'implantation | Faces passant / 16 | Marge minimale au bord de face | Ligament minimal au contour OD32 | Âme minimale entre trous |
|---|---:|---:|---:|---:|
| 2 × M6, entraxe X44 | 16/16 | 6,20 mm | 2,71 mm | — |
| 4 × M5, entraxes 44 × 10 | 16/16 | 1,75 mm | 3,71 mm | 4,50 mm |
| 4 × M6, entraxes 44 × 8 | 16/16 | 2,20 mm | 2,98 mm | 1,40 mm |
| 4 × M6, entraxes 44 × 10 | 16/16 | 1,20 mm | 3,16 mm | 3,40 mm |
| 4 × M6, entraxes 50 × 10 | 16/16 | 1,20 mm | 6,10 mm | 3,40 mm |
| 4 × M8, entraxes 50 × 12 | 0/16 | −0,75 mm | 5,35 mm | 3,50 mm |

Les motifs M8 sont rejetés par le seul critère de bord de face. Les autres passent le filtre géométrique 2D sur les seize faces (huit arbres × deux côtés).

**Aucun de ces motifs n'est sélectionné.** Les trous ne sont pas percés dans la scène et le nom M5/M6/M8 ne vaut pas sélection de vis, de taraudage ou d'écrou. Le dépistage ne calcule ni engagement de filet, ni arrachement, ni matage, ni cisaillement, ni précharge, ni couple de serrage, ni accès d'outil ou risque de débouché dans une autre cavité.

## 6. Validation reproductible

La scène candidate est réouverte indépendamment. Le validateur vérifie de nouveau :

- 8 arbres, 4 longerons modifiés, 16 carriers, 8 enveloppes de réducteur, 8 manchons de moyeu et 16 anneaux ;
- les quatre longerons modifiés comme solides uniques fermés/manifold à volume orienté positif ;
- l'absence d'intersection volumique positive sur les huit paires arbre/longeron ;
- la topologie fermée/manifold et l'orientation positive des seize anneaux ;
- 64 intersections booléennes exactes anneau/voisins et anneau/longeron ;
- la reproduction de la fraction de face annulaire projetée et des 96 lignes de scénarios d'ancrage ;
- l'absence de sélection de roulement, d'attache ou d'autorisation mécanique.

La scène source est vérifiée par SHA-256 avant et après l'audit et reste inchangée.

## 7. Décision et portes suivantes

Cette étude identifie une enveloppe de deux supports par arbre sans collision volumique nominale, et élimine des passages d'arbre qui intersectaient auparavant les solides proxy des longerons. Elle ne ferme pas le chemin de charge.

Les prochaines portes sont :

1. construire une selle ou un berceau qui soutient réellement l'anneau sur une surface suffisante et reprend les efforts radiaux ;
2. concevoir les retenues axiales de l'anneau et du roulement ainsi que l'accès d'assemblage ;
3. définir une liaison réelle au longeron (vis traversantes, taraudages, soudure ou autre), sur une section de châssis faisant autorité ;
4. vérifier les épaisseurs, ligaments, matériaux, filetages, précharge, fatigue, charge, couple et spectre d'impact ;
5. sélectionner un vrai roulement et ses ajustements, sa lubrification, son étanchéité, son régime, sa charge et sa durée de vie ;
6. analyser le chemin de charge complet, puis corréler les calculs avec des essais physiques instrumentés.

**Aucun roulement, anneau de support, berceau, motif de fixation, vis, matériau, soudure ou procédé n'est sélectionné.** Aucune FEA, capacité structurelle, fabrication ou opération en charge n'est autorisée. `ROB-02` et `MOB-01` restent `BLOCKED`.

## 8. Fichiers et reproduction

Depuis la racine du dépôt :

    blender -b -t 2 cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_welded_base_solids_candidate_v1.blend --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_output_shaft_paired_support_envelope_v1.py
    blender -b -t 2 cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_paired_support_envelope_candidate_v1.blend --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_output_shaft_paired_support_envelope_v1.py
    python3 -m pytest -q tests/test_mecanum_output_shaft_paired_support_envelope_v1.py

- Builder/audit : `simulation/experiments/mechanical-design/build_compact_v2_mecanum_output_shaft_paired_support_envelope_v1.py`
- Validateur indépendant : `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_output_shaft_paired_support_envelope_v1.py`
- Scène candidate dérivée : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_paired_support_envelope_candidate_v1.blend`
- Rapport JSON : `simulation/results/compact_v2_mecanum_output_shaft_paired_support_envelope_v1.json`
- CSV (96 variantes de motif) : `simulation/results/compact_v2_mecanum_output_shaft_paired_support_envelope_v1.csv`
- Validation indépendante : `simulation/results/compact_v2_mecanum_output_shaft_paired_support_envelope_v1_validation.json`
- Tests : `tests/test_mecanum_output_shaft_paired_support_envelope_v1.py`
- Registre : `docs/project/project-task-register-v1.csv`

