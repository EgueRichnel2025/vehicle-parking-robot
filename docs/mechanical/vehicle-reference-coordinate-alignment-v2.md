<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Référence véhicule Elantra — alignement du repère projet v2

**Date :** 28 décembre 2026  
**Tâches liées :** VEH-01, P0-03  
**Statut :** PARTIAL_COORDINATE_ALIGNED_VISUAL_PROXY

## 1. Problème détecté dans la référence détaillée v1

L'audit cad/vehicle/tools/audit_vehicle_reference_geometry_v1.py a mesuré les collections du fichier Blender dérivé elantra_se_2025_body_reference_technical_views_v1.blend et les centres des quatre objets pneu nommés. Les dimensions nominales étaient cohérentes avec vehicle_reference_parameters.json à 2 mm près, mais les noms et les signes de coordonnées étaient inversés :

- les objets nommés Front_* étaient centrés vers X = −1,36017 m ;
- les objets nommés Rear_* étaient centrés vers X = +1,36017 m ;
- la calandre était à X = −2,315 m et les feux arrière à X = +2,300 m ;
- les roues nommées gauche étaient à Y négatif.

La convention de projet définie par P0-03 est au contraire +X avant, +Y gauche, +Z haut. La version v1 détaillée ne pouvait donc pas être utilisée directement comme référence de repère pour une intégration véhicule/plateformes.

## 2. Dérivé aligné v2

Le script cad/vehicle/tools/build_vehicle_reference_coordinate_aligned_v2.py ouvre la scène dérivée v1 sans la réécrire et applique une rotation propre de 180° autour de l'axe monde Z aux maillages des quatre collections véhicule :

- 01_BODY_SHELL ;
- 02_GLAZING ;
- 03_WHEELS_AND_TYRES ;
- 04_EXTERIOR_TRIM_AND_LIGHTS.

La matrice appliquée est :

    [-1  0  0  0]
    [ 0 -1  0  0]
    [ 0  0  1  0]
    [ 0  0  0  1]

La rotation ne change pas les dimensions ni la chiralité du modèle. Les caméras techniques sont conservées dans le repère mondial du projet, elles ne sont pas retournées avec le véhicule. Le fichier de travail produit est :

cad/vehicle/blender/derived/elantra_se_2025_body_reference_coordinate_aligned_v2.blend

La source dérivée v1 est vérifiée inchangée par hash. Le fichier Blender maître original cad/vehicle/blender/elantra_se_2025_body_reference_v1.blend n'est pas écrit par ce workflow.

## 3. Mesures après alignement

Le script d'audit cad/vehicle/tools/audit_vehicle_reference_geometry_v1.py, exécuté sur le dérivé v2, confirme les douze contrôles suivants :

| Mesure / convention | Valeur observée | Résultat |
|---|---:|---|
| Longueur coque | 4,676140 m | PASS, écart < 2 mm |
| Largeur coque, hors rétroviseurs | 1,826261 m | PASS, écart < 2 mm |
| Largeur maximale accessoires/rétroviseurs | 2,050000 m | relevée séparément |
| Empattement entre centres des pneus nommés | 2,720340 m | PASS, écart < 2 mm |
| Voie avant | 1,592580 m | PASS, écart < 2 mm |
| Voie arrière | 1,602740 m | PASS, écart < 2 mm |
| Diamètre nominal des pneus | 0,634500 m | PASS, écart < 2 mm |
| Centre des roues avant X | +1,360170 m | +X |
| Centre des roues arrière X | −1,360170 m | −X |
| Centres roues gauches Y | +0,796290 / +0,801370 m | +Y |
| Centres roues droits Y | −0,796290 / −0,801370 m | −Y |
| Calandre / feux arrière | +2,315 / −2,300 m | avant/arrière cohérents |

Le seuil de 2 mm sert ici à vérifier la cohérence du proxy avec les paramètres enregistrés. Il n'est ni une tolérance de fabrication, ni une incertitude de mesure OEM. Les centres d'objets pneu sont extraits de leurs boîtes englobantes Blender, pas de datums de moyeux ou de suspension mesurés sur un véhicule réel.

## 4. Vues techniques

Cinq rendus orthographiques 1280×800 sont produits sous assets/renders/vehicle_technical_views_v2/ :

- vehicle_front.png ;
- vehicle_rear.png ;
- vehicle_left_side.png ;
- vehicle_top.png ;
- vehicle_isometric.png.

La caméra isométrique est active à l'ouverture du dérivé Blender. Ces vues sont des vues de revue visuelle et non des plans de fabrication cotés.

## 5. Échange GLB et MuJoCo — repère et unités

Le script cad/vehicle/tools/export_vehicle_reference_coordinate_aligned_glb_v2.py exporte les 79 objets maillés des quatre collections vers :

cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb

Le GLB conserve les matériaux, mais la hiérarchie des collections Blender n'est pas un contrat d'assemblage ; les caméras et éclairages de studio sont exclus. À la différence des exports STL CAO millimétriques du dépôt, cet export GLB Blender contient les dimensions du proxy en mètres.

Le script simulation/experiments/scenes/audit_vehicle_glb_mujoco_axis_bridge_v2.py importe les 79 acteurs VTK, applique leurs transformations, puis convertit explicitement les axes glTF +Y haut vers le repère projet +Z haut par rotation de +90° autour de X :

(x, y_gltf, z_gltf) → (x, −z_gltf, y_gltf).

Le maillage converti possède une enveloppe globale de 4,676140 × 2,050000 × 1,414780 m, avant compilation. Il est chargé dans MuJoCo avec une échelle 1:1 (pas de facteur 0,001), car le GLB est déjà en mètres. Le contrôle de dimension est effectué sur les sommets VTK après conversion d'axes ; la boîte AABB brute des sommets compilés MuJoCo n'est pas comparée directement, car MuJoCo réoriente les sommets dans un repère principal interne.

Résultat : 9/9 contrôles passent, le GLB source reste inchangé, le geom MuJoCo est contype=0 et conaffinity=0, et un rendu RGB est produit dans simulation/results/vehicle_glb_mujoco_axis_bridge_v2/. Le test tests/test_vehicle_glb_mujoco_axis_bridge_v2.py passe.

## 6. Limites

- La référence reste un proxy visuel simplifié, pas une CAO OEM complète de carrosserie, de châssis, de suspension ou de soubassement.
- La largeur de 2,05 m inclut les accessoires/rétroviseurs du proxy ; elle ne remplace pas la largeur de carrosserie de 1,826 m dans les études d'enveloppe.
- Aucune collision véhicule, contact pneu/plateforme, effort, pression, charge, dynamique ou déformation de pneu n'est qualifié par ce GLB/MuJoCo visuel.
- L'alignement du véhicule ne libère pas ROB-02, ne choisit pas la mobilité Mecanum et ne démontre pas les corridors sous caisse de VEH-04.
- Toute nouvelle intégration doit utiliser explicitement le dérivé v2 ou une conversion équivalente documentée ; ne pas mélanger silencieusement ses coordonnées avec la scène v1 inversée.

**Décision :** VEH-01 avance sur la cohérence du repère et la chaîne visuelle CAO→GLB→MuJoCo, mais reste PARTIAL car la géométrie est encore une référence proxy non OEM.
