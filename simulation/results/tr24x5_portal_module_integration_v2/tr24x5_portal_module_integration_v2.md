# TR24×5 — intégration candidate du module V3 dans le portique V3

Statut : `GEOMETRIC_PACKAGING_CANDIDATE_WITH_RELIEF_STRUCTURAL_RECALCULATION_REQUIRED`

## Géométrie fonctionnelle conservée

- Appuis de mesure : entraxe 280 mm suivant X.
- Vis TR24×5 : entraxe 440 mm suivant Y ; axes parallèles à X.
- Les deux directions restent perpendiculaires. Les axes des vis et l'arbre transversal ne sont pas déplacés.

## Correction du conflit avec le réducteur

La plaque source avait un dessus à Z=96 mm et le réducteur commençait à Z=92 mm : interférence nominale de 4 mm.
La V3 propose une réservation ouverte sur le bord X positif, de 102 × 90 mm et 6,1 mm de profondeur.
Le jeu vertical géométrique candidat est d'environ 2,1 mm et l'épaisseur locale résiduelle d'environ 13,9 mm.
Cette réservation est un changement d'interface proposé ; elle n'est pas présente dans le modèle source module V3.

## Correction du débord

La profondeur de base passe de 650 à 680 mm et la largeur des longerons de 50 à 80 mm.
Les centres des longerons restent à Y=±300 mm ; les pieds 42 × 42 mm restent centrés sur ces longerons.
La limite extérieure des longerons atteint Y=±340 mm, au droit des bords de la plaque : débord nominal nul.

## Recalculs obligatoires

Les résultats du cadre V2 (section de base 50 mm et profondeur 650 mm) ne valident pas cette V3.
Il faut recalculer le portique avec un candidat RHS 80×50×4, la nouvelle portée transversale, la plaque avec sa réservation, les réactions d'appui et les ancrages.
Aucun SWL, charge d'épreuve, dimensionnement de liaison ou autorisation d'essai n'est établi.
