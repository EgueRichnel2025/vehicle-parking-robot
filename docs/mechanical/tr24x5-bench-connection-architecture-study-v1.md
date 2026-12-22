<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — étude des architectures de jonction et préparation FEA locale

**Date :** 22 décembre 2026  
**Statut :** `TOPOLOGY_ALTERNATIVES_ONLY_UNSELECTED_NOT_FOR_FABRICATION`  
**Décision :** `DO_NOT_SELECT_OR_FABRICATE_FROM_THIS_ATLAS`

## 1. Objectif

L'atlas de l'étape précédente localisait les interfaces mais ne montrait pas les familles possibles de transfert d'efforts. Cette étude présente neuf options de topologie, trois par famille : jonction haute du portique, jonction du montant sur la traverse de base et pied au sol.

Chaque option est un schéma de surfaces et de lignes sans épaisseur. Aucune ne constitue une pièce réelle, une géométrie de fabrication ou un assemblage retenu. Les lettres A/B/C servent uniquement à référencer les alternatives.

## 2. Alternatives

| Interface | Option A | Option B | Option C |
|---|---|---|---|
| Traverse haute ↔ montant | Plaques latérales externes | Goussets externes jumelés | Diaphragmes internes |
| Montant ↔ base | Goussets de pied jumelés | Siège / selle de support | Diaphragmes internes dans la traverse |
| Pied ↔ dalle | Ailes extérieures de fixation | Platine périphérique agrandie | Clé de cisaillement sous platine |

Le manifeste JSON décrit pour chaque option le principe, les avantages potentiels et les risques à contrôler. Il reprend aussi les enveloppes de demande issues du registre de jonctions V2 : environ 9,23 kN / 1,464 kN·m au raccord haut, 13,84 kN / 0,927 kN·m au raccord bas, et 13,85 kN / 0,645 kN·m aux appuis. Les maxima de force et de moment peuvent provenir de cas distincts ; ces valeurs ne sont pas des efforts de dimensionnement de connecteur. Aucune notation comparative ni recommandation finale n'est produite : les profils réels, le procédé disponible, l'accessibilité de soudage/boulonnage, les conditions d'environnement, les contraintes de maintenance, le plancher et le budget ne sont pas encore documentés.

## 3. Principaux critères de choix à documenter

- Continuité du chemin des efforts et excentricités introduites par la géométrie de liaison.
- Résistance locale des parois minces des RHS/SHS, écrasement, crippling, voilement et déformation des faces.
- Flexion/prying des plaques, stabilité des goussets et détails de terminaison.
- Accessibilité de montage, soudage, serrage, inspection et protection anticorrosion.
- Démontabilité et remplaçabilité, besoin de réglage et tolérances.
- Transmission des efforts au plancher, ancrages, distances aux bords, épaisseur et ferraillage de la dalle.
- Coût, approvisionnement des profils et capacités réelles de l'atelier.

## 4. Pourquoi la FEA locale n'est pas lancée

Le modèle spatial actuel est un modèle poutres 3D avec bras rigides. Il ne représente ni la souplesse des platines, ni les contacts, ni les boulons/soudures, ni le béton. Le projet ne contient pas encore la géométrie finale, les épaisseurs, les nuances, les détails de fixation et les propriétés du support nécessaires à une analyse locale interprétable.

L'environnement vérifié dispose de NumPy, SciPy et VTK, mais Gmsh et meshio ne sont pas installés. Aucun outil de maillage coques/solides n'a été ajouté à cette étape. Installer un solveur maintenant ne résoudrait pas l'absence des données physiques.

## 5. Précontrôle bloquant des entrées FEA

Un modèle de fiche d'entrée a été créé :

`simulation/inputs/mechanical-design/tr24x5_connection_definition_template_v1.json`

Il couvre 69 champs fixes et des exigences conditionnelles liées à la topologie et au procédé de liaison : matériaux, profilés et parois, topologie/détails des deux jonctions, platine/ancrages/dalle, torseurs de charge aux interfaces physiques, formulation du contact, type d'éléments/maillage et fabrication/qualité. Le contrôle ne réclame pas de détails de boulonnage pour une liaison uniquement soudée, ni de détails de soudure pour une liaison uniquement boulonnée ; une liaison mixte exige les deux.

Le script :

`simulation/experiments/mechanical-design/audit_tr24x5_connection_local_fea_readiness_v1.py`

Le rapport courant :

`simulation/results/tr24x5_connection_local_fea_readiness_v1/tr24x5_connection_local_fea_readiness_v1.json`

Résultat au 22 décembre 2026 après l'export des torseurs cohérents : **69 champs fixes plus des choix et détails conditionnels ; 70 informations requises restent manquantes ; `BLOCKED_MISSING_ENGINEERING_INPUTS`**. Les sources, les vecteurs de forces, les vecteurs de moments et la convention globale sont désormais référencés dans la fiche. Les combinaisons réglementaires de charges restent volontairement non renseignées : les multiplicateurs 1,0 / 1,5 / 2,0 sont uniquement des sensibilités du modèle. L'exécution d'un solveur est interdite. Lorsque les champs seront renseignés, le statut obtenu ne sera que `READY_FOR_INDEPENDENT_MODEL_REVIEW` : une revue de formulation et des conditions aux limites restera obligatoire avant tout calcul.

Reproduction :

```bash
blender -b -t 2 --python cad/robot/builders/build_tr24x5_connection_architecture_study_v1.py
python3 simulation/experiments/mechanical-design/audit_tr24x5_connection_local_fea_readiness_v1.py
pytest -q tests/test_tr24x5_connection_architecture_and_fea_readiness_v1.py
```

## 6. Fichiers

- Générateur : `cad/robot/builders/build_tr24x5_connection_architecture_study_v1.py`
- Assemblage : `cad/assemblies/test-benches/tr24x5_connection_architecture_study_v1/`
- Fiche d'entrées : `simulation/inputs/mechanical-design/tr24x5_connection_definition_template_v1.json`
- Précontrôle : `simulation/experiments/mechanical-design/audit_tr24x5_connection_local_fea_readiness_v1.py`
- Rapport de précontrôle : `simulation/results/tr24x5_connection_local_fea_readiness_v1/tr24x5_connection_local_fea_readiness_v1.json`
- Tests : `tests/test_tr24x5_connection_architecture_and_fea_readiness_v1.py`

**Rappel :** cette étude ne valide pas un assemblage, une section, une fixation, un ancrage, un dimensionnement, un niveau de sécurité ou une mise en charge. Ne pas fabriquer à partir de ces schémas.

## 7. Comparaison des procédés de liaison

L'atlas géométrique de neuf topologies est maintenant complété par une comparaison qualitative des routes soudée, boulonnée et mixte dans le dossier tr24x5-connection-process-decision-matrix-v1.md. Le générateur et le résultat structuré sont respectivement le script build_tr24x5_connection_process_decision_matrix_v1.py et le rapport tr24x5_connection_process_decision_matrix_v1.json.

La matrice ne sélectionne aucune option. Elle clarifie notamment que l'ancrage à une dalle en béton doit être traité séparément de la liaison acier–platine : une soudure seule ne fixe pas un banc à une dalle existante. Les champs de topologie et de procédé dans la fiche d'entrée restent nuls.
