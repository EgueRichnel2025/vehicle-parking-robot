# Compact V2 — lacet, inclinaison et défauts combinés de l'ajustement clé/mortaise Mecanum

**Date :** 27 décembre 2026  
**Statut :** `ACTUAL_MALE_FEMALE_ANGULAR_COMBINED_BOOLEAN_SCREEN_COMPLETED_GEOMETRY_ONLY`  
**Disposition :** seuils de sensibilité angulaire échantillonnés et interactions de défauts illustratifs identifiés. Aucun ajustement de fabrication ou niveau d'alignement autorisé n'est défini.

## 1. Objet

Le contrôle précédent a testé les translations seules de la plaque femelle dans son plan XZ. Cette étape poursuit l'analyse sur les maillages enregistrés : lacet autour de la normale locale de l'interface, inclinaison autour des deux axes du plan, puis huit combinaisons de translations et d'angles. L'objectif est d'identifier les défauts géométriques qui peuvent faire entrer le solide femelle dans le volume réel des languettes mâles.

## 2. Méthode

La scène `compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend` est rouverte sans sauvegarde. Pour chaque gabarit, le volume mâle est extrait par booléen exact dans la zone de projection de 1,00 mm (coupon utile de 0,996 mm, avec 0,002 mm d'exclusion à chaque extrémité). Chaque coupon contient neuf composantes de clé isolées, toutes rattachées à un site.

La plaque femelle sauvegardée, avec ses mortaises et ses reliefs R0,175 mm, est transformée comme un seul corps rigide. Les rotations sont appliquées autour du centre local de l'interface `(X=0, Y=plan d'interface, Z=0)` ; les translations XZ sont ensuite appliquées. Le repère et l'ordre de rotation utilisés sont :

`R = Ry(lacet) × Rx(inclinaison X) × Rz(inclinaison Z)`

L'intersection entre le coupon mâle fixe et la plaque femelle transformée est calculée avec le solveur booléen exact de Blender. Un volume positif, avec topologie fermée/manifold et attribution aux sites, est classé comme interférence volumique géométrique. Quatre gabarits locaux validés indépendamment, chacun répété quatre fois, couvrent les 16 interfaces et 144 clés.

### Grille de sensibilité

- Lacet seul : `±0,10°`, `±0,20°`, `±0,25°`, `±0,30°`, `±0,50°`.
- Inclinaison X seule : `±0,10°`, `±0,20°`, `±0,25°`, `±0,35°`, `±0,50°`.
- Inclinaison Z seule : mêmes amplitudes.
- Défauts combinés : huit cas illustratifs combinant des translations de `0,05` ou `0,10 mm` avec lacet/inclinaisons de `0,10` ou `0,20°` et des signes opposés ou concordants.

La grille représente 39 poses par gabarit et **156 booléens exacts**. Toutes les amplitudes sont des valeurs de sensibilité choisies pour cette étude, pas des tolérances de plan ni des exigences de procédé.

## 3. Résultats

| Famille de cas | Cas évalués | Cas avec interférence volumique | Dernier niveau testé sans interférence | Premier niveau testé avec interférence |
|---|---:|---:|---:|---:|
| Lacet seul | 40 | 24 | `±0,20°` | `±0,25°` |
| Inclinaison X seule | 40 | 16 | `±0,25°` | `±0,35°` |
| Inclinaison Z seule | 40 | 16 | `±0,25°` | `±0,35°` |
| Combinaisons translation + angles | 32 | 12 | Dépend du cas | Voir ci-dessous |

Les résultats sont cohérents sur les quatre gabarits :

- À `±0,25°` de lacet, les neuf sites de clé de chaque gabarit entrent en interférence ; les deux signes et les quatre gabarits sont concernés. Les volumes d'interférence augmentent encore à `0,30°` et `0,50°`.
- À `±0,35°` d'inclinaison X, deux sites par gabarit sont touchés dans la grille échantillonnée ; à `±0,50°`, trois sites. L'inclinaison Z touche deux ou trois sites à `±0,35°`, puis trois sites à `±0,50°`.
- Les cas combinés `COMBINED_01` à `COMBINED_04` restent sans intersection volumique dans les quatre gabarits.
- `COMBINED_05` et `COMBINED_06` produisent chacun deux cas positifs selon le gabarit/côté. Leurs volumes sont faibles, compris entre `0,000073` et `0,000808 mm³` ; ils sont marqués comme quasi-tangences de faible volume à raffiner numériquement, et non assimilés à une collision de marge robuste.
- `COMBINED_07` et `COMBINED_08` présentent une interférence dans les quatre gabarits, avec des volumes d'environ `0,660` à `0,773 mm³` et quatre sites touchés par gabarit.

Bilan : 4/4 cas nominaux sans interférence volumique ; 68/156 cas angulaires ou combinés avec volume d'intersection positif ; aucun cas à topologie incertaine ; aucune composante d'interférence non attribuée à un site de clé.

## 4. Lecture d'ingénierie

La géométrie nominale reste libre de chevauchement volumique pour les 144 clés dans les maillages testés. Le lacet est le premier mode angulaire limitant de cette grille : `0,25°` suffit à provoquer des collisions sur tous les sites, car les centres de clés sont répartis autour d'un rayon de 35 mm. Les inclinaisons atteignent leur premier échantillon interférent à `0,35°`, avec une sensibilité axiale distribuée sur quelques sites périphériques.

Les combinaisons confirment qu'il ne suffit pas de valider séparément chaque composante : des translations et petites rotations prises isolément peuvent passer, tandis qu'une combinaison à signes concordants peut faire apparaître un volume partagé. Les cas `COMBINED_05/06` sont à proximité du seuil volumique choisi et nécessiteraient un raffinement de maillage/solveur et une étude de contact avant une interprétation plus forte.

Ces valeurs ne sont **pas** des tolérances d'assemblage. La grille est discrète ; elle ne prouve aucune frontière continue entre deux amplitudes. Elle ne constitue ni une chaîne statistique ni une analyse des pires cas des tolérances de fabrication. Les dimensions des clés/mortaises, les positions des datums, la planéité, la perpendicularité, le gauchissement des plaques, les bavures, revêtements et déformations ne sont pas variés.

Aucune force d'insertion, pression de contact, charge de cisaillement, contrainte, fatigue, usure, matière, procédé ou essai physique n'est établi. L'absence d'intersection volumique est une condition géométrique nécessaire, pas une preuve de contact mécanique ou de résistance. `ROB-02` reste `BLOCKED` ; aucune fabrication ni opération chargée n'est autorisée.

## 5. Artefacts et reproduction

- Audit Blender : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_key_fit_angular_combined_screen_v1.py`
- Rapport JSON : `simulation/results/compact_v2_mecanum_key_fit_angular_combined_screen_v1.json`
- Écran de translation précédent : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_shear_key_fit_misalignment_boolean_screen_v1.py`
- Tests : `tests/test_mecanum_key_fit_angular_combined_screen_v1.py`

```bash
/snap/bin/blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_key_fit_angular_combined_screen_v1.py
python3 -m pytest -q tests/test_mecanum_key_fit_angular_combined_screen_v1.py
```

Le SHA-256 de la scène candidate avant et après l'audit est identique. Les autorisations de sélection de tolérance, d'approbation de fit, de libération structurelle, de fabrication et d'opération chargée restent `false`.
