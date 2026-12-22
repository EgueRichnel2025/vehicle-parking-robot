# Étude CAO V1 — capot rigide, joues et extrémité flottante

Date : 14 décembre 2026  
Statut : **étude géométrique isolée ; ni dimensionnement final ni libération pour fabrication.**

## 1. Objet et périmètre

Cette étude examine une solution alternative au clip ressort de la cassette de guidage V4 : un capot d'extrémité rigide et démontable, supporté par deux joues latérales, avec une extrémité de patin qui reste libre de se dilater.

La scène ne représente qu'une cassette supérieure de l'interface I1, sur un seul rail et au poste S2. Elle sert à isoler le détail et l'accès de maintenance. Elle ne reproduit pas les 48 cassettes V4, le deuxième rail, les faces opposées ni les interfaces I2/I3. La scène V4 source n'a pas été modifiée.

## 2. Références géométriques reprises

| Élément | Valeur de référence |
|---|---:|
| RHS hôte Base | 76 × 88 × 4,5 mm |
| RHS mobile Stage 1 | 60 × 72 × 4,0 mm |
| Patin I1 | 50 × 56 × 2,0 mm |
| Tôle support | 1,0 mm |
| Jeu radial nominal par face | 0,50 mm |
| Position du poste S2 (repère hôte) | X = −131,316 mm |

Ces valeurs sont issues de la géométrie et du rapport de validation V4, et de l'étude de jonctions V2. Elles restent des dimensions de concept, pas des mesures de pièces fabriquées.

## 3. Détail étudié

Le patin prend appui sur une tôle support de 1,0 mm. Son extrémité négative X constitue le datum axial fixe. À l'extrémité positive X, un capot rigide ferme la cassette sans serrer directement le patin : le jeu froid nominal modélisé entre le patin et la face d'arrêt est de **0,25 mm**.

Le capot est représenté par une plaque de 4 mm d'épaisseur axiale. Deux joues latérales de concept, de 4 mm d'épaisseur, sont placées contre les parois latérales internes du RHS hôte. Deux vis M3 à axe X passent par les joues et sont représentées engagées dans le capot. La classe de vis et la géométrie détaillée des têtes, logements, taraudages et alésages ne sont pas spécifiées. La face capot/joues est le chemin d'appui envisagé pour un effort d'arrêt vers +X ; l'effort inverse et la retenue ultime ne sont pas qualifiés.

**Attention :** les vis de cette scène ont leur axe selon X. La configuration et l'utilisation de cisaillement simple calculées dans la V2 pour deux M3 8.8 transversales dans des joues ne sont donc pas transférables à cette géométrie. Aucune utilisation de vis issue de V2 n'est revendiquée ici.

## 4. Extrémité flottante et dilatation

Le dépistage thermique V2 estime à **0,156 mm** la croissance différentielle libre d'un patin I1 de 50 mm par rapport à l'acier pour une hausse de température de 40 °C. Avec le jeu CAD de 0,25 mm, il reste donc environ **0,094 mm** dans ce modèle nominal simplifié.

Ce résiduel n'est pas une tolérance garantie. Il ne comprend pas la variation d'épaisseur du patin, les défauts de position, les déformations de la tôle support, l'humidité, le fluage, les contraintes de montage ni la distribution réelle de température. La cible de 0,20–0,25 mm proposée dans la V2 doit être arbitrée avec le budget de tolérances complet et les conditions environnementales réelles. Le jeu de 0,25 mm reste donc à confirmer.

## 5. Accès de maintenance

La procédure représentée est :

1. Mettre le mécanisme hors charge et sécuriser le robot.
2. Retirer le stage enfant en le faisant coulisser complètement vers l'extérieur (position CAO de maintenance : X = +320 mm).
3. Introduire une clé hexagonale de 1,5 mm dans l'axe de chacune des deux vis depuis l'extrémité ouverte du RHS.
4. Déposer les vis puis le capot.
5. Faire coulisser le patin hors de sa cassette, puis remonter dans l'ordre inverse.

Le contrôle CAO représente deux enveloppes d'accès cylindriques de rayon 1,15 mm. Dans la position de maintenance et pour la section de l'outil choisie, les marges géométriques calculées sont :

| Vérification de l'enveloppe de l'outil | Marge |
|---|---:|
| Vers l'enveloppe latérale du stage enfant | 0,35 mm |
| Vers la paroi latérale intérieure du RHS | 0,85 mm |
| Au-dessus du stage enfant | 0,85 mm |
| Sous la paroi supérieure intérieure du RHS | 0,35 mm |

Ces marges sont faibles, notamment 0,35 mm. Elles ne démontrent pas qu'une vraie clé peut être insérée, orientée et tournée avec les tolérances, les têtes de vis, les bavures, l'encombrement des gants ou l'espace réel autour du robot. Un essai avec la visserie et l'outil réellement choisis est nécessaire.

## 6. Résultats des contrôles géométriques

| Contrôle | Résultat |
|---|---:|
| Stage mobile contre composants fixes, 9 états échantillonnés | 99 paires |
| Intersections exactes détectées dans ces paires | 0 |
| Enveloppes d'outil contre obstacles, stage retiré | 12 paires |
| Intersections exactes outil/obstacle | 0 |
| Position de retrait du stage | X = +320 mm ; AABB séparée de l'hôte |

Les états de mouvement contrôlés sont les frames 1, 10, 18, 27, 35, 44, 52, 61 et 70. Il s'agit d'une validation géométrique échantillonnée, pas d'une preuve de non-collision continue entre les frames. Les contacts intentionnels (capot/joues, vis/alésages, joues/RHS, support/RHS) sont exclus du test d'interférences parce qu'ils constituent des interfaces d'assemblage.

## 7. Points restant à résoudre

- Dimensionner les vis en traction/serrage, vérifier la classe, le taraudage, la longueur d'engagement, le matage, le desserrage et la fatigue.
- Calculer la flexion du capot, la réaction sur les joues, l'arrachement de bord et les efforts inverses ; vérifier que les joues et leur attache ne déforment pas la paroi du RHS.
- Définir et qualifier le joint des joues au RHS et celui de la tôle support au RHS, avec contrôle du retrait et de la distorsion.
- Fermer la pile de tolérances du jeu flottant et du guidage après soudage/usinage ; mesurer les composants et l'assemblage réel.
- Confirmer le matériau du patin et son aptitude à travailler comme patin plat ; iglide G reste un candidat non approuvé.
- Reproduire le détail sur le deuxième rail, les quatre faces et les interfaces I2/I3 ; vérifier la synchronisation et les assemblages complets.
- Réaliser les contrôles d'accès physique, essais de cycles, vibration, usure et preuve de retenue.
- Compléter l'analyse structurelle multi-étage et les collisions au niveau du robot et du véhicule.

**Aucune fabrication, mise en charge ni opération de levage d'un véhicule n'est autorisée sur la base de cette étude.**

## 8. Livrables

- Constructeur : simulation/experiments/mechanical-design/build_front_arm_rigid_cap_floating_end_study_v1.py
- Validateur : simulation/experiments/mechanical-design/validate_front_arm_rigid_cap_floating_end_study_v1.py
- Scène Blender : cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_rigid_cap_floating_end_study_v1.blend
- Rapport de construction : cad/reports/robot/front_arm_rigid_cap_floating_end_study_v1.json
- Rapport de validation : cad/reports/robot/front_arm_rigid_cap_floating_end_study_v1_validation.json
- Vues : assets/renders/elantra_se_2025_compact_v2_front_arm_rigid_cap_floating_end_study_v1/
