# Compact V2 — rainures de clavette et retenue axiale compacte du moyeu Mecanum

**Date :** 28 décembre 2026  
**Statut :** `NONDESTRUCTIVE_KEY_AND_AXIAL_RETENTION_GEOMETRY_CANDIDATE_BUILT`  
**Décision :** une variante Blender indépendante complète la géométrie d'étude précédente : rainure de clavette dans le manchon, siège correspondant dans l'arbre, clavette représentée et retenue axiale par capuchon à pilote et vis centrale M6. Les huit coins sont traités. Rien n'est sélectionné ni libéré.

## 1. Non-destructivité et géométrie de référence

La scène principale `compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend` est ouverte en lecture. Les nouvelles pièces sont construites dans la collection `KEYED_HUB_AXIAL_RETENTION_VARIANT_V2_NONDESTRUCTIVE` d'une copie de scène indépendante :

`cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_keyed_hub_axial_retention_variant_v2.blend`

Le shaft de référence est un proxy Ø22 mm. Son extrémité n'atteint pas le plan de base du monobloc de **0,3709 mm** environ. La variante prolonge uniquement la copie de cet arbre jusqu'au plan de référence du moyeu. Cette extension n'est pas une modification de l'arbre OEM : le véritable arbre de sortie et ses épaulements restent à identifier.

## 2. Clavette et rainures réellement modélisées

Pour chacun des huit coins, la variante contient :

| Élément | Géométrie nominale représentée |
|---|---:|
| Clavette parallèle | 6 × 6 × 14 mm |
| Rainure dans l'arbre | largeur 6,10 mm ; profondeur 3,50 mm ; longueur 14 mm |
| Rainure dans le moyeu | largeur 6,10 mm ; profondeur 2,80 mm ; longueur 14 mm |
| Position de la clavette | fond relevé de 0,02 mm par rapport au fond du siège d'arbre |
| Longueur axiale commune | 14 mm |

Le jeu latéral nominal entre clavette de 6 mm et rainures de 6,10 mm est de 0,05 mm par flanc lorsque les pièces sont centrées. La géométrie est représentée réellement par des opérations booléennes dans les copies de l'arbre et du manchon ; la clavette est un troisième solide distinct.

Ces dimensions sont une enveloppe d'étude cohérente avec la ligne de clavette 6 × 6 identifiée dans l'étude d'accouplement précédente. Les classes de tolérance, rayons de fond, ajustements, matière, traitement et capacité en cisaillement/matage ne sont pas définis.

## 3. Retenue axiale étudiée

La bague extérieure DIN 471 précédemment examinée ne rentrait pas dans le paquet axial disponible. Une architecture différente est donc matérialisée : un capuchon annulaire à pilote, maintenu par une vis axiale dans l'extrémité de l'arbre.

| Élément | Enveloppe nominale |
|---|---:|
| Pilote du capuchon | Ø21,8 × 2,0 mm |
| Alésage traversant du capuchon | Ø6,5 mm |
| Bride de retenue | Ø26 × 2,0 mm |
| Vis centrale | M6 × 1, tête Ø10 × 4 mm |
| Engagement fileté cible | 10,0 mm |
| Perçage de taraudage représenté | Ø5,0 × 10,2 mm |
| Dépassement axial extérieur total | 6,0 mm au-delà de la face extérieure du monobloc |

Le pilote Ø21,8 entre dans l'alésage de moyeu Ø22,2 avec un jeu diamétral nominal de 0,4 mm. Le capuchon recouvre l'extrémité du moyeu ; la vis traverse son passage Ø6,5 puis rejoint l'enveloppe de taraudage axial de l'arbre. Une empreinte hexagonale est ménagée dans la tête de vis pour visualiser l'accès à l'outil.

Le capuchon ne porte sur la face du monobloc que sur la partie annulaire comprise entre les rayons 11,1 et 13,0 mm. La surface projetée correspondante est d'environ **143,6 mm²**. Ce chiffre est une surface géométrique, pas une pression admissible. La précharge de vis, le matage de la face, l'arrachement du taraudage, le desserrage, la fatigue et les efforts axiaux de service restent inconnus.

## 4. Vérifications CAO

Écrans exécutés sur chacun des huit coins avec Blender 5.2.6 et booléens Exact :

| Vérification | Résultat |
|---|---:|
| Coins candidats | 8/8 |
| Moyeu, monobloc, arbre, clavette, capuchon et vis fermés/manifold | 48/48 solides |
| Arêtes non-manifold | 0 |
| Intersections positives classées au-dessus de 1e-5 mm³ | 0 sur 64 interfaces contrôlées |
| Plus grand volume résiduel calculé | 5,04e-7 mm³ |
| Extension de l'arbre proxy | 0,3709 mm environ par coin |

Interfaces testées : clavette/arbre, clavette/moyeu, moyeu/arbre, capuchon/moyeu, capuchon/arbre, vis/capuchon, vis/arbre et moyeu/monobloc. Le maximum résiduel est inférieur au seuil numérique de classification de 1e-5 mm³ ; il est conservé dans le JSON plutôt que supprimé.

Les contrôles confirment une cohérence de maillage et l'absence d'interférence volumique significative dans les enveloppes nominales. Ils ne prouvent pas les contacts sous précharge, les ajustements réels, la tenue structurelle ou le dégagement avec la caisse du véhicule.

## 5. Limites et décisions encore nécessaires

1. Vérifier que le moteur/réducteur réel possède un arbre de sortie Ø22 mm et autorise une extension, une rainure et un taraudage axial ; ce n'est pas établi.
2. Fixer les classes de tolérances de l'arbre, du moyeu, de la clavette, des mortaises et du pilote.
3. Choisir les matériaux et vérifier cisaillement/matage de la clavette, concentrations aux rainures, flexion du moyeu et transmission séquentielle du couple par les six ergots.
4. Vérifier l'engagement réel de filetage M6, la précharge, la résistance au dévissage et la capacité de la bride de retenue.
5. Mesurer le dégagement axial disponible autour du capuchon, qui dépasse de 6 mm au-delà de la face du monobloc.
6. Réaliser FEA de contact et essais de torsion/traction axiale après fixation des charges, matériaux et tolérances.

**ROB-02 reste `BLOCKED`.** La variante est une étude de géométrie, sans validation mécanique, choix du motoréducteur, fabrication, fonctionnement chargé ou autorisation de mise en service.

## 6. Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_keyed_hub_axial_retention_variant_v2.py
python3 -m pytest -q tests/test_mecanum_keyed_hub_axial_retention_variant_v2.py
```

Artefacts :
- Générateur : `simulation/experiments/mechanical-design/build_compact_v2_mecanum_keyed_hub_axial_retention_variant_v2.py`
- Scène : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_keyed_hub_axial_retention_variant_v2.blend`
- Résultats : `simulation/results/compact_v2_mecanum_keyed_hub_axial_retention_variant_v2.json`
- Tests : `tests/test_mecanum_keyed_hub_axial_retention_variant_v2.py`
