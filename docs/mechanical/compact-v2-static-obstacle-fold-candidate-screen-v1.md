<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Dépistage des candidats de repli contre le soubassement — Compact V2, V1

**Date :** 30 décembre 2026  
**Variante source :** `compact_v2_mecanum_arm_two_stage_contact_follow_study_v2`  
**Décision :** `NOT_RELEASED` — aucun des quatre candidats n'est retenu comme solution mécanique.

## 1. Objectif

Après le balayage des angles de repli (30°, 45°, 60°, 75°, 90°), cette étude reprend l'audit V3 d'enveloppe balayée du soubassement avec quatre variantes : **30°, 45°, 75° et 90°**. Elle vérifie si la réduction des intersections entre modules déplace les bras ou leurs pièces de trajectoire dans les 25 composants de soubassement modélisés.

Le générateur V3 et sa loi de yaw de référence restent inchangés. Pour chaque essai, un contrôleur temporaire en mémoire ajoute le biais de repli au yaw des rotors et applique exactement le même incrément aux **24 maillages indépendants** de chemin de bras autour de leur datum de pivot. Les éléments descendants des rotors — dont les deux étages télescopiques et les 32 maillages de patin — héritent de la rotation via leur parenté existante. Aucun fichier `.blend`, générateur de production ou mouvement de référence n'est modifié.

## 2. Loi candidate et couverture

La loi est identique à celle du dépistage inter-modules :

```text
poids = clamp(1 - angle_pivot / 90°, 0, 1)
angle_effectif = angle_pivot + fold_angle × poids
angle_rotor = angle_initial + sx × sy × angle_effectif
```

Les 24 maillages indépendants `RAISED_PATH` sont tournés autour du datum de pivot de leur module afin de rester cohérents avec le rotor. Le contrôleur confirme leur présence à chaque changement de frame. Les courses télescopiques de 96 mm + 190 mm, le levage de 47 mm et le suivi Stage 2 des 32 maillages de patin ne changent pas.

Pour chaque angle, l'audit V3 contrôle :

- **516 maillages robot** et **25 composants de soubassement** ;
- 12 900 couples robot–soubassement pendant l'insertion des plateformes ;
- 2 400 intervalles de déploiement/repli synchronisés, soit 11 520 000 évaluations de couples ;
- bornes d'AABB balayées et raffinements BVH exacts pour les intervalles tubulaires non positifs ou proches de zéro selon les règles V3.

## 3. Résultats croisés

| Biais de repli | Borne minimale robot–soubassement | Bornes non positives non résolues | Paires inter-modules restantes | Événements paire-image inter-modules | Déplacement max d'origine d'un patin à l'image 1 |
|---:|---:|---:|---:|---:|---:|
| 30° | **0,105049 mm** | 0 | 113 | 3 320 | 838,424 mm |
| 45° | **1,000017 mm** | 0 | 103 | 2 706 | 1 239,672 mm |
| 75° | **1,014345 mm** | 0 | 11 | 831 | 1 972,034 mm |
| 90° | **1,030010 mm** | 0 | 0 | 0 | 2 290,616 mm |

Les quatre variantes passent les contrôles d'intégrité de l'audit V3 et ne laissent aucune borne non positive non résolue selon ce dépistage. Cela ne constitue pas une marge de conception acceptable : la plus faible borne est de 0,105 mm, et les bornes proches de 1 mm ne prennent pas en compte une chaîne de tolérances complète. Le seuil de raffinement proche de zéro est un sélecteur de calcul, pas une exigence de jeu mécanique.

Le candidat 90° est le seul sans intersection inter-modules détectée par le dépistage BVH des 168 maillages mobiles ; il déplace toutefois l'origine d'un maillage de patin jusqu'à **2,291 m** en pose rangée. Le rapport de déplacement ne mesure pas directement l'écart au point de contact pneu, mais il est suffisamment important pour interdire de considérer le candidat comme compatible sans étude de la cible de roue.

## 4. Interprétation

Aucun candidat ne satisfait simultanément les trois conditions de sélection nécessaires :

1. absence d'intersection inter-modules ;
2. dégagement robuste par rapport au véhicule ;
3. maintien des patins sur des cibles de contact pneu réalistes pendant rangement et déploiement.

Les variantes 30°, 45° et 75° gardent respectivement 113, 103 et 11 paires d'intersection entre modules. La variante 90° supprime les intersections inter-modules échantillonnées, mais son déport des patins est massif. En outre, les bornes positives de l'audit de soubassement ne signifient pas que la position des patins sur les pneus est correcte.

**Conclusion : aucune variante n'est promue dans la CAO de production.** La prochaine vraie étape est de définir et vérifier les cibles de contact sur les pneus, puis de concevoir une trajectoire qui conserve ces cibles tout en évitant les bras voisins. Si nécessaire, il faudra revoir l'implantation des pivots et l'architecture des bras plutôt que d'augmenter uniquement l'angle de repli.

## 5. Limites importantes

- Les 25 composants du véhicule sont des proxies géométriques estimés à partir de références de topologie et d'informations publiques ; ce ne sont ni le CAO OEM installé, ni un relevé métrologique du véhicule. Le rapport source précise que les dessins et illustrations sont non dimensionnés et ne fournissent pas les coordonnées installées.
- Le dépistage ne vérifie pas directement que les patins correspondent à la surface et à la zone de contact des pneus du véhicule. Le déplacement des origines de patins est uniquement une différence de transformée monde par rapport à la pose de référence.
- Les catégories robot (châssis de base, rails, guides d'essieu, Mecanum, transmission, pivots, bras, adaptateurs et télescopes) sont comparées aux proxies du soubassement ; cela ne remplace pas une revue de toutes les interfaces de roue ou des suspensions en débattement.
- La méthode V3 utilise des bornes d'AABB balayées et un raffinement BVH mesh-vers-centreline de tube sur des intervalles sélectionnés. Elle ne prouve pas un volume balayé exact mesh-mesh pour chaque couple.
- Les jeux d'assemblage, déformations sous charge, efforts d'actionnement, attaches, transfert de charge, pression de contact, déformation des pneus, tolérances et incertitudes de mesure ne sont pas qualifiés.
- Les intersections inter-modules proviennent d'un audit séparé des surfaces BVH aux 241 images entières ; les intersections entre images ne sont pas éliminées par ce seul audit discret.

Le statut reste `NOT_RELEASED`. Aucun mouvement chargé, levage du véhicule, approbation structurelle ou lancement en fabrication n'est autorisé.

## 6. Reproductibilité

```bash
blender -b -t 2 --python cad/vehicle/tools/audit_dual_platform_underbody_fold_candidates_v1.py -- --angles 30 45 75 90
python -m pytest -q tests/test_dual_platform_underbody_fold_candidates_v1.py
```

Rapport agrégé : `cad/reports/vehicle/compact_v2_static_obstacle_fold_candidates_v1.json`. Les rapports détaillés par angle sont dans `cad/reports/vehicle/dual_platform_underbody_fold_candidate_*_v1.json`.
