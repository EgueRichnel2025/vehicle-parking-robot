# Compact V2 — sensibilité du relief de clé Mecanum au décalage relatif

**Date :** 27 décembre 2026  
**Statut :** `RELATIVE_POSITION_SENSITIVITY_SCREEN_GEOMETRY_ONLY`  
**Périmètre :** audit géométrique discret du pourtour des reliefs d'entrée de clés positives sur les 16 plaques latérales de l'étude Mecanum V1.

## 1. Objectif

Le raffinement précédent plaçait la limite nominale de support échantillonné entre `R0,401 mm` (144/144 sites) et `R0,402 mm` (128/144). Cette marge est trop étroite pour être interprétée comme robuste. L'étude présente examine la sensibilité du résultat lorsque l'enveloppe du pourtour est décalée par rapport au maillage nominal de la plaque.

Il s'agit de sondes géométriques choisies pour l'analyse : les offsets de `±0,05 mm` ne représentent ni une classe de tolérance, ni une capacité de procédé, ni une distribution probabiliste.

## 2. Méthode

- Scène source rouverte en lecture seule : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_integral_positive_shear_key_candidate_v1.blend`.
- 16 plaques latérales et 144 sites évalués par variante.
- Pas maximal d'échantillonnage du pourtour : `0,10 mm`.
- Rayons de congé de racine : `0,350`, `0,400` et `0,401 mm`.
- Repère local de chaque clé : offsets radiaux et tangentiels de `0` ou `±0,05 mm`.
- L'offset translate uniquement les points de l'enveloppe d'échantillonnage par rapport au maillage nominal. Il ne translate pas la clé CAO, la plaque, ni un assemblage physique.

## 3. Résultats

Nombre de sites satisfaisant l'écran de support du pourtour, sur 144 :

| Cas de décalage | R0,350 mm | R0,400 mm | R0,401 mm |
|---|---:|---:|---:|
| Nominal | 144/144 | 144/144 | 144/144 |
| Radial +0,05 mm | 0/144 | 88/144 | 0/144 |
| Radial −0,05 mm | 0/144 | 144/144 | 0/144 |
| Tangentiel +0,05 mm | 0/144 | 128/144 | 0/144 |
| Tangentiel −0,05 mm | 0/144 | 120/144 | 0/144 |

Le premier défaut de support des cas décalés est observé dès le site 1 de l'interface `Front / front_left / LEFT`. Les résultats montrent que le simple décalage de l'enveloppe échantillonnée peut modifier fortement le décompte de sites qui passent ; le résultat nominal seul n'est donc pas une démonstration de robustesse de positionnement.

## 4. Portée des marges secondaires

Les valeurs de jeu au contre-alésage et de ligaments radial externe/interne sont reprises du calcul de l'auditeur de base. Elles sont évaluées à partir des centres nominaux des clés/sites et du rayon étudié. Elles ne sont **pas recalculées** à partir de l'enveloppe décalée. Elles ne doivent donc pas être interprétées comme des marges de dégagement garanties dans les cas décalés.

Le rapport conserve ces valeurs pour traçabilité de l'écran nominal, mais déclare explicitement `first_order_clearance_metrics_recomputed_for_offset = false`.

## 5. Limites et disposition

Cet audit ne constitue pas une simulation d'empilement de tolérances. Il ne déplace pas les corps CAO, ne modélise ni jeu d'assemblage réel, ni datums, ni défaut de position, ni défaut de forme, ni bavure, ni déformation. Le prélèvement discret ne prouve pas le support continu entre points. Aucun calcul de contrainte, contact, fatigue, résistance de clé, capacité de fixation, ni essai n'est inclus.

**Disposition :** conserver cette étude comme indicateur de sensibilité et ne sélectionner aucun rayon ni offset pour libération. `ROB-02` reste `BLOCKED` : l'architecture de locomotion n'est pas libérée et les interfaces mécaniques, charges, matière, tolérances et validation locale restent à établir. Aucune libération structurelle, fabrication, mouvement chargé ou opération de levage n'est autorisée.

## 6. Artefacts et reproduction

- Script : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_relief_position_tolerance_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_relief_position_tolerance_v1.json`
- Scène source : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_integral_positive_shear_key_candidate_v1.blend`
- Test ciblé : `tests/test_mecanum_relief_position_tolerance_v1.py`

```bash
/snap/bin/blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_relief_position_tolerance_v1.py
python3 -m pytest -q tests/test_mecanum_relief_position_tolerance_v1.py
```
