# Intégration géométrique — Hyundai Elantra SE 2025 + robot compact v2

- Date : 13 décembre 2026
- Statut : **assemblage 3D préliminaire — placement vérifié dans Blender, jeux mécaniques non validés**
- Véhicule : Hyundai Elantra SE 2025, spécification États-Unis
- Robot : compact split-frame v2, export CAD existant

## 1. Objectif

Positionner le robot compact v2 existant sous l'Elantra de référence, au niveau des deux essieux. L'assemblage distingue deux états : robots repliés pour l'insertion et bras déployés pour atteindre les roues.

## 2. Architecture reprise

- 2 robots par véhicule : un à l'essieu avant et un à l'essieu arrière.
- 4 bras pivotants/télescopiques par robot, soit 8 bras au total.
- Enveloppe repliée par robot : 620 × 384 × 90 mm.
- Base à deux longerons et tunnel central ouvert de 216 mm.
- Roues motrices robot : diamètre 90 mm.
- Bras déployés vers les flancs intérieurs des pneus.
- Empattement de référence : 2 720 mm ; centres d'essieux à X = ±1 360 mm.
- Voies 15 pouces : 1 593 mm avant et 1 603 mm arrière.
- Pneus véhicule : 195/65 R15.

## 3. Fichiers créés

Scènes Blender éditables :
- `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_retracted_assembly_v1.blend`
- `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend`

Rendus :
- `assets/renders/elantra_se_2025_compact_v2_integration_v1/elantra_se_2025_robot_compact_v2_retracted_isometric.png`
- `assets/renders/elantra_se_2025_compact_v2_integration_v1/elantra_se_2025_robot_compact_v2_retracted_top.png`
- `assets/renders/elantra_se_2025_compact_v2_integration_v1/elantra_se_2025_robot_compact_v2_deployed_isometric.png`
- `assets/renders/elantra_se_2025_compact_v2_integration_v1/elantra_se_2025_robot_compact_v2_deployed_top.png`

Rapports et guide :
- `assets/renders/elantra_se_2025_compact_v2_integration_v1/elantra_se_2025_robot_compact_v2_retracted_assembly_report.json`
- `assets/renders/elantra_se_2025_compact_v2_integration_v1/elantra_se_2025_robot_compact_v2_deployed_assembly_report.json`
- `assets/renders/elantra_se_2025_compact_v2_integration_v1/integration_validation_summary_v1.json`
- `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/README.md`

## 4. Résultats géométriques Blender

| État | Maillages par robot | Enveloppe robot par essieu |
|---|---:|---:|
| Replié | 48 | 620 × 384 × 90 mm |
| Déployé | 52 | environ 620 × 1 406 × 115 mm |

Le GLB déployé intègre deux pneus de référence pour illustrer le contact. Ils ont été exclus de l'assemblage final, car les quatre pneus de l'Elantra sont déjà présents dans la scène véhicule.

Dans l'état déployé, l'enveloppe latérale des bras atteint environ ±703 mm depuis l'axe longitudinal du véhicule. Les positions nominales des flancs intérieurs des pneus sont environ ±699 mm à l'avant et ±704 mm à l'arrière. Il s'agit d'un contrôle de positionnement d'enveloppe, pas d'une validation du point exact de contact, de la pression admissible ou de la déformation du pneu.

## 5. Réserve sur le passage sous caisse

L'étude compacte v2 existante rapporte :
- écart vertical AABB minimal en position installée : 65 mm à l'avant et 75 mm à l'arrière ;
- écart vertical AABB minimal sur les trajectoires d'entrée : 58 mm à l'avant et 58 mm à l'arrière ;
- aucune intersection 3D AABB dans les cas étudiés.

Ces valeurs sont issues d'enveloppes de composants sous caisse dont les positions et sections sont en partie supposées. La garde au sol Hyundai de 139,7 mm est une valeur minimale globale et ne représente pas un tunnel libre de 139,7 mm sur toute la longueur ou toute la largeur.

## 6. Limites

Cet assemblage est une intégration géométrique visuelle. Il ne constitue pas :
- une simulation dynamique multibody ;
- une preuve de passage sans contact sous une Elantra réelle ;
- une validation de l'effort ou de la pression sur les pneus ;
- une validation des charges, de la résistance des bras, des axes, vis, soudures et roulements ;
- une validation de la stabilité, du freinage ou de la synchronisation des deux robots.

La carrosserie utilisée est une maquette stylisée issue des dimensions publiées, et non une CAO constructeur. Les enveloppes locales de soubassement doivent être confirmées par relevés sur véhicule ou données CAO fiables avant de figer la hauteur et les trajectoires de la base.

## 7. Décision et suite

**Décision :** conserver compact v2 comme architecture d'intégration préliminaire et utiliser les deux scènes Blender pour revoir le positionnement autour des roues.

**Étape technique suivante :** faire une vérification locale des dégagements entre la base/bras du robot et les éléments du soubassement aux deux essieux, puis contrôler les zones de contact pneu–rouleaux et l'enveloppe de mouvement des bras. Ne pas lancer de fabrication sur la seule base de ces rendus.

Aucun commit ni push n'a été effectué.


## 2026-12-13 — contrôle additionnel de la position déployée

Un dépistage AABB des 52 maillages déployés par robot contre les 25 proxies sous caisse du rapport v1.1 a été effectué. Résultat : zéro intersection AABB 3D détectée dans les deux poses finales ; 15 recouvrements en plan à l'avant et 5 à l'arrière. Le jeu vertical minimal estimé est de 31 mm à l'avant, au voisinage des bras inférieurs de suspension extérieurs (33 mm pour les bras intérieurs), et de 75 mm à l'arrière au voisinage du silencieux. Les proxies de suspension restent positionnés/dimensionnés par hypothèse : ce 31 mm est un point prioritaire à mesurer, pas une distance réelle garantie. Le mouvement de déploiement n'a pas encore fait l'objet d'un contrôle de volume balayé.

Le rapport ancien \`exhaust_robot_clearance_comparison_v1.json\` concerne le robot v1 (900 × 460 × 110 mm) ; ses valeurs de 37–38 mm ne s'appliquent pas au compact v2 (620 × 384 × 90 mm replié). Utiliser \`compact_v2_underbody_clearance_audit_v2.json\` pour l'état actuel.


## 2026-12-13 — sweep cinématique des bras compact v2

Une séquence de 207 états a été échantillonnée pour les 8 bras des deux plateformes : pivotement 0–90°, extension télescopique, montée/descente du patin, rétraction et repli. Les pièces mobiles sont des boîtes orientées (bras, coulisseau, patin) comparées aux AABB des composants de soubassement reconstruits. Résultat : zéro intersection 3D AABB dans les états échantillonnés. Jeux verticaux minimaux par phase : pivotement sortie 61 mm, extension 59 mm, montée des patins 31 mm, descente 33 mm, rétraction télescopique 59 mm, repli 61 mm. Le point le plus proche est le patin avant à 31 mm de l'enveloppe estimée d'un bras inférieur de suspension avant. Reach nominal corrigé par essieu : 579 mm avant et 584 mm arrière.

Ce contrôle est plus complet qu'une comparaison des deux poses extrêmes, mais reste un dépistage AABB sur des composants sous caisse dont plusieurs positions/sections sont supposées. Il ne démontre pas un passage réel sans collision et ne couvre pas la flexion, les tolérances, les charges ni la déformation du pneu. Scène animée, GIF, planche de poses, CSV et JSON associés sont dans les livrables de \`compact-v2-arm-deployment-sweep-v1.md\`.


## 2026-12-13 — contrôle visuel de l'animation, unités Blender corrigées

La scène animée et la coupe sous caisse ont été corrigées : les coordonnées d'essieux et d'articulations sont converties mm -> m avant placement dans Blender. Les bases robot et les bras apparaissent désormais aux deux stations d'essieu dans l'Elantra. La scène de coupe masque les panneaux de carrosserie, mais conserve les quatre pneus et les AABB de keep-out. Cette correction ne modifie pas les résultats du balayage (calculs en mm).


## 2026-12-13 — identification OEM des bras inférieurs avant

Le catalogue 2025 Elantra Gas distingue les bras inférieurs avant pour la variante arrière à essieu de torsion : LH 54500-AA100 et RH 54501-AA100 (production depuis 08/2023). Les références 54500-AAAA0 / 54501-AAAA0 concernent l'autre variante à suspension arrière multibras/bras tirés. Une scène de référence du train avant a été créée avec deux branches visuelles par bras, silentblocs et rotule simplifiés, et sous-châssis. Les positions proviennent toujours des centre-lines supposées du rapport de collision ; seules les identités et variantes catalogue sont appuyées par les références. Les cotes installées exactes ne sont pas disponibles dans les schémas consultés. Le jeu de 31 mm près du patin avant reste donc un résultat de proxy, pas une distance réelle. Voir `docs/mechanical/front-suspension-reference-elantra-se-2025-v1.md`.


## 2026-12-13 — clarification visuelle du premier essieu / pneu avant

La vue v1 montrait les bras inférieurs avant sous forme de deux tubes séparés et des marqueurs de joints volumineux, ainsi que les boîtes rouges AABB. Cela pouvait donner l'impression de plateformes ou d'éléments surnuméraires. Une nouvelle scène v2 remplace les deux branches par un seul proxy triangulé par côté, garde les articulations et sous-ensembles du train avant distincts et masque les boîtes AABB dans la vue de présentation. Les deux bases robot restent inchangées. Les bras triangulés sont des proxies visuels, pas de la CAO constructeur ; les 31 mm restent un jeu AABB estimé et non une mesure réelle.
