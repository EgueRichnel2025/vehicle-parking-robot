<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Véhicules voisins différenciés — parking V1

**Date :** 28 décembre 2026  
**Tâche :** `ENV-04`  
**Statut :** `DONE_FOR_STATIC_PARAMETRIC_VISUAL_VARIETY`

## 1. Composition de la scène

Les treize véhicules stationnés dans le parking ne réutilisent plus tous la même silhouette. La scène comprend trois familles de maillages paramétriques, chacune avec une carrosserie, une cabine et des vitrages dédiés :

| Variante visuelle | Nombre | Longueur | Largeur | Hauteur visuelle |
|---|---:|---:|---:|---:|
| Berline (`sedan`) | 5 | 4,676 m | 1,826 m | 1,405 m |
| Compacte à hayon (`hatchback`) | 4 | 4,350 m | 1,780 m | 1,320 m |
| Crossover (`crossover`) | 4 | 4,550 m | 1,900 m | 1,640 m |

Les dimensions sont des paramètres visuels de démonstration, non des mesures de modèles OEM identifiés. Les treize véhicules conservent des noms de corps stables (`north_parked_i`, `south_parked_i`) et une liste d'affectation déterministe enregistrée dans `simulation/scenarios/parking_layout_v1.json`.

La berline Elantra de référence qui se déplace dans la scène conserve les trois maillages `sedan_*` ; seuls les véhicules voisins reçoivent la séquence de variantes.

## 2. Maillages dédiés et intégration

Le générateur `simulation/experiments/scenes/build_parking_scene_v1.py` construit neuf assets triangulés OBJ :

- berline : `sedan_body.obj`, `sedan_cabin.obj`, `sedan_glazing.obj` ;
- compacte : `hatchback_body.obj`, `hatchback_cabin.obj`, `hatchback_glazing.obj` ;
- crossover : `crossover_body.obj`, `crossover_cabin.obj`, `crossover_glazing.obj`.

Les maillages utilisent le repère local du véhicule avec X longitudinal, Y latéral et Z vertical, en mètres. Le MJCF référence chaque mesh séparément. Les trois familles sont visibles dans les quatre rendus de la scène et leurs dimensions sont reprises dans le plan A3 au 1:100.

Le rapport `simulation/results/parking_scene_validation_v1.json` conserve la liste de chaque véhicule, son emplacement, son orientation, sa variante, ses dimensions et les noms des trois assets utilisés. Le modèle compilé contient neuf meshes.

## 3. Collision et limites essentielles

La géométrie visuelle (`lower_shell`, `cabin_shell`, `glass`) est non collidable (`contype=0`, `conaffinity=0`). Les volumes `collision_lower` et `collision_cabin` restent les boîtes génériques de la scène d'origine, dimensionnées comme des proxies de berline. Ils ne suivent pas automatiquement les dimensions propres de chaque variante : ils ne constituent pas des volumes de collision exacts et peuvent sous-représenter un crossover plus large.

En conséquence :

- cette amélioration porte sur la diversité de présentation et les enveloppes paramétriques affichées ;
- elle ne valide pas les distances de sécurité entre ces véhicules et un robot ;
- les écrans géométriques de manœuvre ne doivent pas supposer que les enveloppes de collision des variantes sont déjà individualisées ;
- aucun modèle OEM, modèle photoréaliste, calcul dynamique, essai de contact ou validation physique n'est revendiqué.

Une prochaine amélioration dédiée devra dériver les volumes de collision conservatifs depuis chaque enveloppe, les intégrer aux audits SAT/contacts et ajouter des cas de régression par variante avant d'utiliser ces véhicules comme obstacles de planification.

## 4. Tests et reproduction

```bash
source /home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/activate
MUJOCO_GL=egl python simulation/experiments/scenes/build_parking_scene_v1.py
MUJOCO_GL=egl python simulation/experiments/scenes/audit_parking_site_plan_scale_v1.py
MUJOCO_GL=egl python -m pytest -q \
  tests/test_parking_vehicle_variants_v1.py \
  tests/test_parking_site_plan_scale_v1.py \
  tests/test_parking_destination_zone_v1.py \
  tests/test_parking_environment_dressing_v1.py
```

Les trois tests `test_parking_vehicle_variants_v1.py` contrôlent le compte des variantes, l'affectation des neuf meshes, les dimensions des fichiers OBJ et la séparation entre meshes visuels et proxies de collision. Les tests du plan et de la scène ont été rejoués après la génération des nouvelles variantes.

Résultat de la campagne ciblée combinée incluant également les tests de stationnement lent, de sensibilité et de capture caméra : **20 passed in 9,53 s**. Le générateur compile neuf meshes et passe 22/22 contrôles de scène ; l'audit du plan de masse reste 8/8.

## 5. Décision

`ENV-04` passe à `DONE` pour le critère de création de véhicules voisins stationnés et visuellement différenciés. Cette clôture ne valide pas les volumes de collision communs, le comportement dynamique, les modèles OEM ou la sûreté de manœuvre. Ces sujets restent explicitement hors du périmètre achevé.
