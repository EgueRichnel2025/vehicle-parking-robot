# TR24×5 — intégration candidate du module V3 dans le portique V2

Statut : `RIGID_PLAN_TRANSFORM_FOUND_MOUNTING_GEOMETRY_CANDIDATE_NOT_RELEASED`

## Distinction des deux entraxes

- Appuis des cellules de mesure : 280 mm, suivant X.
- Axes des deux vis TR24×5 : 440 mm, suivant Y après orientation du module.
- Les axes sont perpendiculaires : les deux entraxes coexistent et ne doivent pas être confondus.

## Transformation candidate

Rotation de +90° autour de Z, puis translation : `(-100, +220, +128) mm`.

`X_portail = -Y_module - 100`  
`Y_portail = X_module + 220`  
`Z_portail = Z_module + 128`

Axes des vis (points de référence) : `[[190.0, -220.0, 140.0], [190.0, 220.0, 140.0]]` mm. Les deux axes sont parallèles à X et dirigés vers -X.
Arbre transversal : axe Y, point de référence `[163.0, 0.0, 140.0]` mm, longueur 516,5 mm.

## Montage de la plaque du module

Encombrement transformé de la plaque : X `[-395.0, 395.0]` mm, Y `[-340.0, 340.0]` mm.
Pieds transformés : `[[355.0, -300.0, 68.0], [-355.0, -300.0, 68.0], [355.0, 300.0, 68.0], [-355.0, 300.0, 68.0]]` mm.
Longerons candidats du portique : centres Y = `[-300.0, 300.0]` mm, largeur 50 mm.
Le débord de la plaque est de **15.0 mm par côté** au-delà de l'enveloppe Y ±325 mm.
L'enveloppe du réducteur central pénètre de **4.0 mm** dans la plaque de fondation en Z.
Recouvrement transversal minimal pied/longeron : 42.0 mm; la largeur du pied est 42 mm.

## Vérifications

- screw_x_bounds_inside_portal_frame : `True`
- crossshaft_y_bounds_inside_portal_frame : `True`
- feet_fully_within_50mm_rail_width : `True`
- module_plate_fits_650mm_base_depth : `False`
- central_reducer_clear_of_module_plate : `False`

## Conclusion

USE_AS_CANDIDATE_LAYOUT_ONLY; plate overhangs the nominal base by 15 mm per side and the reducer envelope intrudes 4 mm into the plate; both packaging issues require correction before interface design, with no structural connection or load rating implied.

La V2 CAO conserve la portée de mesure 280 mm, sépare les axes des vis et oriente le module V3 selon cette transformation. L'intégration du chemin de charge entre appuis de mesure et cassettes de levage reste à détailler. Aucune section, liaison, soudure, visserie, charge admissible ou ancrage n'est libéré.

Générateur : `simulation/experiments/mechanical-design/audit_tr24x5_portal_module_integration_v1.py`.
Résultats : `simulation/results/tr24x5_portal_module_integration_v1/`.
