<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — audit de préparation de l'interface de lacet

**Statut :** `KINEMATIC_ROOT_OVERLAP_CONFIRMED_ROTARY_INTERFACE_MISSING`  
**Date :** 25 décembre 2026.  
**Scène source :** `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_pivot_elevator_guide_study_v1.blend`  
**Portée :** référence géométrique du raccord entre les huit chapes mobiles d'élévateur et les huit poutres de bras animées.

## Pourquoi cette vérification

L'étude précédente a ajouté huit chapes mobiles guidées, mais a explicitement laissé le palier d'orientation et le chemin de charge entre chape et poutre à définir. Avant d'ajouter une cartouche de roulement dans la CAO, il faut distinguer le chevauchement de raccordement utilisé par l'animation d'un véritable joint rotatif.

## Méthode

Le script rouvre la scène Blender enregistrée et vérifie son empreinte SHA-256 par rapport au rapport du générateur d'élévateur. Pour chaque bras des deux robots, il identifie la poutre `RAISED_PATH_beam` et la chape `PIVOT_LIFT_MONOLITHIC_CARRIAGE_YOKE`. Il calcule le volume d'intersection par booléen `INTERSECT` Exact, en appliquant le déterminant de transformation du maillage pour convertir correctement le volume dans les unités mm³.

Neuf images-clés sont échantillonnées : `1, 11, 51, 96, 111, 126, 166, 176, 181`, soit 72 paires poutre/chape.

## Résultats

| Pose | Largeur × hauteur nominales de poutre | Paires avec intersection positive | Intersection moyenne par paire |
|---|---:|---:|---:|
| Repliée, image 1 | 42 × 10 mm | 8/8 | 924,002 mm³ |
| Levée avant lacet, image 11 | 42 × 10 mm | 8/8 | 923,999 mm³ |
| Lacet engagé, image 51 | 54 × 16 mm | 8/8 | 1 638,003 mm³ |
| Extension, image 96 | 54 × 16 mm | 8/8 | 1 638,003 mm³ |
| Contact du patin, image 111 | 54 × 16 mm | 8/8 | 1 638,003 mm³ |
| Retour de lacet, image 176 | 42 × 10 mm | 8/8 | 923,999 mm³ |

Le chevauchement moyen augmente d'environ 1,77 fois entre les images 11 et 51. Il augmente parce que le générateur de trajectoire fait varier la section de la poutre de 42 × 10 à 54 × 16 mm pendant le lacet. Cette morphologie est une enveloppe animée de conditionnement, pas une poutre physique de section constante.

## Interprétation mécanique

Le volume commun est un raccord cinématique volontaire des proxies actuels. Il ne doit pas être interprété comme un contact de roulement, une liaison boulonnée, un ajustement, une retenue axiale ou une reprise d'effort approuvée. L'âme de 14 × 22 mm qui traverse la lumière de 16 × 24 mm du longeron est un datum de translation ; elle ne constitue pas une fusée pivotante avec deux appuis radiaux espacés.

La prochaine étude devra donc remplacer explicitement l'âme pleine et le chevauchement poutre/chape par des fonctions séparées : support fixe lié à la chape mobile, arbre de lacet solidaire du bras, deux appuis radiaux distincts, retenue axiale, et interface de pied de poutre définie. Elle devra également vérifier que le logement ne heurte pas la vis de translation décalée de 18 mm, les tiges de guidage, les rails, l'entraînement Mecanum et les enveloppes de sous-caisse.

La section de poutre variable de l'animation reste une limite : aucun pied de poutre définitif ne peut être considéré compatible tant que sa section et son orientation physiques ne sont pas fixées.

## Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_yaw_interface_readiness_v1.py
python3 -m pytest -q tests/test_compact_v2_yaw_interface_readiness_audit.py
```

Rapport : `cad/reports/robot/compact_v2_yaw_interface_readiness_audit_v1.json`.  
Données détaillées : `simulation/results/compact_v2_yaw_interface_readiness_audit_v1/yoke_beam_overlap_keyframes_v1.csv`.

## Autorisations

Aucun roulement, arbre, verrouillage axial, entraînement de lacet, fixation de poutre, matériau ou charge n'est sélectionné. Aucune approbation structurelle ou FEA n'est donnée. Le mouvement en charge, le levage de véhicule et la fabrication restent non autorisés.


## Suivi des études de lacet

Les études ultérieures ont ajouté une cartouche de palier à deux rangées, puis un concept distinct de butées positives sur les huit modules. Deux variantes CAO des doigts de butée (6 × 3 mm et 8 × 4 mm) ont ensuite passé leurs vérifications géométriques indépendantes ; leur comparaison statique reste illustrative et aucune section n'est sélectionnée. Ces géométries restent des études de conditionnement : la plage de lacet 0–90° est héritée de l’animation, pas validée comme exigence ou limite opérationnelle. Voir `compact-v2-mecanum-yaw-bearing-cartridge-study-v1.md`, `compact-v2-mecanum-yaw-positive-stops-study-v1.md` et `compact-v2-mecanum-yaw-stop-cad-variants-v1.md`.
