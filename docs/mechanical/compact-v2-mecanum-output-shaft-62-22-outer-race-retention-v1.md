# Compact V2 Mecanum — écran de retenue axiale externe des roulements 62/22 (V1)

**Date : 31 décembre 2026**  
**Statut : enveloppe géométrique de plaque de retenue étudiée ; fixation, capacité, ajustements et fabrication non validés.**

## 1. Objet et continuité

Cette étape poursuit l'étude de packaging des roulements SKF 62/22 autour des huit arbres de sortie Ø22. Elle examine une plaque annulaire mince placée sur la face externe de chaque roulement afin de représenter une possible retenue axiale de sa bague extérieure. Chaque roulement n'a donc qu'une plaque sur sa face extérieure au longeron ; l'autre face est supposée buter contre l'épaulement de fond du siège dans le modèle géométrique. Cette hypothèse de chemin de retenue reste à vérifier sur la géométrie et la cinématique finales.

Les scènes d'entrée et de logement restent inchangées. Le candidat est une scène dérivée distincte :

- scène source : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_62_22_bearing_housing_candidate_v1.blend`
- scène candidate : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_candidate_v1.blend`
- constructeur : `simulation/experiments/mechanical-design/build_compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_v1.py`
- balayage d'épaisseur : `simulation/experiments/mechanical-design/screen_compact_v2_mecanum_output_shaft_62_22_retainer_thickness_sweep_v1.py`
- validateur indépendant par réouverture : `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_v1.py`
- rapport machine : `simulation/results/compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_v1.json`
- export des positions : `simulation/results/compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_v1.csv`
- validation indépendante : `simulation/results/compact_v2_mecanum_output_shaft_62_22_outer_race_retainer_v1_validation.json`
- tests : `tests/test_mecanum_output_shaft_62_22_outer_race_retainer_v1.py`

## 2. Enveloppe de plaque étudiée

| Paramètre géométrique | Valeur exploratoire |
|---|---:|
| Diamètre extérieur | 64 mm |
| Ouverture centrale | 44 mm |
| Épaisseur axiale | 1,2 mm |
| Recouvrement radial nominal sur l'enveloppe Ø50 | 3,0 mm |
| Trous de passage | 4 × Ø3,4 mm |
| Cercle de perçage | Ø58 mm |
| Nombre de plaques | 16 |

Les 16 plaques représentent les faces externes des 16 enveloppes de roulement, soit deux roulements par arbre et huit arbres. Les 64 trous ne sont que des trous de passage géométriques. Aucun standard de vis, diamètre de vis, classe, longueur, tête, lamage, filetage, taraudage, pilote, rondelle, couple de serrage ou accès outil n'est sélectionné. Le recouvrement radial de 3 mm est mesuré sur l'enveloppe cylindrique nominale du roulement ; il ne prouve pas la largeur ni la position de la piste de contact réelle de la bague extérieure SKF. Le motif laisse seulement environ **1,3 mm de ligament radial entre le bord extérieur des trous et le diamètre extérieur Ø64**, ce qui est une autre raison de ne pas interpréter la plaque comme dimensionnée.

## 3. Méthode et résultats géométriques

Le balayage exploratoire a comparé 0,8 / 1,0 / 1,2 / 1,5 / 2,0 mm sur un site représentatif de la plateforme avant. L'épaisseur de 2,0 mm provoque une intersection volumique importante avec un carrier adjacent (environ 187,0 mm³) dans le cas OUTBOARD. Les autres épaisseurs testées ne montrent que de petits résidus booléens, tous inférieurs au plafond numérique exploratoire de 0,05 mm³. L'épaisseur 1,2 mm est conservée comme enveloppe d'étude, pas comme choix de résistance ou de fabrication.

Après construction sur les huit arbres et réouverture indépendante de la scène :

- 16 plaques sauvegardées, chacune fermée/manifold, monocomposante et de volume positif ;
- 64 trous de passage géométriques au total ;
- 16 contrôles booléens exacts indépendants, sans intersection volumique positive ;
- 32 contacts/tangences AABB sous la résolution de 0,001 mm (principalement faces de siège/rail coplanaires) ;
- 64 paires AABB disjointes ;
- aucun échec booléen ni intersection positive au-delà de 0,05 mm³ ;
- alignement de chaque plaque avec la face extérieure nominale du roulement à moins de 0,001 mm ;
- empreinte SHA-256 de la scène source identique avant et après la construction et la validation.

Les contacts AABB sous 0,001 mm ne sont pas convertis en tolérance mécanique : ils sont classés séparément et ne déclenchent pas le booléen exact, car Blender peut retourner à tort le volume entier de la plaque lorsqu'une face coplanaire présente un écart numérique de quelques 10⁻⁵ mm. Toute intersection volumique réelle au-delà du seuil géométrique continue d'être contrôlée par booléen exact.

## 4. Limite axiale critique

La plaque de 1,2 mm réduit le jeu minimal entre la face externe du logement OUTBOARD et l'enveloppe de carrier voisine d'environ 1,629 mm à **0,429 mm**. Cette valeur est une distance géométrique nominale sur les proxies, pas un jeu de fonctionnement acceptable. Elle ne réserve pratiquement aucune place connue pour une tête de vis, un outil, une tolérance, une déformation ou un montage. L'architecture à plaque vissée n'est donc pas validée, même si l'enveloppe seule passe les contrôles de collision retenus.

Le jeu minimal correspondant du côté INBOARD reste environ 3,800 mm. Les écarts sont calculés depuis les boîtes englobantes des enveloppes adjacentes ; ils ne remplacent pas une étude de tolérances ni une vérification d'accès d'assemblage.

## 5. Comparaison dimensionnelle avec un circlip intérieur

Une table commerciale consultée pour une bague d'arrêt intérieure nominale Ø50 indique, à titre de comparaison, une gorge Ø53 × 2,15 mm, une bague de 2 mm et une règle d'écartement au bord de 3 fois la profondeur de gorge (4,5 mm pour 1,5 mm). En additionnant cette marge, la largeur de gorge et les 14 mm de largeur de chaque roulement, l'empilage axial indicatif atteint 20,65 mm par côté, soit 41,3 mm pour les deux côtés. Il dépasse de 1,3 mm l'épaisseur proxy de 40 mm du longeron.

Ce calcul est un filtre dimensionnel à partir d'une table fournisseur, pas une exigence universelle de la norme DIN 472 ni une recommandation de gorge. Il ne démontre pas la résistance de la gorge, la matière nécessaire, la capacité de la bague, l'installation ou l'accessibilité. Aucune gorge n'est créée dans la scène et aucun circlip n'est sélectionné.

## 6. Décision et limites

La plaque annulaire 1,2 mm passe l'écran géométrique nominal sur les seize positions, mais l'architecture n'est pas prête à être retenue :

- la bande de contact de la bague extérieure réelle n'est pas connue ;
- le ligament radial de matière entre les trous et le bord extérieur de la plaque est d'environ 1,3 mm ;
- les quatre trous Ø3,4 et leur PCD58 ne sont pas reliés à des vis, à des filetages ni à un volume de tête ;
- le dégagement OUTBOARD résiduel d'environ 0,429 mm est insuffisant pour conclure à l'assemblabilité ;
- la tenue en traction, cisaillement, matage, fatigue et desserrage des plaques et fixations n'est pas calculée ;
- la retenue de la bague intérieure sur l'arbre Ø22 reste entièrement ouverte ;
- l'ajustement des deux bagues, les matériaux, les traitements, les charges, les vitesses, la lubrification et l'étanchéité ne sont pas définis ;
- le longeron est toujours un proxy simplifié, et non la section réelle du châssis.

**Décision :** conserver cette plaque comme simple enveloppe de packaging et ne pas sélectionner de vis, de circlip, de gorge, de fit ou de matériau. `ROB-02` et `MOB-01` restent `BLOCKED`. Aucune FEA, validation physique, fabrication ou opération chargée n'est autorisée sur la base de cet écran.
