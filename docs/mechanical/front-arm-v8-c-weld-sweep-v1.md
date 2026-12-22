# V8 — solides 3D de cordons en C à trajectoire continue

## Objectif

La note précédente définissait uniquement une trajectoire centrale dans le plan X/Z. Cette étape balaie une section triangulaire le long de cette trajectoire pour produire deux solides 3D indépendants, un sur chaque flanc du RHS. Le résultat sert à examiner la topologie du proxy avant de définir une méthode de maillage structurel.

## Hypothèses numériques

Les valeurs ci-dessous restent des entrées nominales héritées ou des scénarios :

| Paramètre | Valeur étudiée |
|---|---:|
| Largeur extérieure RHS | 76 mm (scénario hérité) |
| Plan de départ des cordons | Y = ±38 mm |
| Longueur X | 3 à 25 mm |
| Hauteur Z | 18 à 39,5 mm |
| Patte triangulaire | 3 mm (hypothèse non sélectionnée) |
| Run-out aux deux extrémités libres | 3 mm (scénario) |
| Pas maximal des stations | 0,5 mm |
| Rayon des deux raccords du chemin | 1, 2, 3, 4 et 5 mm (scénarios) |

Le rayon qui varie ici est celui des deux raccords du chemin central du cordon. Il ne s'agit pas du rayon extérieur du RHS, ni d'un rayon de pied ou de racine de soudure. Le chemin X/Z et les positions Y sont des hypothèses de conception héritées ; ils ne sont pas mesurés sur une pièce réelle.

## Construction 3D

Le module `simulation/experiments/mechanical-design/front_arm_v8_c_weld_sweep_v1.py` construit une section triangulaire locale : une patte pointe vers l'extérieur du flanc en Y, l'autre suit la normale locale de la trajectoire dans le plan X/Z. Cette section tourne avec le chemin sur les deux raccords circulaires. Un run-out arrondi réduit progressivement la section aux deux extrémités hautes libres.

Le générateur Blender `build_front_arm_v8_c_weld_sweep_family_v1.py` construit cinq scénarios, chacun avec un solide LEFT et un solide RIGHT, soit dix objets maillés. Les variantes sont espacées dans la scène pour permettre leur comparaison visuelle ; ce décalage est uniquement graphique.

Fichiers produits :

- Scène Blender : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_c_weld_sweep_family_v1.blend`
- Rapport : `cad/reports/robot/front_arm_v8_c_weld_sweep_family_v1.json`
- Aperçu : `assets/renders/front_arm_v8_c_weld_sweep_family_v1/c_weld_sweep_family.png`

## Contrôles géométriques

Chaque maillage est contrôlé par le graphe d'incidence des arêtes et par Blender/BMesh : fermeture, manifold, orientation des normales, volume signé positif et composante connexe unique. La caractéristique d'Euler vaut 2 pour les dix solides fermés de topologie sphérique. Une recherche BVH Blender ne détecte aucun recouvrement entre faces non adjacentes dans un même solide ; une recherche séparée ne trouve aucun recouvrement entre les deux solides LEFT/RIGHT d'une même variante.

| Rayon du chemin | Stations | Sommets | Faces | Volume d'un cordon (mm³) |
|---:|---:|---:|---:|---:|
| 1 mm | 187 | 557 | 558 | 293,364 |
| 2 mm | 179 | 533 | 534 | 289,496 |
| 3 mm | 171 | 509 | 510 | 285,628 |
| 4 mm | 163 | 485 | 486 | 281,758 |
| 5 mm | 155 | 461 | 462 | 277,890 |

Pour les dix objets : 0 arête frontière, 0 arête non-manifold, 0 arête libre, un seul composant connexe, volume signé positif, aucune paire de faces non adjacentes signalée par le contrôle BVH. L'écart mineur entre les volumes LEFT/RIGHT provient des arrondis numériques du calcul du volume.

## Limites — ce que ces contrôles ne prouvent pas

- Les solides ne sont **pas fusionnés** au RHS ni à la selle. L'interface géométrique, la racine, le jeu et le contact ne sont donc pas validés.
- Le profil triangulaire de 3 mm et le run-out sont des proxies. Aucune taille de soudure n'est sélectionnée et aucune forme déposée réelle n'est représentée.
- La trajectoire n'a pas été validée contre les rayons réels du RHS, les congés de selle, l'accès torche, les collisions de procédé, la séquence thermique ou l'inspectabilité.
- Le contrôle BVH est un écran de recouvrement de maillage, pas une preuve formelle de toutes les intersections possibles ni une validation de fabrication.
- Ce solide n'est pas encore un maillage FEM. Le solveur existant utilise une discrétisation cartésienne et un traitement fractionnaire des sections de cordon ; il ne doit pas recevoir ces solides comme si l'interface était déjà conforme.

**Décision :** géométrie de cordon continue construite et contrôles topologiques réussis. Avant de relancer le FEM, il reste à définir et vérifier l'interface de fusion avec le RHS et la selle, le profil réaliste du cordon, puis à générer un maillage volumique conforme et à vérifier le transfert de charge à l'interface.

Aucune approbation de soudure, aucun dimensionnement, aucun pass/fail structurel, aucune libération de fabrication, aucun mouvement télescopique sous charge du véhicule et aucun levage ne sont autorisés par cette étude.
