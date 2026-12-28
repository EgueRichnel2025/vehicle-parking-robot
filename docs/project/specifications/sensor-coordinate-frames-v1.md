# Convention de repères des capteurs et plateformes — v1

**Date :** 28 décembre 2026  
**Statut :** `SOFTWARE_CONVENTION_DEFINED_SCENE_MAPPING_PENDING`  
**Portée :** convention logicielle plane destinée aux simulations de perception et de mobilité. Elle ne fige ni les dimensions mécaniques, ni la pose réelle des capteurs, ni une architecture matérielle.

## 1. Convention générale

Le modèle utilise des repères cartésiens directs, exprimés en mètres et radians :

- `map` : repère monde local, fixe pendant une simulation ; `+X` vers l'avant de la scène, `+Y` vers la gauche de la scène, `+Z` vers le haut.
- `base_link` : repère du centre de référence d'une plateforme ; `+X` vers l'avant de la plateforme, `+Y` vers sa gauche, `+Z` vers le haut.
- `front_base_link` et `rear_base_link` : repères propres aux deux plateformes. Ils ne doivent pas être confondus avec le repère du véhicule transporté.
- `<sensor>_link` : repère local d'un capteur ; son axe optique/mesure principal est `+X`, son axe latéral `+Y`, et sa normale positive `+Z`.

Les angles positifs sont antihoraires autour de `+Z`. Les poses planes sont `(x_m, y_m, yaw_rad)`. Les vitesses angulaires sont en rad/s. Les identifiants de repère sont des chaînes non vides et stables.

## 2. Composition des poses planes

La pose d'un capteur embarqué est définie relativement à la plateforme par `(x_mount, y_mount, yaw_mount)`. Pour une pose monde de plateforme `(x_b, y_b, yaw_b)` :

`x_sensor = x_b + cos(yaw_b) * x_mount - sin(yaw_b) * y_mount`

`y_sensor = y_b + sin(yaw_b) * x_mount + cos(yaw_b) * y_mount`

`yaw_sensor = wrap(yaw_b + yaw_mount)`

Un angle de rayon LiDAR est relatif à `<sensor>_link`; l'angle monde du rayon est `yaw_sensor + angle_ray`. Les distances de mesure sont indépendantes de l'orientation et exprimées en mètres.

## 3. Identifiants de référence

Les identifiants recommandés pour les simulations sont `map`, `front_base_link`, `rear_base_link`, puis des identifiants capteur explicites tels que `front_lidar_link`, `rear_lidar_link`, `front_underbody_proximity_link` et `rear_underbody_proximity_link`. Ces noms sont des conventions de code, pas des références matérielles.

## 4. Limites et intégration restante

- Les scènes MuJoCo existantes disposent de poses/caméras virtuelles ; leur correspondance exhaustive avec ces identifiants n'est pas encore établie.
- Les translations et orientations réelles de montage des capteurs restent à définir depuis la CAO et les composants choisis.
- Les hauteurs, champs de vision, portées, fréquences, résolutions, erreurs, protections et interfaces électriques ne sont pas spécifiés par cette convention.
- Aucun LiDAR, capteur de proximité ou caméra réel n'est sélectionné. Les simulateurs logiciels ne constituent pas une validation de perception en environnement réel.

**Décision :** adopter cette convention pour les nouveaux modules logiciels de perception plane. `PER-01` reste `PARTIAL` jusqu'au mappage de tous les repères de scène et de plateforme ; `PER-03` reste à implémenter et à valider en simulation.
