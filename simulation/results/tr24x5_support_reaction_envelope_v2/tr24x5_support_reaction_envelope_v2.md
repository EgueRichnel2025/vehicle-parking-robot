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

- Seuls les membres RHS/SHS idéalisés du portique ont leur poids propre inclus; le module, l'entraînement, l'actionneur, le chariot de réglage, les cellules, plaques de base, soudures, boulons, ancrages, éprouvette et câbles sont exclus.
- La charge appliquée reste la référence historique de 7063,2 N; ce n'est ni une charge d'essai approuvée ni une charge de service admissible.
- Les quatre réactions sont des sorties simultanées du modèle poutres; ne pas recombiner les extrema indépendants des composantes en un cas fictif.
- Les conditions pinned/fixed sont idéalisées. Le contact de plaque, les groupes d'ancrages, le béton, la raideur des assemblages, le flambement local et la conception des liaisons ne sont pas étudiés.
- La plaque du module V2 déborde de 15 mm au-delà de l'empreinte nominale du bâti de chaque côté; l'ajustage physique et le chemin d'effort restent à revoir. L'enveloppe du réducteur central pénètre aussi de 4 mm dans la plaque.
- Aucune capacité structurelle, libération de fabrication, conception d'ancrage ou autorisation de mise en charge n'est délivrée.

Générateur : `simulation/experiments/mechanical-design/extract_tr24x5_support_reaction_envelope_v2.py`.
Résultats : `simulation/results/tr24x5_support_reaction_envelope_v2/`.
