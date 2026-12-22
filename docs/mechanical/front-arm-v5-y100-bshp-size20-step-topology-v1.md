<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# V5 Y100 — extraction topologique du STEP générique BSHP SNS taille 20

**Statut : interface de face et motif de quatre trous extraits du STEP de famille ; noyau B-Rep, variante commandable et capacité mécanique non validés.**

## 1. Source et méthode

Le portail média Bosch Rexroth a fourni `R1622_size20.stp`, produit STEP `1622-8XX-2X`, 262 174 octets. SHA-256 : `a6873ebb7c57633ba944ea45e6bab0622d2370743557a72363db9622bdad6197`. Le fichier reste sous `/tmp/vehicle-parking-robot-bosch-reference/` et n'est pas ajouté au dépôt.

Le script de cette étude lit les entités STEP et reconstruit les références entre `ADVANCED_FACE`, `PLANE`, `FACE_OUTER_BOUND`, `FACE_BOUND`, `EDGE_LOOP`, `EDGE_CURVE`, `CIRCLE`, `VERTEX_POINT` et `CARTESIAN_POINT`. Il ne constitue pas un noyau géométrique : aucune validité B-Rep, couture, tolérance ou intersection n'est certifiée.

Le produit `1622-8XX-2X` reste une famille générique. Ce n'est pas un numéro de matériel complet ni une variante configurée. Le rapport JSON conserve les identifiants d'entités, les coordonnées et le hash source pour rendre l'extraction reproductible.

## 2. Repère natif du STEP

Les 242 sommets topologiques donnent l'enveloppe native suivante :

| Axe STEP | Bornes (mm) | Étendue | Lecture géométrique |
|---|---:|---:|---|
| X | −22,00 à +22,00 | 44,00 | largeur transversale A |
| Y | −25,35 à 0,00 | 25,35 | direction de hauteur du corps ; face de montage à Y=0 |
| Z | −37,50 à +37,50 | 75,00 | longueur axiale du bloc B |

Les dimensions X=44 mm et Z=75 mm recoupent A=44 mm et B+0,5=75 mm du catalogue BSHP taille 20. L'étendue brute du corps suivant Y (25,35 mm) correspond exactement à H1=25,35 mm dans le tableau catalogue ; elle ne correspond pas à H=30 mm. H est la hauteur globale bloc + rail. Pour le rail size20, H2 vaut 20,55 mm sans bande de protection (20,75 mm avec bande), et le catalogue reprend ces valeurs dans la table d'ensemble bloc/rail. Le datum H/H1/H2 est donc réconcilié : ne pas étiqueter l'étendue STEP comme H.

## 3. Face de montage et perçages

Le lecteur trouve une face plane unique répondant au motif de fixation attendu : `ADVANCED_FACE #3143`, portée par `PLANE #3111`, origine native sur Y=0 et normale native +Y. Son contour extérieur présente les limites X=[−21,2 ; +21,2] mm et Z=[−24,8 ; +24,8] mm, soit une empreinte plane de 42,4 × 49,6 mm.

La face possède un contour extérieur et quatre contours intérieurs circulaires. Les quatre centres natifs sont :

| Trou | X (mm) | Y (mm) | Z (mm) |
|---|---:|---:|---:|
| 1 | −16 | 0 | −18 |
| 2 | −16 | 0 | +18 |
| 3 | +16 | 0 | −18 |
| 4 | +16 | 0 | +18 |

Les limites circulaires sur la face ont un rayon géométrique de 2,0 mm. Le catalogue désigne S2 comme M5. Le STEP générique ne donne pas ici une représentation hélicoïdale du filet : le diamètre de frontière ne permet pas, à lui seul, de déduire la longueur d'engagement, la classe de tolérance ou le couple de serrage.

Les entraxes du motif sont de 32 mm dans X et 36 mm dans Z. Ils sont désormais extraits du contour de face et non déduits du seul dessin catalogue.

## 4. Transformation vers le repère Y100

Pour conserver un repère direct et droitier avec l'axe axial du bloc parallèle à l'axe Z du robot, la transformation de travail est :

`(X_robot, Y_robot, Z_robot) = (−Y_STEP, X_STEP, Z_STEP)`.

Ainsi, X_STEP (largeur 44 mm) devient Y_robot ; Z_STEP (longueur 75 mm) devient Z_robot ; Y_STEP devient −X_robot. La face `Y_STEP=0` devient une face YZ normale à −X_robot.

La plaque mobile actuelle est horizontale XY, normale à Z_robot. Elle ne peut donc pas être la face de contact directe du bloc. La liaison nécessite une géométrie intermédiaire à 90° — architecture d'équerre/L ou support vertical avec semelle — à dimensionner et à contrôler dans la scène complète. Cette extraction permet maintenant de placer les quatre axes M5, mais elle ne choisit ni épaisseur, matière, visserie, longueur de filet, ni chemin de charge.

![Face de montage STEP native et entraxes](../../assets/diagrams/mechanical/front-arm-v5-y100-bshp-size20-step-topology-v1.svg)

## 5. Décisions et limites

- Conserver le repère fournisseur et appliquer la transformation explicitement dans chaque modèle dérivé ; ne plus redéduire l'orientation depuis le seul libellé A/B/H.
- Traiter le rectangle 42,4 × 49,6 mm et le motif 32 × 36 mm comme géométrie de face de la famille générique, pas comme preuve d'une variante commandable.
- Concevoir la prochaine étude comme un adaptateur indépendant à 90°, puis vérifier son enveloppe sur toutes les poses et l'accès aux vis avant de l'intégrer au yoke.
- Obtenir le numéro de matériel complet et idéalement son CAD configuré, valider le STEP avec un noyau B-Rep, puis vérifier filetages, contact, tolérances et visserie.
- Revoir la différence entre l'étendue native Y=25,35 mm du solide de bloc et H=30 mm au catalogue à partir des datums explicites du dessin système bloc/rail.
- L'étude ne fournit aucun calcul de résistance, de fatigue, de durée de vie, de fixation, de facteur de sécurité, ni autorisation de levage. Le verrou positif et l'anti-chute restent indépendants des guidages.

## 6. Artefacts

- Extracteur : `simulation/experiments/mechanical-design/inspect_bshp_size20_step_topology_v1.py`.
- Rapport : `cad/reports/robot/front_arm_v5_y100_bshp_size20_step_topology_v1.json`.
- Schéma : `assets/diagrams/mechanical/front-arm-v5-y100-bshp-size20-step-topology-v1.svg`.
- Tests : `tests/test_front_arm_v5_y100_bshp_size20_step_topology_v1.py`.
- Écran catalogue corrigé associé : `docs/mechanical/front-arm-v5-y100-bshp-size20-reference-screen-v2.md`.
