# Compact V2 — sensibilité d'enveloppe des sièges internes C93200

**Date :** 30 décembre 2026  
**Statut :** `PARAMETRIC_COUNTERBORE_ENVELOPE_SCREEN_NOT_CAD_OR_DESIGN_RELEASE`  
**Objet :** prolonger la topologie d'étude PR #29 (pin fixe, galet tournant sur deux bagues lisses internes) par une sensibilité analytique de profondeur et diamètre de sièges. Aucune géométrie n'est choisie.

## Base et hypothèses

L'écran réutilise les données de la comparaison cinématique : galet longueur 25,993245 mm, rayon de profil d'extrémité 8,034059 mm, bague Bunting C93200 CBM008012008 de longueur maximale 8,12 mm et OD maximal 12,076 mm, pin actuel Ø7,888530 mm. Le rapport source et le hash de scène sont référencés dans le JSON.

Le balayage est volontairement simple : cinq diamètres de siège (12,076 à 12,30 mm) et cinq profondeurs par côté (7,88 à 8,50 mm), soit 25 points. Il calcule le ligament central restant `Lgalet − 2 × profondeur` et la différence radiale entre le rayon d'extrémité mesuré et le rayon de siège. Cette dernière est **une soustraction d'enveloppes au profil d'extrémité seulement** ; le modèle ne connaît pas la vraie forme intérieure du galet ni la section locale au fond du logement.

## Résultats utiles

- Avec deux sièges de profondeur 8,12 mm, le ligament axial central vaut 9,753245 mm.
- À OD maximal de bague 12,076 mm, la différence radiale simple depuis le rayon d'extrémité 8,034059 mm vaut 1,996059 mm.
- Chaque +0,10 mm de profondeur par côté retire 0,20 mm au ligament central.
- Chaque +0,10 mm de diamètre de siège retire 0,05 mm à la différence radiale calculée au rayon d'extrémité.
- La plage de siège plus large que l'OD catalogue est un paramètre d'étude, pas une recommandation de jeu ou d'ajustement.

## Limites

Ce rapport n'est pas une CAO paramétrique ni un contrôle de volume 3D. Il ne prouve ni la paroi minimale réelle, ni la concentricité, l'épaulement, la tenue de bague, l'ajustement, le contact, la résistance, la fatigue, la lubrification, la poussée axiale ou le dégagement des galets voisins. Les charges de référence sont encore synthétiques et non mesurées. Aucun alésage, siège, bague, matériau, fit ou procédé n'est sélectionné ; aucune fabrication ni rotation chargée n'est libérée. Le Blender V3 source n'a pas été modifié.

`ROB-02` et `MOB-01` restent `BLOCKED`.

## Reproduction

```bash
python3 simulation/experiments/mechanical-design/audit_compact_v2_mecanum_internal_c93200_counterbore_packaging_v1.py
python3 -m pytest -q tests/test_mecanum_internal_c93200_counterbore_packaging_v1.py
```

Artefacts : script d'audit, JSON d'entrée/résultats, CSV des 25 points et test automatisé dans les chemins correspondants sous `simulation/` et `tests/`.
