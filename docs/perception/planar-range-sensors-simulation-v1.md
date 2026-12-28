# Simulation plane LiDAR et capteurs de proximité — v1

**Date :** 28 décembre 2026  
**Statut :** `GEOMETRY_LEVEL_SIMULATION_IMPLEMENTED_SCENE_AND_HARDWARE_VALIDATION_PENDING`  
**Tâche :** `PER-03` (partielle)

## 1. Périmètre

Deux modèles géométriques déterministes sont disponibles dans `src/perception/` :

- `PlanarLidarSimulator` : faisceau 2D multi-rayons, champ angulaire configurable, portées minimale/maximale, bruit gaussien, pertes de mesure et identification de l'obstacle intersecté ;
- `PlanarProximitySensor` : éventail de rayons de courte portée, recherche du retour le plus proche et comparaison à un seuil de détection.

Les obstacles de référence sont des cercles et segments dans le plan monde. Les rayons sont testés analytiquement contre ces primitives. Le résultat LiDAR expose les mesures par faisceau, les compteurs de hits/pertes et les points 2D dans le repère capteur ou le repère monde.

## 2. Convention de repères

Les capteurs utilisent `docs/project/specifications/sensor-coordinate-frames-v1.md` : axes `+X` avant, `+Y` gauche, `+Z` haut ; angles positifs antihoraires ; distances en mètres et angles en radians. `PlanarSensorMount` exprime la pose du capteur relativement à la plateforme. La pose monde du capteur est la composition SE(2) de la pose de la plateforme et du montage.

## 3. Contrat logiciel LiDAR

`PlanarLidarConfig` définit `min_range_m`, `max_range_m`, `field_of_view_rad`, `ray_count`, `range_noise_std_m`, `dropout_probability` et `seed`. Un champ de 360° ne duplique pas le rayon de fermeture. Un retour clair est représenté par `hit=false` et une distance `max_range_m`; une perte est distincte (`dropped=true`, `range_m=None`). Les points de nuage n'incluent que les retours confirmés comme hits.

## 4. Contrat logiciel proximité

`ProximitySensorConfig` définit la plage utile, le seuil `detection_range_m`, le demi-champ angulaire et le nombre de rayons. Une lecture valide peut ne détecter aucun obstacle ; une panne est représentée séparément par `valid=false` et `dropped=true`. La détection compare la distance mesurée au seuil configuré. Le balayage est un éventail discret : ce n'est pas un cône continu.

## 5. Scénario reproductible

Le script `simulation/experiments/perception/simulate_parking_planar_range_sensors_v1.py` construit une scène synthétique avec quatre murs, une enveloppe rectangulaire de véhicule stationné, une colonne circulaire et deux butées représentées par des segments. Il simule des LiDAR avant/arrière (121 faisceaux chacun) et deux capteurs de proximité sous caisse. Il exporte :

- `simulation/results/planar_range_sensors_synthetic_parking_v1.json` : configuration, obstacles, poses, synthèses et points de nuage dans le repère monde ;
- `simulation/results/planar_range_sensors_synthetic_parking_v1.csv` : une ligne par faisceau, y compris les faisceaux clairs et perdus.

Toutes les dimensions et primitives du scénario sont des données de démonstration inventées pour le test logiciel. Elles ne proviennent ni d'une CAO validée, ni d'un relevé réel du parking ou du véhicule.

## 6. Résultats du scénario synthétique

Exécution du 28 décembre 2026 avec les graines documentées dans le JSON :

| Capteur | Mesures | Hits | Pertes | Mesure proximité |
|---|---:|---:|---:|---:|
| LiDAR avant | 121 faisceaux | 120 | 1 | — |
| LiDAR arrière | 121 faisceaux | 119 | 2 | — |
| Proximité avant sous caisse | 7 rayons géométriques | — | 0 | 0,558217 m, butée avant détectée |
| Proximité arrière sous caisse | 7 rayons géométriques | — | 0 | 0,564545 m, butée arrière détectée |

La scène compte 11 primitives (cercles/segments). Les portées LiDAR sont de 8 m, le champ de vision est de 270° et l'écart-type de bruit est de 8 mm. Les deux capteurs de proximité ont un seuil de 0,65 m. Ces chiffres valident la génération et la reproductibilité du scénario, pas la précision d'un capteur réel.

## 7. Tests et reproduction

```bash
python3 simulation/experiments/perception/simulate_parking_planar_range_sensors_v1.py
python3 -m pytest -q tests/test_planar_lidar.py tests/test_planar_proximity.py tests/test_planar_range_sensor_scenario_v1.py
```

Les tests couvrent intersections cercle/segment, plus proche obstacle, tangence, transformations de poses, champs de vision, plages, bruit, pertes, reproductibilité, points de nuage et exports JSON/CSV.

## 8. Limites et décisions

- Le modèle est plan et géométrique : pas de hauteur, occultation 3D, diffraction, intensité, matériaux, réflectivité, surfaces inclinées, multipath, retour multi-écho ou dynamique de balayage.
- Le bruit est un bruit gaussien scalaire simple ; les pertes sont indépendantes par faisceau/lecture. Il ne s'agit pas d'un profil fabricant ou d'une calibration.
- Les capteurs de proximité sont simulés comme un nombre fini de rayons, sans modèle acoustique ou optique.
- Les obstacles ne sont pas encore extraits des scènes MuJoCo/CAO et les poses de montage ne sont pas confirmées dans les scènes du projet.
- Aucun produit matériel, fréquence, résolution, portée constructeur ou taux de détection n'est retenu ; aucune validation sur données ou capteurs réels.

**Décision :** le contrat logiciel et la démonstration synthétique sont disponibles. `PER-03` passe à `PARTIAL`, pas `DONE`. `PER-01` reste `PARTIAL` jusqu'au raccordement complet des repères aux scènes/CAO. `PER-05` ne doit pas être considéré comme une détection d'objet visuelle entraînée. `ROB-02` et les tâches de mobilité restent inchangées.
