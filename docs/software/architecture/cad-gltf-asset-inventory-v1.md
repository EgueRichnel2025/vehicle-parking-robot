<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Inventaire des exports glTF CAO — audit VTK v1

**Date :** 28 décembre 2026  
**Tâche :** `P0-04`  
**Statut :** `READ_ONLY_IMPORT_INVENTORY_PASS_NOT_MECHANICAL_VALIDATION`

## Résultat

Le script `simulation/experiments/scenes/audit_cad_gltf_asset_inventory_v1.py` parcourt récursivement `cad/exports`, importe chaque `.gltf`/`.glb` avec `vtkGLTFImporter`, vérifie la présence d'acteurs contenant des triangles, mesure les comptes de sommets/cellules et compare le SHA-256 de chaque source avant/après.

| Mesure | Résultat |
|---|---:|
| Exports glTF/GLB trouvés | 22 |
| Imports VTK réussis | 22 |
| Imports échoués | 0 |
| Sources inchangées | 22/22 |
| Test automatisé | 1 passed |

Le manifeste détaillé est `simulation/results/cad_gltf_asset_inventory_v1/cad_gltf_asset_inventory_v1.json`. Il enregistre, pour chaque asset, son chemin, hash, nombre d'acteurs, points et cellules, enveloppe de scène et état d'import.

## Reproduction

```bash
source /home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/activate
python simulation/experiments/scenes/audit_cad_gltf_asset_inventory_v1.py
python -m pytest -q tests/test_cad_gltf_asset_inventory_v1.py
```

## Limites

Cet inventaire prouve uniquement que VTK lit les scènes et expose des géométries triangulées non vides. Il ne compile pas les 22 assets dans MuJoCo, ne vérifie pas leurs unités, axes sémantiques, matériaux, textures, hiérarchie, animations, collisions, contacts, propriétés mécaniques ou dimensions OEM. Les imports réussis ne valent ni qualification géométrique, ni validation mécanique, ni validation physique.

**Décision :** la disponibilité des 22 exports glTF pour import VTK est vérifiée en lecture seule. `P0-04` reste `PARTIAL`.
