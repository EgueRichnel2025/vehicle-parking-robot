# Carrosserie masquable et vues techniques — véhicule de référence V1

**Date :** 28 décembre 2026  
**Tâche :** `VEH-05`  
**Statut :** `DONE_FOR_MASKABLE_EXTERIOR_LAYER_AND_FIVE_PRESENTATION_VIEWS`

## 1. Livrable

Une copie dérivée du modèle Blender du véhicule de référence fournit désormais des collections indépendantes pour masquer/afficher la coque, les vitrages, les roues/pneus, les éléments extérieurs et le studio. Cinq caméras orthographiques sont enregistrées et cinq rendus PNG techniques sont produits.

Le fichier source `cad/vehicle/blender/elantra_se_2025_body_reference_v1.blend` n'a pas été modifié. Le fichier de travail enrichi est :

`cad/vehicle/blender/derived/elantra_se_2025_body_reference_technical_views_v1.blend`

## 2. Utiliser le masquage dans Blender

Ouvrir le `.blend` dérivé. Dans l'Outliner, chaque couche apparaît dans sa propre collection :

| Collection | Objets | Fonction |
|---|---:|---|
| `01_BODY_SHELL` | 4 | Coque basse, pavillon/piliers, capot et coffre ; masquer pour dégager la vue des autres couches. |
| `02_GLAZING` | 8 | Pare-brise, vitres latérales/arrière et verres de rétroviseurs. |
| `03_WHEELS_AND_TYRES` | 52 | Quatre pneus, quatre ensembles de jantes, moyeux et rayons. |
| `04_EXTERIOR_TRIM_AND_LIGHTS` | 31 | Optiques, poignées, rétroviseurs, baguettes, grilles et détails extérieurs. |
| `90_STUDIO_LIGHTS_AND_GROUND` | 4 | Éclairage et sol de studio. |
| `99_TECHNICAL_CAMERAS` | 6 | Caméra de référence existante et cinq nouvelles caméras orthographiques. |

Utiliser l'icône œil pour masquer une collection dans la vue 3D, et l'icône caméra pour désactiver son rendu. Les couches sont visibles par défaut. Le masquage de `01_BODY_SHELL` ne supprime pas les objets et peut être révoqué à tout moment.

## 3. Vues et rendus livrés

Toutes les images sont des PNG de 1 280 × 800 pixels :

| Vue | Caméra | Rendu |
|---|---|---|
| Dessus | `TECH_TOP_ORTHO` | `assets/renders/vehicle_technical_views_v1/vehicle_top.png` |
| Avant | `TECH_FRONT_ORTHO` | `assets/renders/vehicle_technical_views_v1/vehicle_front.png` |
| Arrière | `TECH_REAR_ORTHO` | `assets/renders/vehicle_technical_views_v1/vehicle_rear.png` |
| Côté gauche | `TECH_LEFT_SIDE_ORTHO` | `assets/renders/vehicle_technical_views_v1/vehicle_left_side.png` |
| Isométrique | `TECH_ISOMETRIC_ORTHO` | `assets/renders/vehicle_technical_views_v1/vehicle_isometric.png` |

La caméra isométrique est active à l'ouverture du fichier. Les caméras sont orthographiques pour faciliter la comparaison visuelle des vues ; ces images ne sont pas des plans de fabrication cotés.

## 4. Construction, rapport et tests

Le générateur est `cad/vehicle/tools/build_vehicle_technical_views_v1.py`. Il classe les 100 objets sources selon leur nom/type, les relie à des collections dédiées dans une copie, crée les cinq caméras et rend les PNG. Le rapport machine-readable est `cad/reports/vehicle/vehicle_technical_views_v1.json`.

Reproduction :

```bash
/snap/bin/blender -b -t 2 --python cad/vehicle/tools/build_vehicle_technical_views_v1.py
source /home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/activate
python -m pytest -q tests/test_vehicle_technical_views_v1.py
```

Le test vérifie la cohérence du manifeste, les groupes et leurs comptes, l'empreinte de la scène source, l'existence des cinq vues, leur résolution, leur hash et une variation minimale de pixels afin de détecter un rendu vide.

Résultat au 28 décembre 2026 : **2 tests passés**. Le rapport du générateur indique 7/7 contrôles réussis ; une réouverture indépendante du `.blend` a confirmé les six collections, les cinq caméras et la possibilité de masquer/restaurer la coque.

Empreinte SHA-256 de la scène source, avant/après :

`b6b416f2ff0bc07b178f9c28429d868d90ff4b061e953eb5572fcea59231f3db`.

## 5. Limites de la maquette

- Le véhicule est un modèle de référence extérieur simplifié, pas une CAO OEM.
- La géométrie réelle du dessous, les organes mécaniques internes, les ancrages, les renforts et les jeux de fabrication ne sont pas révélés en masquant la coque ; ils ne sont pas tous modélisés dans ce fichier.
- Les dimensions extérieures héritées du constructeur restent des paramètres de référence provisoires ; le modèle n'est pas une validation de dégagement sous caisse.
- Les vues sont destinées à la présentation et à l'inspection visuelle. Elles ne remplacent ni les relevés de métrologie ni des plans de fabrication.

**Décision :** le livrable de carrosserie extérieure masquable et ses cinq vues sont terminés. Les tâches distinctes de modèle de dessous, d'enveloppe d'insertion, de points de contact pneus et de validation géométrique restent à leurs statuts actuels.
