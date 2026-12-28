# Animation pickup — carrosserie détaillée multi-apparences v3

**État :** démonstration visuelle cinématique ; `ENV-05` reste `PARTIAL`.

## Pourquoi cette version

La version précédente importait une carrosserie complète via un seul STL, ce qui uniformisait la teinte de toutes les pièces. Cette version sépare les acteurs du GLB par couleur de base/opacité VTK et compile un mesh visuel MuJoCo par groupe. Les roues demeurent indépendantes et articulées.

## Export et compilation des apparences

Script : `simulation/experiments/scenes/export_vehicle_body_material_groups_v1.py`.

Source : `cad/exports/vehicle/elantra_se_2025_body_only_visual_v1.glb`.

- 27 acteurs visuels importés ; 2 330 triangles au total.
- 6 groupes d'apparence RGBA détectés et exportés en six STL séparés.
- Les six meshes sont compilés par MuJoCo comme six géométries visuelles distinctes.
- Les six géométries ont `contype=0`, `conaffinity=0`.
- Dimensions du corps converti : 4,67614 × 2,05000 × 1,09753 m ; tolérance d'écran d'import 2 mm, pas tolérance OEM/fabrication.
- Hash de la source GLB inchangé.
- Manifeste : `simulation/results/vehicle_body_material_bridge_v1/vehicle_body_visual_material_manifest_v1.json`.
- Résumé : `simulation/results/vehicle_body_material_bridge_v1/vehicle_body_material_groups_summary_v1.json`.
- Preview : `simulation/results/vehicle_body_material_bridge_v1/vehicle_body_material_groups_mujoco_v1.png`.

Les couleurs de base sont distinctes : bleu carrosserie, bleu-noir des vitrages, noir des éléments sombres, gris métallisé, rouge des feux arrière et blanc/bleuté des éléments clairs. Les textures PBR, normal maps, transparences complexes et propriétés optiques ne sont pas conservées : il s'agit d'un regroupement par couleur de base, pas d'un pipeline matériau complet.

## Animation pickup v3

Le scénario utilise `--body-visual-manifest` dans `simulation/experiments/visualization/animate_demo_vehicle_pickup_v1.py`. Il valide le hash du manifeste et de chacun des STL avant compilation, puis ajoute les six géométries dans une copie MJCF temporaire.

- Trajet quintique rectiligne de (-5,80 ; -1,80) m vers le centre du pad `PICKUP_EAST_01` (7,15 ; -1,80) m.
- Durée : 37,3558 s ; vitesse maximale : 0,6500 m/s ; 375 états espacés de 0,10 s.
- Quatre charnières de roue animées.
- 13 véhicules stationnés ; marge SAT minimale 2,249 m (projection SAT, pas distance euclidienne exacte).
- 1 473 contacts pneu/asphalte attendus cumulés ; zéro contact interdit observé.
- Six proxies de collision conservés et actifs : deux boîtes caisse/cabine et quatre cylindres de pneus ; tous gardent `contype=1`, `conaffinity=1`.
- Six meshes d'apparence de carrosserie non-collidables ; `contype=0`, `conaffinity=0`.
- Hash du manifeste et des six STL inchangés pendant l'animation ; MJCF parking source inchangé.
- 18/18 checks vrais.
- Résultats : `simulation/results/demo_vehicle_pickup_animation_material_v3/` ; 24 PNG, deux GIF 12 images, storyboard, CSV 375 lignes et résumé JSON.

## Reproduction

```bash
MUJOCO_GL=egl python simulation/experiments/scenes/export_vehicle_body_material_groups_v1.py

MUJOCO_GL=egl python simulation/experiments/visualization/animate_demo_vehicle_pickup_v1.py \
  --output-dir simulation/results/demo_vehicle_pickup_animation_material_v3 \
  --sample-period-s 0.10 --frame-count 12 --width 960 --height 540 \
  --body-visual-manifest simulation/results/vehicle_body_material_bridge_v1/vehicle_body_visual_material_manifest_v1.json

MUJOCO_GL=egl python -m pytest -q \
  tests/test_vehicle_body_material_groups_v1.py \
  tests/test_demo_vehicle_pickup_detailed_visual_v2.py
```

## Limites et décision

La carrosserie est un proxy visuel aligné, pas une CAO OEM qualifiée. L'export conserve les couleurs de base des acteurs mais pas les textures/PBR. Les collisions ne suivent pas le maillage détaillé : elles reposent encore sur six proxies. La pose du véhicule et les angles de roue sont prescrits cinématiquement ; pas de dynamique force-driven, direction, suspension, adhérence, contrôleur en boucle fermée ou CCD. Le parking et ses véhicules restent paramétriques ; aucun essai physique, transfert vers les plateformes, levage ou chargement n'est montré. `ENV-05` reste `PARTIAL` et `ROB-02` reste `BLOCKED`.
