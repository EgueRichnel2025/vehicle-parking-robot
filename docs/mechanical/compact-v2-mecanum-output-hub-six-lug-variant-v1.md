# Compact V2 — variante géométrique du moyeu de sortie à six ergots

**Date :** 28 décembre 2026  
**Statut :** `NONDESTRUCTIVE_GEOMETRY_CANDIDATE_BUILT`  
**Décision :** une variante Blender indépendante a été construite sur les huit coins. Elle matérialise un manchon allongé, un pilote cylindrique et six ergots axiaux engagés dans six mortaises. Ce n'est ni une sélection de conception ni une libération.

## 1. Non-destructivité

La source `compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend` a été ouverte en lecture puis laissée intacte. La variante est enregistrée dans `compact_v2_mecanum_output_hub_six_lug_variant_v1.blend`, dans une collection dédiée `OUTPUT_HUB_SIX_LUG_VARIANT_V1_NONDESTRUCTIVE`. Les huit arbres, moyeux et monoblocs originaux demeurent inchangés ; les copies candidates sont identifiées comme non physiques et non sélectionnées.

## 2. Géométrie matérialisée

Pour chacun des huit coins :

- manchon annulaire nominal OD 38,0 / ID 22,2 mm ;
- enveloppe axiale utile du manchon : 14,0 mm, pour permettre ultérieurement une rainure de clavette de longueur d'étude 14 mm ; **aucune rainure n'est encore usinée** ;
- pilote étagé OD 39,2 mm, ID 22,2 mm, engagement axial nominal 2,0 mm dans la couronne du monobloc ;
- six ergots axiaux, rayon de pas 20,1 mm, profondeur radiale 1,0 mm et largeur tangentielle 2,5 mm ;
- six mortaises correspondantes, largeur tangentielle 2,7 mm, profondeur radiale de coupe 1,2 mm et surcourse axiale de 0,1 mm à chaque extrémité pour éviter un fond de coupe coplanaire.

Les cotes sont des paramètres nominaux d'exploration. Le jeu tangentiel nominal est de 0,10 mm par flanc si les pièces sont centrées ; il ne constitue pas une tolérance de fabrication.

## 3. Contrôles géométriques

| Contrôle | Résultat |
|---|---:|
| Coins construits | 8/8 |
| Manchons candidats fermés/manifold | 8/8 |
| Monoblocs candidats fermés/manifold | 8/8 |
| Arêtes non-manifold sur les 16 solides candidats | 0 |
| Intersections volumiques positives hub/monobloc | 0/8 au seuil 1e-7 mm³ |
| Plus grand volume d'intersection calculé | 3,97 × 10⁻¹⁴ mm³ (bruit numérique, sous le seuil) |
| Diamètre pilote nominal | 39,2 mm |
| Engagement axial du pilote | 2,0 mm |
| Longueur enveloppe du manchon | 14,0 mm |

Les intersections ont été évaluées par booléen Blender Exact sur des copies temporaires. Ce contrôle indique l'absence d'interférence volumique significative dans cette géométrie triangulée nominale ; il ne prouve ni contact porteur, ni pression, ni absence d'interférence sous tolérances.

## 4. Limites encore ouvertes

1. La rainure de clavette n'est pas modélisée ; la longueur 14 mm est seulement une enveloppe disponible.
2. La retenue axiale du moyeu et de l'arbre n'est pas définie.
3. La transmission de couple par six ergots suppose un partage d'effort non démontré ; le cas d'un seul ergot en prise demeure dimensionnant.
4. Les rayons de racine, concentrations de contrainte, pression locale, flexion du voile, matage, fatigue, matériaux et traitements ne sont pas qualifiés.
5. Aucun roulement, épaulement d'arbre fabricant, palier de sortie ou accouplement réel de motoréducteur n'est défini.
6. La géométrie de la couronne et des mortaises doit être revue avec les tolérances, le procédé de fabrication et les accès d'assemblage.

**ROB-02 reste `BLOCKED`.** Aucun couple, matériau, roulement, retenue, tolérance, fabrication, FEA ou fonctionnement chargé n'est approuvé.

## 5. Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_output_hub_six_lug_variant_v1.py
python3 -m pytest -q tests/test_mecanum_output_hub_six_lug_variant_v1.py
```

Artefacts :
- Générateur : `simulation/experiments/mechanical-design/build_compact_v2_mecanum_output_hub_six_lug_variant_v1.py`
- Variante : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_hub_six_lug_variant_v1.blend`
- Résultat : `simulation/results/compact_v2_mecanum_output_hub_six_lug_variant_v1.json`
- Tests : `tests/test_mecanum_output_hub_six_lug_variant_v1.py`
