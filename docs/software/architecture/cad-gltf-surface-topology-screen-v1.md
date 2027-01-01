<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Audit topologique des surfaces glTF — v1

**Date :** 1 janvier 2027  
**Tâche :** P0-04  
**Statut :** DIAGNOSTIC_TOPOLOGIQUE_NON_QUALIFIANT

## Objectif

Après la conservation des 2 354 objets de scène dans le catalogue glTF et leur compilation visuelle séparée dans MuJoCo, le dépôt ne disposait pas encore d'un relevé topologique objet par objet. Cet audit ajoute une étape diagnostique en lecture seule avant toute étude future de géométrie de collision :

glTF/GLB → VTK actors + nœuds sources → triangulation diagnostique → fusion de sommets strictement coïncidents → métriques de topologie → rapport JSON.

Il ne génère aucun mesh de collision, ne répare pas les surfaces, ne modifie pas les exports et ne change aucun masque de collision MuJoCo.

## Résultat sur l'inventaire courant

Le script simulation/experiments/scenes/audit_cad_gltf_surface_topology_v1.py a parcouru les **24 exports** et relié les **2 354 acteurs** à leurs chemins de nœuds glTF. Les 2 351 acteurs surfaciques ont été analysés ; les trois primitives LINES de vehicle_underbody_clearance_scene_v0.gltf restent cataloguées uniquement.

| Classification principale | Objets | Interprétation du contrôle |
|---|---:|---|
| Surface connectée, fermée et manifold | 2 270 | Topologie compatible avec un écran de surface fermée ; aucune aptitude collision n'en découle. |
| Topologie fermée avec conflits d'orientation | 32 | Les deux triangles partageant certaines arêtes les parcourent dans le même sens. |
| Triangles de surface nulle | 4 | Aire calculée exactement nulle, sans seuil géométrique arbitraire. |
| Arêtes non-manifold | 2 | Au moins une arête est incidente à plus de deux triangles. |
| Arêtes de bord ouvertes | 43 | Au moins une arête n'est incidente qu'à un triangle. |
| Primitives non surfaciques cataloguées | 3 | Primitives LINES, non converties en surfaces artificielles. |

Les résultats signalent notamment :
- les 32 conflits d'orientation sur des objets de arm_pivot_crossroller_v1.gltf et arm_pivot_support_frame_v2.gltf ;
- les quatre triangles de surface nulle sur les deux lampes arrière et les deux blocs optiques avant du GLB visuel Elantra ;
- les deux objets non-manifold dans arm_pivot_crossroller_v1.gltf et elantra_se_2025_body_coordinate_aligned_v2.glb ;
- les surfaces ouvertes des scènes éclatées, vitres, enveloppes et certaines références de soubassement. Ces ouvertures peuvent être intentionnelles pour des objets d'affichage et ne sont pas déclarées comme défauts de conception.

Les 24 sources conservent leurs SHA-256 initiaux ; aucun échec d'import n'a été relevé. Après fusion exacte des points, les 2 351 surfaces représentent **310 434 triangles**, **804 arêtes de bord**, **3 arêtes non-manifold**, **8 triangles d'aire exactement nulle**, **8 192 conflits de sens d'arête** et **0 face dupliquée**. Les agrégats d'arêtes/triangles ne sont pas des critères de certification ; ils complètent les diagnostics par objet. Le rapport détaillé de tous les objets est versionné dans simulation/results/cad_gltf_surface_topology_screen_v1/cad_gltf_surface_topology_screen_v1.json ; les **81 surfaces hors de la catégorie fermée/connectée/manifold** figurent également dans simulation/results/cad_gltf_surface_topology_screen_v1/cad_gltf_surface_topology_triage_v1.csv pour faciliter leur revue.

## Méthode

- Seules les primitives dont tous les modes glTF sont TRIANGLES (4), TRIANGLE_STRIP (5) ou TRIANGLE_FAN (6) entrent dans l'analyse surfacique. Les modes mixtes, lignes et points restent catalogués sans conversion inventée.
- vtkTriangleFilter triangule les cellules polygonales.
- vtkCleanPolyData fusionne uniquement les points de coordonnées exactement égales, avec tolérance absolue 0.0. Aucun point simplement proche n'est déplacé ou fusionné.
- L'incidence des arêtes est calculée à partir des triangles après cette fusion exacte : une incidence correspond à une arête de bord, deux à une arête manifold, plus de deux à une arête non-manifold.
- Les conflits d'orientation sont les arêtes à deux faces parcourues dans le même sens par les deux triangles.
- Les triangles dégénérés sont ceux dont l'aire calculée est exactement 0.0. Aucun seuil en mm, tolérance de fabrication ou critère de contact n'est introduit.
- Le nombre de composants connexes, les triangles dupliqués, les points fusionnés et les aires/longueurs min/max sont conservés dans le rapport.

La conversion d'unités de la politique source est appliquée avant de rapporter les aires et longueurs en mètres. Les rotations et permutations d'axes du pipeline ne modifient pas ces invariants topologiques.

## Limites et autorité

**Aucun des 2 354 acteurs n'est qualifié pour les collisions. Aucun geom MuJoCo n'est rendu collidable.**

Une surface fermée et manifold au sens de cet écran n'est pas nécessairement un solide physique correct, une pièce OEM, une surface de contact réelle ou un volume représentatif de sa structure. Une surface ouverte peut être une peau d'affichage intentionnelle. Une topologie régulière ne valide ni précision géométrique, ni échelle physique, ni épaisseur, ni matériau, ni masse, ni inertie, ni contact, ni charge, ni dynamique, ni résistance, ni fabrication, ni sécurité.

L'audit ne réalise aucune fermeture de trous, correction de normales, fusion par proximité, réparation de faces, simplification, remeshing, enveloppe convexe, décomposition, génération de proxies ou activation des contacts. Les résultats sont des diagnostics logiciels et doivent être revus avant d'envisager une géométrie de collision dédiée.

## Vérification automatisée

tests/test_cad_gltf_surface_topology_screen_v1.py couvre des maillages synthétiques fermés et ouverts, des sommets dupliqués, des arêtes non-manifold, des composants déconnectés, des conflits d'orientation, des triangles dégénérés et les primitives non surfaciques. Le dernier test rejoue le relevé des 24 exports et vérifie la traçabilité, les hashes sources et l'absence de qualification/activation collision.

Le job CI glTF/MuJoCo visual inventory (Python 3.14) exécute maintenant ce test avec VTK et MuJoCo installés.
