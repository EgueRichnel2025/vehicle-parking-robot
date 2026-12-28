<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Pont glTF CAO → MuJoCo → rendu Python — audit v1

**Date :** 28 décembre 2026  
**Tâche :** `P0-04`  
**Statut :** `PARTIAL_GLTF_VISUAL_BRIDGE_PROVEN_ON_TWO_ASSETS`

## Résultat

Le chemin glTF est maintenant démontré sur deux exports CAO existants, en complément du prototype STL direct :

`glTF multi-objets → VTK vtkGLTFImporter → transformation des acteurs → fusion polydata → STL dérivé → MJCF → MuJoCo → RGB Python`.

Le script `simulation/experiments/scenes/audit_cad_gltf_mujoco_bridge_v1.py` importe la scène sans modifier le glTF, applique la matrice de chaque acteur aux sommets, fusionne les surfaces, écrit un STL dérivé dans le répertoire de résultats puis compile ce maillage en MuJoCo avec une échelle explicite `0,001`.

## Assets audités

| Export glTF | Acteurs VTK | Sommets source | Triangles | Dimensions source (mm) | Résultat |
|---|---:|---:|---:|---:|---|
| `cad/exports/robot/parking_robot_compact_v2_retracted.gltf` | 48 | 3 200 | 2 752 | 620 × 384 × 90 | 7/7 contrôles |
| `cad/exports/vehicle/elantra_se_2025_reference_envelope.gltf` | 31 | 4 904 | 4 748 | 4 676 × 1 825 × 1 415 | 7/7 contrôles |

Pour chaque asset, un STL fusionné est relu et compilé en MuJoCo ; un rendu RGB est généré. Les hashes des sources glTF avant/après sont identiques. Les masques de collision du geom visuel sont désactivés (`contype=0`, `conaffinity=0`). Les résultats détaillés, hashes, dimensions, versions et checks sont archivés dans `simulation/results/cad_gltf_mujoco_bridge_v1/`.

## Contrôle des dimensions et repères

Les dimensions source du robot sont exactement 620 × 384 × 90 mm. L'Elantra mesure 4 676 × 1 825 × 1 415 mm dans le repère de l'export. MuJoCo réoriente les sommets des meshes dans un repère principal interne ; la boîte alignée sur les axes du mesh compilé peut donc différer de la boîte alignée sur les axes glTF. Le contrôle de cohérence utilise une tolérance de 10 mm sur les trois dimensions triées, uniquement pour absorber cet effet de boîte englobante. Cette marge n'est ni une tolérance de fabrication, ni une mesure de précision géométrique, ni une validation de l'alignement des axes sémantiques.

L'unité millimètre est une convention explicitement supposée pour ces exports CAO du projet et confrontée à leurs enveloppes de référence ; elle n'est pas déduite d'une métadonnée d'unité glTF normalisée.

## Reproduction

```bash
source /home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/activate
MUJOCO_GL=egl python simulation/experiments/scenes/audit_cad_gltf_mujoco_bridge_v1.py
MUJOCO_GL=egl python simulation/experiments/scenes/audit_cad_gltf_mujoco_bridge_v1.py \
  --source cad/exports/vehicle/elantra_se_2025_reference_envelope.gltf \
  --output-dir simulation/results/cad_gltf_mujoco_bridge_v1/elantra_reference
MUJOCO_GL=egl python -m pytest -q tests/test_cad_gltf_mujoco_bridge_v1.py
```

## Limites

- La hiérarchie, les noms d'objets, les matériaux, les textures, les animations et les propriétés de scène glTF ne sont pas préservés dans le STL fusionné/MJCF.
- Le pont teste deux exports, pas l'ensemble des assets glTF du dépôt.
- Le maillage est exclusivement visuel ; aucune géométrie de collision n'est générée ni qualifiée.
- Pas de reconstruction CAO paramétrique, d'export inverse MuJoCo vers CAO/glTF, de dynamique, de contact, de charge ou d'essai physique.
- Les axes sémantiques et les transformations de montage doivent encore être audités asset par asset avant toute utilisation multi-corps.

**Décision :** le chemin glTF multi-objets → STL dérivé → MJCF → RGB est reproduit sur deux exports représentatifs. `P0-04` reste `PARTIAL` jusqu'à la validation des transformations sémantiques, des matériaux/hiérarchies, des ressources MJCF et d'une séparation collision/visuel dédiée.
