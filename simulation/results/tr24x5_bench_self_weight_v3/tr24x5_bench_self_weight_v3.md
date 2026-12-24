# TR24×5 — écran du poids propre des membres du portique d'essai

**Statut :** `MEMBER_SELF_WEIGHT_SCREEN_ONLY_NO_STRUCTURAL_RELEASE`  
**Base :** modèle 3D V2 avec déports rigides et profils RHS/SHS candidats ; charge verticale historique de 7 063,2 N (720 kg), non homologuée.

## Méthode

La masse de chaque profil est calculée avec l'aire nominale à coins vifs du modèle et une densité supposée de 7 850 kg/m³. Le poids propre est appliqué comme charge linéique uniforme sur chaque membre physique, transformée en charges nodales cohérentes à travers les déports rigides. Chaque cas est résolu une fois sans poids propre et une fois avec ; la différence isole son incrément par superposition linéaire.

Le balayage comprend 162 états : 27 combinaisons de sections × 2 conditions idéalisées de support × 3 excentricités X.

## Résultats de masse propre

- Masse théorique des seuls membres : 49.23 à 81.56 kg.
- Poids propre correspondant : 482.7 à 799.8 N.
- Part du cas de charge historique 720 kg : 6.8 à 11.3 %.
- Réaction verticale combinée minimale/maximale parmi les quatre appuis et tous les cas : 1.422 à 2.448 kN.

## Par famille de membre

| Famille | Masse minimale | Masse maximale |
|---|---:|---:|
| crosshead | 8.29 kg | 13.34 kg |
| column | 15.19 kg | 38.25 kg |
| base_x | 15.32 kg | 17.84 kg |
| base_y | 10.42 kg | 12.13 kg |

## Validation numérique

- Équilibre vertical de tous les cas : OK.
- Équilibre global force/moment de tous les cas : OK.
- Les vecteurs complets des quatre pieds, leur incrément dû au poids propre et les identifiants de cas sont conservés dans le CSV.

## Limites

La masse ne comprend que les membres rectilignes : aucune platine, oreille, gousset, soudure, boulon, ancre, capteur, câble, moteur, réducteur, vis, écrou, chariot, accessoire ou bâti d'instrumentation. La densité est une hypothèse, les profils sont des alternatives et aucune section n'est sélectionnée. Le cas de 720 kg est historique et ne constitue pas une capacité nominale.
Le modèle reste linéaire et à poutres, avec joints rigides et deux idéalisations de support. Il ne modélise ni dalle, ni contact, ni perte de contact, ni ancrage. Les efforts d'extrémité issus de la charge répartie ne constituent pas un calcul de contrainte locale ou une récupération complète du moment maximal entre les extrémités.

## Décision

Cette étude quantifie l'effet du poids propre des profilés candidats dans le modèle V2 ; elle ne fournit pas la masse réelle du portique. La prochaine mise à jour devra intégrer les masses catalogue confirmées et peser la structure réelle, puis inventorier séparément l'entraînement, les composants mobiles, les capteurs, les câbles et les accessoires. Aucun calcul d'ancrage, perçage, fabrication ou chargement n'est autorisé par ce rapport.

Générateur : `simulation/experiments/mechanical-design/screen_tr24x5_bench_self_weight_v3.py`
CSV : `simulation/results/tr24x5_bench_self_weight_v3/tr24x5_bench_self_weight_support_cases_v3.csv`
JSON : `simulation/results/tr24x5_bench_self_weight_v3/tr24x5_bench_self_weight_v3.json`
