# Compact V2 — écran de demande en flexion des entretoises inboard Mecanum

**Statut :** `IDEALIZED_STANDOFF_CANTILEVER_DEMAND_SCREEN_NOT_STRUCTURAL_VALIDATION`  
**Périmètre :** 144 entretoises coniques de support des cartouches de galets, géométrie de la scène V3 courante.

## Pourquoi cet écran

La chaîne d'efforts V3 fait passer la réaction de chaque cartouche inboard par une entretoise conique jusqu'à la face intérieure de la flasque. L'audit de géométrie signale une paroi radiale locale minimale de **0,2883 mm** à l'extrémité coupée obliquement. La réaction maximale par cartouche issue du contact rigide phase-résolu est d'environ **933 N** dans le cas avant provisoire à 1,0×. Cette interface est un verrou critique et ne doit pas être assimilée à une simple entretoise sans charge.

## Méthode

Le nouvel audit joint les rapports de chemin d'efforts et de charge phase-résolue uniquement si leurs SHA-256 de scène Blender concordent. Il traite chaque réaction de cartouche comme une force transverse appliquée à l'extrémité libre d'une poutre en porte-à-faux encastrée idéalement sur la flasque.

La section est une couronne circulaire à alésage constant Ø8,0885 mm, avec diamètre extérieur linéairement variable de Ø12 mm côté cartouche à Ø10 mm côté flasque, sur 6,4912 mm. La contrainte nominale est évaluée le long de la poutre ; la flèche est calculée par intégration Euler-Bernoulli avec une inertie variable. Module d'Young utilisé pour la sensibilité : 200 GPa, non sélectionné.

## Résultats de sensibilité

Pour le cas avant provisoire, le contact MuJoCo place presque toute la réaction sur un galet dans la plupart des phases. Chaque entretoise d'extrémité reprend alors approximativement la moitié de la réaction du galet :

| Facteur dynamique | Réaction max/cartouche | Contrainte nominale max du modèle | Flèche de bout max |
|---:|---:|---:|---:|
| 1,0× | 932,98 N | 107,85 MPa | 0,00114 mm |
| 1,5× | 1 399,47 N | 161,78 MPa | 0,00171 mm |
| 2,0× | 1 865,96 N | 215,70 MPa | 0,00228 mm |

Le cas maximal est la phase 19,5°, chiralité RIGHT, charge avant provisoire, galet 6. Chaque facteur couvre 328 lignes de charge actives (324 cas de contact, avec les quatre transferts symétriques comptant deux galets). Les valeurs détaillées et flèches figurent dans `simulation/results/compact_v2_mecanum_standoff_bending_demand_v1.json` ; les lignes de détail sont dans le CSV associé.

## Limites impératives

- La charge de roue est une hypothèse synthétique, pas une mesure.
- Le contact amont est un modèle rigide statique ; il ne valide ni la distribution réelle des pressions ni les chocs.
- La poutre idéalisée ne représente pas l'extrémité coupée obliquement et sa paroi locale minimale de 0,2883 mm ; la section circulaire est donc une simplification potentiellement non conservative pour la zone de raccord.
- L'encastrement parfait ignore la flexibilité de la flasque, le contact, les vis/soudures, le matage, les concentrations de contrainte, le flambement et la fatigue.
- Aucune matière, admissible, roulement, liaison, FEA ou preuve physique n'est sélectionné ou validé.

Cet écran sert à hiérarchiser les travaux et non à accepter la géométrie. Il ne ferme pas le chemin d'efforts, ne débloque pas `ROB-02` ou `MOB-01` et n'autorise ni fabrication ni mouvement chargé.

## Reproduction

```bash
python3 simulation/experiments/mechanical-design/audit_compact_v2_mecanum_standoff_bending_demand_v1.py
python3 -m pytest -q tests/test_mecanum_standoff_bending_demand_v1.py
```
