# Compact V2 — séquence de rangement après rétraction des télescopes

**Date :** 30 décembre 2026  
**Statut :** séquence cinématique échantillonnée et écrans proxy réussis — NOT_RELEASED

## Pourquoi cette étude

Le candidat de la PR #21 évitait les intersections intermodules sur le cycle normal, mais le déplacement maximal d’un patin V6 dans la configuration repliée restait de 1 915,50 mm, pour une moyenne de 1 052,08 mm.

Abaisser simplement les angles de repli réduit fortement ces valeurs à l’image de rangement, mais le premier essai de cette carte d’angles sur le cycle synchronisé a échoué (100 paires distinctes, 1 346 événements d’intersection). Cette carte n’est donc utilisée qu’après la rétraction complète. La nouvelle proposition sépare donc les deux opérations : le cycle télescopique existant se termine d’abord, puis les modules changent d’orientation alors que Stage1 et Stage2 sont entièrement rentrés (image 241).

## Carte finale de rangement

| Module | Biais final |
|---|---:|
| Front / sx+1 / sy+1 | 0° |
| Front / sx+1 / sy-1 | 0° |
| Front / sx-1 / sy+1 | 60° |
| Front / sx-1 / sy-1 | 60° |
| Rear / sx+1 / sy+1 | 40° |
| Rear / sx+1 / sy-1 | 40° |
| Rear / sx-1 / sy+1 | 10° |
| Rear / sx-1 / sy-1 | 10° |

La séquence n’est pas une simple interpolation simultanée. Les paires opposées sont traitées l’une après l’autre. Pour les deux paires avant, une recherche sur une grille de 2,5° choisit les itinéraires et vérifie chaque arête à des incréments de 0,5°. Les deux paires arrière utilisent les chemins issus de la recherche pairwise, ensuite vérifiés lors de l’audit global.

La paire avant sy+1 passe temporairement par un biais allant jusqu’à 137,5°. Cette excursion angulaire devra être comparée aux butées, aux articulations, aux flexibles et aux contraintes physiques avant tout dessin mécanique ou mouvement motorisé.

## Résultats intermodules

Le replay global vérifie chaque incrément de 0,5° du module déplacé contre les meshes des sept autres modules.

| Mesure | Résultat |
|---|---:|
| Paires de modules traitées | 4 |
| Incréments vérifiés | 1 065 |
| Intersections de surface détectées | 0 |
| Paires candidates AABB/BVH vérifiées | Toutes les candidates |

Aucune intersection de surface n’a été détectée parmi les poses échantillonnées. Ce résultat n’est pas une preuve de balayage continu exact entre les incréments.

## Déplacement des patins V6

Les 32 meshes V6 restent attachés cinématiquement à leur membre Stage2 correspondant. Le déplacement est mesuré par rapport à la pose de biais nul au même instant.

| Mesure en position rangée | PR #21 | Nouvelle séquence |
|---|---:|---:|
| Déplacement maximal | 1 915,50 mm | 1 221,45 mm |
| Déplacement moyen | 1 052,08 mm | 360,83 mm |

Le déplacement maximal diminue d’environ 36,2 % et la moyenne d’environ 65,7 %. Les valeurs restent importantes : la séquence améliore le rangement relatif, mais ne démontre pas un rangement compact au sens industriel.

## Écran sous-châssis pendant la séquence

Après rétraction complète, les meshes des modules qui changent d’orientation et les 24 meshes indépendants de bras relevés sont évalués par intervalles contre les 25 composants proxy du dessous du véhicule.

| Mesure | Résultat |
|---|---:|
| Poses de transition rejouées | 1 065 |
| Meshes robot de référence | 516 |
| Composants proxy sous-châssis | 25 |
| Paires robot/proxy uniques réconciliées | 12 900 |
| Évaluations d’intervalles sur les meshes modifiés | 479 250 |
| Bornes proxy non positives non résolues | 0 |
| Borne minimale pendant la transition | 34,134867 mm |
| Borne minimale globale, état initial inclus | 16,000001 mm |

La borne de 16,000001 mm appartient à l’état sûr initial, sur le guide d’élévateur avant contre le pare-chaleur moteur proxy. La plus petite borne parmi les échantillons de la transition elle-même est de 34,134867 mm.

Cet écran utilise les bornes AABB balayées de la méthode V3 avec la distance à la ligne centrale pour les obstacles de type tube. Les composants sous-châssis sont des approximations estimées, pas des données OEM ni un relevé du véhicule. Les boîtes et ellipsoïdes restent évalués par AABB. Les résultats ne constituent donc pas une preuve exacte de volume balayé ni une marge de conception approuvée.

## Ce que cela ne valide pas

- Les butées mécaniques et la possibilité physique d’atteindre les orientations, notamment l’excursion de 137,5°.
- Les actionneurs, freins, verrous, capteurs, synchronisation et stratégie de commande de la séquence après rétraction.
- Les collisions sous-échantillonnées entre les incréments angulaires.
- Les charges, la rigidité, la fatigue, les fixations, la rétention, le transfert de charge et la déformation des pneus.
- Le contact chargé avec le véhicule, les tolérances, le débattement de suspension, la planéité du sol et l’ajustement physique.
- Le levage d’un véhicule ou une autorisation de fabrication.

engineering_release = NOT_RELEASED. Aucun mouvement chargé ou levage n’est autorisé par ces études.

## Reproduction

Depuis la racine du dépôt, lancer :

    blender -b -t 2 --python cad/vehicle/tools/audit_compact_v2_full_staged_stow_transition_v1.py
    blender -b -t 2 --python cad/vehicle/tools/audit_compact_v2_stow_transition_underbody_v1.py
    pytest -q tests/test_compact_v2_staged_stow_transition_v1.py

Rapports :
- cad/reports/robot/compact_v2_full_staged_stow_transition_v1.json
- cad/reports/vehicle/compact_v2_stow_transition_underbody_v1.json
