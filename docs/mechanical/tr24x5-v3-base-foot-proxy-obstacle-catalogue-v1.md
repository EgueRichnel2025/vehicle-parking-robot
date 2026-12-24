<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 V3 — catalogue des enveloppes proxy du pied de base

**Statut :** `REFERENCE_ONLY_NOT_FOR_CLEARANCE_PASS`  
**Inventaire :** 7 enveloppes de membres proxy + 2 enveloppes proxy de pieds.

## Contenu

Le générateur lit les centres et dimensions des objets `base_frame_proxy_members` et `base_foot_envelope_proxies` dans le manifeste CAO V3. Pour chaque objet, il calcule les bornes AABB dans le repère `V3_PORTAL_GLOBAL` :

`bounds_min = centre - dimensions / 2`  
`bounds_max = centre + dimensions / 2`

Les 9 enregistrements sont exportés en JSON et CSV afin de préparer le relevé d’accès et de repérer les objets qu’il faudra reconstruire avec leurs vraies sections.

## Limite d’autorité

Tous les enregistrements portent `geometry_authority = SCHEMATIC_PROXY_ONLY`, `physical_geometry_confirmed = false` et `eligible_for_clearance_pass = false`. Ils ne peuvent donc pas satisfaire le contrôle d’autorité géométrique du nouvel audit AABB.

Le catalogue exclut volontairement le plancher de studio décoratif et les marqueurs d’ancrage visuels : le premier n’est pas une dalle réelle, les seconds ne sont pas des ancrages installés.

## Fichiers

- Générateur : `simulation/experiments/mechanical-design/build_tr24x5_v3_base_foot_proxy_obstacle_catalogue_v1.py`
- JSON : `simulation/results/tr24x5_v3_base_foot_proxy_obstacle_catalogue_v1/tr24x5_v3_base_foot_proxy_obstacle_catalogue_v1.json`
- CSV : `simulation/results/tr24x5_v3_base_foot_proxy_obstacle_catalogue_v1/tr24x5_v3_base_foot_proxy_obstacle_catalogue_v1.csv`
- Tests : `tests/test_tr24x5_v3_base_foot_proxy_obstacle_catalogue.py`

Régénération :

```bash
python3 simulation/experiments/mechanical-design/build_tr24x5_v3_base_foot_proxy_obstacle_catalogue_v1.py
python3 -m pytest -q tests/test_tr24x5_v3_base_foot_proxy_obstacle_catalogue.py
```
