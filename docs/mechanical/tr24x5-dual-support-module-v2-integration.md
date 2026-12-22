<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — Intégration du module double V2

**Statut : assemblage CAO de packaging actualisé. Ce n'est ni une validation de résistance, ni une libération pour fabrication ou levage réel.**

## 1. Pourquoi une V2

La V1 du module double montre bien les deux bras de support, les deux cales, les deux vis TR24×5 et leur mouvement cinématique synchronisé. En revanche, son entraînement et ses paliers étaient encore des enveloppes simplifiées : vis lisses de 520 mm, paliers génériques à ±240 mm et boîtiers d'entraînement qui empiétaient sur le volume du nouveau logement 7204.

La V2 a été construite sans écraser la V1. Elle reprend la scène cinématique et importe les arbres, roulements, carters et pieds du modèle détaillé `tr24x5_shaft_bearing_detail_v1`.

## 2. Éléments intégrés

| Sous-ensemble | Géométrie intégrée |
|---|---|
| Deux vis de levage | Noyau de 620 mm, diamètre de noyau supposé 18,5 mm |
| Filetage | Enveloppe filetée indiquée de Y = −235 à +225 mm, avance 5 mm/tr |
| Appui fixe de chaque vis | Deux SKF 7204 BEGAP en DB/O, centres Y = −326 et −312 mm |
| Appui radial distal de chaque vis | SKF NU 204 ECP, centre Y = +240 mm |
| Arbre transversal | Ø18 mm, portée physique 496 mm, supports et roulements détaillés repris du modèle de référence |
| Entrée moteur | Arbre d'entrée avec 6204 localisant, NU204 flottant et enveloppe de réducteur |
| Transmission | Enveloppes de renvois à angle droit et ébauches coniques visuelles, sans denture réelle |
| Fondation | Platine conceptuelle 680 × 790 × 20 mm avec quatre entretoises |

Les axes des vis restent à X = −440 mm et X = 0 mm. Les composants tournants propres à chaque vis sont rattachés aux deux racines cinématiques correspondantes. Leurs origines ont été replacées sur l'axe de rotation avant parentage ; la lecture du fichier Blender sauvegardé confirme que les noyaux restent coaxiaux.

## 3. Déplacement du plan d'entraînement

Le premier placement hérité de la scène de détails mettait le plan des ébauches d'engrenages à Y = −290 mm, trop près du logement de la paire fixe 7204. La V2 déplace le plan de transmission et l'axe de l'arbre transversal à **Y = −263 mm**, soit un déplacement de 27 mm.

Les deux boîtiers de renvoi à angle droit de la V1 sont conservés, mais déplacés de 3 mm vers Y négatif pour suivre ce plan. Une extension d'arbre d'entrée Ø20 mm de 27 mm relie l'extrémité de l'arbre d'entrée à ce nouveau plan. Les roulements d'entrée restent aux stations Y = −366 et −312 mm.

Ce déplacement est une correction d'encombrement. La géométrie de denture, le rapport, le contact, le rendement, le jeu et les efforts des engrenages ne sont pas définis. Les ébauches coniques sont des volumes lisses de visualisation.

## 4. Contrôle d'encombrement et de fondation

Le script calcule des jeux axiaux à partir des boîtes englobantes alignées (AABB). Les résultats sont :

| Contrôle d'enveloppe | Jeu axial calculé |
|---|---:|
| Cartouche fixe vis 1 ↔ carter NU gauche de l'arbre transversal | 4,0 mm |
| Cartouche fixe vis 2 ↔ carter NU droit de l'arbre transversal | 4,0 mm |
| Carter fixe central de l'arbre transversal ↔ carter NU de l'entrée moteur | 4,0 mm |
| Cartouche vis 1 ↔ ébauche conique de sortie gauche | 13,30 mm |
| Cartouche vis 2 ↔ ébauche conique de sortie droite | 13,30 mm |
| Cartouche vis 1 ↔ boîtier du renvoi gauche | 9,0 mm |
| Cartouche vis 2 ↔ boîtier du renvoi droit | 9,0 mm |

Le plus petit jeu AABB reporté est donc **4,0 mm**. Ce n'est pas une analyse de tolérances ni une preuve d'absence de collision entre pièces usinées. Les contacts fonctionnels entre engrenages sont volontairement laissés à l'état d'ébauches et ne sont pas vérifiés par ce contrôle.

La platine a été étendue pour couvrir aussi les paliers d'entrée et l'enveloppe du réducteur : centre (−220, −100, −42) mm, dimensions 680 × 790 × 20 mm. Les **neuf pieds de fixation de roulements** sont géométriquement posés sur la face supérieure de la platine ; les quatre entretoises ont leur face supérieure au contact de sa face inférieure. Il s'agit de contacts CAO sans boulons, soudures, efforts, rigidité ou vérification de contrainte.

## Mise à jour — réactions de paliers sur cette implantation

Le déplacement du plan d'engrènement à Y = −263 mm a été réintroduit dans un modèle poutre multi-appuis séparé. Le calcul V3 donne des réactions locales de 429 N et 569 N aux centres des deux 7204 de chaque vis (contre 222 N et 359 N avec l'ancien plan à −290 mm). La résultante radiale externe de la paire reste proche de 140 N ; elle ne décrit pas le partage de charge interne des deux rangées. Voir [`tr24x5-bearing-load-screen-v3.md`](tr24x5-bearing-load-screen-v3.md). Cette hausse de réactions locales confirme que la géométrie V2 est encore un packaging conceptuel à reprendre ; l'audit AABB de 4 mm ne constitue pas une validation mécanique.

## 5. Cinématique conservée et éléments non animés

La V2 conserve les 120 images à 24 images/s de la V1, les phases de levage et de capture prescrites, ainsi que la rotation cinématique des deux vis jusqu'à 56,923 tours (environ 357,66 rad) à l'image 36. Les rotations des deux vis restent opposées comme dans la V1.

L'arbre transversal et l'entrée moteur ne sont pas animés. Le rapport de réduction, les rapports de renvoi, les phases d'engrènement et la loi d'entraînement ne sont pas définis. Il serait trompeur de montrer une synchronisation physique complète qui n'a pas encore été calculée.

Le fichier GLB exporté est un glTF 2.0 valide et contient dix actions d'animation, dont les deux rotations de vis, les déplacements des cales, des chariots et les actions des cliquets.

## 6. Limites restantes

- Les engrenages coniques restent des ébauches sans denture : aucun calcul ISO 10300/AGMA, contact, résistance en pied, backlash, rendement ou lubrification.
- Les jeux AABB de 4 mm ne prennent pas en compte les tolérances, déformations, boulons, accès de montage et enveloppes réelles des engrenages.
- La platine, ses entretoises, fixations et raccordements au châssis n'ont pas de dimensionnement structurel.
- Les roulements SKF restent des candidats catalogue préliminaires. Les ajustements, précharges, durée de vie, lubrification, charge minimale, échauffement et comportement des carters restent à vérifier.
- La vis TR24×5 et les écrous demeurent des volumes conceptuels ; l'engagement réel des filets, le partage de charge, la combinaison flexion-compression, le flambage avec imperfections, la fatigue et la vitesse critique ne sont pas établis par ce modèle.
- L'animation demeure cinématique prescrite : elle ne simule ni les couples transmis, ni la torsion, le jeu, les contacts, ni les déformations.
- Aucun matériel n'a été fabriqué, aucun essai matériel ni levage de véhicule n'a été effectué. Cette V2 n'autorise pas une fabrication ou une utilisation de levage.

## 7. Fichiers

- Générateur : `cad/robot/builders/build_tr24x5_dual_support_module_v2.py`
- Scène Blender éditable : `cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v2/tr24x5_dual_support_module_v2.blend`
- Export GLB : `cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v2/tr24x5_dual_support_module_v2.glb`
- Métadonnées et audit : `cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v2/tr24x5_dual_support_module_v2.json`
- Rendus : `cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v2/renders/`
- Tests : `tests/test_tr24x5_dual_support_module_v2.py`

La V1 est conservée dans son répertoire d'origine.

## Sensibilité complémentaire du plan d'entraînement

Un balayage 1D du groupe de transmission complet montre le compromis entre les jeux d'enveloppe et les réactions de paliers. À +6 mm, le jeu AABB minimal passerait de 4 à 10 mm, mais la réaction maximale aux stations des 7204 passerait de 568,61 à 610,73 N et celle du 6204 d'entrée de 256,59 à 288,00 N. Les décalages négatifs rapprochent le groupe des carters et produisent un chevauchement AABB dès −6 mm. Aucun nouveau plan n'est choisi ; voir [`tr24x5-gear-plane-clearance-sensitivity-v1.md`](tr24x5-gear-plane-clearance-sensitivity-v1.md).
