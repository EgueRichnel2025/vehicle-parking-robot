# Prototype des semelles de contact conformes — compact v2 / V4

**Date :** 13 décembre 2026  
**Statut :** prototype 3D généré ; géométrie partiellement validée, non figée.

## 1. Objectif

Remplacer les blocs rectangulaires de contact par des semelles qui suivent la forme réelle des flancs des quatre pneus de la maquette Elantra SE 2025. La portée doit être calculée séparément à l'avant et à l'arrière.

## 2. Géométrie V4

Huit semelles ont été créées, deux par pneu :

- empreinte projetée : 70 × 50 mm ;
- centre de chaque semelle : à ±100 mm de l'axe de la roue ;
- hauteur centrale : environ 85 mm ;
- couche de contact élastomère : 4 mm ;
- support rigide : 12 mm ;
- jeu géométrique central : 2 mm ;
- retrait progressif des bords : jusqu'à 4 mm supplémentaires ;
- liaison déportée entre le bras et la semelle : environ 108 mm ;
- siège sphérique et tige de support représentés.

Les surfaces sont construites en projetant une grille de 61 × 45 points sur le maillage de chaque pneu. Le décalage est effectué suivant la normale locale du pneu. Les positions et les portées sont donc calculées pneu par pneu, plutôt que d'appliquer la voie avant à l'essieu arrière.

## 3. Résultats géométriques

Les sommets de la face de contact sont à environ 2 mm du pneu dans la zone centrale et jusqu'à 6 mm près du pourtour. Il s'agit d'un jeu de pré-contact dans la maquette, pas d'une pression de contact calculée.

Les bras de déploiement ont été raccourcis pour rejoindre les semelles déportées :
- longueur du bras extérieur : environ 563,9 mm à l'avant et 568,4 mm à l'arrière ;
- longueur de coulisseau : environ 503,9 mm à l'avant et 508,4 mm à l'arrière.

## 4. Dépistage sous caisse

Le contrôle sur les objets robot de cette scène a relevé :
- 128 objets maillés du robot ;
- 206 paires avec recouvrement en plan XY ;
- aucune intersection 3D AABB détectée ;
- jeu vertical AABB minimal estimé : **27,83 mm**.

Ce contrôle compare la géométrie aux 25 composants sous caisse et aux variantes d'échappement représentées par des proxies. Leurs positions et sections sont en partie supposées ; le jeu de 27,83 mm n'est donc pas une mesure réelle garantie sur une Elantra.

## 5. Points encore ouverts

Le contrôle BVH triangle-triangle signale encore des paires de triangles proches ou potentiellement intersectantes sur les bords de quatre semelles (celles du côté longitudinal sx = −1). Les quatre semelles opposées ne présentent pas ces paires dans le contrôle. Le résultat doit être traité comme un défaut géométrique à résoudre, pas comme un succès de non-intersection.

La prochaine correction devra supprimer ces interactions de bord, puis refaire le contrôle BVH. La cinématique de pliage des liaisons déportées doit aussi être reconstruite : cette scène représente seulement la configuration déployée.

## 6. Livrables

- Scène Blender V4 : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_contact_shoes_prototype_v4.blend`
- Script de génération : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_contact_shoes_prototype_v4.py`
- Rapport de génération : `cad/reports/robot/wheel_contact_shoes_prototype_v4.json`
- Rapport de contrôle : `cad/reports/robot/wheel_contact_shoes_prototype_v4_validation.json`
- Vue d'ensemble : `assets/renders/elantra_se_2025_contact_shoes_prototype_v4/contact_shoes_prototype_v4_overview.png`
- Détail avant gauche : `assets/renders/elantra_se_2025_contact_shoes_prototype_v4/contact_shoes_prototype_v4_front_left_detail.png`

## 7. Limites

Les pneus utilisés sont des maillages idéalisés 195/65 R15, pas des scans. La pression sur le flanc, la déformation, la distribution des charges, la résistance, la fatigue, les articulations réelles, l'actionneur, la stabilité et la sécurité du levage ne sont pas validés. La structure rétractée n'a pas encore été mise à jour pour accueillir les nouvelles liaisons.

Aucun modèle source n'a été écrasé. Aucun commit ni push Git n'a été effectué.
