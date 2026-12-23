# TR24×5 — réconciliation géométrique intégrée des trois interfaces

Date : 2026-12-23  
Statut : INTEGRATED_ENVELOPE_RECONCILIATION_ONLY_NO_SELECTION  
Décision : DO_NOT_SELECT_OR_FABRICATE_FROM_THIS_AUDIT

## Résultat

La jointure des trois études produit **45 combinaisons continues** : la section du montant est identique en haut et en bas, et la section de traverse de base est identique entre le raccord montant–base et le pied–sol.

| Observation d'enveloppe | Combinaisons concernées |
|---|---:|
| Intrusion du bout de traverse haute dans l'enveloppe du montant | 30 |
| Extrémités hautes non coplanaires | 18 |
| Interférence d'enveloppe au raccord montant–base | 30 |
| Traverse de base sous le plan de référence du sol | 15 |
| Recouvrement avec l'enveloppe visuelle de pied | 45 |
| Repères d'ancrage à l'intérieur du membre longitudinal | 45 |

## Ce que cette réconciliation clarifie

- Les trois études indépendantes peuvent désormais être lues comme des variantes de portique géométriquement continues, sans mélanger des montants ou traverses de sections différentes.
- Le pied reste le blocage géométrique majeur : les repères d'ancrage historiques ne sont pas des trous valides et demanderaient des pénétrations de paroi non définies.
- L'enveloppe de pied 160×650×20 mm intersecte les membres de base dans les trois familles étudiées ; elle ne doit donc pas être transformée en platine réelle sans redéfinir la géométrie.

## Limites

Les intersections signalées sont des intersections de boîtes extérieures, pas des volumes réels de matière. Ce résultat ne valide ni appui, ni assemblage, ni platine, ni ancrage, ni capacité. Les sections demeurent non sélectionnées. Les profils réels, rayons, tolérances, matériaux, détails de liaison, mesures de dalle et combinaisons de charges manquent toujours.

Aucune fabrication, aucun perçage et aucun chargement ne sont autorisés par ce rapport.

Fichiers reproductibles :
- JSON : simulation/results/tr24x5_bench_integrated_fitup_v1/tr24x5_bench_integrated_fitup_v1.json
- CSV : simulation/results/tr24x5_bench_integrated_fitup_v1/tr24x5_bench_integrated_fitup_v1.csv
- Générateur : simulation/experiments/mechanical-design/audit_tr24x5_bench_integrated_fitup_v1.py
