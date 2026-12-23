# TR24×5 — audit des CG locaux et des repères V1

Statut : `LOCAL_CGS_ESTABLISHED_CANDIDATE_PORTAL_TRANSFORM_FOUND_ASSEMBLY_CG_OPEN`

## CG local du mécanisme de levage testé

Masse de groupe issue des inerties MJCF : **17.10 kg**.
- Position au niveau de levée q=0 : `[-0.205, 0.0, 119.508]` mm.
- Position à q=40 mm : `[-0.205, 0.0, 159.508]` mm.

Ce groupe comprend le corps `lift_carriage` (15 kg), six rouleaux (0,20 kg chacun) et deux suiveurs (0,45 kg chacun). C'est le sous-ensemble mobile du mécanisme simulé, pas le chariot horizontal de réglage excentré du banc.

## CG local du couple de vis

Masse d'enveloppe par vis : 1.971194 kg; paire : 3.942388 kg.
CG calculé dans le repère `SHAFT_BEARING_DETAIL_SCENE_GLOBAL_XYZ_MM` : `[-220.0, -27.565, 12.0]` mm.

La coordonnée axiale est une moyenne pondérée des volumes du noyau Ø18,5 mm et de la partie filetée représentée par un cylindre Ø24 mm.

## Intégration géométrique candidate dans le portique

- Portée des appuis métrologiques : **280 mm**, axe X.
- Entraxe des vis du module : **440 mm**, axe Y.
- Les deux dimensions sont perpendiculaires et coexistent après une rotation de 90° autour de Z.
- Axe des vis transformé vers le portique : `[-1.0, 0.0, 0.0]`; longueur 620 mm.

Transformation candidate : rotation Z +90°, translation (-100, +220, +128) mm. Les CG locaux des vis, de l'arbre transversal et de l'arbre d'entrée ont des coordonnées candidates dans le repère du portique; elles ne constituent pas un CG global d'assemblage.

## Éléments encore sans CG de banc

Le chariot de réglage horizontal de la CAO du banc est une enveloppe de 170×190×64 mm, sans masse ni position de CG physique. Les CG des vis et de l'arbre sont transférés comme coordonnées candidates de packaging via la transformation nominale V2. La plaque du module déborde de 15 mm par côté en profondeur; le chemin d'effort détaillé entre les appuis des cellules et les cassettes n'est pas encore clos. Le CG global du portique assemblé reste inconnu.

## Décision

USE_CANDIDATE_RIGID_TRANSFORM_FOR_PACKAGING_REVIEW; KEEP_COMPLETE_ASSEMBLY_CG_UNRESOLVED

Générateur : `simulation/experiments/mechanical-design/audit_tr24x5_local_cg_and_coordinate_frames_v1.py`.
Résultats : `simulation/results/tr24x5_local_cg_coordinate_audit_v1/`.
