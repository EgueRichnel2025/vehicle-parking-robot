<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Pipeline CAO → MuJoCo → rendu Python — prototype v1

**Date :** 28 décembre 2026  
**Tâche :** `P0-04`  
**Statut :** `PARTIAL_STL_VISUAL_IMPORT_AND_RENDER_PROVEN_GENERIC_GLB_GLTF_BRIDGE_PENDING`

## 1. Résultat de l'audit

Le dépôt dispose déjà de deux chemins CAO distincts :

1. Les constructeurs CAO VTK peuvent exporter des scènes/assemblages en glTF avec `vtkGLTFExporter` et les importer avec `vtkGLTFImporter`.
2. Les maillages destinés aux scènes MuJoCo utilisent des fichiers OBJ/STL référencés par les éléments `<asset><mesh .../></asset>` du MJCF. Les scènes de parking existantes chargent notamment les voitures et le robot via OBJ ; le robot est explicitement mis à l'échelle avec `scale=".001 .001 .001"`.

La capture Python existe également : les scripts de perception créent un `mujoco.Renderer` et exportent RGB, profondeur et segmentation. Le prototype ci-dessous raccorde effectivement un export STL de la CAO au chargement MuJoCo puis à un rendu RGB Python.

## 2. Prototype livré

Fichiers principaux :

- `simulation/experiments/scenes/probe_cad_stl_mujoco_pipeline_v1.py` : import, contrôles d'échelle et rendu ;
- `tests/test_cad_stl_mujoco_pipeline_v1.py` : tests automatisés ;
- `simulation/results/cad_to_mujoco_bridge_v1/cad_robot_stl_import_probe_v1.xml` : MJCF dérivé de test ;
- `simulation/results/cad_to_mujoco_bridge_v1/cad_robot_mujoco_preview_v1.png` : image RGB rendue ;
- `simulation/results/cad_to_mujoco_bridge_v1/cad_robot_mujoco_import_summary_v1.json` : rapport de synthèse.

Le STL source est `cad/exports/robot/parking_robot_compact_v2_retracted.stl`. Le script ne le modifie pas. Il mesure d'abord l'enveloppe en millimètres, génère un MJCF dans le dossier de sortie avec un facteur de conversion explicite `0,001` sur les trois axes, compile le mesh dans MuJoCo 4.1.0, puis utilise le renderer MuJoCo Python.

### Mesures effectivement obtenues

| Contrôle | Valeur observée |
|---|---:|
| Dimensions VTK du STL source | 620 × 384 × 90 mm |
| Points / triangles dans le STL | 1 472 / 2 752 |
| Échelle MJCF | 0,001 / 0,001 / 0,001 |
| Dimensions du mesh compilé | 0,090 × 0,384 × 0,620 m |
| Résolution RGB | 1 280 × 720 px |
| Contrôles du rapport | 6/6 PASS |
| Tests ciblés | 2 passed |

Les dimensions compilées sont comparées aux dimensions sources converties en mètres, en tenant compte du fait que MuJoCo peut réorienter les sommets dans son repère principal interne. Le rendu s'appuie sur la transformation de géométrie compilée par MuJoCo.

SHA-256 du STL source avant et après l'expérience :

`4b27d727b93dfabfcc46fbde7016153cd7c6d64a5b9af2edb77348018bb1fda2`.

SHA-256 du rendu RGB nominal :

`0093d4b6b29aaf0fbc48e4f3e7a22bfa541a60e13df1fdef068f84012599addd`.

## 3. Reproduction

```bash
source /home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/activate
MUJOCO_GL=egl python simulation/experiments/scenes/probe_cad_stl_mujoco_pipeline_v1.py
MUJOCO_GL=egl python -m pytest -q tests/test_cad_stl_mujoco_pipeline_v1.py
```

Le dossier de sortie par défaut est `simulation/results/cad_to_mujoco_bridge_v1/`. Le répertoire peut être remplacé avec `--output-dir`; les dimensions d'image sont configurables avec `--width` et `--height`. Le MJCF créé est une copie dérivée : aucun fichier de scène ou de maillage source n'est réécrit.

## 4. Limites du prototype

- L'import testé concerne un export STL triangulé du robot compact V2, pas l'ensemble des variantes glTF du dépôt.
- Le maillage est uniquement visuel : `contype=0` et `conaffinity=0`. Il n'est pas utilisé comme collision géométrique.
- Le STL ne permet pas de reconstruire les surfaces analytiques ou l'arbre de fonctions CAO.
- MuJoCo peut créer un repère principal interne pour le mesh. Le tri des dimensions démontre la cohérence d'échelle, pas la correspondance complète de chaque axe sémantique du modèle CAO.
- Le pipeline ne réexporte pas un modèle MuJoCo éditable vers CAD/glTF. Le chemin glTF existant via VTK demeure un chemin séparé.
- Aucune collision, dynamique, charge, locomotion, contact, fabricabilité ou validation physique n'est évalué.

## 5. Architecture cible proposée, non implémentée

Pour les futures scènes, conserver une source CAO/versionnée et générer des dérivés explicites :

`CAO maître → export glTF (visualisation) + STL/OBJ (maillage) → contrôle dimensions/axes → MJCF dérivé → MuJoCo MjModel/MjData → Renderer Python (RGB/depth/segmentation)`.

Les exports de collision doivent être séparés des maillages visuels et faire l'objet d'une simplification/validation propre, sans supposer qu'un STL d'apparence est apte à la simulation de contact. Chaque import devra enregistrer l'unité, le facteur d'échelle, l'orientation, le repère, le hash source, les versions d'outils et les dimensions observées.

Les travaux restant avant de confirmer entièrement `P0-04` :

1. établir une importation glTF reproductible (ou documenter le glTF → STL/OBJ explicite) avec vérification des transformations et matériaux ;
2. tester les orientations, unités et offsets des axes sur plusieurs assets représentatifs ;
3. définir deux niveaux de maillage, visualisation et collision, avec validation dédiée ;
4. documenter le chemin d'export depuis les résultats MuJoCo vers les formats d'échange sans le confondre avec une exportation CAO paramétrique ;
5. automatiser le contrôle des ressources MJCF relatives et la reproductibilité des scènes complètes.

**Décision :** le pipeline minimal STL CAO → MJCF MuJoCo → rendu RGB Python est démontré. `P0-04` passe à `PARTIAL`, pas à `DONE`, jusqu'à l'établissement et la validation des chemins glTF/repères/maillages d'usage général.
