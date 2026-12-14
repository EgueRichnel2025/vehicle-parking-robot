# Compact v2 — simulation du déploiement et de la rétraction des bras

**Statut :** dépistage géométrique échantillonné, avec proxies AABB du soubassement ; pas une validation physique.

## Mouvement reproduit

1. Rotation des 8 bras de 0° à 90° autour de leurs pivots.
2. Extension télescopique jusqu’au flanc intérieur des pneus.
3. Montée du pad latéral de 14 à 70 mm à la position de contact.
4. Descente du pad, rétraction télescopique et repli des bras.

Le contrôle échantillonne les bras tous les 2° pendant la rotation, tous les 10 mm pendant l’extension, et tous les 4 mm pendant la montée/descente du pad.

## Résultats par phase

| Phase | Échantillons | Jeu vertical AABB minimal | Recouvrements 3D AABB |
|---|---:|---:|---:|
| swing_out | 46 | 61.0 mm | 0 |
| telescope_out | 44 | 59.0 mm | 0 |
| pad_raise | 14 | 31.0 mm | 0 |
| pad_lower | 14 | 33.0 mm | 0 |
| telescope_retract | 44 | 59.0 mm | 0 |
| swing_in | 45 | 61.0 mm | 0 |

## Composants les plus proches

- **front / sidewall_pad / front_left_lower_arm_outer** : 31.0 mm, phase `pad_raise`, statut composant : `variant_fitment_confirmed`.
- **front / sidewall_pad / front_right_lower_arm_outer** : 31.0 mm, phase `pad_raise`, statut composant : `variant_fitment_confirmed`.
- **front / sidewall_pad / front_left_lower_arm_inner** : 33.0 mm, phase `pad_raise`, statut composant : `variant_fitment_confirmed`.
- **front / sidewall_pad / front_right_lower_arm_inner** : 33.0 mm, phase `pad_raise`, statut composant : `variant_fitment_confirmed`.
- **front / sidewall_pad / front_under_cover_left** : 60.0 mm, phase `pad_raise`, statut composant : `plant_restriction_unresolved`.
- **front / sidewall_pad / front_under_cover_right** : 60.0 mm, phase `pad_raise`, statut composant : `plant_restriction_unresolved`.
- **front / sidewall_pad / exhaust_front_pipe** : 61.0 mm, phase `swing_out`, statut composant : `plant_restriction_unresolved`.
- **rear / sidewall_pad / center_exhaust_pipe_rear** : 61.0 mm, phase `swing_out`, statut composant : `emissions_option_unresolved`.
- **front / sidewall_pad / front_subframe_left_rail** : 62.0 mm, phase `telescope_out`, statut composant : `variant_fitment_confirmed`.
- **front / sidewall_pad / front_subframe_right_rail** : 62.0 mm, phase `telescope_out`, statut composant : `variant_fitment_confirmed`.
- **front / sidewall_pad / front_engine_sump_guard** : 68.0 mm, phase `swing_out`, statut composant : `visual_assumption_only`.
- **front / telescopic_slide / front_left_lower_arm_outer** : 71.5 mm, phase `telescope_out`, statut composant : `variant_fitment_confirmed`.
- **front / telescopic_slide / front_right_lower_arm_outer** : 71.5 mm, phase `telescope_out`, statut composant : `variant_fitment_confirmed`.
- **front / telescopic_slide / front_left_lower_arm_inner** : 73.5 mm, phase `telescope_out`, statut composant : `variant_fitment_confirmed`.
- **front / telescopic_slide / front_right_lower_arm_inner** : 73.5 mm, phase `telescope_out`, statut composant : `variant_fitment_confirmed`.
- **front / telescopic_slide / front_subframe_left_rail** : 74.5 mm, phase `telescope_out`, statut composant : `variant_fitment_confirmed`.
- **front / telescopic_slide / front_subframe_right_rail** : 74.5 mm, phase `telescope_out`, statut composant : `variant_fitment_confirmed`.
- **front / sidewall_pad / front_subframe_center_brace** : 75.0 mm, phase `swing_out`, statut composant : `variant_fitment_confirmed`.

## Intersections détectées

Aucune intersection 3D AABB détectée dans les états échantillonnés.

## Interprétation et limites

Les composants sous caisse sont des volumes simplifiés. Plusieurs positions, sections et hauteurs restent supposées. Les intersections AABB sont volontairement conservatrices et peuvent signaler des faux positifs ; l’absence d’intersection ne prouve pas un dégagement réel. Le mouvement est représenté par des boîtes orientées et non par les surfaces exactes des bras.

Les résultats doivent servir à identifier les zones à mesurer sur une Elantra réelle ou sur une CAO constructeur confirmée. Il ne faut pas figer la conception ni lancer une fabrication sur cette seule simulation.

## Livrables

- Scène Blender animée : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_compact_v2_arm_deployment_sweep_v1.blend`
- Aperçu GIF : `assets/renders/elantra_se_2025_compact_v2_arm_sweep_v1/compact_v2_arm_deployment_retraction_underbody.gif`
- Planche de poses : `assets/renders/elantra_se_2025_compact_v2_arm_sweep_v1/compact_v2_arm_sweep_underbody_contact_sheet.png`
- CSV : `simulation/results/compact_v2_arm_deployment_sweep_v1.csv`
- JSON : `simulation/results/compact_v2_arm_deployment_sweep_v1_summary.json`

Aucun commit ni push effectué.


## Contrôle de la scène et correction d'unités

La première exportation de la scène Blender avait un défaut de visualisation : les translations d'essieux, exprimées en millimètres, étaient utilisées directement dans une scène en mètres. Les bases robot apparaissaient donc hors champ. La conversion a été corrigée pour les meshes, les pivots, les bras animés et les proxies d'obstacles. La scène principale et la scène de coupe sous caisse ont été réenregistrées et les sept poses ont été rerendues. Le calcul de collision, entièrement effectué en millimètres, n'a pas été modifié.

Vue de contrôle retenue : `assets/renders/elantra_se_2025_compact_v2_arm_sweep_v1/compact_v2_arm_sweep_underbody_contact_sheet.png`. Animation de contrôle : `assets/renders/elantra_se_2025_compact_v2_arm_sweep_v1/compact_v2_arm_deployment_retraction_underbody.gif`.
