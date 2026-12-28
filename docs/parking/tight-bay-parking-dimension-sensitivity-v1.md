# Sensibilité dimensionnelle de la place de stationnement serrée — v1

**Date :** 28 décembre 2026  
**Statut :** `ANALYST_SELECTED_DIMENSION_SWEEP_COMPLETE_NOT_OEM_TOLERANCE_OR_PHYSICAL_VALIDATION`  
**Tâche :** `ENV-08` (partielle)

## 1. Objectif

Cette étude mesure comment les marges géométriques du scénario `tight_bay_parking_maneuver_v1` changent lorsque l'on perturbe les dimensions de l'enveloppe voiture et de la place. Elle réutilise la trajectoire cinématique et les 13 rectangles de véhicules stationnés comme obstacles proxies.

Les perturbations choisies sont uniquement exploratoires. Elles ne proviennent ni d'une spécification OEM, ni d'une chaîne de tolérances de fabrication, ni d'un relevé d'un parking construit.

## 2. Balayage

Le script `simulation/experiments/parking/audit_tight_bay_parking_envelope_sensitivity_v1.py` croise les quatre axes suivants :

| Dimension | Valeurs testées |
|---|---|
| Longueur enveloppe voiture | 4,636 / 4,676 / 4,716 m |
| Largeur enveloppe voiture | 1,786 / 1,826 / 1,866 m |
| Largeur de place | 2,40 / 2,50 / 2,60 m |
| Profondeur de place | 4,70 / 5,00 / 5,10 m |

Soit 81 combinaisons. Pour chaque cas, le script calcule les quatre marges de l'enveloppe finale dans la place et la marge de séparation SAT minimale sur le chemin vis-à-vis des 13 véhicules stationnés. Le chemin est ré-échantillonné à 0,10 s pour ce balayage.

## 3. Résultats

| Résultat | Nombre |
|---|---:|
| Cas examinés | 81 |
| Cas passant les marges de place et de véhicules stationnés | 72 |
| Cas échouant le test d'emprise finale dans la place | 9 |

Le cas nominal (4,676 × 1,826 m dans une place 2,50 × 5,00 m) conserve 0,162 m de marge longitudinale et 0,337 m de marge latérale. Sa marge SAT minimale vers les véhicules stationnés dans le ré-échantillonnage à0,10s est de 0,0811m.

Les neuf échecs partagent la même combinaison longitudinale : enveloppe voiture de 4,716 m et place de 4,70 m de profondeur. La marge aux extrémités tombe à −0,008 m. La variation de largeur de place (2,40 à2,60m) et de largeur voiture n'élimine pas cet échec de profondeur. Sur l'ensemble des cas, la plus petite marge SAT le long du trajet reste positive à0,0537m ; les échecs sont donc des problèmes d'emprise dans le slot, pas un recouvrement détecté avec les véhicules stationnés.

## 4. Fichiers et reproduction

- `simulation/experiments/parking/audit_tight_bay_parking_envelope_sensitivity_v1.py` ;
- `simulation/results/tight_bay_parking_maneuver_v1/tight_bay_parking_dimension_sensitivity_v1.json` ;
- `simulation/results/tight_bay_parking_maneuver_v1/tight_bay_parking_dimension_sensitivity_v1.csv` ;
- `tests/test_tight_bay_parking_sensitivity_v1.py`.

```bash
source /home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/activate
MUJOCO_GL=egl python simulation/experiments/parking/audit_tight_bay_parking_envelope_sensitivity_v1.py
MUJOCO_GL=egl python -m pytest -q tests/test_tight_bay_parking_sensitivity_v1.py
```

Les tests contrôlent les 81 combinaisons, la reproduction du cas nominal, la localisation des 9 cas échoués et l'export JSON/CSV.

## 5. Limites

- Les deltas de dimensions sont choisis pour explorer la sensibilité ; ils ne représentent pas des tolérances garanties, tolérances de montage ou limites de plans constructeur.
- Les 13 véhicules stationnés restent aux dimensions nominales de la scène ; seul le rectangle de l'enveloppe active est perturbé.
- La trajectoire est cinématique ; aucun braquage, dynamique, suivi ou détection continue n'est simulé.
- Le SAT est une marge de projection sur axes, pas une distance euclidienne.
- Le scénario reste une pré-étude géométrique ; pas d'essai réel ni d'approbation de conception.

**Décision :** le balayage révèle qu'une réduction de profondeur à4,70m devient incompatible avec une enveloppe active de4,716m. `ENV-08` reste `PARTIAL` jusqu'au modèle dynamique et à la validation de dimensions matérielles/parking réelles.
