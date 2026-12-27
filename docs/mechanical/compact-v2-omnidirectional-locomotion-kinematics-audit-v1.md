<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — audit de locomotion omnidirectionnelle

**Statut :** `CURRENT_FIXED_WHEEL_CONCEPT_NOT_HOLONOMIC_MECANUM_CANDIDATE_KINEMATICS_PASS`  
**Date de référence :** 24 décembre 2026.  
**Périmètre :** roues motrices compact V2 des deux plateformes et dépistage cinématique d'un candidat Mecanum à quatre roues. Aucun composant Mecanum n'est encore intégré à la CAO native.

## Constat sur les scènes existantes

Le modèle compact V2 contient quatre roues motrices par robot, soit huit pour le système à deux plateformes. Chaque roue est actuellement un maillage cylindrique lisse unique, Ø90 × 44 mm, avec son axe parallèle à Y. Les huit objets ont 160 sommets et 156 faces triangulaires dans l'export Blender étudié ; aucun galet libre ni assemblage de galets n'est associé à ces roues.

Le constructeur historique `cad/robot/builders/build_parking_robot_concept.py` appelait déjà ces modules « omnidirectional-wheel concept ». Ce commentaire n'est pas corroboré par sa géométrie : il crée lui aussi un cylindre lisse par roue, sans galets passifs. Le constructeur compact V2 crée également des cylindres, un moyeu plein, un carter motoréducteur en boîte et un contrôleur en boîte.

La documentation fonctionnelle demande pourtant le déplacement latéral et les mouvements omnidirectionnels (FR-009). La locomotion omnidirectionnelle n'est donc pas encore réalisée par les scènes CAO ni par les simulations de transport longitudinal existantes.

## Modèle cinématique des roues fixes actuelles

Repère du robot : X vers l'avant, Y vers la gauche et rotation positive autour de Z dans le sens antihoraire. Les centres des roues du compact V2 sont à X = ±180 mm et Y = ±170 mm. Les roues roulent suivant X et leur contrainte latérale idéale sans glissement s'écrit :

`v_y + omega_z * x_i = 0`

Les quatre roues donnent une matrice de contraintes de rang 2 pour les trois composantes du twist plan `[v_x, v_y, omega_z]`. Le sous-espace compatible avec le roulement latéral sans glissement est donc de dimension 1 : translation longitudinale `v_x` uniquement. Le déplacement latéral et la rotation exigent du glissement latéral (scrub) ou un changement d'orientation des roues. Le concept fixe actuel ne peut donc pas revendiquer la mobilité holonomique demandée sans un modèle de glissement ou une autre architecture.

## Candidat Mecanum — dépistage cinématique

Un candidat standard à quatre roues Mecanum utilise des galets passifs inclinés de 45° et deux chiralités, avec le motif en X vu de dessus :

| Position | Orientation du galet |
|---|---|
| Avant gauche | Gauche |
| Avant droite | Droite |
| Arrière gauche | Droite |
| Arrière droite | Gauche |

Cette disposition est cohérente avec les guides d'assemblage Mecanum (motif X et deux orientations gauche/droite) et avec la cinématique usuelle à galets de 45°. Le modèle idéal du compact V2 utilise `r = 45 mm`, `l = 180 mm` et `w = 170 mm`, avec la matrice inverse :

```text
[omega_FL]   1/r * [ 1  -1  -(l+w)] [vx     ]
[omega_FR] = 1/r * [ 1   1  +(l+w)] [vy     ]
[omega_RL]   1/r * [ 1   1  -(l+w)] [omega_z]
[omega_RR]   1/r * [ 1  -1  +(l+w)]
```

La matrice est de rang 3. Quatre essais synthétiques sont calculés puis réinjectés dans une résolution aux moindres carrés :

| Consigne de corps | Vitesses de roue FL / FR / RL / RR (rad/s) |
|---|---|
| Avant 0,1 m/s | +2,222 / +2,222 / +2,222 / +2,222 |
| Latéral 0,1 m/s | −2,222 / +2,222 / +2,222 / −2,222 |
| Rotation 0,2 rad/s | −1,556 / +1,556 / −1,556 / +1,556 |
| Diagonal 0,1 m/s + lacet 0,2 rad/s | −1,556 / +6,000 / +2,889 / +1,556 |

Les quatre twists sont retrouvés avec un résidu numérique inférieur à `1e-9 rad/s`. C'est un résultat de cinématique idéale, pas une validation de contact ou de performance mécanique.


**Mise à jour de géométrie (27 décembre 2026) :** le rayon de 45 mm utilisé
ci-dessus était un paramètre idéal de premier dépistage. La variante CAO à neuf
galets fixe une enveloppe de galets de 44,2 mm, mais ses flasques annulaires
ont un rayon de 47 mm. Le contrôle radial plus récent détecte un dépassement
de 2,8 mm et bloque l'interprétation du rayon comme rayon de roulement effectif.
Voir `compact-v2-mecanum-contact-geometry-audit-v1.md` pour la réconciliation
et le compromis avec les trous d'axes.

## Éléments encore absents avant une CAO Mecanum exploitable

1. Profil réel des galets : un cylindre droit simplifié peut produire une variation de rayon effectif et une trajectoire de contact verticale non constante. La géométrie du galet doit tenir compte du diamètre de roue, de la largeur et du diamètre du galet.
2. Axes, paliers, bagues, flasques latéraux, vis/entretoises, retenue et accès de maintenance des galets.
3. Profil de roulement, matière et coefficient de friction des galets/sol ; adhérence, usure, bruit et franchissement de joints de sol.
4. Transmission du couple depuis l'arbre continu de l'étude précédente vers le moyeu et les flasques Mecanum.
5. Efforts sur les galets, roulements et flasques sous la charge de véhicule ; partage des charges entre quatre roues d'une plateforme.
6. Effets sur la hauteur libre : le diamètre extérieur de 90 mm et la largeur 44 mm du compact V2 sont des dimensions d'enveloppe héritées, pas une preuve qu'un Mecanum réel peut tenir ces dimensions et porter la charge.
7. Motorisation, réduction, freinage, maintien sûr hors tension, courant, régime, échauffement, étanchéité et stratégie de synchronisation.

## Décision

Le Mecanum est retenu comme **candidat d'étude cinématique**, pas comme architecture sélectionnée. La CAO existante reste inchangée. La prochaine étape est une scène séparée de packaging des galets à l'intérieur de l'enveloppe Ø90 × 44 mm, avec vérification des collisions, des axes de palier et de la connexion au moyeu. Elle devra ensuite être comparée à une architecture swerve ou à des roues fixes avec braquage, avant toute sélection.

## Références de conception

- AndyMark, *Mecanum Chassis Assembly Guide*, section « Wheel Placement » : deux orientations de roue gauche/droite et motif X vu de dessus. `https://cdn.robotshop.com/media/A/And/RB-And-2136/pdf/andymark_mecanam_ftc_chassis_assembly_guide.pdf`
- Modelling of a Mecanum wheel taking into account the geometry of road rollers, *IOP Conference Series: Materials Science and Engineering*, 227 (2017), 012060, DOI: `10.1088/1757-899X/227/1/012060`. Le profil des galets dépend du diamètre de roue, de la largeur et du diamètre du galet ; la forme est importante pour éviter une trajectoire verticale irrégulière.
- Analysis of Kinematic Constraints in the Linkage Model of a Mecanum-Wheeled Robot and a Trailer with Conventional Wheels, *Applied Sciences*, 13(13), 7449 (2023). Le contact idéal satisfait la contrainte `V_P · gamma = 0`, avec galets inclinés usuellement à 45°.

## Fichiers et reproduction

- Audit : `cad/robot/tools/audit_compact_v2_locomotion_kinematics_v1.py`
- Rapport : `simulation/results/compact_v2_locomotion_kinematics_audit_v1/compact_v2_locomotion_kinematics_audit_v1.json`
- Inventaire : `simulation/results/compact_v2_locomotion_kinematics_audit_v1/compact_v2_locomotion_wheel_inventory_v1.csv`
- Tests : `tests/test_compact_v2_locomotion_kinematics_audit.py`

```bash
blender -b -t 2 --python cad/robot/tools/audit_compact_v2_locomotion_kinematics_v1.py
python3 -m pytest -q tests/test_compact_v2_locomotion_kinematics_audit.py
```

Les entrées CAO sont ouvertes en lecture seule. Le rapport ne donne aucune autorisation de sélection mécanique, de charge, de mouvement chargé ou de fabrication.
