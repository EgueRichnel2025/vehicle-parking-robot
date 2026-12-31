<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 Mecanum — écran de tolérance de la pile de rondelles de poussée V1

**Date :** 31 décembre 2026  
**Statut :** `TOLERANCE_SCENARIO_SCREEN_ONLY_NO_THRUST_HARDWARE_SELECTED`  
**Décision :** aucune rondelle ni architecture de butée n'est sélectionnée. Les épaisseurs de 0,10 et 0,125 mm passent uniquement le seuil de jeu de ce scénario hypothétique ; cela ne suffit pas à en faire des pièces adaptées.

## 1. Objet et séparation des fonctions

Cet écran prolonge `compact-v2-mecanum-pin-axial-retention-thrust-screen-v1.md`. Il traite uniquement l'espace axial entre le galet tournant et ses deux supports fixes. Il ne modifie ni ne valide la retenue du pin fixe, étudiée séparément dans la PR #48.

Le rapport de référence décrit 72 galets, 72 pins, 144 bagues internes et un jeu nominal galet/support de 0,25 mm à chaque extrémité. La bague C93200 CBM008012008 est non épaulée. Le pin est affleurant aux faces extérieures des supports. La géométrie ne fournit donc pas à elle seule une butée axiale captive.

Un couple de rondelles n'est fonctionnel que si son propriétaire de rotation et son chemin de charge sont définis. Le scénario examiné suppose conceptuellement des rondelles immobilisées dans un carrier stationnaire, en contact avec les faces tournantes bague/galet. Aucun carrier ni dispositif anti-rotation n'est actuellement défini ou modélisé.

## 2. Méthode de calcul

Le jeu total nominal est calculé à partir des deux jeux nominaux de 0,25 mm, soit 0,50 mm. Sept épaisseurs candidates de rondelle par côté sont balayées : 0,10 ; 0,125 ; 0,15 ; 0,175 ; 0,20 ; 0,225 et 0,25 mm.

Pour rendre visible la sensibilité, le scénario applique :

- ±0,10 mm sur le jeu axial total assemblé ;
- ±0,02 mm sur chaque épaisseur de rondelle ;
- un seuil de jeu résiduel total minimal de 0,10 mm.

Ces valeurs sont des hypothèses d'exploration, pas des tolérances de plan, des capacités fournisseur ou une exigence validée. Le calcul conservatif est :

`jeu_residuel_min = (0,50 − 0,10) − 2 × (épaisseur_nominale + 0,02)`

Le rapport fournit également les bornes nominale et favorable. La répartition par extrémité est divisée par deux uniquement pour un centrage symétrique, explicitement non vérifié.

## 3. Résultats de la pile de rondelles

| Épaisseur nominale par côté | Jeu résiduel total nominal | Jeu résiduel total pire cas | Seuil hypothétique 0,10 mm |
|---:|---:|---:|---|
| 0,100 mm | 0,300 mm | 0,160 mm | Passe |
| 0,125 mm | 0,250 mm | 0,110 mm | Passe |
| 0,150 mm | 0,200 mm | 0,060 mm | Échoue |
| 0,175 mm | 0,150 mm | 0,010 mm | Échoue |
| 0,200 mm | 0,100 mm | −0,040 mm | Échoue |
| 0,225 mm | 0,050 mm | −0,090 mm | Échoue |
| 0,250 mm | 0,000 mm | −0,140 mm | Échoue |

Une valeur négative signifie une interférence arithmétique dans le scénario, et non une preuve de contact physique ou de déformation réelle. Même les deux épaisseurs qui passent ne démontrent pas un jeu fonctionnel : faux-rond, défaut de centrage, dilatation, déformation, usure, variation de longueur des bagues et séquence de contact ne sont pas caractérisés.

## 4. Sensibilité de pression moyenne

Le rapport reprend l'aire projetée minimale de face de bague catalogue, environ 63,46 mm², et calcule des pressions moyennes arithmétiques pour 50, 100, 250, 500 et 1 000 N. Ces forces sont des cas illustratifs, pas des charges mesurées ou approuvées. La pression uniforme projetée ne représente ni une pression locale de contact, ni le frottement, ni un facteur PV, ni une capacité admissible du matériau.

## 5. Décision et preuves encore requises

Aucune épaisseur n'est recommandée comme choix matériel. Avant de dessiner ou d'intégrer une butée, il faut obtenir :

1. un carrier contrôlé avec poches de rondelles et dispositif anti-rotation positif ;
2. la chaîne de cotes axiales réelle des supports, galets et bagues, avec tolérances sourcées ;
3. la retenue positive de chaque bague dans le galet dans les deux directions ;
4. une charge de poussée axiale et un cycle de service mesurés ou approuvés ;
5. les matériaux, lubrification, limites d'usure et de température ;
6. l'accès de maintenance et le dégagement des 72 galets dans l'assemblage complet.

**ROB-02 et MOB-01 restent `BLOCKED`.** Cette étude ne démontre aucune résistance, durée de vie, compatibilité de lubrification, fabrication, validation physique ou autorisation de mouvement chargé.

## 6. Reproduction

```bash
python3 simulation/experiments/mechanical-design/screen_compact_v2_mecanum_roller_thrust_washer_stack_v1.py
python3 -m pytest -q tests/test_mecanum_roller_thrust_washer_stack_v1.py
```

Artefacts :

- Calcul : `simulation/experiments/mechanical-design/screen_compact_v2_mecanum_roller_thrust_washer_stack_v1.py`
- JSON : `simulation/results/compact_v2_mecanum_roller_thrust_washer_stack_v1.json`
- CSV : `simulation/results/compact_v2_mecanum_roller_thrust_washer_stack_v1.csv`
- Tests : `tests/test_mecanum_roller_thrust_washer_stack_v1.py`
- Source : `simulation/results/compact_v2_mecanum_pin_axial_retention_thrust_screen_v1.json`
