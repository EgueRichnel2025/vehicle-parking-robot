# Registre des masses et centres de gravité TR24×5 — V1

Statut : `FRAME_MEMBER_GROUP_CG_ESTABLISHED_OTHER_ASSEMBLY_CG_OPEN`

## Résultat exploitable

- Masse théorique des seuls tubes du portique : 42.55 à 90.46 kg.
- CG X : -0.000000 à 0.000000 mm.
- CG Y : 0.000000 à 0.000000 mm.
- CG Z : 314.312 à 541.981 mm.
- Calcul basé sur 162 cas de poids propre et 27 combinaisons de sections.
- Cas CG Z minimal : `pinned|RHS_80x60x4|SHS_60x60x4|SHS_80x80x5|ex-120`.
- Cas CG Z maximal : `pinned|RHS_100x80x5|SHS_100x100x6|SHS_50x50x4|ex-120`.

## Centres des groupes de membres idéalisés

| Groupe | CG X (mm) | CG Y (mm) | CG Z (mm) | Masse min–max (kg) |
|---|---:|---:|---:|---:|
| FRAME_BASE_X_MEMBERS | 0.0 | 0.0 | 35.0 | 11.56–23.55 |
| FRAME_BASE_Y_MEMBERS | 0.0 | 0.0 | 35.0 | 7.51–15.31 |
| FRAME_COLUMN_MEMBERS | 0.0 | 0.0 | 600.0 | 15.19–38.25 |
| FRAME_CROSSHEAD_MEMBERS | 0.0 | 0.0 | 1100.0 | 8.29–13.34 |

## Centroïdes candidats des arbres intégrés — V2

| Sous-ensemble | CG candidat X, Y, Z (mm) | Base |
|---|---:|---|
| Paire d'enveloppes de vis TR24×5 | (-72.435; 0.000; 140.000) | enveloppe cylindrique pleine transformée par Rz(+90°) |
| Barre principale d'arbre transversal V3 | (163.000; 0.000; 140.000) | barre pleine Ø18 × 516,5 mm |

Ces coordonnées sont des centroïdes géométriques candidats transformés dans le repère du portique V2. Elles n'incluent pas tous les composants de transmission et ne sont pas des mesures de pièces réelles.

## Ce qui reste inconnu

Le CG de l'assemblage complet n'est pas établi. Le groupe mobile de 17,1 kg appartient au mécanisme de levage simulé; son CG local est connu dans le modèle MuJoCo mais il n'est pas transféré dans le repère du banc. Les masses des paliers, capteurs, carters, engrenages, accouplements, écrous, actionneur, chariot de réglage, platines, ancrages, câbles et accessoires sont absentes ou incomplètes.

Les centres d'enveloppes de packaging CAO restent séparés des centres de gravité des pièces physiques. La plaque du module V2 déborde de 15 mm par côté en profondeur; le fit-up et le chemin d'effort restent à traiter. Le CG global du banc reste inconnu.

## Décision

Utiliser les CG des groupes de tubes pour le poids propre et les CG transformés des arbres uniquement pour le packaging V2. Ne pas utiliser ce registre pour annoncer la masse totale ou le CG complet du banc, ni pour autoriser une fabrication ou un essai physique.
