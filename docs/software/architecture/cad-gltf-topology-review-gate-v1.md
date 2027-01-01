<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Gate topologique et files de revue sémantique glTF — v1

**Date :** 1 janvier 2027  
**Tâche :** P0-04  
**Statut :** TOPOLOGY_GATE_ONLY_NOT_COLLISION_QUALIFICATION

## Objectif

L'écran de topologie v1 classe chaque acteur triangulaire selon ses arêtes, ses faces, son orientation et sa connectivité. Cette étape ajoute une décision explicite sur la possibilité de poursuivre vers une revue humaine de l'identité et de l'autorité de la source.

Le flux devient :

glTF/GLB → catalogue source lié → écran topologique → gate topologique → revue sémantique/provenance → définition séparée des futurs proxies de collision.

Le gate ne crée ni ne répare de géométrie. Il ne transforme pas un acteur visuel en objet physique et ne définit aucune géométrie de collision.

## Résultats sur les 24 exports existants

Le rapport d'entrée est simulation/results/cad_gltf_surface_topology_screen_v1/cad_gltf_surface_topology_screen_v1.json. Le générateur simulation/experiments/scenes/audit_cad_gltf_topology_review_gate_v1.py produit trois décisions pour les 2 354 acteurs :

| Décision | Objets | Étape autorisée |
|---|---:|---|
| ADVANCE_TO_SEMANTIC_REVIEW_ONLY | 2 270 | Revue sémantique, d'identité et d'autorité de source uniquement. |
| HOLD_FOR_TOPOLOGY_REVIEW | 81 | Résoudre ou comprendre les indicateurs topologiques avant l'étape suivante. |
| CATALOG_ONLY_NON_SURFACE | 3 | Conserver au catalogue ; ne pas inventer une surface ou une épaisseur. |

Les 2 270 objets du premier groupe passent uniquement le gate topologique logiciel défini ici. Ce résultat **n'est pas** une sélection de collision proxy, une recommandation d'utiliser le mesh visuel comme collision, ni une approbation mécanique. Une revue distincte doit confirmer le rôle sémantique de chaque objet, la provenance et l'autorité du modèle, le caractère OEM ou dérivé, la pertinence de sa géométrie pour l'interaction considérée et les dimensions physiques requises.

Les trois primitives non surfaciques proviennent de vehicle_underbody_clearance_scene_v0.gltf ; elles restent dans le catalogue sans solidification artificielle.

## Règles du gate

Un acteur ne peut entrer dans ADVANCE_TO_SEMANTIC_REVIEW_ONLY que si toutes les conditions suivantes sont présentes et vraies :

1. Chaque primitive source utilise un mode triangulaire glTF (4, 5 ou 6).
2. L'écran de surface a réellement été exécuté.
3. La classification est CLOSED_CONNECTED_MANIFOLD_TOPOLOGY_SCREEN.
4. La surface passe l'écran fermé/manifold et l'orientation des faces est cohérente.
5. Il existe exactement un composant connexe.
6. Les compteurs d'arêtes de bord, d'arêtes non-manifold, de triangles d'aire exactement nulle, de conflits d'orientation et de triangles dupliqués sont tous nuls.
7. Le nombre de triangles est strictement positif.

Toute donnée obligatoire absente ou contradictoire échoue de manière fermée. Les primitives mixtes ou non triangulaires restent cataloguées et ne passent jamais dans la branche surfacique.

## Livrables générés

Dans simulation/results/cad_gltf_topology_review_gate_v1/ :

- cad_gltf_topology_review_gate_v1.json — résumé global et décision par export ;
- cad_gltf_topology_review_matrix_v1.csv — une ligne par acteur, soit 2 354 lignes ;
- cad_gltf_semantic_review_queue_v1.csv — les 2 270 objets qui peuvent seulement entrer en revue sémantique.

Chaque ligne conserve le fichier source et son SHA-256, l'identité de l'acteur, les noms et chemins glTF, les références de mesh, le résultat topologique, les conditions bloquantes et l'étape de revue suivante. Les deux indicateurs collision_qualified et mujoco_collision_enabled restent False pour toutes les lignes.

## Étape de revue sémantique requise

Pour chaque objet de la file, la revue ultérieure devra établir, avec une preuve appropriée :

- ce que représente réellement l'objet dans l'assemblage ;
- si sa source est un modèle OEM, un dérivé de conception, une enveloppe ou une simple aide visuelle ;
- si l'objet correspond à une frontière géométrique pertinente pour l'interaction ou le contact étudié ;
- si le niveau de détail et les dimensions sont justifiés par une source vérifiée ;
- si une géométrie proxy distincte est nécessaire, et selon quelles règles d'approximation contrôlées.

Sans cette revue, l'objet reste un mesh de scène visuel. Aucune valeur manquante de cote, épaisseur, masse, matériau ou tolérance n'est déduite de ce gate.

## Vérification

tests/test_cad_gltf_topology_review_gate_v1.py vérifie les cas admissibles, les ouvertures, les conflits d'orientation, les composantes multiples, les arêtes non-manifold, les triangles dégénérés, les doublons, les primitives linéaires et les enregistrements incomplets. Le test d'intégration rejoue le rapport versionné et vérifie la couverture exhaustive des 2 354 identités et des trois décisions.

Le job CI glTF/MuJoCo visual inventory (Python 3.14) exécute aussi ce test. P0-04 reste PARTIAL : le pipeline d'import/rendu est démontré, mais l'autorité sémantique, les proxies de collision, les contacts et l'intégration dynamique ne sont pas validés par cette étape.
