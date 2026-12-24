<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — étude de guidage de l'élévateur de pivot Mecanum

**Statut géométrique :** `REOPENED_GUIDED_ELEVATOR_GEOMETRY_SCREEN_PASSED_STUDY_ONLY`  
**Date :** 24 décembre 2026.  
**Scène :** `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_pivot_elevator_guide_study_v1.blend`  
**Portée :** huit modules de guidage de pivot, intégrés dans une variante séparée de la scène compact V2 à longerons creux et roues Mecanum.

## Architecture CAO étudiée

Le pivot relevable de 47 mm, jusque-là représenté par un simple datum animé, reçoit désormais un sous-ensemble de conditionnement géométrique par module :

| Élément | Quantité totale | Hypothèse de géométrie |
|---|---:|---|
| Plaque fixe supérieure | 8 | 112 × 34 × 6 mm, posée sur le toit du longeron |
| Plaque d'ancrage interne | 8 | 112 × 34 × 4 mm, dans la partie supérieure de la cavité |
| Tiges de guidage verticales | 16 | Ø12 mm, entraxe 68 mm, Z=58 à 139 mm |
| Vis de translation proxy | 8 | Ø12 mm, sans filetage ni motorisation définis |
| Chapes mobiles monoblocs | 8 | Plaque 112 × 34 × 6 mm, deux bossages de guidage et un bossage d'écrou |
| Colliers de butée | 32 | 2 butées basse et 2 hautes par module, non retenues positivement |

Les alésages des plaques fixes sont Ø14 mm ; ceux de la chape mobile et du bossage d'écrou sont Ø12,6 mm. L'hypothèse de jeu radial est de 0,3 mm autour des tiges et de la vis. La chape monte de Z=83 à Z=130 mm, soit 47 mm. Une âme verticale de 14 × 22 mm relie la chape au datum de pivot et passe dans une ouverture de 16 × 24 mm découpée dans le toit du longeron et la plaque fixe.

L'implantation des tiges a été corrigée après un contrôle exact : la première hauteur d'ancrage traversait l'enveloppe des arbres de sortie. Les plaques internes ont été remontées dans la partie haute de la cavité et les tiges commencent maintenant à Z=58 mm, au-dessus de l'enveloppe arbre observée (Z=34–56 mm). Le jeu AABB minimal mesuré entre le support fixe et l'entraînement est ainsi d'environ 2,00 mm.

## Validation géométrique rouverte

Le validateur rouvre la scène `.blend` enregistrée ; il ne se contente pas d'inspecter le rapport du générateur. Résultats :

- 4 longerons et 80 maillages de composants d'élévateur examinés ; les 84 maillages examinés sont fermés, manifold, à composante unique et de volume positif.
- 328 paires d'interfaces booléennes contrôlées : passages des tiges et vis dans rails/plaques, guidage des chapes, âme dans les ouvertures, plaques contre longerons, butées contre tiges et butées en position basse/haute. Aucune intersection supérieure à la tolérance numérique déclarée de 0,01 mm³.
- 181 images échantillonnées pour la trajectoire. Aucune intersection AABB chape/roues motrices, chape/sous-caisse, supports fixes/roues ou supports fixes/sous-caisse.
- Jeux AABB minimaux : 3,82 mm entre chapes et pièces d'entraînement ; 18,00 mm entre chapes et enveloppes de sous-caisse ; 2,00 mm entre supports fixes et pièces d'entraînement ; 16,00 mm entre supports fixes et sous-caisse.

Ces résultats constituent un dépistage de collision géométrique. Les contrôles dynamiques utilisent des boîtes englobantes, et les enveloppes de sous-caisse proviennent d'un rapport de fitment partiellement hypothétique. Une absence de recouvrement AABB ne prouve pas à elle seule le jeu réel sur toutes les surfaces et dans toutes les tolérances.

## Limites et portes ouvertes

Toutes les pièces restent des proxies CAO. Les Ø12, entraxes, épaisseurs, jeux et positions sont des hypothèses de conditionnement, pas des dimensions calculées à partir des charges. Les points suivants ne sont pas sélectionnés ou approuvés :

- roulements ou douilles linéaires, ajustements, frottement, lubrification et usure ;
- vis réelle, pas, écrou, rendement, motoréducteur, paliers de butée, frein et anti-retour ;
- fixation des tiges et des plaques, renfort des ouvertures du longeron, soudures, boulons et matériaux ;
- palier d'orientation du bras, retenue axiale et verrou positif indépendant en position levée ;
- charges mesurées, efforts de contact pneu/flanc, flambement, flexion, fatigue, stabilité, calculs structurels et FEA ;
- commande coordonnée des huit pivots, synchronisation, détection de défaut, arrêt sûr et essais physiques.

Les autorisations `fea_authorized`, `loaded_motion_authorized`, `vehicle_lifting_authorized` et `manufacturing_release_authorized` restent `false`. Cette scène ne doit pas servir à fabriquer, déplacer un véhicule ou revendiquer une capacité de levage.

## Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_pivot_elevator_guide_study_v1.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_pivot_elevator_guide_study_v1.py
python3 -m pytest -q tests/test_compact_v2_mecanum_pivot_elevator_guide_study.py
```

Rapports :
- `cad/reports/robot/compact_v2_mecanum_pivot_elevator_guide_study_v1.json`
- `cad/reports/robot/compact_v2_mecanum_pivot_elevator_guide_study_v1_validation.json`
- `simulation/results/compact_v2_mecanum_pivot_elevator_guide_validation_v1/pivot_elevator_clearance_sweep_v1.csv`

Rendu : `assets/renders/compact_v2_mecanum_pivot_elevator_guide_study_v1/guided_pivot_elevator_module.png`.
