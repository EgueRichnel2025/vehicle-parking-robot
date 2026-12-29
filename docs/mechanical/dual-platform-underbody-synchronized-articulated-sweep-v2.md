<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Écran synchronisé d'insertion et d'articulation CAO sous caisse — v2

**Date :** 29 décembre 2026  
**Statut du calcul :** `SYNCHRONIZED_ARTICULATED_SWEPT_INTERVAL_SCREEN_V2_PASSES_REFINED_PROXY_BOUNDS`  
**Décision d'ingénierie :** `NOT_RELEASED`  
**Travaux concernés :** VEH-04, INT-02, P0-02, ROB-01, ROB-02, MOB-01.

## 1. Objet du raffinement

La version v1 contrôlait 12 900 paires de maillages robot–obstacles et 2 400 intervalles d'articulation. Elle raffinait par BVH les intervalles de tubes dont la borne AABB était non positive, mais conservait directement les bornes AABB positives, même lorsqu'elles étaient quasi nulles. Le minimum v1 de `0,000011 mm` était donc une borne inférieure conservative issue d'une AABB, pas une mesure de proximité exacte entre le maillage et le tube.

La v2 conserve le calcul v1 et étend son raffinement aux intervalles d'articulation contre obstacles tubulaires dont la borne AABB positive est inférieure ou égale à **1,0 mm**. Ce seuil est uniquement un déclencheur de calcul supplémentaire. Il ne constitue ni une exigence de conception, ni une tolérance, ni un dégagement minimal acceptable.

Le raffinement utilise le même mécanisme de distance BVH maillage–axe de tube échantillonné, en retranchant le demi-espacement maximal des échantillons, le rayon du tube et la moitié de la borne de déplacement du maillage sur l'intervalle. Les bornes non positives restent subdivisées adaptativement.

## 2. Périmètre et couverture

La scène candidate demeure la variante à deux étages télescopiques, distincte de l'intégration V2 à coulisseau unique. Les sources et transformations sont vérifiées par leurs empreintes SHA-256 avant le calcul.

| Élément | Couverture v2 |
|---|---:|
| Maillages actifs des deux plateformes | 516 |
| Composants de soubassement proxy | 25 |
| Paires maillage–obstacle uniques | 12 900 |
| Intervalles d'articulation | 2 400 |
| Évaluations paire/intervalle d'articulation | 11 520 000 |
| Intervalles AABB tubulaires non positifs | 69 |
| Intervalles AABB tubulaires positifs ≤ 1 mm | 9 684 |
| Raffinements BVH initiaux | 9 753 |
| Raffinements BVH adaptatifs supplémentaires | 37 |
| Raffinements BVH au total | 9 790 |
| Paires finales avec borne non positive non résolue | **0** |

Les intervalles positifs au-dessus de 1 mm, les obstacles non tubulaires et la phase d'insertion rigide restent contrôlés au niveau AABB. Le présent rapport ne prétend donc pas avoir calculé un volume balayé exact de tous les maillages.

## 3. Résultats principaux

Le minimum final est de **0,036580 mm** pour `TELESCOPE_STAGE1_OUTER | Front | sx-1 sy+1` face au proxy `front_right_lower_arm_outer`, dans l'intervalle `[166,2 ; 166,3]`. Il provient du raffinement BVH adaptatif après subdivision d'un intervalle dont la première borne BVH était négative.

Le minimum de la famille `raised_arm_path` est `0,097434 mm`, également trop faible pour être considéré comme une marge mécanique utilisable. Les 9 684 intervalles positifs proches du seuil ont chacun reçu un raffinement BVH initial ; les 69 intervalles AABB tubulaires non positifs ont aussi été raffinés. Les 37 raffinements adaptatifs ont été exécutés et les contrôles automatisés du rapport passent tous.

La comparaison v1/v2 illustre l'effet du niveau de raffinement :

| Version | Borne inférieure minimale | Méthode du témoin |
|---|---:|---|
| v1 | 0,000011 mm | AABB balayée synchronisée |
| v2 | 0,036580 mm | BVH maillage–axe de tube, raffinement adaptatif |

Cette hausse ne signifie pas que le mécanisme possède désormais un dégagement acceptable. **0,036580 mm reste une quasi-coïncidence à l'échelle mécanique** et est inférieur à 0,1 mm. Le résultat reste conditionné par les géométries proxy, le modèle cinématique et les hypothèses de borne utilisées.

## 4. Limites et statut d'ingénierie

- Les 25 composants du soubassement sont des proxies estimés, pas une CAO OEM ou un relevé métrologique du véhicule installé.
- Les intervalles tube proches sont raffinés par BVH vers un axe de tube échantillonné ; ce calcul n'est pas un booléen exact de volume balayé maillage–maillage.
- Les bornes AABB positives au-dessus de 1 mm, les obstacles non tubulaires et la phase d'insertion rigide ne reçoivent pas ce raffinement BVH additionnel.
- Les 32 solides de contact pneu V6 restent parentés au rotor, et non à l'étage télescopique 2 ; leur suivi axial mécanique n'est toujours pas modélisé.
- Actionneur, paliers/liners, retenue des étages, anti-rotation, course sous charge et chemin de charge ne sont pas qualifiés.
- Suspension, déformation du pneu, irrégularité du sol, charge du véhicule, tolérances, déformation élastique et incertitude de mesure ne sont pas incluses.

En conséquence, `VEH-04` reste `BLOCKED`, `INT-02` reste `PARTIAL`, `ROB-02` et `MOB-01` restent `BLOCKED`, et `P0-02` / `ROB-01` restent `PARTIAL`. Aucune libération mécanique, fabrication, opération chargée ou autorisation de levage n'est accordée.

## 5. Reproductibilité

Depuis la racine du dépôt :

```bash
blender -b -t 2 --python cad/vehicle/tools/audit_dual_platform_underbody_synchronized_articulated_sweep_v2.py -- --near-zero-refinement-threshold-mm 1.0
python -m pytest -q tests/test_dual_platform_underbody_synchronized_articulated_sweep_v2.py
```

- Script : `cad/vehicle/tools/audit_dual_platform_underbody_synchronized_articulated_sweep_v2.py`
- Rapport : `cad/reports/vehicle/dual_platform_underbody_synchronized_articulated_sweep_v2.json`
- Test : `tests/test_dual_platform_underbody_synchronized_articulated_sweep_v2.py`
- Référence précédente : `docs/mechanical/dual-platform-underbody-synchronized-articulated-sweep-v1.md`
