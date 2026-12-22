<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — seuil d'excentricité NU202 recalculé directement sur une grille de 0,5 mm

**Date :** 22 décembre 2026  
**Statut :** `DIRECT_0P5MM_ECCENTRICITY_GRID_NU202_MINIMUM_LOAD_SCREEN_NOT_DESIGN_RELEASE`  
**Référence de calcul :** calculateur signé V4 ; frottement nominal supposé `μ gauche = μ droite = 0,12`.

## 1. Objectif

L'étude `tr24x5-nu202-eccentricity-threshold-v1.md` estimait les excentricités de franchissement du critère de charge minimale NU202 par interpolation linéaire entre quelques scénarios V4. Cette V1 remplace cette interpolation par des évaluations directes à chaque point d'une grille de 0,5 mm.

Le balayage couvre toute la demi-largeur de pneu, de −97,5 à +97,5 mm, dans les deux directions. À chaque point, le programme recalcule les réactions des deux appuis, les couples TR24×5, les efforts des engrenages coniques et les réponses de l'arbre pour les quatre combinaisons de signes radiaux. Les limites de modèle V4 restent applicables.

## 2. Méthode

Le script utilise directement `evaluate_split()` du modèle des deux vis, puis propage les parts de couple dans le calcul signé V4. Les hypothèses de filet, d'angle de coin, de rendement et de géométrie de l'arbre sont donc les mêmes que dans la V4. Les seules variables balayées ici sont l'excentricité et le cas de charge d'engrenage ; le frottement est fixé à 0,12 sur les deux vis.

Pour chaque excentricité, le calcul évalue :
- les réactions radiales minimales gauche et droite des NU202 parmi les quatre orientations radiales ;
- le minimum global des deux paliers extérieurs et son orientation dimensionnante ;
- le ratio de ce minimum sur la charge minimale catalogue calculée à 1 504,893 tr/min ;
- la réaction maximale des quatre supports, les réactions locales de la paire centrale 7204, la sensibilité de contrainte d'épaulement avec `Kts = 3` et l'enveloppe de poussée axiale.

Les deux sens de rotation moteur ne sont pas recalculés séparément dans ce balayage : l'inversion change le signe global des forces tangentielles, mais pas les magnitudes scalaires de réactions et de contraintes utilisées ici. Cette invariance des métriques scalaires est couverte par le balayage signé V4.

Le franchissement est défini comme le premier point directement calculé où `réaction radiale minimale / charge minimale NU202 < 1`. Aucune interpolation n'est utilisée pour déterminer le premier point d'échec.

## 3. Domaine couvert

| Paramètre | Valeur |
|---|---:|
| Excentricité | −97,5 à +97,5 mm |
| Pas | 0,5 mm |
| Points par cas d'engrenage | 391 |
| Cas d'engrenage | 4 |
| Évaluations directes | 1 564 |
| Orientations radiales par point | 4 |
| Frottement filet gauche / droite | 0,12 / 0,12 |
| Charge minimale NU202 | 58,815 N à 1 504,893 tr/min |

Les références d'effort sont : MuJoCo 420 kg, MuJoCo 720 kg, cas analytique de bras (référence de partage 720 kg) et MuJoCo 720 kg avec damping 0,02 (référence de partage 720 kg).

## 4. Premiers franchissements directs du critère NU202

| Cas | Charge à droite | Charge à gauche |
|---|---:|---:|
| MuJoCo 420 kg | 32,0 mm passe → 32,5 mm échoue | 27,5 mm passe → 28,0 mm échoue |
| MuJoCo 720 kg | 66,0 mm passe → 66,5 mm échoue | 63,0 mm passe → 63,5 mm échoue |
| Analytique, référence de partage 720 kg | 80,0 mm passe → 80,5 mm échoue | 77,0 mm passe → 77,5 mm échoue |
| MuJoCo 720 kg, damping 0,02 | Aucun franchissement jusqu'à +97,5 mm | Aucun franchissement jusqu'à −97,5 mm |

Les ratios aux premiers points défaillants sont proches de la frontière 1,0 : 0,999 à 420 kg côté droit, 0,997 à 420 kg côté gauche, 0,999 à 720 kg côté droit, 0,994 à 720 kg côté gauche, 0,994/0,995 pour le cas analytique.

Les premières limites par interpolation de l'ancienne note étaient 32,36 mm à droite et 27,71 mm à gauche pour 420 kg, puis 66,44 mm à droite pour 720 kg. Les résultats directs encadrent ces valeurs dans le pas de 0,5 mm. Le cas 720 kg chargé à gauche est maintenant également borné directement, avec un premier point défaillant à 63,5 mm ; l'ancienne étude ne disposait pas d'un point de calcul au-delà de 56 mm dans cette direction.

## 5. Pire ratio sur toute la largeur du pneu

| Cas | Excentricité la plus défavorable | Réaction extérieure minimale | Ratio NU202 |
|---|---:|---:|---:|
| MuJoCo 420 kg | −97,5 mm | 23,69 N | 0,403 |
| MuJoCo 720 kg | −97,5 mm | 33,13 N | 0,563 |
| Analytique, référence 720 kg | −97,5 mm | 40,33 N | 0,686 |
| MuJoCo 720 kg, damping 0,02 | −97,5 mm | 64,58 N | 1,098 |

Le critère de charge minimale NU202 n'est donc pas satisfait sur toute l'enveloppe d'excentricité pour les trois premiers cas. Le scénario damping 0,02 conserve un ratio supérieur à 1 dans cette grille, avec une marge minimale d'environ 9,8 % seulement. Ce cas provient d'un paramètre de simulation non calibré et ne doit pas être utilisé comme justification de conception.

## 6. Lecture et limites

Les seuils sont des frontières d'un seul critère de charge minimale, dans un modèle statique réduit et avec un frottement identique supposé sur les deux vis. Ils ne représentent pas une limite d'utilisation admissible du véhicule ou de la plateforme.

Le balayage n'étudie pas la dispersion indépendante de frottement gauche/droite ; la V4 montre déjà que cette dispersion peut déplacer fortement le partage de couple. Il ne remplace pas non plus une mesure de charge aux appuis, de couple de vis, une géométrie réelle de denture, un calcul ISO 281 de durée de vie, un calcul ISO 76 de sécurité statique, une étude de lubrification ou une analyse de fatigue complète.

Le corps reste rigide avec deux appuis. Les engrenages coniques n'ont pas de dents ni de contact CAO défini. L'arbre reste une poutre Euler–Bernoulli 1D avec facteurs théoriques d'épaulement ; `Kts = 3` est une sensibilité, pas une valeur qualifiée. Aucune FEA 3D locale ni validation expérimentale n'a été faite.

Aucun roulement n'est sélectionné, aucune CAO n'est modifiée et aucune autorisation de fabrication ou de levage n'est accordée.

## 7. Fichiers reproductibles

- Script : `simulation/experiments/mechanical-design/screen_tr24x5_nu202_direct_eccentricity_threshold_v1.py`
- JSON des 1 564 points : `simulation/results/tr24x5_nu202_direct_eccentricity_threshold_v1/tr24x5_nu202_direct_eccentricity_threshold_v1.json`
- Grille CSV : `direct_eccentricity_load_case_grid_v1.csv`
- Synthèse des seuils directs : `direct_eccentricity_threshold_summary_v1.csv`
- Tests : `tests/test_tr24x5_nu202_direct_eccentricity_threshold_v1.py`

Recalcul :

```bash
python3 simulation/experiments/mechanical-design/screen_tr24x5_nu202_direct_eccentricity_threshold_v1.py
```

Vérification :

```bash
python3 -m pytest -q tests/test_tr24x5_nu202_direct_eccentricity_threshold_v1.py
```

**Conclusion :** les seuils précédemment interpolés sont désormais encadrés par des calculs directs de 0,5 mm. Le NU202 devient insuffisamment chargé dès environ 28 à 32,5 mm à 420 kg, et environ 63,5 à 66,5 mm à 720 kg selon le côté chargé, sous les hypothèses nominales retenues. Ces valeurs restent des résultats de présélection, non des limites de sécurité.
