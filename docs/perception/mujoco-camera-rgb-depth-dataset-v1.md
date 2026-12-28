# Capture RGB, profondeur et segmentation des caméras embarquées — v1

**Date :** 28 décembre 2026  
**Statut :** `MUJOCO_RGB_DEPTH_SEGMENTATION_CAPTURE_IMPLEMENTED_PHYSICAL_CAMERA_VALIDATION_PENDING`  
**Tâche :** `PER-02` (partielle)

## 1. Source et intégrité

Le script `simulation/experiments/perception/capture_parking_robot_rgb_depth_segmentation_v1.py` charge en lecture seule `simulation/worlds/parking_robot_approach_scene_v1.xml`. Il utilise les caméras déjà présentes `CAM_ROBOT_FRONT_SENSOR` et `CAM_ROBOT_REAR_SENSOR`. Pour chaque snapshot, un état cinématique déterministe est écrit dans un nouvel objet `MjData`, puis les vues sont rendues. Le script ne réécrit pas le MJCF ni les assets.

Le manifeste enregistre le SHA-256 du MJCF. Pour la capture exécutée le 28 décembre 2026, le hash relu après la capture correspond exactement à celui enregistré avant le rendu : la scène source n'a pas été modifiée.

## 2. Dataset

Trois états sont capturés pour chaque caméra :

| Snapshot | Temps de storyboard | État plateforme |
|---|---:|---|
| `waiting` | 0,0 s | positions de départ |
| `coarse_alignment` | 5,6 s | pré-alignement grossier |
| `prealigned` | 7,3 s | pré-alignement final |

Cela donne 6 échantillons à 320 × 240 pixels, FOV vertical 72° et MuJoCo 4.1.0. Chaque échantillon comprend :

- `<sample>_rgb.png` : image RGB 8 bits issue du renderer ;
- `<sample>_depth_mm.png` : aperçu profondeur uint16 millimètres, `0` indiquant une profondeur invalide ou hors plage ;
- `<sample>_geom_ids.png` : masque uint16 d'identifiants de géométrie (+1 ; `0` = fond) ;
- `<sample>_arrays.npz` : `depth_m` float32 (NaN invalide), `depth_valid_mask`, identifiant de géométrie, type d'objet MuJoCo, pose et matrice de rotation monde de la caméra.

`camera_dataset_manifest_v1.json` fournit les noms de fichiers, les intrinsics pinhole dérivées du FOV et de la résolution, les poses monde, une légende des géométries et les métriques de qualité.

## 3. Contrôle des sorties

Pour les 6 images 320 × 240 :

| Vue | Pixels profondeur valides | Fraction valide | Médiane profondeur |
|---|---:|---:|---:|
| Avant — attente | 39 547 | 51,49 % | 1,025 m |
| Arrière — attente | 45 824 | 59,67 % | 0,887 m |
| Avant — alignement grossier | 48 352 | 62,96 % | 0,799 m |
| Arrière — alignement grossier | 52 401 | 68,23 % | 0,882 m |
| Avant — pré-aligné | 49 116 | 63,95 % | 0,786 m |
| Arrière — pré-aligné | 52 146 | 67,90 % | 0,885 m |

Les valeurs sont des statistiques de rendu sur cette scène et ces états. Elles ne représentent pas une précision de profondeur physique.

## 4. Reproduction

L'environnement physique du projet est optionnel et hérite actuellement de paquets système ; il doit être activé explicitement pour ce script :

```bash
source /home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/activate
MUJOCO_GL=egl python simulation/experiments/perception/capture_parking_robot_rgb_depth_segmentation_v1.py
MUJOCO_GL=egl python -m pytest -q tests/test_mujoco_camera_dataset_v1.py
```

Le test d'intégration écrit ses rendus dans `tmp_path`, vérifie les dimensions des images, les masques de profondeur, les IDs de géométrie et les poses/intrinsics des caméras. Il est ignoré dans les environnements où la dépendance optionnelle MuJoCo n'est pas installée.

## 5. Limites

- L'image est un rendu MuJoCo, pas une mesure optique. Aucun bruit image, exposition, rolling shutter, distorsion, vignettage, flou, compression ou réponse couleur constructeur n'est simulé.
- La profondeur est issue du z-buffer MuJoCo et limitée à 8 m ; aucune modélisation ToF/stéréo, multipath, matériaux, trous de mesure ou calibration n'est présente.
- La segmentation donne un ID de géométrie et le type d'objet moteur ; elle ne donne pas des classes sémantiques `vehicle`, `pedestrian`, `wheel`, `obstacle` validées pour entraîner un détecteur.
- Les snapshots changent directement `MjData.qpos`, puis appellent `mj_forward`. Il ne s'agit pas d'une trajectoire dynamique, ni d'un essai de suivi de mouvement par caméra.
- La position, le champ de vision et les caractéristiques des caméras du MJCF sont des paramètres de simulation ; leur correspondance avec des composants matériels n'est pas prouvée.

**Décision :** une chaîne d'acquisition RGB + profondeur + IDs géométriques reproductible est disponible ; `PER-02` reste `PARTIAL` jusqu'au modèle optique/capteur, à l'étalonnage réel, à des annotations sémantiques définies et à la validation matérielle.
