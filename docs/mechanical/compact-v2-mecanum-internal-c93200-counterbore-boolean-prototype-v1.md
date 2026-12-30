# Compact V2 — prototype booléen isolé de deux sièges internes C93200

**Date :** 30 décembre 2026  
**Statut :** `ISOLATED_TWO_END_BOOLEAN_PROTOTYPE_GEOMETRY_ONLY_NOT_RELEASED`  
**Périmètre :** un seul galet proxy représentatif ; deux poches cylindriques internes sur une copie isolée. La scène V3 d'origine et ses 72 galets ne sont pas modifiés.

## Géométrie du prototype

- Objet copié : `MECANUM_ROLLER | Front | front_left | 00`.
- Source : scène V3 `compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend`, SHA-256 `d1ee8906d981695faadfc6cad96107f2a6bf160d9bb8a2bc2393d4c3b25233d2` avant et après.
- Diamètre de coupe hypothétique : **12,076 mm**, soit le diamètre extérieur maximal catalogue de la C93200 CBM008012008 ; rayon 6,038 mm.
- Profondeur : **8,12 mm** à chaque extrémité, égale à la longueur maximale catalogue considérée.
- Opération : différence booléenne Blender `EXACT`, cylindre segmenté à 384 côtés. Deux outils temporaires sont supprimés après coupe.
- Le ligament axial central restant est d'environ **9,753 mm**.

Le diamètre de coupe n'est pas un ajustement de montage. Il est pris égal à la borne catalogue maximale de la bague afin de tester la faisabilité géométrique d'une poche ; aucun jeu, serrage ou tolérancement n'est choisi.

## Convergence de la discrétisation de l'outil

| Segments du cylindre | Volume retiré (mm³) | Faces finales | Arêtes non-manifold | Composantes |
|---:|---:|---:|---:|---:|
| 384 | 1 034,970423 | 1 639 | 0 | 1 |
| 512 | 1 035,006724 | 1 893 | 0 | 1 |
| 768 | 1 035,032665 | 2 404 | 0 | 1 |

L'écart du volume retiré entre 384 et 768 segments est d'environ **0,006 %**. Le candidat sauvegardé utilise 384 segments afin de conserver un maillage plus léger ; la sensibilité de discrétisation reste documentée.

## Contrôles du candidat sauvegardé

- Maillage de départ : 1 200 sommets, 2 400 arêtes, 1 200 faces, zéro arête non-manifold, une composante ; volume ≈ 4 766,294 mm³.
- Après les deux coupes : 2 447 sommets, 4 086 arêtes, 1 639 faces, **zéro arête non-manifold**, une composante ; volume ≈ 3 731,323 mm³.
- Volume retiré : ≈ **1 034,970 mm³**.
- Épaulement annulaire interne détecté de chaque côté : 2 faces par côté ; rayon échantillonné de 4,044 à 6,038 mm ; aire agrégée ≈ 63,73 mm² par épaulement.
- Le fichier Blender autonome a été réouvert après sauvegarde et ses deux maillages ont été contrôlés à nouveau. Le candidat est visible ; le proxy d'origine est conservé dans la collection `00_SOURCE_REFERENCE_HIDDEN`, masqué par défaut.
- Unités du fichier autonome : métrique, millimètres.

## Ce que cette étape prouve — et ne prouve pas

Elle prouve qu'une copie de ce maillage représentatif peut recevoir deux poches cylindriques à ces dimensions, avec des épaulements, et que le résultat sauvegardé est un maillage fermé d'une seule composante selon les contrôles de topologie Blender utilisés.

Elle ne constitue pas une vérification par noyau CAO tiers ni une preuve de surface continue. Le maillage de départ est un proxy d'étude. Le diamètre du siège, la profondeur et la forme cylindrique sont hypothétiques. Il manque encore l'ajustement réel bague/logement, la tolérance de concentricité, la tenue de bague, les butées axiales, la reprise de poussée, le matériau et ses admissibles, la lubrification, les charges et vitesses mesurées, la fatigue, le contact et la vérification structurelle/FEA. La paroi résiduelle d'environ 1,996 mm reste une mesure géométrique d'écran, pas une épaisseur qualifiée.

**Aucun roulement ni bague n'est sélectionné. Aucun siège de fabrication, procédé, mouvement chargé ou validation mécanique n'est approuvé.** `ROB-02` et `MOB-01` restent `BLOCKED`.

## Artefacts et reproduction

- Constructeur et audit : `simulation/experiments/mechanical-design/build_compact_v2_mecanum_internal_c93200_counterbore_boolean_prototype_v1.py`
- Prototype Blender autonome : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_internal_c93200_counterbore_boolean_prototype_v1.blend`
- Rapport : `simulation/results/compact_v2_mecanum_internal_c93200_counterbore_boolean_prototype_v1.json`
- Tests : `tests/test_mecanum_internal_c93200_counterbore_boolean_prototype_v1.py`

```bash
blender -b cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_internal_c93200_counterbore_boolean_prototype_v1.py
python3 -m pytest -q tests/test_mecanum_internal_c93200_counterbore_boolean_prototype_v1.py
```
