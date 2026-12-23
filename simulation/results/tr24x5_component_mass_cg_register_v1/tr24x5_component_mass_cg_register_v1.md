# Registre des masses et centres de gravité TR24×5 — V1

Statut : `FRAME_MEMBER_GROUP_CG_ESTABLISHED_OTHER_ASSEMBLY_CG_OPEN`

## Résultat exploitable

- Masse théorique des seuls tubes du portique : 41.85 à 89.04 kg.
- CG X : -0.000000 à 0.000000 mm.
- CG Y : 0.000000 à 0.000000 mm.
- CG Z : 320.790 à 547.005 mm.
- Calcul basé sur 162 cas de poids propre et 27 combinaisons de sections.
- Cas CG Z minimal : `pinned|RHS_80x60x4|SHS_60x60x4|SHS_80x80x5|ex-120`.
- Cas CG Z maximal : `pinned|RHS_100x80x5|SHS_100x100x6|SHS_50x50x4|ex-120`.

## Centres des groupes de membres idéalisés

| Groupe | CG X (mm) | CG Y (mm) | CG Z (mm) | Masse min–max (kg) |
|---|---:|---:|---:|---:|
| FRAME_BASE_X_MEMBERS | 0.0 | 0.0 | 35.0 | 11.56–23.55 |
| FRAME_BASE_Y_MEMBERS | 0.0 | 0.0 | 35.0 | 6.82–13.89 |
| FRAME_COLUMN_MEMBERS | 0.0 | 0.0 | 600.0 | 15.19–38.25 |
| FRAME_CROSSHEAD_MEMBERS | 0.0 | 0.0 | 1100.0 | 8.29–13.34 |

## Ce qui reste inconnu

Le CG de l'assemblage complet n'est pas établi. Le groupe mobile de 17,1 kg est une hypothèse de masse, mais son CG réel est inconnu. Les masses des paliers, capteurs, carters, engrenages, accouplements, écrous, actionneur, platines, ancrages, câbles et accessoires sont absentes ou incomplètes.

Les centres d'enveloppes du fichier CAO sont exportés comme marqueurs de packaging séparés. Ils ne sont jamais injectés comme centres de gravité physiques. Le modèle de vis utilise un axe local Y alors que la CAO place des axes de vis verticaux; la transformation de repère n'étant pas documentée, aucun CG global des vis n'est attribué.

## Décision

Utiliser les CG des groupes de tubes uniquement pour le calcul de poids propre du portique. Ne pas utiliser ce registre pour annoncer la masse totale ou le CG complet du banc, ni pour autoriser une fabrication ou un essai physique.
