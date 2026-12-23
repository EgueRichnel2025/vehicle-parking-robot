# TR24×5 — enveloppe des réactions aux quatre pieds

**Statut :** `SIMULTANEOUS_SUPPORT_REACTION_EXTRACTION_ONLY_NO_ANCHOR_DESIGN`  
**Charge de référence :** 7 063,2 N (cas historique de 720 kg) ; hors poids propre et tare.

## Méthode

L'extraction conserve 162 états simultanés du balayage principal, soit 648 lignes pied/état. Les états 1,5× et 2,0× du balayage ont été exclus de cette enveloppe de référence ; ils restent des sensibilités, pas des coefficients de calcul. Les deux conditions d'appui sont séparées.
Chaque état conserve les quatre réactions ensemble. Les extrema composante par composante sont fournis avec leur identifiant d'état ; ils ne doivent pas être recombinés en un vecteur artificiel.

## Enveloppe verticale par pied

| Condition d'appui | Pied | Réaction verticale min. | Réaction verticale max. | Résultante de force max. | Moment résultant max. |
|---|---|---:|---:|---:|---:|
| pinned | front_left | 1.315 kN | 2.217 kN | 2.246 kN | 0.0 N·m |
| pinned | front_right | 1.315 kN | 2.217 kN | 2.246 kN | 0.0 N·m |
| pinned | rear_right | 1.315 kN | 2.217 kN | 2.246 kN | 0.0 N·m |
| pinned | rear_left | 1.315 kN | 2.217 kN | 2.246 kN | 0.0 N·m |
| fixed | front_left | 1.244 kN | 2.287 kN | 2.320 kN | 317.1 N·m |
| fixed | front_right | 1.244 kN | 2.287 kN | 2.320 kN | 317.1 N·m |
| fixed | rear_right | 1.244 kN | 2.287 kN | 2.320 kN | 317.1 N·m |
| fixed | rear_left | 1.244 kN | 2.287 kN | 2.320 kN | 317.1 N·m |

## Sensibilité séparée à l'excentricité transversale

Le fichier de sensibilité existant utilise une section de référence unique et un couple nodal équivalent pour ±50 mm en Y. Il ne représente pas un support physique d'actionneur. Ces valeurs ne sont pas fusionnées à l'enveloppe principale.

| Condition | Réaction verticale min. parmi les pieds | Réaction verticale max. parmi les pieds |
|---|---:|---:|
| pinned | 0.998 kN | 2.554 kN |
| fixed | 0.823 kN | 2.738 kN |

## Interprétation et limites

- `pinned` : translations bloquées aux quatre points, rotations libres ; les moments de réaction sont nuls par construction.
- `fixed` : six degrés de liberté bloqués à chaque point ; les moments calculés sont des réactions de maintien rotationnel idéalisé, pas des efforts directement applicables à un groupe d'ancrages.
- Aucun poids propre, masse mobile, tare, effort de transmission, frottement, arrêt d'urgence, blocage ou cas d'épreuve n'est inclus.
- Aucune platine, soudure, boulon, cale, contact au sol, dalle ou ancre n'est modélisé.
- Les profils sont des variantes candidates non sélectionnées. Les réactions ne sont donc pas une base d'achat ou de fabrication.
- L'absence de réaction verticale négative dans ces cas limités ne prouve pas l'absence de décollement dans le système réel.

## Décision

Cette extraction améliore la traçabilité des efforts transmis au niveau des quatre points de support. Elle ne dimensionne pas les pieds ou les ancrages et n'autorise ni perçage, ni fabrication, ni mise en charge. Il faut d'abord établir les masses réelles, les scénarios approuvés et leurs simultanéités, puis remplacer les appuis idéalisés par un modèle revu de platine/contact/ancrage sur dalle relevée.

Générateur : `simulation/experiments/mechanical-design/extract_tr24x5_support_reaction_envelope_v1.py`
CSV simultané : `tr24x5_support_reaction_simultaneous_cases_v1.csv`
JSON : `tr24x5_support_reaction_envelope_v1.json`
