# Compact V2 — candidat d'entretoises Mecanum à racine intégrée dans la flasque

**Statut :** `INDEPENDENT_REOPEN_VALIDATION_PASSED_GEOMETRY_CONTINUITY_ONLY`  
**Décision :** le candidat remplace la coupe oblique trop mince de l'entretoise par un cône Ø12→Ø9,2 mm qui se prolonge en un tronçon cylindrique de racine jusqu'à l'intérieur de la flasque. Les racines sont fusionnées géométriquement aux flasques par booléen Exact. Ce résultat n'est ni une qualification structurelle ni une libération de fabrication.

## Géométrie et construction

- 8 ensembles de roues, 72 galets, 144 cartouches-enveloppes et 144 supports.
- Neuf supports par côté de roue : 144 positions réparties dans 16 flasques candidates.
- OD côté cartouche : 12,0 mm ; OD de racine côté flasque : 9,2 mm ; alésage proxy constant : 8,08853 mm.
- Longueur nominale du cône : 6,49117 mm. Au-delà de la station nominale, le diamètre racine reste constant pendant la coupe oblique, au lieu de continuer à diminuer.
- Emboîtement géométrique de la racine dans la flasque : 0,35 mm, utilisé pour créer une union booléenne volumique.
- Les 9 racines de chaque côté sont réunies en un lot temporaire puis unies à une copie de la flasque par Blender Boolean Exact. Les pièces V3 d'origine sont conservées et masquées dans le fichier de candidat.

## Résultats indépendamment rouverts

- 16/16 flasques candidates sont des maillages fermés/manifold, sans arête frontière ni arête non-manifold, chaque flasque constituant une seule composante connectée.
- Les 144 couronnes de départ des supports sont à moins de 0,0001 mm de leur enveloppe de cartouche correspondante ; 144/144 restent sous le seuil de vérification géométrique de 0,01 mm.
- Aucun recouvrement de surface n'est détecté entre les flasques candidates et les 72 galets ou les 8 moyeux proxy.
- L'extension radiale maximale de la flasque reste inchangée par rapport à la géométrie source ; le jeu radial nominal minimal entre la racine et la limite extérieure mesurée est 0,14644 mm.
- La paroi radiale minimale du tronçon racine est 0,55573 mm, contre 0,28828 mm sur l'ancien tube obliquement coupé.
- Le SHA-256 de la scène V3 source est identique avant et après la construction ; la scène source n'a pas été modifiée.

### Lecture de l'interface cartouche

Le builder original signale 140 paires d'objets avec un chevauchement de surface BVH entre flasques candidates et cartouches. Ce compteur discret n'est pas remplacé ou présenté comme 144. Le validateur indépendant examine séparément les 48 sommets de chaque couronne de départ dans le repère local de sa cartouche correspondante : les 144/144 couronnes sont à moins de 0,01 mm (distance maximale observée <0,0001 mm). Les écarts de détection sont conservés explicitement, car les surfaces coïncidentes/tangentes et la tessellation peuvent faire varier un comptage BVH. Cette proximité ne définit pas un roulement, un ajustement, une retenue, un préchargement ou une capacité de transfert d'effort.

## Paramétrage et limites

Le diamètre de racine Ø9,2 mm est un compromis d'encombrement : il donne une paroi idéale d'environ 0,556 mm tout en conservant environ 0,146 mm de marge radiale nominale à la périphérie existante de la flasque. Cette marge est une mesure de maillages en pose nominale, pas une tolérance de fabrication ; elle reste faible et devra être réévaluée avec les tolérances, faux-rond, déflexions, revêtements et bavures.

L'union booléenne prouve seulement la continuité topologique d'un maillage numérique candidat. Elle ne définit ni un procédé de fabrication, ni un assemblage réel, ni une soudure, ni une continuité matière qualifiée. La cartouche reste une enveloppe solide, pas un roulement choisi. La jonction cartouche-support, les matériaux, ajustements, retenues, attaches, précharges, charges réelles, fatigue, flambement, contacts non linéaires et capacités locales ne sont pas dimensionnés. Aucun FEA ou essai physique n'est inclus.

`ROB-02` et `MOB-01` restent `BLOCKED`. Aucun roulement, matériau, charge admissible, mouvement chargé, levage ou fabrication n'est approuvé.

## Artefacts

- Builder : `simulation/experiments/mechanical-design/build_compact_v2_mecanum_standoff_root_integrated_candidate_v1.py`
- Validation indépendante : `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_standoff_root_integrated_candidate_v1.py`
- Rapport de construction : `simulation/results/compact_v2_mecanum_standoff_root_integrated_candidate_v1.json`
- Rapport de validation : `simulation/results/compact_v2_mecanum_standoff_root_integrated_candidate_v1_validation.json`
- Scène candidate : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_standoff_root_integrated_candidate_v1.blend`
- Tests : `tests/test_mecanum_standoff_root_integrated_candidate_v1.py`
