# Annotations pseudo-sémantiques depuis la géométrie MuJoCo — v1

**Date :** 28 décembre 2026  
**Statut :** `GEOMETRY_RULE_LABELS_AVAILABLE_NOT_VISION_GROUND_TRUTH`  
**Tâche :** `PER-05` (partielle)

## 1. Objectif

Les rendus des caméras embarquées disposent maintenant de masques d'identifiants géométriques MuJoCo. Ce livrable convertit ces IDs en classes grossières à l'aide du nom exact/préfixe de chaque géométrie MJCF. Il s'agit d'annotations pseudo-sémantiques obtenues depuis la scène connue, pas d'une détection faite à partir des pixels.

La fonction `semantic_class_for_geom_name()` dans `simulation/experiments/perception/capture_parking_robot_rgb_depth_segmentation_v1.py` fournit une table de règles déterministe. La correspondance est conservée dans `camera_dataset_manifest_v1.json`.

## 2. Classes

| ID | Classe | Règle de nommage principale |
|---:|---|---|
| 0 | `background_or_no_geometry` | Pixels de fond (ID géométrie −1) |
| 1 | `ground_surface` | `parking_asphalt`, `pickup_zone_pad`, trottoirs, joints d'asphalte, passages piétons et pointillés de voie |
| 2 | `vehicle` | Géométries préfixées `main_vehicle_`, `north_parked_`, `south_parked_` |
| 3 | `robot_platform` | Géométries préfixées `robot_` |
| 4 | `pedestrian_or_driver` | Géométries `pedestrian_` et `driver_` |
| 5 | `parking_markings_and_fixture` | Butées de roue, bordures, lignes de place, bordures de zone de prise, limites de zone de travail, flèches et tirets de dégagement |
| 6 | `static_environment_obstacle` | Arbres, mâts/lampes, bornes, jardinières et panneaux d'orientation |
| 7 | `unknown_geometry` | Tout nom non couvert par les règles |
| 8 | `visualization_overlay_ignore` | Chemins planifiés et repères/cadres de cible de visualisation |

Le masque `semantic_class_id` est ajouté dans chaque fichier NPZ et exporté en aperçu PNG 8 bits. Les pixels de fond sont l'ID 0. Les repères de visualisation ne sont pas des obstacles physiques ; leur classe 8 permet de les exclure explicitement.

## 3. Statistiques sur les six vues

Sur les six images 320 × 240 capturées à partir de deux caméras et trois snapshots, les comptes cumulés de pixels sont :

| Classe | Pixels cumulés |
|---|---:|
| Fond | 169 828 |
| Surface au sol | 87 003 |
| Véhicules | 181 516 |
| Plateformes robot | 6 480 |
| Piétons/conducteur | 1 781 |
| Marquages/équipements parking | 12 604 |
| Obstacles environnement fixes | 363 |
| Overlays à ignorer | 1 225 |

Chaque image contient 76 800 pixels. Les nombres ci-dessus sont des comptes de rasterisation et ne constituent pas une fréquence réelle d'objets ou un jeu de données équilibré.

## 4. Fichiers

Pour chaque capture `<side>_<snapshot>` :

- `<sample>_geom_ids.png` : identifiants géométriques encodés ;
- `<sample>_semantic_classes.png` : ID de classe pseudo-sémantique ;
- `<sample>_arrays.npz` : profondeur, masque de validité, ID géométrique, type d'objet et classe sémantique.

Le script régénère aussi le manifeste et tous les rendus. Test optionnel : `tests/test_mujoco_camera_dataset_v1.py`.

## 5. Limites

- Les classes viennent des noms des géométries, pas d'une perception visuelle ; un détecteur qui ne connaît pas ces noms n'aurait pas cette information.
- Les classes sont volontairement grossières : les roues, carrosseries, vitres et pare-chocs sont tous `vehicle`; aucun type fin ou état (frein, porte, personne occluse) n'est appris.
- L'ID 7 préserve les objets non classés et l'ID 8 marque des overlays à ignorer ; la liste de règles doit être auditée à chaque évolution de scène.
- Aucun rectangle de détection, tracking, score de confiance, segmentation instance sémantique issue d'un modèle, ni test sur caméra réelle n'est fourni.

**Décision :** la scène fournit des labels raster pseudo-sémantiques reproductibles pour du prototypage et la vérification des sorties de rendu. `PER-05` reste `PARTIAL` jusqu'à un pipeline de détection/segmentation basé sur les pixels et une évaluation sur données indépendantes.
