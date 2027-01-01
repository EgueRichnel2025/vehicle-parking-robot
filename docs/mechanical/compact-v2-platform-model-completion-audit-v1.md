<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — audit de complétude du modèle de plateforme

**Statut :** `INVENTORY_PASS_ENGINEERING_INTEGRATION_BLOCKED`  
**Date de référence :** 24 décembre 2026.  
**Portée :** scènes maîtresses compact V2, scène de présentation, intégration du bras V5 et interface locale V8. Cet audit ne couvre pas l'approbation de résistance, de fabrication ou de levage.

## Ce qui existe réellement dans la CAO

| Scène native | Objets | Maillages | Périmètre observé |
|---|---:|---:|---|
| `elantra_se_2025_robot_compact_v2_retracted_assembly_v1.blend` | 198 | 176 | Véhicule de référence, 2 groupes robot avant/arrière, 4 pneus — pose rétractée importée depuis la génération compact V2. |
| `elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend` | 208 | 184 | Même intégration à deux robots et quatre pneus — pose déployée issue de la géométrie conceptuelle V2. |
| `elantra_se_2025_robot_presentation_platforms_only_v1.blend` | 233 | 187 | Deux bases compact V2, châssis véhicule et proxies animés de bras ; vue de présentation, pas assemblage détaillé de quatre bras. |
| `elantra_se_2025_robot_compact_v2_front_arm_v5_vertical_lift_carriage_v1.blend` | 385 | 345 | Étude détaillée d'un seul bras avant gauche avec boom télescopique, chariot vertical, pointe et patin ; le reste du véhicule reste une référence d'intégration. |
| `front_arm_v8_joint_assembly_v1.blend` | 8 | 4 | Étude locale d'une section RHS 76×88×4,5, d'une selle et de deux cordons C conceptuels. Ce n'est ni un bras complet ni une fixation V5 acceptée. |

La scène de présentation contient 56 objets dans `Compact_v2_Actual_Base_CAD` et 32 dans `Compact_v2_Animated_Arm_Proxies`. Ces 32 objets représentent huit chaînes de quatre éléments (pivot, poutre, coulisseau et patin), mais restent des proxies animés. Ils ne remplacent pas les composants V5 détaillés.

La scène V5 contient un seul mécanisme détaillé front-left. Les quatre pneus visibles sont ceux du véhicule de référence ; ils ne prouvent pas que quatre mécanismes de levage complets sont présents.

## Blocages d'ingénierie qui empêchent la fusion

- Le gate de préparation mécanique V5 est `BLOCKED_PREREQUISITES_MISSING` : **0/6** portes ont leurs entrées physiques validées. Les portes couvrent l'interface châssis, les charges, le guidage, le pivot et sa retenue axiale, la fixation structurelle et les verrous positifs indépendants.
- Le dépistage du chemin de charge rejette l'architecture actuelle de chariot V5 comme reprise de la charge de service. La paire de tiges Ø8 à faible entraxe n'est pas acceptée pour le moment de service ; le moteur et la vis ne remplacent pas des verrous mécaniques indépendants.
- La correspondance V5/V8 est seulement un recalage de repères CAO. Le RHS V8 hypothétique ne correspond pas directement au longeron V5 ouvert ; le rapport confirme `direct_v8_to_v5_compatibility = false`.
- Le scénario V8 isolé révèle un volume d'interférence selle/cordon d'environ 4,725 mm³ de chaque côté. Le joint doit être repris et revalidé même comme étude locale avant d'être candidat à une intégration.
- Un modèle MuJoCo séparé, `four_wheel_vehicle_lift_v1`, instancie quatre modules TR24×5 autour d'un châssis rigide et passe ses contrôles numériques. Il s'agit d'une autre génération de mécanisme, pas du modèle maître compact V2 ; il suppose des roues/châssis rigides, des transmissions idéales et ne valide pas le partage de charge d'un véhicule flexible.

## Conclusion

Les scènes rétractée et déployée prouvent qu'une **intégration visuelle à deux bases et quatre pneus** existe. Elles ne prouvent pas que le mécanisme détaillé le plus récent est assemblé quatre fois, que les attaches au châssis sont dimensionnées, ou que la plateforme peut porter et déplacer un véhicule.

Il n'existe donc pas encore un assemblage CAO maître complet, homogène et libéré qui réunisse les deux plateformes, les quatre bras détaillés, les interfaces structurelles acceptées et les équipements de mobilité/commande. Il ne faut pas fusionner les V5, V8 et TR24×5 par simple copie géométrique : leurs bases, repères, profils et chemins de charge ne sont pas démontrés compatibles.

## Ordre de suite

1. Figer l'architecture de levage mobile retenue pour la plateforme compacte ; garder le banc de levage TR24×5 comme projet d'essai séparé tant que son transfert n'est pas étudié.
2. Obtenir le relevé physique du châssis hôte et une base de charges vérifiée, puis redessiner le support de pivot, le guidage et les verrous V5.
3. Résoudre la géométrie selle/cordons V8 et établir une interface mesurée au V5 avant tout adaptateur.
4. Une fois un coin mécaniquement revu, l'intégrer dans un assemblage de référence puis le dupliquer/mirrorer aux quatre pneus avec vérifications exactes de collisions, de synchronisation et de charges.
5. Traiter la mobilité des deux robots, les capteurs, les contrôleurs, la coordination, la mission et les arrêts sûrs comme sous-systèmes et portes de validation distincts.

## Reproduction

```bash
blender -b -t 2 --python cad/robot/tools/audit_compact_v2_platform_model_completion_v1.py
python3 -m pytest -q tests/test_compact_v2_platform_model_completion_audit.py
```

Les rapports JSON/CSV générés sont dans `simulation/results/compact_v2_platform_model_completion_audit_v1/`. Les scènes Blender sources ne sont pas modifiées.

## Mise à jour — intégration Mecanum, longerons et nouveau chemin de bras (24 décembre 2026)

Le candidat Mecanum a maintenant une variante de longeron creux indépendante. Après réouverture de la scène et validation des 4 longerons, 16 bagues, 8 arbres, 72 axes et 8 flasques, le contrôle statique ne relève aucune interférence non prévue. Les jeux géométriques minimaux sont de 0,82 mm entre les axes de galets et les longerons et de 1,39 mm entre flasques et longerons. Les bagues sont des douilles simples non qualifiées ; les longerons restent des proxies.

L'audit dynamique a aussi découvert une omission de l'ancien balayage de déploiement : celui-ci ne vérifiait pas les bras contre les roues motrices du robot. Le chemin à faible hauteur produit 360 intersections Boolean Exact positives sur cinq poses de transition/déploiement (72 paires par pose), alors que les positions repliées de début et de fin sont libres.

Une variante de trajectoire avec 47 mm de levée temporaire des pivots a été créée dans une scène séparée. Son balayage AABB sur 181 images ne montre aucune intersection avec les maillages Mecanum ou les enveloppes de sous-caisse utilisées. Les jeux minimaux restent modestes (environ 2 mm côté entraînement, 16 mm sous caisse). Le mécanisme réel de levée des pivots, les guidages, l'actionneur, le verrouillage et les efforts ne sont pas conçus.

Cette avancée améliore l'intégration géométrique de la base et propose un chemin de mouvement candidat ; elle ne rend toujours pas la plateforme complète, dimensionnée ou libérée. Les 4 bras détaillés, les attaches au châssis, les roulements, les charges, le freinage, le contrôle, les sécurités et les essais physiques restent des portes de complétude.

## Mise à jour — guidage du pivot relevable (24 décembre 2026)

Une scène séparée détaille désormais le conditionnement d'un pivot relevable sur les huit coins : 8 chapes monoblocs, 16 tiges de guidage Ø12 à entraxe 68 mm, 8 vis de translation proxies, 8 plaques fixes supérieures, 8 plaques d'ancrage internes et 32 colliers de butée. La course étudiée reste de 47 mm. Les tiges commencent à Z=58 mm et les plaques internes sont placées dans la partie haute de la cavité ; cette implantation évite l'intersection exacte initialement détectée avec les arbres de sortie.

Après réouverture de la scène, le validateur examine 84 maillages (4 longerons et 80 pièces d'élévateur), 328 interfaces booléennes et 181 images de trajectoire. Aucune intersection de volume au-delà de la tolérance numérique de 0,01 mm³ n'est relevée sur les interfaces ciblées. Le balayage AABB ne montre aucune collision entre chapes et entraînements/sous-caisse ni entre supports fixes et ces enveloppes. Les jeux minimaux sont de 3,82 mm côté chapes/entraînement, 2,00 mm côté supports fixes/entraînement et 16,00 mm côté supports/sous-caisse.

Cette étape remplace les simples repères de levée par une étude de conditionnement de guidages et de butées, mais ne constitue pas un mécanisme approuvé. Les tiges, paliers, vis, écrous, motoréducteurs, freins, ancrages, renforts de longeron, palier d'orientation et verrous positifs restent non sélectionnés. Les charges, la résistance, la stabilité, la FEA et les essais physiques ne sont pas établis ; mouvement en charge, levage réel et fabrication restent interdits/non autorisés. La scène et le rapport détaillé sont décrits dans `compact-v2-mecanum-pivot-elevator-guide-study-v1.md`.

## Mise à jour — cartouche de lacet à deux rangées (25 décembre 2026)

Une scène dérivée de l'élévateur guidé remplace les huit webs pleins par huit passages d'arbre Ø12,4 mm et huit cartouches de lacet à deux rangées séparées de 10 mm. Chaque pivot reçoit un logement OD18/ID16,2 mm, un arbre proxy Ø10 mm, deux bagues intérieures/extérieures, un pont support avec passage de vis de translation et un adaptateur de pied de bras. Le jeu nominal logement/vis est de 2,239 mm.

La réouverture indépendante de la scène valide 112 maillages (104 nouveaux composants et huit chapes modifiées), 144 interfaces booléennes et un balayage de 181 images. Les collisions AABB détectées contre 176 maillages Mecanum et les 25 enveloppes de sous-caisse utilisées sont nulles ; les jeux minimaux sont de 2,823 mm et 3,000 mm. Le détail est dans `compact-v2-mecanum-yaw-bearing-cartridge-study-v1.md`.

La variante reste un conditionnement géométrique. Les roulements catalogue, les ajustements, la retenue axiale des bagues et de l'arbre, les fixations pont/chape et pied/poutre, la section constante de la poutre, les efforts, les matériaux, le frein/motorisation de lacet et la qualification structurelle restent non définis. Aucune FEA, aucun mouvement chargé, aucun levage réel et aucune fabrication ne sont autorisés.

## Mise à jour — interface racine poutre/pivot de lacet (25 décembre 2026)

Une variante à section constante 146 ×54 ×16 mm et quatre passages Ø5,5 mm (motif 32 ×30 mm) a été générée pour huit bras. Elle intègre géométriquement un patin, un pont de transfert 22 ×18 ×5 mm, un moyeu OD24/ID10,2 et un arbre proxy Ø10 ×39 mm.

**Décision : variante bloquée.** Le dépistage sur 181 images ne détecte pas de collision des nouvelles pièces avec les maillages d'entraînement Mecanum, mais il conserve des recouvrements avec les enveloppes de sous-caisse/échappement et des interfaces exactes non résolues à la racine. Le rapport détaillé et les paires fautives sont dans `compact-v2-mecanum-yaw-beam-root-fastener-interface-study-v1.md` et son JSON de validation. La cartouche de lacet reste une étude de conditionnement ; le raccord de poutre doit être redessiné avec l'implantation du pivot avant toute qualification.

## Mise à jour — décision d'architecture de levage de référence (27 décembre 2026)

Le jalon P0 est maintenant clos au niveau de la cohérence de modèle : la famille **bras latéral à pivot relevable et télescopage** est retenue comme référence géométrique de la plateforme mobile compact V2. Le mécanisme TR24×5 à rouleaux sous bande de roulement reste un banc/une alternative séparée et n'est pas fusionné dans les scènes Mecanum. Cette décision repose sur la continuité du package Mecanum, du chemin cinématique à pivot relevé, du guidage de pivot et des études de télescopage ; elle ne prétend pas que le contact latéral est mécaniquement supérieur ou qualifié.

Le registre complet, les motifs, les limites et les conditions de réouverture sont dans `docs/decisions/compact-v2-lifting-architecture-baseline-v1.md`; le rapport structuré est `cad/reports/robot/compact_v2_lifting_architecture_baseline_v1.json`. L'audit de complétude lit maintenant ce registre et retire le P0 de sa liste des prochaines tâches.

Le P1 devient le prochain blocage : obtenir une métrologie physique du châssis hôte et une base de charges véhicule vérifiée, puis redéfinir le support de pivot, les guidages, les retenues et les verrous positifs. Le gate V5 reste à **0/6** et aucune autorisation de mouvement en charge, de fabrication ou de levage n'est créée par cette décision. Le modèle maître complet reste incomplet.


## Mise à jour — audit des entrées P1 (27 décembre 2026)

Le prochain jalon a été audité sans créer un nouveau formulaire : le contrôle réutilise l'entrée métrologique V5 existante et ses validateurs, les audits géométriques, le registre de véhicule et les rapports de charge historiques. Résultat : les 17 définitions métrologiques du membre hôte restent vides (0 observation), aucun échantillon physique, matériau, type de section, permission d'attache ou photo n'est enregistré. Le modèle nominal du longeron provient d'une boîte VTK 560×40×42 mm sans section creuse ni épaisseur de paroi.

Le registre véhicule garde l'Elantra SE 2025 USA comme candidat provisoire. La longueur de travail est résolue à 4 676 mm selon la fiche officielle Hyundai USA spécifique à la SE (184,1 in = 4 676,14 mm) ; les 4 710 mm du manuel général restent une référence secondaire non retenue pour cette finition. La plage de masse de gamme de 1 236–1 301 kg concerne plusieurs versions et la masse exacte SE reste à confirmer. Aucun GVWR/masse maximale chargée ni pesée d'essieu/roue n'est présent. Le rapport V5 réutilise une hypothèse historique de 1 600 kg et un effort de 4 237,92 N par bras ; l'origine est la cassette à rouleaux sous bande de roulement avec coin TR24×5. Cette base n'a pas été réconciliée avec la famille de bras latéral actuellement retenue.

Le rapport `simulation/results/compact_v2_lift_p1_input_readiness_v1.json` maintient explicitement deux portes P1 bloquées : métrologie du longeron robot et base de charges véhicule/contact du flanc du pneu. La note détaillée est `docs/mechanical/compact-v2-lift-p1-input-readiness-v1.md`. Aucun chiffre manquant n'est inféré et aucune autorisation de dimensionnement, FEA, fabrication, mouvement chargé ou levage n'est accordée.


## Mise à jour — audit de la paire de plateformes et des bras proxies (27 décembre 2026)

La scène de présentation dérivée comporte deux bases statiques de 28 maillages chacune, positionnées à X=−1 360 mm et X=+1 360 mm. Chaque base a quatre chaînes de bras proxies (pivot Empty non animé, poutre, coulisseau, patin), et les 24 maillages animés partagent les mêmes sept frames clés. Quatre pneus de référence sont visibles. Ce calendrier commun n'est pas une synchronisation de mission : aucune base n'a de trajectoire propre, aucun contrôleur ne coordonne les robots et les mécanismes de levage V5 détaillés ne sont pas présents quatre fois.

L'audit de réouverture est consigné dans `docs/mechanical/compact-v2-dual-platform-presentation-synchronization-audit-v1.md` et `cad/reports/robot/compact_v2_dual_platform_presentation_synchronization_audit_v1.json`. ROB-06/ROB-07 restent PARTIAL ; aucune validation de dégagement continu, de résistance ou de levage n'est ajoutée.
