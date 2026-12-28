<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Habillage visuel du parking extérieur V1

**Date :** 28 décembre 2026  
**Tâche :** `ENV-03`  
**Statut :** `DONE_FOR_STATIC_VISUAL_SCENE_DRESSING`

## 1. Matériaux de surface

La scène MuJoCo utilise maintenant des ressources de matériau nommées et reproductibles au lieu de n'utiliser que des couleurs unies :

| Matériau | Texture / finition | Utilisation |
|---|---|---|
| `asphalt_material` | Texture procédurale `asphalt_grain`, damier à faible contraste | Chaussée et surface de parking |
| `walkway_material` | Texture procédurale `walkway_grain`, damier gris clair | Trottoirs nord et sud |
| `curb_material` | Béton gris clair légèrement spéculaire | Bordures de trottoir |
| `bench_seat_material` | Finition brun bois stylisée | Assises et dossiers |
| `bench_frame_material` | Métal sombre | Piètements, traverses et couvercles |
| `litter_bin_material` | Métal peint gris-vert | Corps des corbeilles |

Deux textures 2D procédurales ont été ajoutées en plus de la texture de ciel existante. Les matériaux sont définis dans le bloc `<asset>` du MJCF, et attachés explicitement aux géométries concernées. Il ne s'agit pas de textures PBR photographiques ni d'une mesure de propriétés des matériaux physiques.

## 2. Éclairage

Le dispositif comporte cinq sources dans le modèle compilé : les deux lumières générales `sun_key` et `sky_fill`, ainsi que trois sources locales chaudes `pole_light_source_0..2` positionnées au voisinage des têtes des mâts existants. Les projecteurs locaux ont une direction descendante et une ouverture bornée ; ils complètent les deux sources générales dans les rendus.

Les mâts et têtes de lampes existants restent des objets de décor. Le rendu n'est pas un calcul photométrique : aucune mesure de lux, uniformité, éblouissement, flicker, consommation, conformité d'éclairage routier ou propagation nocturne n'a été effectuée.

## 3. Végétation et mobilier

La végétation de référence déjà présente est conservée : quatre jardinières, quatre troncs et quatre couronnes d'arbres stylisées. Le présent livrable ne leur attribue aucune espèce réelle ni aucune dimension horticole.

Le trottoir sud reçoit deux bancs et deux corbeilles :

- bancs `bench_0` et `bench_1`, chacun composé d'une assise, d'un dossier, de deux pieds et d'une traverse ;
- corbeilles `litter_bin_0` et `litter_bin_1`, chacune avec un corps cylindrique et un couvercle.

Ils sont placés sur le trottoir sud, à l'écart du cheminement piéton nord déjà utilisé par les piétons stylisés. Les quatorze géométries des nouveaux meubles ont `contype=0` et `conaffinity=0`. Elles n'interfèrent donc pas avec les contacts ou les tests de manœuvre actuels.

## 4. Fichiers et reproduction

Le constructeur reste `simulation/experiments/scenes/build_parking_scene_v1.py`. Le MJCF régénéré est `simulation/worlds/parking_surface_scene_v1.xml` et le rapport complet `simulation/results/parking_scene_validation_v1.json`.

La planche de revue versionnée est :

`simulation/results/parking_environment_dressing_v1/parking_environment_dressing_review_v1.png`

La synthèse JSON conserve le nombre de lumières, textures et matériaux, les identifiants des sources locales, les noms de matériaux de surface, le nombre de meubles et le SHA-256 de la planche.

Reproduction :

```bash
source /home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/activate
MUJOCO_GL=egl python simulation/experiments/scenes/build_parking_scene_v1.py
MUJOCO_GL=egl python -m pytest -q \
  tests/test_parking_environment_dressing_v1.py \
  tests/test_parking_destination_zone_v1.py
```

Résultat du build : 17/17 contrôles passés, MuJoCo 4.1.0, 17 bodies, 578 géométries, 3 meshes, 1 joint, 4 caméras, 5 lumières, 3 textures et 6 matériaux. Les six tests combinés des zones et de l'habillage passent.

## 5. Limites et décision

La scène reste statique et illustrative. Les arbres sont des primitives stylisées, les textures sont procédurales, et le mobilier est strictement visuel. Aucun calcul photométrique, test de visibilité nocturne, vieillissement des matériaux, collision des accessoires, conformité de parking ou essai in situ n'a été effectué. Les voitures stationnées sont des proxies paramétriques ; ce livrable ne transforme pas la scène en jumeau numérique vérifié.

**Décision :** `ENV-03` passe à `DONE` pour l'habillage visuel statique demandé (matériaux, végétation, éclairage et mobilier de présentation). Les validations d'éclairage physique et les scénarios d'exploitation restent des activités séparées.
