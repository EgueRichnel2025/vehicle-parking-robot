# Animation de prise en charge avec carrosserie détaillée — v2

**État :** démonstration visuelle cinématique reproductible ; `ENV-05` reste `PARTIAL`.

## Objectif

Remplacer, dans une copie MJCF temporaire du scénario de prise en charge, les géométries d'apparence paramétriques du véhicule principal par un maillage de carrosserie aligné sur les repères du projet. Les quatre roues restent séparées et articulées. Les collisionneurs simples existants sont conservés sans modification.

## Pipeline construit

1. `cad/vehicle/tools/export_vehicle_body_visual_without_wheels_v1.py` ouvre le fichier Blender aligné `cad/vehicle/blender/derived/elantra_se_2025_body_reference_coordinate_aligned_v2.blend` et exporte uniquement les collections de coque, vitrages et garnitures.
2. Les 52 maillages de roues/jantes/moyeux, le sol de studio, les lumières et les caméras sont exclus de cet export. Le GLB obtenu contient 27 objets maillés, 2 330 triangles et 6 matériaux. Le fichier Blender source reste inchangé.
3. `simulation/experiments/scenes/audit_vehicle_glb_mujoco_axis_bridge_v2.py` accepte une source GLB et une enveloppe attendue spécifiques. La conversion glTF +Y-up vers le repère projet +Z-up est explicitée ; le GLB est compilé dans MuJoCo avec collision désactivée.
4. `simulation/experiments/visualization/animate_demo_vehicle_pickup_v1.py --body-visual-stl ...` ajoute le STL visuel à un MJCF temporaire. Les anciennes formes d'apparence sont retirées, mais les quatre pneus articulés et les deux boîtes de collision inférieure/cabine sont conservés.

## Résultat rejoué

- Trajet quintique de `(-5,80 ; -1,80)` m jusqu'au centre du pad `PICKUP_EAST_01` `(7,15 ; -1,80)` m.
- Durée 37,3558 s, vitesse maximale 0,6500 m/s, 375 états à 0,10 s.
- Quatre charnières de roues, 13 véhicules stationnés, marge SAT minimale 2,249 m ; cette marge est une marge de projection SAT et non une distance euclidienne exacte.
- 1 473 contacts pneu/asphalte attendus cumulés, zéro contact interdit observé sur les 375 états.
- Les 6 proxies de collision du véhicule sont présents et conservent `contype=1` / `conaffinity=1` : deux boîtes (caisse basse et cabine) et quatre cylindres de pneus.
- Le maillage détaillé de carrosserie a `contype=0` et `conaffinity=0` ; il ne participe pas aux contacts.
- Source MJCF de parking et STL visuel : hashes SHA-256 identiques avant/après.
- Artefacts de revue : `simulation/results/demo_vehicle_pickup_animation_visual_v2/` (résumé JSON, CSV 375 états, 24 images RGB, deux GIF de 12 images, planche storyboard).

## Reproduction

```bash
/snap/bin/blender -b --factory-startup \
  --python cad/vehicle/tools/export_vehicle_body_visual_without_wheels_v1.py

MUJOCO_GL=egl python simulation/experiments/scenes/audit_vehicle_glb_mujoco_axis_bridge_v2.py \
  --source cad/exports/vehicle/elantra_se_2025_body_only_visual_v1.glb \
  --expected-dimensions-m 4.67614 2.05 1.09753 \
  --output-dir simulation/results/vehicle_body_only_visual_bridge_v1

MUJOCO_GL=egl python simulation/experiments/visualization/animate_demo_vehicle_pickup_v1.py \
  --output-dir simulation/results/demo_vehicle_pickup_animation_visual_v2 \
  --sample-period-s 0.10 --frame-count 12 --width 960 --height 540 \
  --body-visual-stl simulation/results/vehicle_body_only_visual_bridge_v1/elantra_coordinate_aligned_z_up_v2.stl
```

Test bout-en-bout : `tests/test_demo_vehicle_pickup_detailed_visual_v2.py`.

## Limites importantes

- Le véhicule reste un modèle de référence/proxy paramétrique aligné, pas une CAO OEM qualifiée de finition Hyundai Elantra SE américaine 2025.
- Le STL et la géométrie MuJoCo sont des apparences uniquement. La conversion STL aplatit les 6 matériaux/couleurs du GLB en une teinte visuelle uniforme ; les matériaux GLB ne sont pas utilisés pour une restitution PBR dans MuJoCo.
- Les collisions restent des boîtes de caisse/cabine et quatre cylindres de pneus ; elles ne suivent pas chaque courbe de la carrosserie détaillée.
- La pose du véhicule et les angles de roue sont prescrits. Il n'y a ni dynamique de conduite force-driven, ni direction/adhérence/suspension, ni contrôleur en boucle fermée, ni CCD, ni essai réel.
- Les écrans SAT et contacts discrets sont des contrôles géométriques de scénario, pas une démonstration de sûreté routière ou humaine.
- Le pad de prise en charge est un repère spatial ; aucun transfert effectif vers les deux plateformes, levage ou chargement n'est montré.

**Décision :** `ENV-05` progresse pour la représentation visuelle et l'animation du véhicule ; il reste `PARTIAL`. L'architecture de mobilité `ROB-02` reste `BLOCKED`.
