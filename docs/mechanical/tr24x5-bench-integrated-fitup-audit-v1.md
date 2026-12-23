<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — réconciliation géométrique intégrée des trois interfaces

**Date :** 23 décembre 2026  
**Statut :** INTEGRATED_ENVELOPE_RECONCILIATION_ONLY_NO_SELECTION  
**Décision :** DO_NOT_SELECT_OR_FABRICATE_FROM_THIS_AUDIT

## 1. Objectif

Les trois études d'ajustage précédentes examinaient séparément le raccord traverse haute–montant, le raccord montant–traverse de base et le pied–sol. Cet audit les relie à l'échelle d'une même configuration de portique.

La jointure n'associe que des variantes continues : même section de montant entre le haut et le bas, puis même section de traverse de base entre le raccord inférieur et le pied. Elle évite de composer artificiellement un « portique » qui changerait de section au milieu d'un même élément.

## 2. Résultat

Les sources contiennent 15 variantes au raccord haut, 9 variantes montant–base et 3 variantes de pied. La réconciliation produit **45 combinaisons continues**. Les trois familles de sections et leurs orientations candidates sont conservées ; aucune section n'est retenue.

L'audit compte :
- 30 combinaisons avec interférence d'enveloppe au raccord montant–base ;
- 15 combinaisons où la traverse de base descend sous le plan de référence du sol ;
- 45 combinaisons où l'enveloppe visuelle héritée du pied recouvre l'enveloppe de la traverse de base ;
- 45 combinaisons où les anciens repères d'ancrage se trouvent à l'intérieur de l'enveloppe du membre longitudinal et nécessiteraient des pénétrations de paroi non définies.

Ces nombres comptent des variantes candidates, pas des défauts mesurés de pièces réelles. Les intersections sont celles des boîtes extérieures nominales.

## 3. Conséquence pour la suite de conception

Le point à résoudre en premier est l'interface pied–base : les repères cylindriques hérités ne sont pas des trous valides et l'enveloppe de platine 160×650×20 mm n'est pas compatible sans réconciliation de la position des membres. Il faut définir une vraie architecture de pied à partir de la géométrie réelle de l'atelier et de la dalle, puis contrôler son raccordement aux deux traverses de base.

La géométrie haut et bas devra ensuite être ajustée avec les rayons de coins et tolérances des profilés réellement fournis. Les sections restent des candidats de catalogue : aucune disponibilité locale, nuance de lot ou certification 3.1 n'est confirmée.

## 4. Fichiers reproductibles

- Générateur : simulation/experiments/mechanical-design/audit_tr24x5_bench_integrated_fitup_v1.py
- Rapport JSON : simulation/results/tr24x5_bench_integrated_fitup_v1/tr24x5_bench_integrated_fitup_v1.json
- Tableau CSV : simulation/results/tr24x5_bench_integrated_fitup_v1/tr24x5_bench_integrated_fitup_v1.csv
- Rapport Markdown : simulation/results/tr24x5_bench_integrated_fitup_v1/tr24x5_bench_integrated_fitup_v1.md
- Tests : tests/test_tr24x5_bench_integrated_fitup_v1.py

Reproduction :

~~~bash
python3 simulation/experiments/mechanical-design/audit_tr24x5_bench_integrated_fitup_v1.py
pytest -q tests/test_tr24x5_bench_integrated_fitup_v1.py
~~~

## 5. Limites

Cet audit n'effectue ni coupe/cope booléen, ni analyse de contact ou d'appui, ni calcul de résistance, ni dimensionnement de soudure, boulon, platine ou ancrage. Il n'intègre pas les rayons de coins, tolérances réelles, matériaux certifiés, combinaisons de charges, dalle/ferraillage ou FEA locale. Il ne remplace pas une revue indépendante.

**Aucune fabrication, aucun perçage et aucun chargement ne sont autorisés par ce document.**
