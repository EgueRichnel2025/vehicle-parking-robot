<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — registre des interfaces de liaison et des efforts de calcul

**Date :** 22 décembre 2026  
**Statut :** INTERFACE_GEOMETRY_AND_DEMAND_REGISTER_NO_CONNECTION_SIZING  
**Objectif :** localiser les huit interfaces structurales du banc, expliciter les écarts entre la maquette CAO et les lignes du modèle spatial, puis extraire les actions d'extrémité nécessaires à la conception ultérieure des assemblages.

> Ce document n'est pas un plan de fabrication ni une note de calcul de soudure, boulonnage ou ancrage. Les dimensions d'intersection proviennent des enveloppes visuelles de la maquette ; elles ne sont pas des dimensions de pièces fabriquées. Aucun matériau, aucune plaque, aucune soudure, aucun boulon et aucun ancrage n'est dimensionné ou sélectionné. Ne pas fabriquer ni mettre en charge le banc à partir de ces fichiers.

## 1. Huit interfaces suivies

Le registre distingue :

- deux jonctions supérieures traverse–montant ;
- deux jonctions inférieures montant–traverse de base ;
- quatre interfaces grille de base–pieds/sol.

Les coordonnées FEM sont celles des nœuds du portique spatial. Les coordonnées CAO désignent les enveloppes visuelles existantes dans le générateur de maquette. Les volumes de recouvrement décrivent des intersections de boîtes englobantes : ce sont des zones d'interférence de la maquette conceptuelle, pas des jeux de soudage, des surfaces d'appui validées ou une géométrie de préparation de joint.

## 2. Écarts CAO–FEM détectés

Sept écarts sont enregistrés dans cad_fem_interface_gap_audit_v1.csv :

| Écart | CAO / interface physique | Modèle spatial | Différence |
|---|---:|---:|---:|
| Pied de montant sur traverse de base | plan de contact Z = 60 mm | nœud Z = 35 mm | +25 mm |
| Appui de pied au sol | dessous de plaque Z = 5 mm | nœud d'appui Z = 35 mm | −30 mm |
| Marqueurs d'ancrage | Y = ±275 mm | appuis FEM Y = ±270 mm | ±5 mm |
| Extrémité haute des montants | Z = 1 140 mm | nœud haut Z = 1 100 mm | +40 mm |
| Dépassement de traverse haute | extrémités X = ±500 mm | nœuds aux axes X = ±470 mm | 30 mm par côté |
| Dépassements de l'embase | base X ±500 mm ; base Y ±295 mm | lignes FEM X ±470 mm ; Y ±270 mm | 30 mm / 25 mm |
| Marqueurs d'ancrage dans la traverse | repères Ø20 × 5 mm à Y = ±275 mm | entièrement dans l'enveloppe de la traverse 50 × 590 × 50 mm | repères occlus, pas des trous |

Ces écarts ne doivent pas être masqués par une liaison parfaite. Avant une FEA locale, il faudra soit introduire explicitement des offsets rigides avec les bonnes longueurs, soit harmoniser les géométries CAO et FEM autour des plans de contact réels.

Le décalage de 30 mm entre le nœud de support FEM et le plan inférieur de la plaque est particulièrement important : une réaction appliquée sur la ligne de centreline n'est pas équivalente à un effort transmis par une plaque et un groupe d'ancrages au plan du sol.

Les quatre petits cylindres appelés marqueurs d'ancrage dans la maquette sont entièrement contenus dans le volume du membre transversal de base. Ils ne sont pas des trous et leur position ne décrit donc pas un motif de boulons ou d'ancrages réalisable. Il faudra définir un nouveau motif en fonction de la plaque de pied, de la géométrie du membre, des distances aux bords et du support béton ; ne pas percer aux coordonnées actuelles.

## 3. Enveloppes géométriques d'intersection

Les enveloppes actuelles conduisent à ces intersections indicatives :

| Zone | Recouvrement de boîtes CAO | Interprétation limitée |
|---|---:|---|
| Traverse haute / montant | 60 × 60 × 80 mm | volumes qui se croisent dans la maquette |
| Montant / traverse de base | empreinte 50 × 60 mm, plan Z = 60 mm | contact géométrique d'enveloppes, détail de liaison absent |
| Longeron / traverse de base | 50 × 50 × 50 mm | recouvrement visuel des deux volumes |
| Plaque de pied / traverse de base | 50 × 590 × 15 mm | interpénétration de proxies, pas un détail soudé ou boulonné |

Ces intersections servent à placer les interfaces et à repérer les incompatibilités. Elles ne définissent pas l'épaisseur d'une plaque, un cordon, un chanfrein, une tolérance ou une pénétration de soudure.

## 4. Enveloppes d'actions aux assemblages

Le solveur spatial conserve maintenant les vecteurs d'action à chaque extrémité d'élément, exprimés dans les axes globaux : forces en N et moments en N·m.

Le balayage des demandes couvre **1 458 cas** :

- 3 sections candidates de traverse ;
- 3 sections candidates de montants ;
- 3 sections candidates de base ;
- pieds articulés et encastrés ;
- excentricité longitudinale X = −120, 0, +120 mm ;
- sensibilité transversale Y = −50, 0, +50 mm ;
- multiplicateurs de charge 1,0, 1,5 et 2,0.

Les multiplicateurs restent des sensibilités numériques, non des facteurs réglementaires ou de sécurité. La sensibilité Y à ±50 mm reste illustrative : elle est appliquée comme couple nodal équivalent, sans représenter le support réel du vérin.

### Enveloppes indicatives des nœuds internes

Dans le balayage des sections et charges :

| Interface | Force résultante maximale sur une extrémité d'élément | Moment résultant maximal |
|---|---:|---:|
| Jonction haute gauche | 9,28 kN | 1,574 kN·m |
| Jonction haute droite | 9,28 kN | 1,574 kN·m |
| Jonction basse gauche | 9,28 kN | 1,393 kN·m |
| Jonction basse droite | 9,28 kN | 1,393 kN·m |

Ces maxima sont des enveloppes d'actions d'extrémité pour dimensionner ultérieurement un chemin de charge d'assemblage. Ils ne sont pas les efforts dans une soudure ou un boulon : il faut d'abord choisir une topologie de joint, définir la géométrie réelle et redistribuer les efforts dans ses composants.

### Enveloppes indicatives aux quatre appuis

Les réactions extrêmes du modèle de support idéal sont :

| Point | Force résultante maximale | Moment résultant maximal |
|---|---:|---:|
| Pied avant gauche | 5,67 kN | 0,723 kN·m |
| Pied avant droit | 5,67 kN | 0,723 kN·m |
| Pied arrière droit | 5,67 kN | 0,723 kN·m |
| Pied arrière gauche | 5,67 kN | 0,723 kN·m |

Le moment d'appui dépend fortement de l'idéalisation encastrée/articulée. Ces valeurs sont les réactions aux nœuds du modèle spatial ; elles ne déterminent pas directement la traction d'une tige d'ancrage ni les pressions sous la platine. La position exacte du plan d'appui, les contacts, le groupe d'ancrages et le support béton doivent être modélisés.

Les vecteurs de demande complets, les cas critiques et les rôles d'éléments connectés se trouvent dans joint_demand_envelope_v1.csv.

## 5. Cohérence des actions nodales

Les actions d'extrémité exportées ont été contrôlées :

- la somme des actions des éléments à chaque nœud interne traverse–montant est nulle à la précision numérique ;
- la somme des actions des trois éléments connectés à chaque nœud montant–base est également nulle ;
- aux quatre appuis, la somme des actions d'extrémité des membres correspond à la réaction calculée par le solveur.

Ce contrôle vérifie le transfert des actions du modèle poutre. Il ne vérifie pas la capacité d'une liaison réelle.

## 6. Paramètres qui restent à concevoir

Pour toutes les interfaces, les champs de conception restent volontairement non renseignés :

- épaisseurs et dimensions de plaques ;
- goussets, raidisseurs, diaphragmes et renforts locaux ;
- type, gorge, longueur et qualité d'exécution des soudures ;
- diamètre, grade, nombre, entraxe et distances aux bords des boulons ;
- diamètre, nuance, implantation et profondeur d'ancrage ;
- matériau certifié, béton, épaisseur de dalle, scellement et coulis ;
- rigidité réelle de connexion, glissement et pression de contact.

Il faut d'abord décider et justifier une topologie d'assemblage compatible avec l'accès de fabrication, l'inspection, les tolérances et le montage. Les demandes d'effort ci-dessus pourront alors alimenter des calculs spécifiques de plaques, soudures, boulons, ancrages et béton.

## 7. Fichiers générés

- Générateur : simulation/experiments/mechanical-design/build_tr24x5_bench_joint_interface_register_v1.py
- Registre JSON : simulation/results/tr24x5_bench_joint_interfaces_v1/tr24x5_bench_joint_interface_register_v1.json
- Actions d'extrémité : simulation/results/tr24x5_bench_joint_interfaces_v1/joint_demand_envelope_v1.csv
- Audit des écarts : simulation/results/tr24x5_bench_joint_interfaces_v1/cad_fem_interface_gap_audit_v1.csv
- Tests : tests/test_tr24x5_bench_joint_interfaces_v1.py
- Atlas Blender : cad/assemblies/test-benches/tr24x5_bench_joint_interface_atlas_v1/ (scène BLEND, GLB, vue de face et vue en plan du pied)

Reproduction :

    python3 simulation/experiments/mechanical-design/build_tr24x5_bench_joint_interface_register_v1.py
    pytest -q tests/test_tr24x5_bench_joint_interfaces_v1.py

**Décision :** registre des interfaces et demandes d'effort uniquement. Aucune connexion n'est dimensionnée, aucune section n'est approuvée et le banc n'est pas libéré pour fabrication ou mise en charge.
