<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — variante géométrique de roue Mecanum à neuf galets

**Statut :** `INDEPENDENT_REOPEN_GEOMETRY_SCREEN_PASSED_PACKAGING_STUDY_ONLY`  
**Architecture :** candidat Mecanum en X, non sélectionné.  
**Date :** 24 décembre 2026.  
**Périmètre :** modèle de packaging pour les huit roues motrices des deux plateformes compact V2. La scène compacte d'origine et la variante à arbres continus restent conservées comme références.

## Pourquoi cette variante a été construite

L'audit de locomotion a montré que les roues actuelles sont huit cylindres lisses à axe fixe. Le modèle sans glissement latéral n'offre qu'un degré de liberté plan — la translation longitudinale. Le besoin de déplacement latéral (FR-009) exige soit une autre architecture de roue, soit du braquage.

L'ancien commentaire « omnidirectional-wheel concept » ne décrivait pas une vraie roue omni : le générateur historique crée lui aussi des cylindres lisses, sans galets passifs. La variante ci-présente est une première matérialisation d'un candidat à quatre roues Mecanum en motif X, avec deux chiralités de galets.

## Architecture de la roue candidate

Chaque roue comporte neuf galets barillets inclinés à 45° autour du moyeu :

| Position | Orientation de galet |
|---|---|
| Avant gauche | Gauche |
| Avant droite | Droite |
| Arrière gauche | Droite |
| Arrière droite | Gauche |

Le profil de barillet suit l'approximation géométrique publiée pour un contact idéal Mecanum :

`rho(s) = sqrt(R² - s² sin²(gamma)) - d`

avec `gamma = 45°`, un rayon central de galet de 9 mm, un rayon d'enveloppe de roue de 44,2 mm et un rayon de ligne centrale de galet de 35,2 mm. À l'extrémité de son axe, le galet conserve environ 5,20 mm de rayon. La longueur d'axe est d'environ 50,74 mm. Neuf galets donnent une couverture angulaire légèrement supérieure au pas de 40°, ce qui permet le recouvrement cinématique sans intersection géométrique dans le modèle discret.

Les composants générés par coin sont : neuf galets creux, deux flasques latéraux annulaires percés de neuf passages d'axe, un manchon de moyeu creux et neuf axes de galet Ø3 mm. Le manchon se place autour de l'arbre de sortie Ø22 mm de la variante précédente ; son alésage Ø22,2 mm demeure une valeur de scénario, pas un ajustement retenu.

## Encombrement constaté

La validation après réouverture mesure :

| Paramètre | Valeur du scénario |
|---|---:|
| Diamètre extérieur des flasques | 94,0 mm |
| Diamètre de référence de la roue lisse actuelle | 90,0 mm |
| Largeur complète avec deux flasques de 3 mm | 49,23 mm |
| Largeur de référence actuelle | 44,0 mm |
| Surplus axial | 5,23 mm |
| Surplus radial de diamètre | 4,0 mm |
| Ligament géométrique minimal entre un passage d'axe et le bord extérieur de flasque | ≥3,0 mm |
| Rayon de l'enveloppe de roulement des galets | 44,2 mm (Ø88,4 mm) |
| Rayon extérieur de la flasque annulaire | 47,0 mm (Ø94,0 mm) |
| Dépassement radial de la flasque au-delà des galets | **2,8 mm** |
| Ligament minimal actuel au bord des trous d'axes | 3,28959 mm (écran géométrique) |

Le dépassement est volontairement conservé dans le modèle. Il ne faut pas le masquer en comprimant les dimensions : le bâti, les bras, le passage du contrôleur et l'espace au sol doivent être redessinés ou la roue doit faire l'objet d'une optimisation spécifique avant toute intégration.

## Audit complémentaire de la surface de contact — bloquant

Un contrôle radial indépendant compare l'enveloppe extérieure des galets à celle
des flasques. Le rayon de 44,2 mm décrit l'enveloppe de la bande de roulement
calculée par le profil des galets ; le rayon de 47,0 mm décrit le bord extérieur
des deux flasques annulaires. Les flasques dépassent donc la bande de roulement
de 2,8 mm radialement (5,6 mm sur le diamètre).

Comme les flasques sont actuellement des anneaux complets coaxiaux à l'axe
de roue et disposés de part et d'autre des galets, leur bord circulaire
constitue une surface extérieure plus
grande que les galets. Dans cette configuration, le contact du flasque avec un
sol plan peut précéder le contact des galets : la géométrie ne démontre donc
pas que les galets portent la roue ni qu'ils assurent le roulement Mecanum.

Le validateur précédent vérifiait la fermeture des maillages, leurs intersections
entre eux et le ligament autour des trous ; il ne testait pas cette compatibilité
avec un plan de sol. Son statut de réussite géométrique reste valide pour les
contrôles qu'il exécutait, mais il ne vaut pas validation de contact au sol.

**Statut ajouté :** `BLOCKED_SIDE_PLATE_RIM_EXCEEDS_ROLLER_TREAD_ENVELOPE`.

Deux familles de résolution sont possibles, sans en sélectionner une ici :

- réduire ou soulager le diamètre extérieur des flasques pour les placer sous
  l'enveloppe des galets, avec un dégagement opérationnel défini ;
- redimensionner le profil et l'enveloppe des galets, puis reconstruire et
  revalider le paquet complet (flasques, axes, largeur, moyeu et dégagements).
Il ne faut pas remplacer 44,2 mm par 47 mm dans la cinématique pour masquer ce
problème : 47 mm est le rayon d'une flasque, pas une preuve de rayon de roulement
sur galets. Le rayon effectif ne sera confirmé qu'après résolution et contrôle
du contact avec un plan de sol. L'écran paramétrique montre qu'un flasque
réduit seul perd le ligament minimal actuel : pour un jeu radial hypothétique
de 0,5 à 2,0 mm sous les galets, les trous devraient être déplacés vers
l'intérieur d'environ 3,01 à 4,51 mm pour retrouver le seuil géométrique de
3 mm. Ce déplacement reste à reconcevoir et à revalider dans la CAO.

## Vérification géométrique indépendante

Le validateur rouvre le `.blend` et inventorie :

- 8 sous-ensembles de roue ;
- 72 galets barillets ;
- 16 flasques latéraux ;
- 8 manchons de moyeu ;
- 72 axes de galet.

Chaque galet, flasque, manchon et axe doit être un maillage fermé/manifold, à volume positif et à une composante connexe. Les 72 paires de galets voisins sont soumises à une intersection Boolean Exact, ainsi que les 72 paires axe/galet. Le rapport de validation indique le volume maximal d'intersection de ces tests et les contrôles par coin.

Ces contrôles vérifient la topologie et les interférences numériques des maillages enregistrés. Ils ne démontrent ni le contact réel du galet, ni la répartition de charge, ni la durée de vie d'un roulement.

## Limites importantes

- La formule de barillet est une approximation ; le maillage polygonal n'est pas un profil d'usinage ou de moulage.
- Les flasques sont des disques percés sans définition de leur attache au manchon, aux galets ou au reste de la roue. Le ligament de 3 mm est seulement géométrique, sans calcul de résistance.
- Les axes de galets sont des tiges pleines : aucune douille, roulement, butée, épaulement, retenue axiale, lubrification ou étanchéité n'est représentée.
- Le matériau, la dureté, le coefficient de friction, l'usure, le bruit, les efforts de contact et la capacité de charge des galets ne sont pas définis.
- L'arbre d'entraînement et le manchon ne possèdent pas de clavette, cannelure, dispositif de serrage ou retenue axiale validée.
- Le moteur, le réducteur, le contrôleur, le frein et le dimensionnement électrique ne sont pas sélectionnés sur des charges vérifiées.
- Le véhicule, les bras V5, leurs pivots et les chemins de charge restent des proxies et des portes d'ingénierie non approuvées.

**Décision :** garder cette roue comme candidate de packaging pour l'étude omnidirectionnelle. La géométrie n'est pas libérée pour fabrication, chargement ni mouvement de véhicule.

## Références de géométrie et d'assemblage

- AndyMark, *Mecanum Chassis Assembly Guide*, pour le motif en X et l'orientation droite/gauche des roues : `https://cdn.robotshop.com/media/A/And/RB-And-2136/pdf/andymark_mecanam_ftc_chassis_assembly_guide.pdf`.
- *Modelling of a Mecanum wheel taking into account the geometry of road rollers*, IOP Conference Series: Materials Science and Engineering 227 (2017), 012060, DOI `10.1088/1757-899X/227/1/012060`, pour le rôle du profil de galet dans la cinématique et le contact.
- La formule de barillet est employée ici comme géométrie de packaging, pas comme définition d'un profil manufacturable.

## Fichiers et reproduction

- Constructeur : `simulation/experiments/mechanical-design/build_compact_v2_mecanum_drive_packaging_study_v1.py`
- Validateur : `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_drive_packaging_study_v1.py`
- Scène native : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_packaging_study_v1.blend`
- Rapports : `cad/reports/robot/compact_v2_mecanum_drive_packaging_study_v1.json` et `cad/reports/robot/compact_v2_mecanum_drive_packaging_study_v1_validation.json`
- Rendu : `assets/renders/compact_v2_mecanum_drive_packaging_study_v1/front_left_mecanum_wheel.png`
- Tests : `tests/test_compact_v2_mecanum_drive_packaging_study.py`

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_drive_packaging_study_v1.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_drive_packaging_study_v1.py
python3 -m pytest -q tests/test_compact_v2_mecanum_drive_packaging_study.py
```
