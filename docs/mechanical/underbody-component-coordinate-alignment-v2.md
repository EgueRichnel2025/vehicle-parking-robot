# Soubassement — alignement de repère et scène de revue v2

**État :** scène géométrique cohérente en repère projet ; `VEH-02` reste `PARTIAL`.

## Objectif

Replacer les 25 enveloppes de composants du rapport de soubassement v1 autour de la carrosserie détaillée déjà alignée sur les repères de travail, sans recalibrer les sections, routes ni hauteurs hypothétiques. La scène rend visible la relation entre la voiture et les composants dans une convention unique :

- `+X` vers l'avant du véhicule ;
- `+Y` vers la gauche du véhicule ;
- `+Z` vers le haut ;
- mètres pour les coordonnées de scène ; composants historiques saisis en millimètres puis convertis uniformément par `0,001`.

## Entrées read-only

- Véhicule : `cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb`.
- Audit géométrique véhicule : `cad/reports/vehicle/vehicle_reference_geometry_coordinate_aligned_v2.json`.
- Modèles/hypothèses de composants : `cad/reports/robot/underbody_component_collision_report_v1_1.json`.

SHA-256 de ces trois entrées vérifiés avant/après ; les fichiers source n'ont pas été modifiés.

## Résultat géométrique

Le modèle véhicule importé comprend 79 acteurs maillés, 19 314 points et 23 824 cellules ; après conversion glTF `+Y-up` vers le repère projet `+Z-up`, l'enveloppe mesure :

- longueur : 4,676140 m ;
- largeur hors tout : 2,050000 m ;
- hauteur : 1,414780 m.

Les 25 enveloppes de composants gardent exactement les coordonnées/sections du rapport v1. Leur AABB agrégée est :

| Axe | Minimum | Maximum |
|---|---:|---:|
| X longitudinal | −2,130 m | +2,250 m |
| Y latéral | −0,784 m | +0,784 m |
| Z vertical | +0,146 m | +0,355 m |

Les 25 enveloppes AABB se trouvent à l'intérieur de l'enveloppe visuelle longitudinale et latérale du véhicule. C'est un contrôle de cohérence de repère et de bookkeeping, pas une preuve que ces pièces sont réellement installées dans ces positions.

## Garde au sol — distinction entre valeur publiée et estimation de composants

- Garde au sol minimale globale publiée dans le dossier : 139,7 mm.
- Point bas des enveloppes de composants supposées : 146 mm au-dessus du plan de sol du modèle.
- Hauteur robot replié dans le dossier : 110 mm.
- Différence globale `139,7 − 110` : 29,7 mm.
- Différence modèle `146 − 110` : 36 mm.

Les deux différences sont arithmétiques. La cote constructeur est globale, pas la mesure locale de chaque composant. Le point bas des composants est une hypothèse du modèle, non une mesure. Aucun de ces écarts ne prouve une garde d'insertion réelle ou dynamique.

## Export géométrique réversible

Le livrable combiné est `cad/exports/vehicle/vehicle_underbody_components_aligned_v2.vtp` (VTK PolyData). Il contient 104 noms d'objets uniques : 79 acteurs de véhicule et 25 composants. Pour chaque cellule, il conserve les attributs :

- `rgba` : quatre composantes couleur/opacité ;
- `object_id` : identifiant entier ;
- `object_name` : nom stable de l'objet.

Le fichier est réimporté par `vtkXMLPolyDataReader` après écriture : 24 602 points, 30 586 cellules, enveloppe restituée 4,676140 × 2,050000 × 1,414780 m à moins de 2 mm de l'enveloppe importée. Les 104 noms et tableaux d'attributs sont présents après round-trip.

## Rendus et reproductibilité

- Générateur : `cad/vehicle/audits/build_underbody_coordinate_aligned_v2.py`.
- Rapport : `cad/reports/robot/underbody_component_coordinate_alignment_v2.json`.
- Rendus : `assets/renders/vehicle_underbody_components_aligned_v2/` (isométrique, dessus, côté ; 1600×1080 px).
- Tests : `tests/test_underbody_coordinate_aligned_v2.py` (2 tests).

Commande :

```bash
MUJOCO_GL=egl python cad/vehicle/audits/build_underbody_coordinate_aligned_v2.py
MUJOCO_GL=egl python -m pytest -q tests/test_underbody_coordinate_aligned_v2.py
```

Le rapport valide 22/22 contrôles, dont hashes source, axes, dimensions véhicule, limites AABB, seuils de hauteur hypothétiques, round-trip VTP, conservation des attributs RGBA et des identités.

## Limites et décision

- Les 25 positions, sections, rayons, routes d'échappement et hauteurs restent celles du modèle v1. Le script ne les calibre pas à partir de photos ou de plans OEM.
- Le statut documentaire de fitment demeure mixte : plusieurs familles sont répertoriées pour la variante, mais cela ne confirme ni les sections ni les positions géométriques ; restrictions d'usine et variantes d'émissions restent non résolues pour plusieurs composants.
- Le véhicule utilisé est un proxy visuel coordonné ; ce n'est pas une CAO OEM validée.
- La containment AABB ne détecte pas les collisions locales, les interférences entre composants, les déplacements de suspension ni le comportement sous charge.
- Aucun corridor d'insertion, trajectoire robot, contact, essai au sol, étude FEA, métrologie ou validation physique n'est réalisé.
- `VEH-04` reste `BLOCKED` et `ROB-02` reste `BLOCKED` ; cette scène ne prouve pas que le robot peut entrer sous le véhicule.

**Décision :** `VEH-02` progresse pour l'organisation, l'alignement des repères et la visualisation des enveloppes du soubassement ; elle reste `PARTIAL` en attente de cotes géométriques autorisées et d'une validation mécanique.
