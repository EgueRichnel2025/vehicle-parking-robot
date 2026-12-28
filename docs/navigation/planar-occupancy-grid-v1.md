# Carte d'occupation plane issue du LiDAR — v1

**Date :** 28 décembre 2026  
**Statut :** `PLANAR_LOG_ODDS_GRID_IMPLEMENTED_SYNTHETIC_INPUT_ONLY`  
**Tâche :** `PER-06` (partielle)

## 1. Modèle

`PlanarOccupancyGrid` convertit les retours `PlanarLidarScan` en grille fixe alignée sur le repère monde `map`. La résolution, les dimensions en cellules et l'origine monde sont configurables. La grille démarre inconnue ; les retours clairs ajoutent une mise à jour libre le long du rayon, et un hit ajoute une mise à jour occupée dans la cellule d'extrémité.

Chaque cellule utilise une représentation log-odds additive bornée. La probabilité est obtenue par fonction logistique. Les seuils définissent les états `UNKNOWN`, `FREE`, `OCCUPIED` ou `UNCERTAIN`. Une observation isolée peut rester `UNCERTAIN` ; plusieurs observations concordantes font évoluer la probabilité jusqu'aux seuils. Les rayons perdus n'affectent aucune cellule.

## 2. Géométrie d'intégration

Le point d'origine du scan est `sensor_pose_world`. Chaque extrémité est obtenue depuis la portée et l'angle relatif du faisceau, transformé par le lacet du capteur. Un tracé de grille de type Bresenham parcourt les cellules entre origine et extrémité. Les extrémités au-delà de la carte sont coupées au rectangle de la grille et marquent uniquement le passage libre ; aucune cellule occupée n'est inventée hors carte.

La grille exige que l'origine du capteur soit à l'intérieur de ses limites. Les mesures perdues sont ignorées ; une mesure non perdue sans portée ou avec portée invalide est rejetée.

## 3. Paramètres par défaut

| Paramètre | Valeur |
|---|---:|
| Résolution | 0,10 m/cellule |
| Dimensions | 240 × 240 cellules |
| Origine monde | (−12 m, −12 m) |
| Mise à jour hit | +0,85 log-odds |
| Mise à jour miss | −0,40 log-odds |
| Bornes log-odds | [−5, +5] |
| Seuil libre | probabilité ≤ 0,35 |
| Seuil occupé | probabilité ≥ 0,65 |

Les valeurs sont des paramètres logiciels génériques, pas une calibration ou un réglage de sûreté.

## 4. Tests

```bash
python3 -m pytest -q tests/test_occupancy_grid.py
```

La suite couvre cellule inconnue, conversions monde/cellule, hits, rayons libres, répétition de mesures, pertes, rayons tournés, extrémités hors carte, validation d'entrées, clamps et export de probabilités.

## 5. Intégration sur la scène synthétique

Le script `simulation/experiments/navigation/build_synthetic_occupancy_map_v1.py` reconstruit les deux scans du scénario de portée, puis les intègre dans une grille de 240 × 240 cellules à 0,10 m. Il exporte un JSON compact de synthèse et un CSV creux contenant toutes les cellules connues : `simulation/results/synthetic_parking_occupancy_map_v1.json` et `.csv`.

Résultat déterministe de la scène proxy : 2 597 cellules observées, dont 1 408 libres, 147 occupées et 1 042 incertaines ; 55 003 restent inconnues. Les deux LiDAR apportent respectivement 120 et 119 rayons intégrés. Cette distribution dépend de la géométrie synthétique, de la résolution, des seuils et des graines ; elle n'est pas une mesure de couverture d'un parking réel.

Reproduction :

```bash
python3 simulation/experiments/navigation/build_synthetic_occupancy_map_v1.py
python3 -m pytest -q tests/test_occupancy_grid.py tests/test_synthetic_occupancy_map_v1.py
```

## 6. Limites

- La carte est 2D, statique et non probabilistiquement calibrée ; log-odds et seuils sont illustratifs.
- Le tracé Bresenham est une discrétisation de rayon, pas une modélisation de faisceau de largeur finie.
- Pas de fusion multi-capteurs, boucle de fermeture, localisation simultanée, suppression d'objets dynamiques, inflation de sécurité ni planification de trajectoire.
- Les scans d'entrée restent synthétiques et les obstacles sont des primitives proxy ; les repères et poses de capteurs des scènes CAO/MuJoCo ne sont pas encore raccordés.
- Cette grille ne doit pas commander un déplacement ni être interprétée comme une carte validée d'un parking réel.

**Décision :** le noyau de mise à jour de grille est disponible pour intégration logicielle. `PER-06` reste `PARTIAL` jusqu'à l'import de géométrie/scans depuis les scènes du projet et aux vérifications de couverture. `NAV-01` reste bloqué par `PER-07` et `MOB-01`.
