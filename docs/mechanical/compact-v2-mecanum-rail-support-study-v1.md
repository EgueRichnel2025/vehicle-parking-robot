<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — adaptation des longerons et passages des entraînements Mecanum

**Statut :** `STATIC_FRAME_PACKAGING_SCREEN_PASSED_DYNAMIC_ARM_INTEGRATION_REMAINS_OPEN`  
**Scène source :** variante Mecanum à neuf galets par roue.  
**Date :** 24 décembre 2026.  
**Portée :** intégration statique des huit roues motrices, des arbres et des enveloppes d'alimentation dans les quatre longerons des deux robots compact V2.

## Problème de la première variante Mecanum

Le contrôle de la première roue Mecanum (72 galets, 16 flasques) contre les longerons pleins du compact V2 a soumis 80 paires candidates AABB à un Boolean Exact. Il a détecté **56 intersections positives** :

- 8 paires arbre de sortie / longeron ;
- 8 paires flasque / longeron ;
- 32 paires axe de galet / longeron ;
- 8 paires arbre / enveloppe de motoréducteur, classées séparément comme engagement géométrique intentionnel de scénario.

Les valeurs d'intersection étaient calculées dans le repère local des maillages puis transformées vers le volume monde en utilisant le déterminant de la matrice d'objet. L'audit a ainsi montré un vrai conflit des roues Mecanum avec les longerons d'origine, et non un simple recouvrement de boîtes.

## Variante de longeron creux

La scène indépendante `compact_v2_platforms_mecanum_rail_support_study_v1.blend` propose quatre longerons fermés avec les hypothèses suivantes :

| Paramètre | Valeur de scénario |
|---|---:|
| Décalage vers le tunnel central | 4 mm |
| Section extérieure | 40 × 53 mm |
| Longueur | 560 mm |
| Parois et fonds d'extrémité | 3 mm |
| Cavité utile de section | 34 × 47 mm |
| Passages d'arbre | 2 × Ø30 mm par longeron |
| Bagues-guides simples | Ø29,8 / Ø22,5 × 3 mm |
| Arbres correspondants | Ø22 mm |

Chaque robot conserve ses deux caissons latéraux ; quatre modules d'alimentation restent représentés comme enveloppes solides dans les cavités. Quatre couvercles d'accès sont déplacés au-dessus des caissons. Les quatre longerons sources, leurs anciens couvercles et les anciens modules sont conservés dans la scène comme références masquées.

Les 72 axes de galets sont raccourcis de 1,2 mm à chaque extrémité dans cette variante pour les garder en retrait des faces extérieures des flasques et éviter leur tangence avec le longeron. Ce raccourcissement ne constitue pas une retenue axiale : il manque toujours épaulement, circlip, écrou, goupille ou autre arrêt positif.

## Contrôle après réouverture du fichier Blender

Le validateur réouvre le `.blend`, recalcule la topologie et les intersections Boolean Exact. Résultats :

- quatre longerons fermés, manifold et connexes ;
- seize bagues-guides fermées et connexes ;
- huit arbres sans intersection volumique avec leur longeron ;
- seize contrôles arbre / bague et seize contrôles bague / passage, tous sans intersection positive ;
- 72 axes de galets sans intersection avec les longerons ; jeu AABB minimal **0,821 mm** ;
- huit flasques sans intersection avec les longerons ; jeu AABB minimal **1,386 mm** ;
- quatre enveloppes de modules d'alimentation contenues dans les cavités ;
- aucun conflit statique non prévu dans le jeu de paires comparées ; huit engagements arbre / enveloppe de réducteur conservés comme interfaces de scénario intentionnelles.

Le résultat passe la vérification de packaging statique des proxies. Le contrôle exclut volontairement les 24 maillages de bras animés ; leur mouvement est couvert dans l'audit dynamique suivant. Il ne s'agit donc pas d'une validation d'intégration complète.

## Limites et portes non approuvées

1. La section 40×53×3 mm, le décalage de 4 mm, les perçages Ø30 et les jeux des bagues sont des hypothèses de packaging. Aucune mesure de châssis ni aucun calcul de résistance n'est associé.
2. Les seize bagues sont des douilles cylindriques schématiques, pas des roulements sélectionnés. Charge, longueur utile, pression de contact, désalignement, lubrification, température et usure restent inconnus.
3. Les longerons ne possèdent ni définition de matériau, ni attaches au châssis, ni soudures dimensionnées, ni calcul de fatigue/flambement.
4. Les modules d'alimentation sont des enveloppes : supports, câbles, connecteurs, refroidissement, étanchéité et maintenance ne sont pas définis.
5. L'arbre pénètre toujours dans une boîte de réducteur générique. Aucun arbre de sortie fournisseur, palier, accouplement ou frein n'est spécifié.
6. La course verticale de pivot des bras et les interactions pendant le déploiement ne sont pas validées dans cette variante statique.

**Décision :** conserver cette scène comme une base de packaging statique pour l'étape de cinématique des bras. La section des longerons, les bagues, les axes et les fixations restent des proxies non libérés. Aucun déplacement chargé, levage ou fabrication n'est autorisé.

## Fichiers et reproduction

- Constructeur : `simulation/experiments/mechanical-design/build_compact_v2_mecanum_rail_support_study_v1.py`
- Validateur : `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_rail_support_study_v1.py`
- Audit de la géométrie précédente : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_base_clearance_v1.py`
- Scène : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_rail_support_study_v1.blend`
- Rapports : `cad/reports/robot/compact_v2_mecanum_rail_support_study_v1.json`, `cad/reports/robot/compact_v2_mecanum_rail_support_study_v1_validation.json`
- Rendu : `assets/renders/compact_v2_mecanum_rail_support_study_v1/rail_and_wheel_interface.png`

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_rail_support_study_v1.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_rail_support_study_v1.py
```
