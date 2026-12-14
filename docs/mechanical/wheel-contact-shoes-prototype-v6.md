# Semelles de contact conformes — prototype V6

**Date :** 13 décembre 2026  
**Statut :** géométrie V6 générée et contrôlée sur les maillages de pneus de référence. Ce contrôle n'est pas une validation physique.

## 1. Correction réalisée

L'inspection de la V4/V5 a isolé toutes les intersections dans une seule face du contour périphérique. Le parcours des points du périmètre n'était pas continu : il reliait certains côtés dans le mauvais ordre et créait une grande face diagonale artificielle.

La V6 corrige le périmètre en suivant un ordre continu :
1. bord supérieur, de gauche à droite ;
2. bord droit, du haut vers le bas ;
3. bord inférieur, de droite à gauche ;
4. bord gauche, du bas vers le haut.

Les dimensions, le jeu central et l'empreinte des semelles n'ont pas changé entre la V5 et la V6.

## 2. Géométrie V6

Huit semelles conformes aux flancs des pneus ont été générées à partir de la géométrie des quatre maillages de pneus :

- empreinte projetée : 70 × 50 mm ;
- centre de semelle : ±100 mm par rapport à l'axe de roue ;
- hauteur centrale : environ 85 mm ;
- échantillonnage de la surface : 121 × 89 points par semelle ;
- jeu géométrique central : 2 mm ;
- retrait progressif du pourtour : jusqu'à 4 mm supplémentaires ;
- couche élastomère : 4 mm ;
- support rigide : 12 mm ;
- liaison déportée : environ 108 mm ;
- tige et siège sphérique de support représentés.

Le calcul prend séparément la géométrie du pneu avant et celle du pneu arrière.

## 3. Contrôle des intersections avec les pneus

Le contrôle comprend :
- construction des BVH sur les triangles réels des maillages en coordonnées monde ;
- test triangle-triangle par axes séparateurs ;
- contrôle des 8 semelles, des 8 supports, des 8 liaisons déportées, des 8 tiges et des 8 sièges sphériques.

**Résultat : 0 paire de triangles intersectante sur 40 éléments testés.**

Le jeu des sommets de la face de contact élastomère est :
- minimum : 2,0 mm ;
- 5e percentile : environ 2,04 mm ;
- médiane : environ 5,93 à 5,95 mm ;
- maximum : environ 9,79 à 9,81 mm.

Le jeu de 2 mm est un jeu de pré-contact géométrique. Il ne représente ni une déformation sous charge, ni une pression de contact calculée.

## 4. Dépistage sous caisse

La V6 a également été contrôlée contre les composants sous caisse reconstruits sous forme de proxies :

- objets robot maillés : 128 ;
- composants sous caisse et variantes d'échappement : 28 ;
- paires avec recouvrement en plan XY : 206 ;
- intersections 3D AABB : 0 ;
- jeu vertical AABB minimal estimé : **27,83 mm**.

Cette valeur reste indicative : les positions et sections de plusieurs composants sous caisse sont des hypothèses, non des relevés OEM mesurés. Elle ne prouve pas la compatibilité avec une voiture réelle.

## 5. Livrables

- Scène Blender V6 : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_contact_shoes_prototype_v6.blend`
- Script de génération : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_contact_shoes_prototype_v6.py`
- Rapport de génération : `cad/reports/robot/wheel_contact_shoes_prototype_v6.json`
- Validation de contact et sous caisse : `cad/reports/robot/wheel_contact_shoes_prototype_v6_validation.json`
- Validation triangle-triangle : `cad/reports/robot/wheel_contact_shoes_v6_exact_triangle_validation.json`
- Vue d'ensemble : `assets/renders/elantra_se_2025_contact_shoes_prototype_v6/contact_shoes_prototype_v6_overview.png`
- Détail avant gauche : `assets/renders/elantra_se_2025_contact_shoes_prototype_v6/contact_shoes_prototype_v6_front_left_detail.png`

## 6. Limites et prochaine étape

Les pneus sont des maillages idéalisés 195/65 R15 et non des scans. Le comportement du caoutchouc, la pression sur les flancs, la déformation des pneus, la répartition de charge, la résistance structurelle, la fatigue, la stabilité et la sécurité du levage ne sont pas validés. La cinématique de pliage des nouvelles liaisons n'est pas encore intégrée à la configuration repliée.

La suite est de mettre à jour la configuration repliée et la trajectoire de déploiement pour intégrer ces semelles, puis de refaire le balayage de collision sur toute la séquence.

Aucun modèle source n'a été écrasé. Aucun commit ni push Git n'a été effectué.
