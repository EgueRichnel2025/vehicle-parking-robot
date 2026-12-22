<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — Module double V3 avec réduction conique latérale 20/47

**Statut : intégration CAO de packaging avec enveloppes coniques sans denture. Ce n'est ni une denture libérée pour fabrication, ni une validation de roulements, ni une autorisation de levage.**

## 1. But de cette version

La V2 avait intégré les arbres et roulements de la transmission, mais les six engrenages restaient des cylindres coniques génériques à rapport 1:1. La comparaison des architectures de réduction a montré qu'il était préférable, au premier ordre, de répartir la réduction sur les deux sorties latérales plutôt que de faire porter le couple des deux vis par un seul engrènement central.

La V3 conserve la cinématique et les supports de la V2, mais remplace les six enveloppes coniques génériques par une architecture d'engrenages plus lisible :

- deux couples coniques latéraux 20/47, un par vis, module 1,5 ;
- un couple conique central d'entrée 20/20, module 2,5, conservé en 1:1 ;
- un arbre transversal prolongé de 496 à 516,5 mm afin d'atteindre les plans de face des deux petits pignons.

La V2 est conservée dans son répertoire d'origine.

## 2. Rapport exact et cinématique

Le rapport entier choisi pour cette CAO est `47/20 = 2,35:1`. Il est proche de la cible théorique 2,342359, avec une erreur de **+0,3262 %**.

| Paramètre | Valeur |
|---|---:|
| Vitesse moyenne de vis (profil de 8 s) | 426,92 tr/min |
| Vitesse de pointe de vis | 640,38 tr/min |
| Rapport exact de la denture | 2,35:1 |
| Vitesse moteur de pointe correspondante | 1 504,893 tr/min |
| Durée idéale de levée si le moteur est plafonné à 1 500 tr/min | 8,0261 s |

Le rapport 2,35 n'est pas exactement 2,342. La V3 documente le rapport entier réel et ne renomme pas le train « 2,342 ».

Le couple central d'entrée reste un étage 1:1. Les deux engrènements latéraux assurent chacun la réduction d'une vis. Le calcul comparatif conserve la même efficacité totale hypothétique de 85 % que les études précédentes ; il ne s'agit pas d'un rendement mesuré.

## 3. Géométrie intégrée des deux sorties

### 3.1 Couples latéraux

Chaque sortie comprend :

| Élément | Spécification de travail |
|---|---:|
| Petit pignon sur arbre transversal | 20 dents, module 1,5 |
| Grande roue sur vis | 47 dents, module 1,5 |
| Largeur de face | 8 mm |
| Diamètre primitif du pignon | 30,0 mm |
| Diamètre primitif de la roue | 70,5 mm |
| Angle de cône du pignon | 23,052° |
| Angle de cône de la roue | 66,948° |
| Distance conique | 38,279 mm |
| Diamètre extérieur approximatif de la grande roue | 71,675 mm |

Les deux intersections d'axes sont :
- côté vis 1 : `X = −440 mm, Y = −263 mm, Z = 12 mm` ;
- côté vis 2 : `X = 0 mm, Y = −263 mm, Z = 12 mm`.

Les grandes roues sont placées sur les axes des vis et les petits pignons sur l'axe X de l'arbre transversal. Les orientations sont symétriques, les petits pignons étant tournés vers l'extérieur de l'arbre.

### 3.2 Couple central d'entrée

Le couple central reste un 20/20, module 2,5, largeur de face 10 mm, à l'intersection d'axes `X = −220, Y = −263, Z = 12 mm`. Il ne participe pas au rapport de réduction total ; il transmet l'entrée moteur à l'arbre transversal.

### 3.3 Nature des solides Blender

Les six cylindres coniques historiques ont été retirés. La V3 contient désormais des volumes annulaires suivant les cônes primitifs théoriques, plus des anneaux de diamètre extérieur approximatif. Les pièces sont volontairement **sans denture** : aucun profil de dent, pied de dent, jeu, congé, bombé ou contact de flanc n'est simulé.

Les deux carters latéraux sont représentés par des cages filaires à 12 arêtes, de dimensions extérieures approximatives `79,675 × 58 × 79,675 mm`. Ils ne constituent pas des boîtiers usinés : parois, joints, fixations, couvercles, lubrification et rigidité sont absents.

## 4. Prolongement de l'arbre transversal

La géométrie du nouvel engrènement demande une portée physique plus grande pour les petits pignons latéraux.

| Paramètre | V2 | V3 |
|---|---:|---:|
| Longueur de barre | 496,0 mm | **516,5 mm** |
| Limites X | −468 à +28 mm | **−478,25 à +38,25 mm** |
| Extension par extrémité | — | **7,25 mm** |
| Diamètre de barre | 18 mm | 18 mm |
| Centres de roulements | −420, −250, −236, −20 mm | inchangés |

Les centres des bagues de retenue terminales sont passés à `X = −476,75 mm` et `X = +36,75 mm`. Les limites X de chaque retenue rejoignent les extrémités de la barre prolongée.

Le contrôle par réouverture du fichier Blender 5.2.6 vérifie les bornes mondiales suivantes pour la barre :

- X : `−478,25 à +38,25 mm` ;
- Y : `−272 à −254 mm` ;
- Z : `3 à 21 mm`.

Cela confirme que la barre est orientée suivant X et conserve sa section 18 × 18 mm. Les journaux de palier restent centrés sur leurs stations d'origine. **La modification de longueur exige de refaire le calcul de torsion, flexion, fatigue, vitesse critique et réactions de paliers** : les résultats antérieurs de la barre de 496 mm ne peuvent pas être réutilisés comme validation de la V3.

## 5. Contrôle de packaging

| Contrôle de premier passage | Valeur |
|---|---:|
| Diamètre extérieur approximatif de grande roue | 71,675 mm |
| Enveloppe radiale du carter filaire | 79,675 mm |
| Jeu radial réservé par côté | 4 mm |
| Jeu théorique du carter à la face supérieure de fondation | 4,163 mm |
| Longueur axiale des carters latéraux | 58 mm |
| Pignon gauche / logement NU204 de l'arbre transversal | 36,89 mm |
| Pignon droit / logement NU204 de l'arbre transversal | 36,89 mm |
| Grande roue / cartouche fixe 7204 de la vis | 23,0 mm |

Ces résultats reprennent l'écran analytique de packaging. Ils n'ont pas valeur d'analyse de tolérances et n'incluent pas les flancs de dents, vis de fixation, déflections, dilatations, accès d'outil ou montage des carters. Le jeu de 4,163 mm entre l'enveloppe filaire et la fondation est uniquement un espace nominal dans le modèle.

## 6. Efforts de denture comparatifs

L'étude d'architecture utilise un calcul Lewis de premier passage. Dans le cas analytique défavorable à 3,423 N·m par vis :

| Engrènement | Contrainte Lewis comparative |
|---|---:|
| Une réduction centrale 20/47 qui reprend les deux branches | 215,9 MPa |
| Chaque réduction latérale 20/47, une branche par vis | 99,5 MPa |
| Couple central d'entrée 20/20, deux branches cumulées | 46,6 MPa |

Cette comparaison explique le choix d'architecture : répartir le couple entre deux engrènements latéraux réduit la sollicitation Lewis maximale du maillage de réduction dans ce modèle simplifié. Elle ne prouve pas que les engrenages sont dimensionnés. Aucun classement ISO 10300 ou AGMA 2003, aucune vérification au contact, pitting, grippage, fatigue, qualité de denture, matériaux ou traitement thermique n'est effectué.

## 7. Cinématique et export

La V3 conserve les 120 images et l'animation prescrite existante : rotations des deux vis, déplacements des deux cales/chariots et mouvements de cliquets. Le GLB exporté est un fichier glTF 2.0 valide qui contient dix actions d'animation.

Les engrenages, l'arbre transversal et l'entrée moteur ne sont **pas** animés comme un train mécanique couplé. Les racines des vis continuent de recevoir les rotations prescrites de la V1 ; ces rotations ne sont pas calculées à partir des contacts de dents de la V3. Il reste à définir et coder le rapport de phase, le sens de rotation, les jeux et le couplage mécanique avant de prétendre simuler la transmission complète.

## 8. Fichiers et vérifications

- Générateur : `cad/robot/builders/build_tr24x5_dual_support_module_v3.py`
- Scène Blender : `cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.blend`
- Export GLB : `cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.glb`
- Métadonnées : `cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.json`
- Rendus : `cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/renders/`
- Tests : `tests/test_tr24x5_dual_support_module_v3.py`

La vérification de scène a relu la géométrie Blender enregistrée, les positions des retenues, les six volumes coniques, les douze barres de chaque cage filaire et le GLB 2.0. Les 12 tests automatisés associés couvrent aussi le maintien des animations existantes et l'absence de revendication d'une denture ou d'un couplage non simulé.

## 9. Limites et suite nécessaire

1. Refaire le modèle de poutre et le calcul de torsion de l'arbre transversal de 516,5 mm, avec les efforts de denture de la nouvelle topologie.
2. Recalculer les réactions des quatre paliers transversaux et le partage interne des roulements 7204 DB/O.
3. Revoir le support NU204 distal des vis, qui reste sous-chargé dans les études précédentes.
4. Générer une vraie géométrie de denture conique et vérifier contact, backlash, ISO 10300/AGMA, matériau, dureté, fatigue et lubrification.
5. Construire les vrais carters, leurs fixations, l'étanchéité, la lubrification et les protections contre le pincement.
6. Ajouter la cinématique couplée du moteur, de l'arbre transversal et des deux branches en respectant les rapports et phases réels.
7. Reprendre le dimensionnement moteur, frein, thermique et rendement sur des courbes fournisseur et des pertes mesurées.

Aucun engrenage de production n'est sélectionné, aucun moteur ni réducteur commercial n'est validé, aucun matériel n'a été fabriqué et aucun essai de levage réel n'a été effectué. Cette V3 est un jalon de packaging numérique, pas une autorisation de fabrication ou d'utilisation.

## Mise à jour — criblage de l'arbre transversal et des paliers V3

La longueur d'arbre de 516,5 mm et les nouvelles charges des deux réductions latérales ont été reprises dans un écran poutre/torsion indépendant. Le couple interne du cas analytique est d'environ 1,58 N·m par branche et la torsion Ø18 calculée sur 220 mm est de 0,0245°. En revanche, les deux NU204 d'extrémité reçoivent environ 98,7 N et 96,7 N dans le cas MuJoCo 720 kg, sous le minimum calculé d'environ 107 N à 1 505 tr/min. Le sens des poussées axiales des engrenages miroirs est encadré entre annulation et addition. Voir `tr24x5-reduced-cross-shaft-screen-v1.md`. Cette vérification ne constitue pas une validation de roulements ou de résistance.
