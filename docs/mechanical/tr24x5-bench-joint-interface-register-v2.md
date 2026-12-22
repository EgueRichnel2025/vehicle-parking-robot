<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — registre des jonctions et actions avec déports rigides

**Date :** 22 décembre 2026  
**Statut :** INTERFACE_GEOMETRY_AND_DEMAND_REGISTER_WITH_RIGID_OFFSETS_NO_CONNECTION_SIZING

> Ce registre suit les efforts dans le modèle poutre 3D avec déports rigides. Les efforts aux nœuds de référence ne sont pas des efforts dans les soudures, boulons ou ancrages. Les bras rigides ne modélisent pas la flexion des platines et aucun composant de liaison n'est dimensionné.

## 1. Interfaces et plans de référence

Les huit interfaces sont conservées : deux jonctions traverse–montant, deux jonctions montant–base et quatre points d'appui au sol.

| Interface | Nœud de référence | Géométrie physique reliée |
|---|---:|---|
| Sommet gauche/droit | Z = 1 100 mm | extrémité physique du montant Z = 1 140 mm |
| Base gauche/droite | Z = 60 mm | centreline de la traverse de base Z = 35 mm |
| Pieds avant/arrière | Z = 5 mm | dessous de l'enveloppe de platine Z = 5 mm |

Les déports cinématiques appliqués sont documentés dans le JSON du registre et dans le rapport du portique spatial. Les efforts sont maintenant extraits au nœud de référence de chaque interface, après transport du torseur depuis l'extrémité physique de la poutre.

## 2. Enveloppe des demandes d'efforts

Le balayage couvre **1 458 cas** (3 profils de traverse × 3 profils de montants × 3 profils de base × 2 conditions d'appui × 3 excentricités X × 3 sensibilités Y × 3 multiplicateurs de charge).

Les maxima sont calculés sur les actions transportées aux nœuds de référence :

| Interface | Force résultante maximale | Moment résultant maximal |
|---|---:|---:|
| Jonction haute gauche | 9,23 kN | 1,464 kN·m |
| Jonction haute droite | 9,23 kN | 1,464 kN·m |
| Jonction basse gauche | 13,84 kN | 0,927 kN·m |
| Jonction basse droite | 13,84 kN | 0,927 kN·m |
| Pied avant gauche | 13,85 kN | 0,645 kN·m |
| Pied avant droit | 13,85 kN | 0,645 kN·m |
| Pied arrière droit | 13,85 kN | 0,645 kN·m |
| Pied arrière gauche | 13,85 kN | 0,645 kN·m |

Les maxima de force et de moment d'une même ligne peuvent provenir de cas différents. Les cas critiques correspondants figurent séparément dans le JSON. Le balayage inclut un multiplicateur de sensibilité égal à 2,0 ; ce n'est pas un facteur réglementaire.

Les forces résultantes aux pieds sont particulièrement sensibles aux bras rigides et à l'idéalisation articulée/encastrée. Une réaction horizontale au point d'appui ne doit pas être assimilée à la traction ou au cisaillement d'une tige d'ancrage. La platine, son groupe d'ancrages et le béton doivent être modélisés séparément.

## 3. Deux torseurs conservés dans le CSV

Le fichier joint_demand_envelope_v2.csv contient, pour chaque extrémité de membre suivie :

- le torseur global transporté au nœud de référence ;
- les coordonnées de l'extrémité physique de la poutre ;
- le déport appliqué entre cette extrémité et le nœud de référence ;
- le torseur global au point physique de la poutre.

Le transport des moments vérifie M_reference = M_physique + r × F. Les lignes de pied contiennent les réactions du nœud de sol ; elles ne contiennent pas de torseur d'extrémité physique d'une poutre.

Cette distinction évite de confondre le moment à la face d'un membre avec le moment ramené au plan d'appui ou au nœud de calcul.

## 4. Cinq points géométriques encore ouverts

Les déports de 30 mm, 25 mm et 40 mm sont maintenant intégrés au modèle spatial. Ils ne sont plus des écarts de coordonnées ignorés.

Cinq questions de géométrie restent néanmoins ouvertes :

1. les marqueurs d'ancrage visuels sont à Y = ±275 mm, alors que les nœuds de référence au sol sont à Y = ±270 mm ;
2. les quatre marqueurs cylindriques sont entièrement enfermés dans l'enveloppe de la traverse de base ; ce ne sont pas des trous ;
3. certains profils candidats de traverse dépassent l'enveloppe visuelle CAO de 80×60 mm ;
4. certains profils candidats de montants dépassent l'enveloppe visuelle de 60×60 mm ;
5. certains profils candidats de base dépassent l'enveloppe visuelle de 50×50 mm.

Les profils sont des hypothèses de balayage, pas des sections retenues. La CAO et le modèle de calcul devront être harmonisés après sélection d'une section réelle.

## 5. Paramètres toujours non dimensionnés

Aucun des champs suivants n'est renseigné :

- épaisseur, dimensions et rigidité des platines ;
- goussets, raidisseurs et diaphragmes ;
- type, gorge, longueur et procédé des soudures ;
- diamètre, classe, nombre, entraxe et distances aux bords des boulons ;
- diamètre, classe, implantation et profondeur des ancrages ;
- béton, épaisseur de dalle, scellement et coulis ;
- capacité de contact, glissement, prying, arrachement et rupture locale.

Les demandes d'efforts alimentent la future étude de ces éléments, mais ne donnent aucune capacité de liaison.

## 6. Fichiers et reproduction

- Générateur : simulation/experiments/mechanical-design/build_tr24x5_bench_joint_interface_register_v2.py
- Registre JSON : simulation/results/tr24x5_bench_joint_interfaces_v2/tr24x5_bench_joint_interface_register_v2.json
- Demandes et torseurs : simulation/results/tr24x5_bench_joint_interfaces_v2/joint_demand_envelope_v2.csv
- Points géométriques ouverts : simulation/results/tr24x5_bench_joint_interfaces_v2/cad_fem_interface_gap_audit_v2.csv
- Tests : tests/test_tr24x5_bench_joint_interfaces_v2.py
- Atlas schématique des déports : cad/assemblies/test-benches/tr24x5_bench_rigid_offset_atlas_v2/ (vue de face, BLEND et GLB).

Reproduction :

    python3 simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v2.py
    python3 simulation/experiments/mechanical-design/build_tr24x5_bench_joint_interface_register_v2.py
    pytest -q tests/test_tr24x5_bench_space_frame_v2.py tests/test_tr24x5_bench_joint_interfaces_v2.py

**Décision :** les interfaces et les actions de calcul sont mieux localisées, mais aucune capacité de liaison ou de fondation n'a été démontrée. Ne pas fabriquer ni mettre en charge le banc.
