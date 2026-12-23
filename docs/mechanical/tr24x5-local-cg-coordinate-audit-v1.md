# TR24×5 — audit des CG locaux et des repères V1

Statut : `LOCAL_CGS_ESTABLISHED_CROSS_ASSEMBLY_TRANSFORM_BLOCKED_BY_GEOMETRY_MISMATCH`

## CG local du mécanisme de levage testé

Masse de groupe issue des inerties MJCF : **17.10 kg**.
- Position au niveau de levée q=0 : `[-0.205, 0.0, 119.508]` mm.
- Position à q=40 mm : `[-0.205, 0.0, 159.508]` mm.

Ce groupe comprend le corps `lift_carriage` (15 kg), six rouleaux (0,20 kg chacun) et deux suiveurs (0,45 kg chacun). C'est le sous-ensemble mobile du mécanisme simulé, pas le chariot horizontal de réglage excentré du banc.

## CG local du couple de vis

Masse d'enveloppe par vis : 1.971194 kg; paire : 3.942388 kg.
CG calculé dans le repère `SHAFT_BEARING_DETAIL_SCENE_GLOBAL_XYZ_MM` : `[-220.0, -27.565, 12.0]` mm.

La coordonnée axiale est une moyenne pondérée des volumes du noyau Ø18,5 mm et de la partie filetée représentée par un cylindre Ø24 mm.

## Incompatibilité géométrique avec le portique de banc

- Entraxe des axes de vis dans la CAO du banc : **280 mm**.
- Entraxe des axes de vis dans le module détaillé : **440 mm**.
- Écart : **160 mm**. Une transformation rigide ne peut pas changer une distance entre axes.
- Enveloppe de vis CAO du banc : 260 mm; noyau détaillé : 620 mm.

L'orientation de l'axe (Y dans le module détaillé, Z dans le banc) pourrait être tournée, mais l'entraxe incompatible bloque tout raccordement physique direct. Il faut choisir le module réel à tester et mettre à jour la maquette de banc en conséquence.

## Éléments encore sans CG de banc

Le chariot de réglage horizontal de la CAO du banc est une enveloppe de 170×190×64 mm, sans masse ni position de CG physique. Les CG locaux des vis et de l'arbre ne sont pas transférés au banc. Le CG global du portique assemblé reste inconnu.

## Décision

KEEP_LOCAL_CGS_IN_THEIR_SOURCE_FRAMES; DO_NOT_TRANSFER_TO_PORTAL_OR_COMBINE_ASSEMBLY_CG

Générateur : `simulation/experiments/mechanical-design/audit_tr24x5_local_cg_and_coordinate_frames_v1.py`.
Résultats : `simulation/results/tr24x5_local_cg_coordinate_audit_v1/`.
