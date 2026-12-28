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
