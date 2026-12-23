# TR24×5 — réactions simultanées aux quatre pieds V2

Statut : `INTEGRATED_PORTAL_V2_SIMULTANEOUS_REACTIONS_WITH_MEMBER_SELF_WEIGHT_NO_ANCHOR_RELEASE`

## Modèle

162 cas : 27 combinaisons de sections × deux conditions d'appui × trois excentricités. La nouvelle implantation V2 place les longerons à Y=±300 mm et porte la plaque du module sur quatre pieds transformés. Le poids propre des seuls membres du portique est inclus.

Positions des pieds : `{'front_left': [-470.0, -300.0, 5.0], 'front_right': [470.0, -300.0, 5.0], 'rear_right': [470.0, 300.0, 5.0], 'rear_left': [-470.0, 300.0, 5.0]}` mm.
Réactions verticales : 1408.3 à 2486.9 N.
Équilibre vertical maximal : 6.276e-11 N.
Résidu force global maximal : 1.832e-10 N.
Résidu moment global maximal : 4.570e-11 N·m.

## Extrêmes par pied et par condition

Les vecteurs de réaction complets restent disponibles dans le JSON/CSV avec leurs identifiants de cas; ne pas recombiner les extrêmes composante par composante.

## Limites

- Only the idealized RHS/SHS portal members have self-weight; module, drive, actuator, measurement carriage, load cells, base plates, welds, bolts, anchors, fixture and cables are excluded.
- The payload remains the historical 7063.2 N reference, not an approved test load or safe working load.
- Four reactions are simultaneous beam-model outputs; do not recombine independent component extrema into a fictitious load case.
- Pinned/fixed remain idealized boundary conditions. No plate contact, anchor-group, concrete, joint stiffness, local buckling or connection design is included.
- The V2 module plate has a 15 mm overhang beyond the nominal base footprint; physical fit-up and load path review remain open.
- No structural rating, fabrication release, anchor design or physical loading permission is provided.

Générateur : `simulation/experiments/mechanical-design/extract_tr24x5_support_reaction_envelope_v2.py`.
Résultats : `simulation/results/tr24x5_support_reaction_envelope_v2/`.
