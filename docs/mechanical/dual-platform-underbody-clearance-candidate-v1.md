<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Écran statique de dégagement des deux plateformes sous le véhicule — v1

**Date :** 28 décembre 2026  
**Statut :** `STATIC_DEPLOYED_POSE_UNDERBODY_PROXY_SCREEN_PASSES_CANDIDATE_FRAME_NOT_INSERTION_VALIDATION`  
**Tâches liées :** P0-02, ROB-01, VEH-04, INT-02, ROB-02, MOB-01

## 1. Objectif et périmètre

Cet audit confronte la géométrie statique déployée des deux plateformes Compact V2 aux 25 composants de soubassement de l'Elantra SE 2025 simplifiée. Il utilise la transformation candidate Rz(π) récupérée depuis les origines CAO et les racines des roues des deux bases. Cette transformation n'est appliquée qu'aux copies mathématiques temporaires des matrices/boîtes des objets pour les comparaisons ; les scènes `.blend` sources et les MJCF ne sont ni modifiés ni sauvegardés.

Scènes et rapports contrôlés par SHA-256 :

- `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_reach_integration_study_v2.blend` ;
- `cad/reports/robot/compact_v2_mecanum_arm_reach_integration_study_v2.json` ;
- `cad/reports/vehicle/dual_platform_base_frames_v1.json` ;
- `cad/reports/robot/underbody_component_collision_report_v1_1.json` ;
- `cad/reports/robot/underbody_component_coordinate_alignment_v2.json`.

L'inventaire robot inclut **508 maillages actifs** : 16 pièces de base CAO, 168 pièces de huit roues Mecanum, 40 pièces de transmission, 28 pièces de rails/guidages, 32 pièces de chemin de bras relevé, 80 pièces d'élévateur, 88 pièces de cartouche yaw, 8 adaptateurs de racine et 48 pièces de reach/contact déployé. Les anciennes scènes de comparaison masquées, les keep-outs hérités et les éléments purement visuels du véhicule ne sont pas comptés comme pièces robot actives.

## 2. Méthode

Chaque maillage robot est confronté à chacun des 25 composants d'underbody, soit **12 700 paires** dans la pose statique déployée (frame 51). Les 25 composants comprennent 15 tubes, 6 boîtes et 4 ellipsoïdes. Leurs enveloppes dérivent du rapport v1 ; les AABB recalculées concordent avec le rapport sous-bassement aligné v2 à l'intérieur de 2 mm (résiduel observé maximal : 0 m).

Le premier niveau est un test AABB. Les paires candidates sont ensuite affinées selon la primitive de l'obstacle :

- **Tubes :** distance minimale du segment d'axe à l'OBB du maillage robot, moins le rayon nominal supposé du tube. C'est une borne inférieure conservative envers l'enveloppe tubulaire modélisée.
- **Boîtes :** séparation par axes (SAT) entre l'OBB robot et la boîte alignée.
- **Ellipsoïdes :** distance des AABB à l'enveloppe AABB de l'ellipsoïde, qui reste une borne inférieure conservative.

Les maillages robot restent en coordonnées natives de la scène V2 ; leur placement candidat vers le repère véhicule est évalué par Rz(π). Les composants d'underbody sont pris dans leur repère projet aligné (+X avant, +Y gauche, +Z haut). Le rapport ne reconstruit pas une trajectoire et ne vérifie que la pose déployée statique.

## 3. Résultats

| Indicateur | Résultat |
|---|---:|
| Maillages robot actifs | 508 |
| Composants underbody | 25 |
| Paires robot × underbody contrôlées | 12 700 |
| Recouvrements AABB bruts | 18 |
| Recouvrements AABB avec dégagement affiné positif | 18 / 18 |
| Paires avec borne affinée nulle ou négative | 0 |
| Plus petit dégagement inférieur de l'écran proxy | **0,980575 mm** |

Le cas limitant est le coulisseau télescopique `ARM_REACH_TELESCOPIC_SLIDER | Front | sx-1 sy+1` face au tube proxy `front_right_lower_arm_outer`. La méthode est `SEGMENT_TO_TRANSFORMED_OBJECT_OBB_MINUS_ASSUMED_TUBE_RADIUS`. L'écran reprend ainsi le cas limite de l'audit de reach V2, mais l'étend à l'ensemble des sous-ensembles actifs robot (bases, roues, transmission, pivot, yaw, rails et bras).

| Groupe robot | Minimum de l'écran proxy | Pièce / obstacle limitant |
|---|---:|---|
| Base CAO | 95,000 mm | `Front_Compact_v2_Base_01` / `front_engine_sump_guard` |
| Transmission | 65,000 mm | `DRIVE_WHEEL_RING | Front | 23` / `front_engine_sump_guard` |
| Roues Mecanum | 63,000 mm | `MECANUM_SIDE_PLATE | Front | rear_left | LEFT` / `front_engine_sump_guard` |
| Rails et guidages | 84,000 mm | `RAIL_TOP_ACCESS_COVER | Front | 1` / `front_engine_sump_guard` |
| Chemins de bras relevés | 6,500 mm | `Front_Arm_-1_-1_RAISED_PATH_beam` / `front_subframe_center_brace` |
| Élévateurs | 16,000 mm | `PIVOT_LIFT_GUIDE_ROD_A | Front | sx+1 sy-1` / `front_engine_sump_guard` |
| Cartouches yaw | 7,000 mm | `YAW_ROTATING_SPINDLE_D10 | Rear | sx-1 sy-1` / enveloppe AABB `rear_muffler` |
| Adaptateurs de racine | 4,500 mm | `YAW_ARM_ROOT_ADAPTER_PAD | Rear | sx-1 sy-1` / enveloppe AABB `rear_muffler` |
| Reach et contacts déployés | **0,981 mm** | coulisseau Front / bras inférieur avant droit |

Les 18 recouvrements AABB sont conservés dans le rapport JSON pour inspection ; chacun reçoit une borne de dégagement positive avec sa méthode correspondante. Un recouvrement AABB seul n'est donc pas compté comme collision géométrique.

## 4. Interprétation

Dans la pose déployée candidate et sous les géométries proxy disponibles, aucun des 508 maillages actifs ne reçoit de borne d'écran nulle ou négative contre les 25 obstacles d'underbody. La marge minimale de 0,981 mm est toutefois très faible ; elle ne constitue pas une marge de conception, une tolérance, une réserve de déformation ou une preuve de fonctionnement. Le jeu réel pourrait être inférieur si les dimensions, les positions, les charges ou les déformations diffèrent des hypothèses.

Les catégories d'underbody restent hétérogènes : 12 éléments ont une identité/variante documentée, mais les sections et positions demeurent supposées ; d'autres sont des enveloppes schématiques, de panneaux estimés, de silencieux/échappement ou d'options d'émissions/usine non confirmées. Les points de dégagement sont donc des distances à des proxies, non à une CAO OEM relevée.

## 5. Ce qui reste non validé

- Les trajectoires d'approche et d'insertion des bases, les volumes balayés continus et la totalité du cycle déploiement/rétraction/rangement.
- Les déplacements indépendants des bases, la suspension en charge, les variations de hauteur du véhicule, l'irrégularité du sol, les déformations et l'empilement de tolérances.
- Le contact chargé avec les pneus, les efforts de serrage, la pression, la stabilité, la résistance structurale, la FEA, la sécurité et la capacité de levage.
- La géométrie OEM précise des 25 éléments de soubassement et la confirmation des options d'usine/échappement.

**Décision :** l'écran statique de dégagement candidat passe, mais il ne clôt pas le corridor d'insertion. `VEH-04` reste `BLOCKED`, `INT-02` reste `PARTIAL`, `ROB-02` et `MOB-01` restent `BLOCKED`, et `P0-02` / `ROB-01` restent `PARTIAL`.

Le script exécutable est `cad/vehicle/tools/audit_dual_platform_underbody_clearance_candidate_v1.py`, le rapport machine-readable est `cad/reports/vehicle/dual_platform_underbody_clearance_candidate_v1.json`, et le test est `tests/test_dual_platform_underbody_clearance_candidate_v1.py`.


## 6. Rejeu cinématique discret du corridor d'insertion

Le rejeu comparatif et son échantillonnage dense sont documentés séparément dans docs/mechanical/dual-platform-insertion-frame-alignment-v1.md. Il examine la trajectoire archivée avec le lacet arrière historique (0) puis avec le lacet candidat CAO (π) : 2 161 configurations par rejeu à 180 Hz, zéro échantillon de contact parasite dans les deux cas, et 121 requêtes de distance à 10 Hz par rejeu. La distance signée minimale échantillonnée dans la configuration candidate est de 15,945942 mm ; les six marqueurs de contact par pneu sont présents à la fin.

Cette preuve complète l'écran statique mais ne le remplace pas : les deux utilisent des représentations simplifiées, et l'échantillonnage discret n'établit aucun volume balayé continu. VEH-04 reste BLOCKED et INT-02 reste PARTIAL.


## 7. Certificat intervalle continu du rejeu sous caisse

Le rejeu d'insertion est maintenant complété par une borne conservatrice de dégagement continu pour les géométries collision MuJoCo simplifiées. La méthode et ses hypothèses sont détaillées dans docs/mechanical/dual-platform-insertion-frame-alignment-v1.md §6. Pour chaque couple et chaque intervalle, elle utilise d(midpoint) - V_pair(interval) × interval_width/2 ; les vitesses sont bornées depuis les dérivées exactes des quintiques analytiques, la cinématique des articulations, le déplacement télescopique et la croissance du bras principal. Les intervalles dont la borne est positive mais ≤5 mm sont subdivisés ; aucune borne non positive ne peut passer.

Les deux conventions de lacet arrière certifient 3 050 couples, dont 24 contacts rouleau–pneu affectés exclus et 72 couples croisés testés, 120 intervalles initiaux de 0,1 s par couple et 366 768 évaluations adaptatives ; 384 intervalles sont subdivisés, aucune collision observée et aucun intervalle non résolu. La borne inférieure continue minimale est **5,085795 mm**. Les 56 géométries articulées sont contenues dans le rayon vérifié de 1 m (maximum mesuré centre-pivot + rayon : 0,789503 m).

Ce certificat couvre uniquement les géométries collision et le mouvement analytique du monde MuJoCo proxy, avec véhicule fixe. Il ne certifie pas le volume balayé des 508 maillages CAO, les pièces OEM, le mouvement de suspension, les tolérances, les efforts ou une insertion physique. VEH-04 reste BLOCKED et INT-02 PARTIAL.


## 8. Écran continu de translation rigide des AABB CAO

Un audit complémentaire est disponible dans `docs/mechanical/dual-platform-underbody-swept-aabb-v1.md`. Il reprend les 508 maillages actifs de la scène CAO déployée, applique le repère candidat Rz(π), puis étend chaque AABB sur toute la translation longitudinale monotone du scénario d'insertion (avant +1,39→0 m ; arrière −1,39→0 m). Les deux extrémités suffisent pour l'enveloppe AABB de cette translation rigide à lacet, Y et Z constants ; la monotonie est contrôlée sur 1 201 instants.

Les 12 700 paires maillage–composant sont évaluées. Les bornes inférieures sont toutes positives, avec un minimum de **0,934278 mm** au coulisseau télescopique avant droit face au tube proxy du bras inférieur avant droit. Aucun couple n'a une borne nulle ou négative.

Cette preuve est strictement limitée à la translation rigide des AABB de la géométrie CAO statique déployée. Elle n'anime pas le pivot des bras, leur extension télescopique ni l'élévateur ; elle ne calcule pas le volume balayé exact des maillages et conserve les 25 composants sous caisse proxy. Elle ne remplace donc pas une validation du cycle d'insertion complet. VEH-04 reste BLOCKED et INT-02 PARTIAL.


## 9. Rejeu synchronisé des mouvements articulés sur la variante télescopique à deux étages

Un audit distinct est maintenant disponible dans `docs/mechanical/dual-platform-underbody-synchronized-articulated-sweep-v1.md`. Il utilise la scène de variante télescopique à deux étages — et non la scène V2 intégrée à coulisseau unique — et sépare l'insertion des plateformes repliées du cycle articulé à leur position finale.

Les 516 maillages actifs sont confrontés aux 25 proxies de soubassement. Le premier volet vérifie les deux translations d'insertion complètes, bras repliés. Le second rejoue le cycle CAO de 241 images avec dix sous-intervalles par image : yaw signé 90°, levée de pivot 47 mm, premier étage 96 mm et deuxième étage 190 mm relatifs (286 mm absolus). Les 24 maillages indépendamment animés du chemin de bras sont également échantillonnés.

Les 12 900 paires uniques sont contrôlées ; le cycle contient 2 400 intervalles et 11 520 000 évaluations de paires. Les 69 intervalles tube à borne AABB non positive ont reçu un raffinement BVH sur les triangles des maillages et les axes échantillonnés des tubes ; 36 sous-intervalles adaptatifs supplémentaires ont été évalués. Aucune paire ne conserve une borne inférieure finale nulle ou négative.

La borne globale la plus faible reste cependant **0,000011 mm** (étage 1 télescopique avant contre `front_subframe_left_rail`). Cette valeur est pratiquement nulle et ne représente pas une marge de conception. Les autres minima par famille sont également très faibles sur les chemins de bras (0,024 mm), le reach/contact (0,027 mm) et les adaptateurs de racine (0,031 mm).

**Limites critiques :** la scène télescopique est une variante candidate séparée ; les 32 solides V6 de contact pneu restent parentés au rotor, et non au deuxième étage, dans la hiérarchie source. Leur suivi axial par l'étage n'est pas modélisé ou validé. Les 25 composants de soubassement restent des proxies estimés ; les BVH ne raffinent que les intervalles tube initialement non positifs, et aucun volume balayé OEM exact, charge, suspension, tolérance ou fonctionnement physique n'est établi.

Le statut reste `NOT_RELEASED` : `VEH-04` demeure `BLOCKED`, `INT-02` demeure `PARTIAL`, `ROB-02` et `MOB-01` demeurent `BLOCKED`, `P0-02` et `ROB-01` demeurent `PARTIAL`.
