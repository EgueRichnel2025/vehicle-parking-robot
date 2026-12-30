# Compact V2 — mesure du maillage réel aux extrémités des galets pour sièges C93200

**Date :** 30 décembre 2026  
**Statut :** `READ_ONLY_DISCRETE_MESH_WALL_SCREEN_NOT_CAD_DESIGN_RELEASE`  
**Objet :** vérifier sur les maillages V3 des 72 galets l'épaisseur radiale qui resterait si l'alésage actuel était agrandi jusqu'au rayon correspondant à l'OD catalogue maximal d'une bague C93200 CBM008012008.

## Méthode

La scène Blender V3 est ouverte en lecture seule. Le SHA-256 est vérifié avant et après l'audit et correspond au rapport cinématique PR #29. Pour chaque galet, les sommets sont transformés dans le repère de sa racine de roue. L'axe principal PCA est calculé ; les sommets sont regroupés en stations axiales, puis les rayons intérieur et extérieur de chaque anneau sont mesurés.

Le maillage contient 72 proxies, chacun de 1 200 sommets et 1 200 polygones. L'écran identifie 25 stations axiales par galet ; chaque station comporte 48 points, répartis entre 24 points de la boucle intérieure et 24 de la boucle extérieure. L'espacement axial maximal entre stations est d'environ 1,09 mm. Pour une profondeur hypothétique de 8,12 mm à chaque extrémité, huit stations sont incluses de chaque côté, soit 144 extrémités auditées.

Le rayon de siège hypothétique est `12,076 / 2 = 6,038 mm`, basé sur l'OD maximal catalogue. Pour chaque station, l'épaisseur radiale restante est estimée par `rayon extérieur mesuré − 6,038 mm`. Il s'agit d'un écran de sommets, sans coupe booléenne ni modification du maillage.

## Résultats

- Scène source inchangée : SHA-256 identique avant et après (`d1ee8906d981695faadfc6cad96107f2a6bf160d9bb8a2bc2393d4c3b25233d2`).
- 72/72 galets étudiés ; 144/144 zones d'extrémité évaluées.
- Rayon intérieur échantillonné : environ 4,044202 à 4,044257 mm, cohérent avec le diamètre de passage déclaré de 8,08853 mm.
- Épaisseur radiale résiduelle minimale échantillonnée : **1,996076 mm**.
- Épaisseur radiale résiduelle maximale échantillonnée : **1,996110 mm**.
- Les 144 extrémités donnent une valeur inférieure à 2,000 mm dans cet écran. La plus faible valeur est proche de 1,9961 mm, au profil de bord.

La mesure confirme donc presque exactement la soustraction d'enveloppes précédente (1,996059 mm), et ne révèle pas d'extrémité plus mince dans les échantillons du maillage. Elle ne transforme toutefois pas cette valeur en épaisseur minimale continue garantie.

## Limites et décision

Le maillage reste explicitement un proxy d'étude, non dimensionné pour fabrication et sans libération structurelle. Les échantillons axiaux sont espacés d'au plus 1,09 mm et les boucles ont 24 points angulaires ; une variation de surface entre sommets peut donc échapper au contrôle. Le calcul n'exécute ni booléen de siège, ni contrôle d'intersection 3D, ni mesure de distance continue, ni vérification de l'épaulement ou de la retenue de bague.

Aucun ajustement OD/logement n'est déterminé. Un alésage de siège égal à l'OD maximal catalogue ne constitue pas une spécification d'ajustement. Aucune vérification de concentration de contraintes, rigidité, fatigue, matériau, pression de contact, poussée axiale, lubrification, température, tolérances, durée de vie ou essai n'est incluse. Les charges de conception restent provisoires et non mesurées.

**Aucune géométrie de siège, bague, dimension de fabrication ou architecture n'est sélectionnée.** `ROB-02` et `MOB-01` restent `BLOCKED` ; aucune fabrication ni rotation chargée n'est autorisée.

## Artefacts et reproduction

- Audit Blender en lecture seule : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_internal_c93200_actual_mesh_wall_v1.py`
- Résultat JSON : `simulation/results/compact_v2_mecanum_internal_c93200_actual_mesh_wall_v1.json`
- Tableau des 144 extrémités : `simulation/results/compact_v2_mecanum_internal_c93200_actual_mesh_wall_v1.csv`
- Tests : `tests/test_mecanum_internal_c93200_actual_mesh_wall_v1.py`

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_internal_c93200_actual_mesh_wall_v1.py
python3 -m pytest -q tests/test_mecanum_internal_c93200_actual_mesh_wall_v1.py
```
