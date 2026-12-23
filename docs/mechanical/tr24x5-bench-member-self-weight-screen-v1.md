<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — poids propre des membres du portique d'essai

**Date :** 23 décembre 2026  
**Statut :** `MEMBER_SELF_WEIGHT_SCREEN_ONLY_NO_STRUCTURAL_RELEASE`  
**Configuration :** portique d'essai du système de levage à deux vis TR24×5, modèle poutres 3D V2 avec déports rigides.

## 1. Objectif

L'avant-métré géométrique existant fournit les longueurs physiques des membres et leurs masses théoriques individuelles. Cette étude ajoute leur poids propre au modèle 3D V2 afin de quantifier son effet sur les réactions des quatre pieds. Elle ne remplace ni les masses catalogue des fournisseurs, ni une pesée du bâti assemblé.

## 2. Hypothèses de masse

La masse linéique est obtenue à partir de l'aire idéale à coins vifs du profil RHS/SHS :

`A = B × H − (B − 2t) × (H − 2t)`  
`m' = A × 10⁻⁶ × 7 850 kg/m³`

La densité de 7 850 kg/m³ et l'accélération de 9,80665 m/s² sont des hypothèses nominales. Le poids propre est distribué uniformément sur chaque membre physique, puis transformé en charges nodales cohérentes d'élément Euler–Bernoulli à travers les déports rigides du modèle V2. Les traverses transversales sont physiques et continues ; leur séparation au droit des montants reste une subdivision analytique du modèle.

Le balayage croise les 3 options de traverse supérieure, les 3 options de montants, les 3 options de grille de base, les deux conditions idéalisées `pinned`/`fixed` et les trois positions de charge X (−120, 0, +120 mm) : **162 états**.

Pour chaque état, deux solutions sont comparées : charge utile historique seule, puis charge utile et poids propre des membres. Leur différence donne l'incrément de réaction attribuable au poids propre dans ce modèle linéaire.

## 3. Résultats

| Grandeur | Minimum | Maximum |
|---|---:|---:|
| Masse théorique des seuls membres rectilignes | 41,85 kg | 89,04 kg |
| Poids propre des membres | 410,5 N | 873,2 N |
| Part de la charge verticale historique de 7 063,2 N | 5,8 % | 12,4 % |
| Réaction verticale combinée par pied, parmi tous les états | 1,405 kN | 2,485 kN |

Le minimum correspond au groupe RHS 80×60×4 / SHS 60×60×4 pour les montants / SHS 50×50×4 pour la base. Le maximum correspond à RHS 100×80×5 / SHS 100×100×6 / SHS 80×80×5. Ces groupes sont des combinaisons de profils candidats, pas des sélections.

Les masses par famille de membres sont :

| Famille | Masse minimale | Masse maximale |
|---|---:|---:|
| Traverse supérieure | 8,29 kg | 13,35 kg |
| Deux montants | 15,19 kg | 38,25 kg |
| Deux longerons de base | 11,56 kg | 23,55 kg |
| Deux traverses transversales de base | 6,82 kg | 13,89 kg |

La réaction verticale combinée reste en équilibre avec la charge utile et le poids des membres pour chacun des 162 états. Les résidus globaux de force et de moment passent les tolérances de vérification du script.

## 4. Portée et limites

La charge utile de 7 063,2 N provient du cas historique de 720 kg. Elle n'est pas une capacité nominale ou une charge d'essai validée.

La masse estimée n'inclut que les membres rectilignes du portique : aucune platine, oreille, gousset, diaphragme, renfort, soudure, boulon, ancre, capteur, câble, moteur, réducteur, vis, écrou, chariot, support d'actionneur, accessoire ou fixture n'est inclus.

La géométrie des profils est idéale et ignore les rayons d'angle, coutures, tolérances d'épaisseur, masses commerciales réelles, revêtement et surépaisseurs. La densité n'est pas confirmée par certificat matière. Les sections ne sont pas sélectionnées.

Le modèle reste une analyse de poutres Euler–Bernoulli linéaire, avec nœuds rigides et appuis `pinned`/`fixed` idéalisés. Il ne modélise pas la dalle, le contact, le décollement, la flexibilité des platines, les groupes d'ancrages ou les assemblages réels. Les efforts d'extrémité ne récupèrent pas à eux seuls les maxima de moment entre les extrémités des membres chargés uniformément ; aucune vérification de contrainte locale n'est libérée par cette étude.

## 5. Décision

Le poids propre des membres peut représenter environ 5,8 à 12,4 % de la charge utile historique selon les combinaisons de profils candidates. Il doit donc être pris en compte dans les prochaines analyses, mais la masse réelle du portique reste inconnue.

La suite consiste à établir l'inventaire massique des éléments omis (entraînement, vis/écrous, chariot, supports, instrumentation, câbles, fixtures et accessoires), à localiser leurs centres de gravité, puis à remplacer les hypothèses par les masses catalogue confirmées et une pesée du bâti assemblé.

Aucune section, masse réelle, capacité, ancre ou platine n'est validée. Aucun achat, perçage, fabrication ou chargement n'est autorisé par ce document.

## 6. Fichiers et reproduction

- Modèle V2 avec chargement optionnel du poids propre : `simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v2.py`
- Écran : `simulation/experiments/mechanical-design/screen_tr24x5_bench_self_weight_v1.py`
- JSON : `simulation/results/tr24x5_bench_self_weight_v1/tr24x5_bench_self_weight_v1.json`
- CSV (648 lignes pied/état) : `simulation/results/tr24x5_bench_self_weight_v1/tr24x5_bench_self_weight_support_cases_v1.csv`
- Tests : `tests/test_tr24x5_bench_self_weight_v1.py`
