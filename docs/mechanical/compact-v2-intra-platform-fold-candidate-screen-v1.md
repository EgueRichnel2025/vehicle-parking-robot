<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Dépistage des angles de repli inter-modules — Compact V2, V1

**Date :** 30 décembre 2026  
**Variante source :** `compact_v2_mecanum_arm_two_stage_contact_follow_study_v2`  
**Décision :** `NOT_RELEASED` — dépistage géométrique de cinq lois de pose, sans sélection d'une solution mécanique.

## 1. Objectif

Le diagnostic précédent a localisé les 190 paires de surfaces en intersection à l'intérieur de chaque plateforme. Cette étude teste une seule variable cinématique : un biais d'angle supplémentaire lorsque le mécanisme est rangé, qui décroît jusqu'à zéro à l'orientation de pivot déployée de 90°. Le but est de mesurer le compromis entre réduction des interférences entre modules et déplacement des 32 maillages de contact.

Le fichier `.blend` de référence, le générateur des bras et la loi de mouvement de production ne sont pas modifiés. Chaque essai réouvre le même fichier source dans Blender et change les angles des huit rotors uniquement en mémoire.

## 2. Loi de pose candidate

Pour un angle de repli additionnel `β`, la loi testée est :

```text
poids = clamp(1 - angle_pivot / 90°, 0, 1)
angle_effectif = angle_pivot + β × poids
angle_rotor = angle_initial + sx × sy × angle_effectif
```

Ainsi, le biais additionnel est complet à la pose rangée (`angle_pivot = 0°`) et nul lorsque le pivot atteint 90°. Il revient progressivement pendant la phase de retour. Les courses télescopiques, les hauteurs de pivot, les keyframes de Stage 1/Stage 2 et la parenté des 32 maillages ne sont pas modifiées.

Angles examinés : **30°, 45°, 60°, 75° et 90°**. Le cas 90° correspond à une orientation rotor constante de 90° sur toute la loi pivot actuelle ; il sert de borne géométrique, pas de proposition d'actionneur.

## 3. Résultats — intersections entre modules mobiles

Chaque candidat est dépisté sur les huit modules, 168 maillages et 241 images entières, soit 12 348 paires inter-modules par image. Les AABB servent de filtre large ; chaque paire AABB qui se chevauche reçoit un test d'intersection de surface BVH dans Blender.

| Biais de repli | Paires de surfaces en intersection | Événements paire-image | Images touchées | Déplacement maximal d'origine d'un maillage de contact à l'image 1 |
|---:|---:|---:|---:|---:|
| Référence 0° | 190 | 6 462 | 119 | 0 mm |
| 30° | 113 (−40,5 %) | 3 320 (−48,6 %) | 116 | 838,424 mm |
| 45° | 103 (−45,8 %) | 2 706 (−58,1 %) | 112 | 1 239,672 mm |
| 60° | 89 (−53,2 %) | 3 286 (−49,1 %) | 105 | 1 619,710 mm |
| 75° | 11 (−94,2 %) | 831 (−87,1 %) | 84 | 1 972,034 mm |
| 90° | 0 (−100 %) | 0 (−100 %) | 0 | 2 290,616 mm |

Le nombre de paires diminue avec l'angle testé, mais les événements paire-image ne diminuent pas strictement à chaque pas : le candidat 60° produit plus d'événements que le candidat 45°. Cela interdit de réduire le problème à un simple classement par angle.

## 4. Déplacement des maillages de contact

Le déplacement reporté est la distance entre l'origine monde de chaque objet de contact candidat et l'origine correspondante dans la pose de référence. Le tableau donne le maximum sur les 32 objets à l'image 1. Il ne s'agit **pas** d'une mesure de l'écart au point de contact pneu, ni d'une validation de la position de repos.

Pour tous les candidats, le déplacement mesuré est nul à l'image 51, une fois le pivot arrivé à 90°. Pendant le mouvement, le biais est progressivement supprimé : à l'image 31, les déplacements maximaux sont respectivement 422,829 mm, 631,979 mm, 838,424 mm, 1 041,277 mm et 1 239,672 mm pour les angles 30°, 45°, 60°, 75° et 90°.

Ces déplacements importants montrent qu'une forte réduction des intersections entre bras s'obtient en déplaçant substantiellement les modules de contact pendant la phase de rangement et de transition. Il faut encore contrôler les cibles de roues, le châssis, les suspensions, les rails, la transmission et l'espace disponible autour du véhicule avant de considérer une telle loi.

## 5. Interprétation et prochaine vérification

- **30° et 45° :** réductions partielles des intersections, mais des interférences substantielles subsistent.
- **60° :** moins de paires distinctes, mais les événements restent élevés ; ce n'est pas le meilleur résultat selon tous les indicateurs.
- **75° :** réduction marquée, mais 11 paires et 831 événements subsistent.
- **90° :** aucune intersection de surface entre les 168 maillages mobiles aux 241 images testées. Cela ne prouve pas que cette pose est compatible avec le véhicule ou avec le contact roue.

La prochaine étape pertinente est un audit synchronisé des candidats les plus prometteurs contre les composants statiques du véhicule et les enveloppes de suspension, puis une validation des trajectoires des patins par rapport aux cibles de roue. L'audit de soubassement V3 existant utilise la loi de yaw de référence ; ses résultats ne sont donc pas transférables automatiquement à ces candidats.

## 6. Limites et statut

- Les images entières sont testées ; les intersections entre deux images ne sont pas exclues par ce contrôle BVH discret.
- Seules les surfaces inter-modules parmi les 168 maillages descendants des huit rotors/yokes sont incluses.
- Les paires d'un même module, le châssis, le soubassement, les roues, les suspensions, la transmission, les rails et l'environnement ne sont pas couverts par ce dépistage.
- Le déplacement des origines des maillages de contact n'est pas une vérification de la position réelle du patin sur le pneu.
- Les jeux, tolérances, déformations, charges, efforts d'actionnement, attaches et transferts de charge ne sont pas qualifiés.

Le statut reste `NOT_RELEASED`. Aucun mouvement chargé, levage du véhicule, approbation structurelle ou lancement en fabrication n'est autorisé. Aucune variante n'est déclarée mécaniquement acceptable.

## 7. Reproductibilité

```bash
blender -b -t 2 --python cad/vehicle/tools/audit_compact_v2_intra_platform_fold_candidates_v1.py -- --angles 30 45 60 75 90
python -m pytest -q tests/test_compact_v2_intra_platform_fold_candidates_v1.py
```

Rapport : `cad/reports/robot/compact_v2_intra_platform_fold_candidates_v1.json`.
