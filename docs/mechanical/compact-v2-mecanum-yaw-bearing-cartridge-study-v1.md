<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — étude de cartouche de lacet à deux rangées

**Statut :** `REOPENED_TWO_ROW_YAW_CARTRIDGE_GEOMETRY_SCREEN_PASSED_STUDY_ONLY`  
**Date :** 25 décembre 2026.  
**Scène d'entrée :** `compact_v2_platforms_mecanum_pivot_elevator_guide_study_v1.blend`  
**Scène de sortie :** `compact_v2_platforms_mecanum_yaw_bearing_cartridge_study_v1.blend`

## Objectif

Remplacer le web plein qui reliait cinématiquement la chape de l'élévateur au bras par une séparation de fonctions : une partie fixe qui monte avec la chape, une cartouche de guidage rotatif et un arbre entraînant le pied du bras. Le pivot reste vertical et conserve la course de levée de 47 mm ainsi que le mouvement de lacet de 0 à 90°.

La scène source n'est pas modifiée. Le constructeur produit un fichier Blender distinct pour permettre de comparer/rejeter la variante sans dégrader l'étude d'élévateur validée.

## Architecture géométrique étudiée

Le web de chaque chape est supprimé et remplacé par un passage Ø12,4 mm. Un pont de support de 64 × 34 × 4 mm est positionné sur la chape ; il reçoit un logement central Ø18,2 mm, une ouverture Ø14,4 mm pour la vis de translation et quatre perçages de passage Ø4,5 mm aux coordonnées locales (±27, ±8) mm.

La cartouche est représentée par un logement ouvert OD18/ID16,2 mm, hauteur14 mm. Deux rangées de bagues sont espacées de 10 mm, aux hauteurs locales Z=9 et19 mm : bagues extérieures OD16/ID14 ×4 mm et bagues intérieures OD11,5/ID10,2 ×4 mm, avec entretoises correspondantes de 6 mm. L'arbre rotatif est représenté par un cylindre Ø10 ×33 mm passant dans le jeu Ø12,4 mm de la chape. Deux colliers axiaux Ø14/ID10,2 ×1 mm illustrent les enveloppes de butée, sans définir leur retenue réelle.

Le pied de bras est représenté par un patin adaptateur de 44 ×56 ×5 mm avec quatre dégagements Ø5,5 mm. Sa largeur suit l'animation de la poutre proxy (44 à56 mm). Cela permet de conserver une enveloppe cohérente pendant l'animation ; ce changement de largeur est une commodité de modèle, pas une pièce physique variable.

Le conditionnement conserve une distance de 18,439 mm entre l'axe du lacet et l'axe de la vis de translation. Le jeu nominal calculé entre le logement OD18 mm et le passage de vis Ø14,4 mm est de 2,239 mm.

## Validation indépendante

Le validateur rouvre la scène enregistrée et vérifie son empreinte SHA-256, les maillages des 104 nouveaux composants et des huit chapes modifiées, huit passages d'arbre, ainsi que 144 interfaces Boolean Exact à une tolérance numérique de 0,01 mm³.

| Contrôle | Résultat |
|---|---:|
| Maillages nouveaux et chapes | 112/112 fermés, connexes, volume positif |
| Webs retirés et passages d'arbre | 8/8 |
| Interfaces booléennes sans intersection positive | 144/144 |
| Balayage d'animation | 181 images |
| Pièces d'entraînement Mecanum examinées | 176 |
| Enveloppes de sous-caisse utilisées | 25 |
| Paires AABB en collision avec l'entraînement | 0 |
| Paires AABB en collision avec la sous-caisse | 0 |
| Jeu AABB minimal côté entraînement | 2,823 mm |
| Jeu AABB minimal côté sous-caisse | 3,000 mm |

Le balayage limite les comparaisons aux candidats locaux de chaque module : 44 maillages d'entraînement par pivot, et les enveloppes de sous-caisse présentes dans le voisinage du module. Les 181 images sont toutes examinées. Les résultats AABB constituent un dépistage conservateur de volumes englobants, pas une validation de tolérances, de flexion, de vibrations ou de mouvement réel.

## Ce qui reste non résolu

- Les bagues et le logement ne correspondent à aucun roulement catalogue sélectionné. Il n'y a ni éléments roulants, cage, joints, lubrifiant, ajustements ou fabricant.
- La capacité radiale/axiale, le moment admissible, la durée de vie, la précharge, le jeu et la rigidité du palier ne sont pas calculés.
- La retenue axiale de l'arbre et des bagues n'est pas définie : pas d'épaulement dimensionné, écrou, circlip, clavette, cannelure ou verrouillage positif validé.
- Le logement n'a pas de retenue axiale des bagues extérieures ; il reste volontairement ouvert. Le pont comporte des trous de passage, mais aucun boulon, taraudage, serrage ou ancrage n'est sélectionné.
- Le patin de pied de bras n'a pas encore de motif de trous correspondant dans la poutre, ni d'assemblage boulonné validé. La section de poutre animée change de 42 ×10 à54 ×16 mm et ne représente pas une poutre physique constante.
- Aucun moteur de lacet, réducteur, frein, capteur de position, gestion de câble ou butée de rotation n'est défini.
- Les matériaux, traitements, jeux d'usinage, états de surface, corrosion, efforts, stabilité, fatigue et chemin de charge complet sont inconnus.

La prochaine étape utile est l'interface mécanique du pied de poutre : figer une section constante, définir un motif de boulons cohérent entre la poutre et son patin, et ajouter les retenues axiales de palier/arbre avant de réexaminer les charges.

## Étude successeur — butées positives de lacet

Une étude distincte ajoute deux bossages fixes intégrés au pont et un doigt radial intégré à la broche sur les huit modules. Les 181 images de l'animation sont contrôlées ; les butées bloquent géométriquement 1° de dépassement aux deux extrémités. La plage 0–90° reste héritée de l'animation et ne constitue pas une plage opérationnelle sélectionnée. Voir `compact-v2-mecanum-yaw-positive-stops-study-v1.md`.

## Autorisations

Tous les indicateurs d'approbation restent à `false` : roulement et arbre sélectionnés, retenue axiale, ancrage du pont, fixation du pied de poutre, entraînement/frein de lacet, conception structurelle, FEA, mouvement en charge, levage de véhicule et libération de fabrication.

Cette étude valide un conditionnement CAO uniquement. Elle n'autorise ni essai avec charge, ni levage de véhicule, ni fabrication.

## Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_bearing_cartridge_study_v1.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_yaw_bearing_cartridge_study_v1.py
python3 -m pytest -q tests/test_compact_v2_yaw_interface_readiness_audit.py tests/test_compact_v2_mecanum_yaw_bearing_cartridge_study.py
```

Rapports :
- `cad/reports/robot/compact_v2_mecanum_yaw_bearing_cartridge_study_v1.json`
- `cad/reports/robot/compact_v2_mecanum_yaw_bearing_cartridge_study_v1_validation.json`

Rendu : `assets/renders/compact_v2_mecanum_yaw_bearing_cartridge_study_v1/yaw_bearing_cartridge.png`.
