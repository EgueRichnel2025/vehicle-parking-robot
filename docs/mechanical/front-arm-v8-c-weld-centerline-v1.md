# V8 — trajectoire continue des cordons en C (étude géométrique)

## Pourquoi cette étape ?

Le modèle CAO précédent représentait chaque groupe en C par trois solides de cordon indépendants (un talon et deux retours). Chaque solide avait ses propres run-outs. Les jonctions basses n'étaient donc pas décrites par une trajectoire unique et continue. Les pics FEM observés près des retours et des terminaisons restent sensibles au maillage ; cette topologie devait être clarifiée avant toute nouvelle étude locale.

## Ce qui est construit

Le module `simulation/experiments/mechanical-design/front_arm_v8_c_weld_centerline_v1.py` définit une trajectoire 2D dans le plan X/Z pour un groupe en C :

- retour avant descendant depuis Z=39,5 mm ;
- raccord circulaire de 90° au talon ;
- talon longitudinal ;
- second raccord circulaire de 90° ;
- retour arrière montant jusqu'à Z=39,5 mm.

La trajectoire comporte deux jonctions arrondies et deux extrémités libres en haut des retours. Les rayons de 1, 2, 3, 4 et 5 mm sont des scénarios de sensibilité uniquement. Ils ne sont ni des mesures ni des prescriptions de soudage.

Le rapport correspondant est `cad/reports/robot/front_arm_v8_c_weld_centerline_v1.json`. Les longueurs sont fournies sous forme de polyligne échantillonnée (12 segments par quart de cercle) et de longueur analytique exacte ; le léger écart vient de l'approximation des arcs par des cordes.

## Résultats géométriques

Avec les dimensions nominales héritées X=3..25 mm, Z=18..39,5 mm, la longueur analytique diminue légèrement quand le rayon des deux raccords augmente : chaque quart de cercle remplace deux portions droites par un arc. Le rapport donne les valeurs calculées pour chaque scénario.

## Limites impératives

Cette étape ne crée **pas** de solide de cordon balayé, ne détermine aucune section de soudure, ne vérifie pas la continuité réelle du métal déposé, l'accès torche, les collisions, la séquence thermique ou l'inspectabilité. Le rayon du chemin central n'est pas le rayon de pied ou de racine du cordon.

Aucune scène Blender historique n'a été modifiée. Aucun maillage ni calcul FEM n'a été relancé : le solveur actuel utilise encore une approximation cartésienne à frontières en escalier et un traitement fractionnaire des sections de cordon. Il serait prématuré d'interpréter un nouveau pic de contrainte avant de construire et vérifier un solide de cordon continu puis un maillage conforme.

Aucune validation de résistance, aucun dimensionnement de soudure, aucune autorisation de fabrication, de déplacement télescopique sous charge véhicule ou de levage n'est accordée.

## Vérification

Six tests dédiés couvrent la topologie continue, les deux jonctions, les deux extrémités libres, la longueur analytique, la sensibilité au rayon et le rejet des entrées invalides. Les fixtures sont purement numériques.
