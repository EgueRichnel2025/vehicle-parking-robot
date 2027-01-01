<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Conservation des objets de scène glTF dans MuJoCo — v1

**Date :** 1 janvier 2027  
**Tâche :** `P0-04`  
**Statut :** `PARTIAL_SCENE_OBJECTS_COMPILED_VISUAL_ONLY`

## Objectif

L'inventaire fusionné précédent démontrait l'import de chaque export glTF/GLB comme un mesh visuel unique. Cette réduction effaçait les noms des objets et empêchait de relier un geom MuJoCo à son nœud ou matériau source. Ce complément conserve une identité par objet importé :

`glTF/GLB → VTK acteurs + vtkDataAssembly → nœud glTF source → STL par objet → MJCF (mesh + geom + body fixes) → MuJoCo`.

## Identité des objets et provenance

`simulation/experiments/scenes/cad_gltf_scene_actor_catalog_v1.py` utilise l'attribut `flat_actor_id` de la hiérarchie `vtkDataAssembly` pour relier sans ambiguïté chaque acteur VTK à un chemin de scène. Il effectue ensuite la correspondance avec le nœud glTF actif, son index, son chemin, son mesh, ses primitives et les références matériaux. Les noms XML-safe utilisés par VTK sont normalisés uniquement pour la jointure ; le nom original et son chemin source sont conservés dans le manifeste.

L'audit de l'ensemble courant a relié **2 354 acteurs à 2 354 nœuds/maillages sources dans les 24 exports**, sans acteur orphelin ni source modifiée. Les données de chaque objet retiennent aussi la matrice de l'acteur, ses bornes, la couleur d'affichage VTK et les références `baseColorFactor` disponibles dans glTF.

Le générateur `simulation/experiments/scenes/audit_cad_gltf_scene_actor_catalog_v1.py` écrit le catalogue source complet dans `simulation/results/cad_gltf_scene_actor_catalog_v1/cad_gltf_scene_actor_catalog_v1.json` (5,6 Mo à cette révision). Le manifeste contient 2 354 enregistrements, les 24 hashes sources, 2 354 références primitives et 2 354 références matériaux. Les primitives `LINES` ont `source_primitive_modes=[1]`, un `line_count` et zéro `polygon_count` : leur type n'est pas remplacé par un faux nombre de triangles.

## Compilation multi-objets MuJoCo

`simulation/experiments/scenes/audit_cad_gltf_mujoco_scene_objects_v1.py` crée pour chaque acteur un STL dérivé temporaire, un asset `<mesh>`, un `<geom>` et un body fixe nommés. La géométrie de l'objet est convertie dans le repère du projet avant la compilation :

- glTF : +Y haut, +Z avant, +X gauche ;
- projet/MuJoCo : +Z haut, +X avant, +Y gauche.

La transformation est composée à partir de la politique de provenance de chaque source ; une hypothèse d'axes n'est pas déduite de la boîte englobante. Le facteur d'échelle MJCF reste `1 1 1` après normalisation en mètres.

Le registre VTK est complet sur les **24 exports et 2 354 acteurs**. L'audit global objet par objet (`simulation/experiments/scenes/audit_cad_gltf_mujoco_scene_object_inventory_v1.py`) compile **2 351 surfaces triangulaires** en 2 351 meshes, 2 351 geoms et 2 351 bodies fixes. Les **3 primitives glTF `LINES`** de `vehicle_underbody_clearance_scene_v0.gltf` sont explicitement conservées en catalogue seulement : aucune épaisseur ou solide artificiel n'est ajouté. Les 24 exports passent, les hashes sources restent identiques et aucun acteur n'est perdu.

Trois familles représentatives ont ensuite été vérifiées individuellement dans MuJoCo 4.1.0 :

| Export | Objets / meshes / geoms / bodies fixes | Résultat |
|---|---:|---|
| Robot compact V2 replié, pilote glTF normalisé | 48 / 48 / 48 / 48 | PASS |
| Elantra SE 2025, GLB visuel aligné | 79 / 79 / 79 / 79 | PASS |
| Soubassement Elantra, composants V1.1 | 152 / 152 / 152 / 152 | PASS |
| Soubassement Elantra, scène de dégagement V0 | 141 acteurs : 138 meshes/geoms/bodies fixes + 3 lignes cataloguées | PASS, sans épaisseur inventée |

Pour chaque scene-object audit, tous les chemins source sont conservés, les noms de géométries sont uniques, chaque geom compilé pointe vers son mesh, les masques de collision sont désactivés et le hash de la source reste identique. Les sommets MuJoCo sont reconstruits dans le repère projet à partir de la pose compilée du geom puis comparés aux bornes VTK : écart maximal global `1,0972×10⁻⁷ m`, très inférieur au seuil de contrôle logiciel de `0,1 mm`. Il s'agit d'un contrôle d'intégrité du pont d'import, pas d'une tolérance de fabrication ou d'une validation des dimensions physiques.

Le script `audit_scene_objects` produit également des aperçus RGB 1280×800 des géométries compilées :

- Robot compact V2 replié : `simulation/results/cad_gltf_mujoco_scene_object_inventory_v1/previews/parking_robot_compact_v2_retracted_standard_pilot_scene_objects_preview_v1.png`.
- Carrosserie visuelle Elantra : `simulation/results/cad_gltf_mujoco_scene_object_inventory_v1/previews/elantra_se_2025_body_coordinate_aligned_v2_scene_objects_preview_v1.png`.
- Composants de soubassement V1.1 : `simulation/results/cad_gltf_mujoco_scene_object_inventory_v1/previews/vehicle_underbody_components_v1_1_scene_objects_preview_v1.png`.
- Scène de dégagement V0 (les lignes sources restent non compilées) : `simulation/results/cad_gltf_mujoco_scene_object_inventory_v1/previews/vehicle_underbody_clearance_scene_v0_scene_objects_preview_v1.png`.

Le manifeste agrégé `simulation/results/cad_gltf_mujoco_scene_object_inventory_v1/cad_gltf_mujoco_scene_object_inventory_v1.json` enregistre l'inventaire des 24 exports, les hashes, les comptages de meshes/geoms/bodies et les trois éléments non surfaciques.

## Surfaces minces et inertie

Certains éléments du soubassement sont des surfaces visuelles quasi planes, pour lesquelles l'inférence d'inertie volumique échoue avec le message MuJoCo `mesh volume is too small`. Le MJCF spécifie donc `inertia="shell"` sur les assets mesh et `inertiafromgeom="false"` sur le compilateur. Dans MuJoCo, `inertia="shell"` signifie que l'inertie de compilation est déduite de la surface du maillage ; voir la [référence XML MuJoCo — mesh/inertia](https://mujoco.readthedocs.io/en/stable/XMLreference.html#asset-mesh-inertia). Dans ce prototype visuel, cette option permet seulement au compilateur d'accepter les surfaces minces : elle ne définit ni masse ni inertie physique, et les bodies sont fixes.

## Apparence et limites

Lorsqu'un acteur référence exactement un matériau et que son `baseColorFactor` est défini, cette couleur RGBA est transférée à MuJoCo. Sinon, la couleur d'affichage VTK est utilisée. Le manifeste conserve les références de matériaux, mais ne recrée pas le modèle PBR complet.

- Les transformations de scène et du nœud sont cuites dans chaque STL monde ; il n'y a pas de hiérarchie de joints active ou d'animation glTF dans MJCF.
- Les textures, roughness/metallic PBR, alphaMode complet, skins, animations, caméras et éclairages ne sont pas recréés.
- Les geoms sont exclusivement visuels (`contype=0`, `conaffinity=0`). Aucun mesh de collision, contact, mouvement, masse, inertie physique, dynamique, effort, charge ou sécurité n'est validé.
- Les sources glTF/GLB restent en lecture seule ; les STL individuels et le MJCF sont des dérivés temporaires.

Les tests `tests/test_cad_gltf_scene_actor_catalog_v1.py` et `tests/test_cad_gltf_mujoco_scene_objects_v1.py` vérifient l'association des 24 exports, le rejeu intégral de leurs 2 354 objets, les compilations individuelles, les trois primitives lignes cataloguées seulement et les rendus RGB. Le job CI `glTF/MuJoCo visual inventory` installe VTK et MuJoCo avant de les exécuter.

**Décision :** l'identité des objets et les chemins source sont conservés dans le manifeste et en objets visuels MuJoCo séparés pour trois exports représentatifs. `P0-04` reste `PARTIAL` jusqu'à la conservation de scène/PBR complète, aux géométries de collision dédiées, à l'intégration dynamique et à la validation indépendante des poses sémantiques.
