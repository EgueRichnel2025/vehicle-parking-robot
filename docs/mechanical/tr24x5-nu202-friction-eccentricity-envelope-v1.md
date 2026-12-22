<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — enveloppe directe excentricité / frottement des filetages pour le NU202

**Date :** 22 décembre 2026  
**Statut :** `DIRECT_0P5MM_ECCENTRICITY_GRID_WITH_THREAD_FRICTION_SENSITIVITY_NOT_DESIGN_RELEASE`  
**Calcul :** V4 signé, 0,5 mm d'excentricité par point, quatre orientations radiales.

## 1. Objectif

Le seuil NU202 dépend du partage de couple entre les deux vis TR24×5. Ce partage est sensible à l'excentricité de la charge et au frottement individuel de chaque filetage. La précédente étude directe couvrait uniquement le cas nominal μ = 0,12 / 0,12. Cette étude étend le calcul à sept paires de coefficients.

Les coefficients restent des hypothèses de sensibilité. Ils ne proviennent ni d'un essai tribologique ni d'une mesure de couple sur le mécanisme. Les résultats sont une enveloppe du modèle, pas une distribution statistique de fonctionnement.

## 2. Méthode et domaine

| Paramètre | Valeur |
|---|---:|
| Paires de frottement gauche/droite | 7 |
| Paires étudiées | 0,08/0,08 ; 0,08/0,16 ; 0,09/0,15 ; 0,12/0,12 ; 0,15/0,09 ; 0,16/0,08 ; 0,16/0,16 |
| Excentricité | −97,5 à +97,5 mm |
| Résolution | 0,5 mm |
| Points par paire | 1 564 (4 cas × 391 excentricités) |
| Total | 10 948 évaluations directes |
| Orientations radiales par point | 4 |
| Charge minimale NU202 calculée | 58,815 N à 1 504,893 tr/min |

À chaque point, les réactions aux deux appuis sont recalculées par le modèle statique à deux appuis, puis converties en couples de vis avec les coefficients gauche et droite indiqués. Les parts de couple sont propagées aux efforts des engrenages coniques V2, aux réactions de l'arbre et aux contraintes avec le modèle V4.

Le critère est `ratio = réaction radiale extérieure minimale NU202 / charge minimale catalogue calculée`. Le premier point où le ratio devient strictement inférieur à 1 est le premier échec. Aucun lissage ou interpolation entre les points n'est fait.

## 3. Résultats — MuJoCo 420 kg

| μ gauche/droite | Premier échec, charge à droite | Premier échec, charge à gauche |
|---:|---:|---:|

| 0.08/0.08 | 32.5 mm (ratio 0.999) | 28.0 mm (ratio 0.997) |
| 0.08/0.16 | 2.0 mm (ratio 0.999) | 56.5 mm (ratio 0.996) |
| 0.09/0.15 | 10.0 mm (ratio 0.998) | 49.5 mm (ratio 0.997) |
| 0.12/0.12 | 32.5 mm (ratio 0.999) | 28.0 mm (ratio 0.997) |
| 0.15/0.09 | 53.5 mm (ratio 0.999) | 5.0 mm (ratio 0.999) |
| 0.16/0.08 | 0.0 mm (ratio 0.975) | 0.0 mm (ratio 0.975) |
| 0.16/0.16 | 32.5 mm (ratio 0.999) | 28.0 mm (ratio 0.997) |


Le résultat le plus sévère apparaît avec μ gauche = 0,16 et μ droite = 0,08 : le ratio NU202 est déjà de **0,975** à charge centrée, donc le critère est franchi dès e = 0 mm dans les deux directions du balayage. À l'inverse, μ = 0,08 / 0,16 fait échouer le côté droit dès **+2,0 mm**, tout en repoussant le premier échec du côté gauche à 56,5 mm. L'inversion des coefficients inverse fortement le côté fragile.

Pour le frottement nominal égal (0,12 / 0,12), les seuils sont identiques à ceux du balayage direct précédent : 32,5 mm à droite et 28,0 mm à gauche. Les paires uniformes 0,08/0,08 et 0,16/0,16 donnent le même partage de couple que le nominal égal dans ce modèle, car une mise à l'échelle égale des deux coefficients ne crée pas de dissymétrie entre les branches.

## 4. Résultats — MuJoCo 720 kg

| μ gauche/droite | Premier échec, charge à droite | Premier échec, charge à gauche |
|---:|---:|---:|

| 0.08/0.08 | 66.5 mm (ratio 0.999) | 63.5 mm (ratio 0.994) |
| 0.08/0.16 | 40.5 mm (ratio 0.997) | 85.5 mm (ratio 0.996) |
| 0.09/0.15 | 47.5 mm (ratio 0.998) | 80.5 mm (ratio 0.994) |
| 0.12/0.12 | 66.5 mm (ratio 0.999) | 63.5 mm (ratio 0.994) |
| 0.15/0.09 | 83.0 mm (ratio 0.999) | 43.5 mm (ratio 0.999) |
| 0.16/0.08 | 88.0 mm (ratio 0.9997) | 36.5 mm (ratio 0.997) |
| 0.16/0.16 | 66.5 mm (ratio 0.999) | 63.5 mm (ratio 0.994) |


À 720 kg, le cas nominal donne des premiers échecs à 66,5 mm (charge à droite) et 63,5 mm (charge à gauche). Les paires asymétriques déplacent ces seuils : avec μ = 0,16 / 0,08, ils deviennent 88,0 mm à droite et 36,5 mm à gauche. La même dissymétrie de frottement améliore donc un sens de charge tout en détériorant l'autre.

## 5. Cas analytique et cas damping 0,02


### Analytique — référence de partage 720 kg

| μ gauche/droite | Droite | Gauche |
|---:|---:|---:|
| 0.08/0.08 | 80.5 mm (ratio 0.994) | 77.5 mm (ratio 0.995) |
| 0.08/0.16 | 57.0 mm (ratio 0.995) | 96.5 mm (ratio 0.997) |
| 0.09/0.15 | 63.5 mm (ratio 0.994) | 92.0 mm (ratio 0.999) |
| 0.12/0.12 | 80.5 mm (ratio 0.994) | 77.5 mm (ratio 0.995) |
| 0.15/0.09 | 94.5 mm (ratio 0.998) | 60.0 mm (ratio 0.995) |
| 0.16/0.08 | aucun jusqu’à 97,5 mm | 53.5 mm (ratio 0.994) |
| 0.16/0.16 | 80.5 mm (ratio 0.994) | 77.5 mm (ratio 0.995) |

### MuJoCo — 720 kg, damping 0,02

| μ gauche/droite | Droite | Gauche |
|---:|---:|---:|
| 0.08/0.08 | aucun jusqu’à 97,5 mm | aucun jusqu’à 97,5 mm |
| 0.08/0.16 | 87.0 mm (ratio 0.994) | aucun jusqu’à 97,5 mm |
| 0.09/0.15 | 91.5 mm (ratio 0.999) | aucun jusqu’à 97,5 mm |
| 0.12/0.12 | aucun jusqu’à 97,5 mm | aucun jusqu’à 97,5 mm |
| 0.15/0.09 | aucun jusqu’à 97,5 mm | 89.0 mm (ratio 0.995) |
| 0.16/0.08 | aucun jusqu’à 97,5 mm | 84.0 mm (ratio 0.996) |
| 0.16/0.16 | aucun jusqu’à 97,5 mm | aucun jusqu’à 97,5 mm |


Le cas damping 0,02 n'est pas robuste à l'ensemble des paires de frottement : certaines paires restent au-dessus du critère jusqu'au bord du pneu, tandis que d'autres franchissent la frontière entre 84 et 91,5 mm. Le paramètre de damping de ce cas n'est pas calibré et ne doit pas servir de base de conception.

## 6. Contrôles de cohérence

- Pour le cas nominal μ = 0,12 / 0,12, les 1 564 points sont comparés au balayage direct V1 précédent. Les parts de couple, les réactions NU202 minimales, les ratios et les contraintes de racine comparés correspondent à la précision machine.
- Chaque point inclut les quatre combinaisons de signes radiaux.
- Les cinq entrées numériques/géométriques ont leurs empreintes SHA-256 consignées dans le JSON.
- Les lignes sans franchissement sont marquées `NOT_CROSSED_WITHIN_TIRE_HALF_WIDTH` et conservent le dernier point vérifié à 97,5 mm.

## 7. Artefacts reproductibles

- Calcul : `simulation/experiments/mechanical-design/screen_tr24x5_nu202_friction_eccentricity_envelope_v1.py`
- JSON : `simulation/results/tr24x5_nu202_friction_eccentricity_envelope_v1/tr24x5_nu202_friction_eccentricity_envelope_v1.json`
- Grille complète : `friction_eccentricity_load_case_grid_v1.csv`
- Synthèse des 56 seuils : `friction_eccentricity_threshold_summary_v1.csv`
- Tests : `tests/test_tr24x5_nu202_friction_eccentricity_envelope_v1.py`

Recalcul :

```bash
python3 simulation/experiments/mechanical-design/screen_tr24x5_nu202_friction_eccentricity_envelope_v1.py
```

Vérification :

```bash
python3 -m pytest -q tests/test_tr24x5_nu202_friction_eccentricity_envelope_v1.py
```

## 8. Limites d'ingénierie et de sécurité

- Les coefficients de frottement sont des valeurs imposées, pas des mesures ou un modèle de dispersion statistique.
- Le corps est réduit à un solide rigide porté par deux appuis. La souplesse du chariot, du cadre, des pneus et les contacts réels ne sont pas modélisés.
- Les engrenages restent des cônes primitifs sans denture réelle. La ligne de contact, le jeu, la main de denture et les directions finales des efforts ne sont pas résolus par la géométrie.
- L'arbre reste une poutre Euler–Bernoulli 1D avec facteurs théoriques d'épaulement et `Kts = 3` comme sensibilité. Aucune FEA 3D locale, vérification de fatigue complète ou caractérisation matière n'est réalisée.
- Le critère de charge minimale NU202 ne remplace ni ISO 281 (durée de vie), ni ISO 76 (sécurité statique), ni le calcul de lubrification, de température ou de contamination.
- Aucune sélection de roulement n'est faite. Aucune CAO n'est modifiée. Aucun matériel n'est fabriqué ou essayé ; aucun véhicule n'a été soulevé. Aucune autorisation de levage n'est donnée.

**Conclusion :** le seuil NU202 dépend fortement de la différence de frottement entre les deux filetages. Certaines paires asymétriques font échouer le critère de charge minimale même avec une charge centrée. Avant d'utiliser ces seuils comme exigences mécaniques, les couples de vis et les réactions d'appui doivent être mesurés sur un banc instrumenté et le calcul de palier complet doit être effectué.

