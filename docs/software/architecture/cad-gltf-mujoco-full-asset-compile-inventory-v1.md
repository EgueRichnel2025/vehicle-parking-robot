# Inventaire de compilation MuJoCo de tous les exports glTF CAO — v1

**Statut :** audit d'import/compilation visuelle terminé ; `P0-04` reste `PARTIAL`.

## Objectif

Compléter l'inventaire VTK des exports glTF/GLB de `cad/exports` par une vérification de compilation dans MuJoCo. L'audit parcourt chaque export, importe les acteurs avec VTK, bake leurs transformations dans un STL dérivé temporaire, puis construit un MJCF minimal contenant un unique mesh visuel sans collision.

## Résultat du dépôt au 28 décembre 2026

- 22 exports glTF/GLB découverts.
- 22/22 importés par VTK et compilés par MuJoCo ; 0 échec.
- 22/22 hashes SHA-256 des sources identiques avant/après.
- 22/22 géométries compilées avec `contype=0` et `conaffinity=0`.
- VTK : version enregistrée dans le manifeste ; MuJoCo : version enregistrée dans le manifeste.
- Manifeste : `simulation/results/cad_gltf_mujoco_compile_inventory_v1/cad_gltf_mujoco_compile_inventory_v1.json`.
- Générateur : `simulation/experiments/scenes/audit_cad_gltf_mujoco_compile_inventory_v1.py`.
- Tests : `tests/test_cad_gltf_mujoco_compile_inventory_v1.py`.

## Reproduction

Depuis la racine du dépôt et l'environnement de simulation équipé de VTK/MuJoCo :

```bash
MUJOCO_GL=egl python simulation/experiments/scenes/audit_cad_gltf_mujoco_compile_inventory_v1.py
MUJOCO_GL=egl python -m pytest -q tests/test_cad_gltf_mujoco_compile_inventory_v1.py tests/test_cad_gltf_asset_inventory_v1.py tests/test_cad_gltf_mujoco_bridge_v1.py
```

Les STL et MJCF intermédiaires sont créés dans un répertoire temporaire et supprimés à la fin. Seul le manifeste JSON est conservé.

## Portée et limites

- L'échelle `0.001` est appliquée uniformément selon la convention de projet « source en mm ». glTF ne fournit pas ici de preuve que chaque export respecte cette unité ; l'unité n'est pas inférée des métadonnées.
- La compilation démontre que MuJoCo accepte un mesh visuel dérivé. Elle ne vérifie pas la sémantique des axes, l'orientation, la position, les dimensions nominales, l'intention CAO ou l'assemblage.
- L'aplatissement VTK/STL ne conserve pas la hiérarchie, les noms de nœuds, les matériaux, les textures ou les animations glTF.
- Les géométries sont explicitement non-collidables. Aucun contact, dynamique, charge, contrainte, fatigue, fabricabilité ou fonctionnement n'est validé.
- Cet audit ne débloque ni `ROB-02` ni `MOB-01` et ne transforme pas `P0-04` en `DONE` : l'export inverse, la validation des transformations sémantiques, la conservation de scène et un pipeline collision/visuel complet restent absents.

## Décision

L'inventaire de disponibilité de compilation visuelle est couvert pour les 22 exports présents dans le dépôt au moment de l'audit. Toute modification ou tout nouvel export doit relancer le script pour actualiser le manifeste. Ne pas utiliser ce résultat comme qualification mécanique ou preuve de compatibilité physique.

## Découverte dynamique des nouveaux exports — 28 décembre 2026

Le nombre d'assets n'est pas une constante fonctionnelle du dépôt. Les assertions automatisées utilisent désormais le nombre réellement découvert, avec 22 comme seuil historique minimal, et continuent d'exiger la réussite de tous les imports/compilations et l'absence de modification des sources. Au contrôle suivant, un 23e fichier GLB était présent sous `cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb` ; les deux inventaires ont alors détecté et traité les 23 fichiers présents. Ce GLB est encore non suivi par Git dans l'arbre de travail observé ; il n'est donc pas intégré au manifeste v1 versionné, qui reste un instantané 22/22. Relancer le générateur actualise le manifeste selon le contenu effectif de `cad/exports`.

## Correction de provenance des unités et des repères — 1 janvier 2027

L'audit initial appliquait `0.001` à chaque fichier. Cette règle était incorrecte pour les exports déjà normalisés en mètres et ne corrigeait pas les axes de plusieurs exports VTK historiques. La spécification glTF 2.0 fixe les distances linéaires en mètres et définit un repère droitier avec −X à droite, +Y en haut et +Z vers l’avant : [Khronos glTF 2.0 — Coordinate System and Units](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#coordinate-system-and-units).

Le registre de politiques `simulation/experiments/scenes/cad_gltf_source_frame_policy_v1.py` traite explicitement les 24 exports actuellement présents :

- 21 anciens exports VTK conservent les coordonnées projet X longitudinal, Y latéral, Z haut en millimètres. Ce sont des exports historiques non conformes à la convention d'unités/axes glTF ; ils sont identifiés par une liste d'autorisation explicite, puis convertis sans modifier les fichiers sources vers les mètres et le repère glTF standard.
- `parking_robot_compact_v2_retracted_standard_pilot.gltf` contient déjà la conversion racine et ses métadonnées `asset.extras.coordinate_conversion`. Il n'est ni mis à l'échelle une seconde fois ni tourné une seconde fois.
- Les deux GLB véhicule exportés par Blender sont déjà en mètres et +Y-haut, mais conservent l'avant projet sur +X après l'export `export_yup=True`. Une rotation documentée les replace dans le repère canonique glTF avec +Z avant ; aucune conversion d'unité n'est appliquée.

Tous les STL temporaires passent donc à un repère commun en mètres avant compilation ; l'échelle MJCF devient `1 1 1`. Les nouveaux assets inconnus échouent volontairement avec une erreur de provenance au lieu de recevoir une unité inférée depuis leur boîte englobante. Les sources glTF/GLB restent en lecture seule.

Les dix tests autonomes de politique d'unité/repère et les contrôles VTK associés passent localement ; les 24 exports ont tous été importés/normalisés par VTK sans modifier les sources. Le workflow ajoute un job dédié `glTF/MuJoCo visual inventory` sous Python 3.14, qui installe explicitement les extras `dev` et `visualization` puis exécute les deux modules de test. Ce job compile effectivement les 24 exports par MuJoCo en tant que meshes visuels non collidables et vérifie les empreintes des sources. Le manifeste JSON versionné ci-dessus reste l'instantané historique 22/22 tant qu'il n'a pas été régénéré dans un environnement MuJoCo équipé ; il ne doit pas être interprété comme un résultat courant pour les 24 exports. `P0-04` demeure `PARTIAL`.


## Conservation de la structure objet

Le complément de compilation objet par objet et de correspondance nœud/matériau glTF est documenté dans [Conservation des objets de scène glTF dans MuJoCo — v1](cad-gltf-mujoco-scene-object-preservation-v1.md). Il conserve les identités et compile trois scènes multi-objets en géométries visuelles distinctes ; il ne qualifie toujours aucune collision ou dynamique.


## Inventaire MuJoCo objet par objet — 1 janvier 2027

Le second audit, distinct de l'inventaire à mesh fusionné, conserve les objets et leurs chemins/nœuds/maillages source : [Conservation des objets de scène glTF dans MuJoCo — v1](cad-gltf-mujoco-scene-object-preservation-v1.md). Sur les 24 exports glTF/GLB : **2 354 acteurs identifiés**, **2 351 surfaces triangulaires compilées séparément** en meshes/geoms/bodies visuels, et **3 primitives `LINES`** conservées en catalogue uniquement. Les 24 exports sont traités, sans échec, les hashes sont inchangés et toutes les boîtes englobantes par objet sont retrouvées à moins de 0,1 mm après reconstruction de la pose MuJoCo. Le delta maximum observé est `1,0972×10⁻⁷ m`. Aucun des geoms compilés n'est collidable.

Le manifeste agrégé est `simulation/results/cad_gltf_mujoco_scene_object_inventory_v1/cad_gltf_mujoco_scene_object_inventory_v1.json`. Quatre aperçus RGB 1280×800 et leurs rapports d'objet se trouvent dans `simulation/results/cad_gltf_mujoco_scene_object_inventory_v1/previews/`. Les trois objets lignes n'ont ni rayon ni épaisseur dérivés : ils ne sont pas transformés en solides. Cette chaîne conserve des éléments visuels fixes uniquement ; elle ne valide pas une scène dynamique, un pipeline collision, des contacts ou un comportement physique. `P0-04` reste `PARTIAL`.


Un catalogue source plus détaillé des 2 354 acteurs, avec les index/chemins de nœuds, mesh IDs, références matériaux, matrices importées et types exacts de cellules est produit par `simulation/experiments/scenes/audit_cad_gltf_scene_actor_catalog_v1.py` et conservé dans `simulation/results/cad_gltf_scene_actor_catalog_v1/cad_gltf_scene_actor_catalog_v1.json`. Les 3 objets `LINES` restent des lignes cataloguées, pas des triangles ou des solides.
