<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Clôture d’étude — retenue télescopique V7/V8

**Date de clôture de cette étape :** 14 décembre 2026
**Périmètre :** architecture de retenue I1, attache au RHS, validation géométrique locale et premier dépistage FEM 3D.
**Décision :** l’étude conceptuelle V8 est documentée et les contrôles numériques disponibles ont été exécutés. La V8 reste un concept de recherche non qualifié et non libéré pour fabrication.

## 1. Résultat de conception

La V7 a révélé une faiblesse de définition de l’attache : la joue de 22 × 24 mm ne recouvrait la face latérale plane du RHS que sur 7 mm de hauteur. Le périmètre de soudure complet supposé dans un ancien screen n’était donc pas justifié par la surface plane effectivement représentée.

La V8 est une variante CAO indépendante : une selle en U de 12 mm qui coiffe le toit du RHS et descend sur ses deux flancs. Elle augmente le recouvrement latéral à 26 mm par côté. La V7 reste une archive intacte ; la V8 est la candidate géométrique à approfondir, pas une conception finale validée.

### Paramètres V8 documentés

| Paramètre | Valeur du concept |
|---|---:|
| Profil RHS représenté | 100 × 76 × 88 mm, paroi nominale 4,5 mm |
| Selle en U | 22 × 100 × 38 mm hors détails de fabrication |
| Épaisseur nominale de selle | 12 mm |
| Recouvrement latéral | 26 mm par côté |
| Couverture nominale du toit | 22 × 76 mm |
| Surface nominale flancs + toit | 2 816 mm² |
| Masse géométrique estimée | 0,31294 kg à 7 850 kg/m³ |

La masse et les surfaces sont des propriétés du modèle conceptuel, pas des caractéristiques d’une pièce de fabrication définie.

## 2. Validations réalisées

- Validation Blender locale : 9 paires contrôlées, 246 candidats BVH, aucune pénétration détectée dans le périmètre échantillonné ; deux enveloppes d’accès outil conservées sans obstruction.
- Screen comparatif de liaison : l’indicateur latéral simplifié V8 ressort à 49,8 MPa contre 97,0 MPa pour le patch V7 au scénario historique haut. C’est un indicateur comparatif sous une gorge hypothétique de 2 mm, sans admissible ni verdict de conformité.
- Premier modèle FEM 3D : éléments solides hexaédriques à 8 nœuds, deux maillages, résolution SciPy par gradient conjugué préconditionné. Le maillage fin compte 44 040 éléments, 57 000 nœuds et 171 000 degrés de liberté.
- Maillage fin, cas haut historique de 2,1755 kN repris par un seul côté : pic von Mises de 152,14 MPa dans la selle, 76,44 MPa dans le RHS et déplacement maximal de 0,011367 mm. Au partage idéal 50/50 : pics de 76,02 MPa dans la selle et 34,92 MPa dans le RHS.
- Comparaison des deux maillages : variation maximale du déplacement de 1,07 %, mais variation jusqu’à 14,53 % des percentiles locaux et 14,37 % des pics. La convergence locale des contraintes n’est donc pas atteinte.
- Batterie de tests du dépôt : **13 tests passés**. `git diff --check` ne signale aucune erreur d’espacement dans les changements suivis.

## 3. Limites déterminantes — aucun verdict de résistance

Le modèle FEM lie parfaitement la selle et le RHS par des nœuds partagés. Cette liaison idéalisée est plus rigide qu’un assemblage réel et ne représente pas un cordon de soudure. La traction M5 est remplacée par un patch uniforme de 4 × 4 mm ; filets, vis, précharge, contact, matage et glissement ne sont pas résolus.

Le matériau S355 est un comparateur proxy, non une nuance certifiée pour les pièces. Le RHS réel, ses rayons de coin, sa couture, son épaisseur tolérancée et sa nuance restent à relever. L’effort haut de 2,1755 kN est une ancienne sensibilité d’actionnement, pas une poussée nominale ou de blocage mesurée. L’encastrement proximal est une condition limite idéalisée et non la fixation réelle au châssis.

Le modèle ne démontre pas la résistance d’une soudure, la tenue du RHS mince, la fatigue, le voilement/crippling, la stabilité, ni la sécurité du robot complet. Il n’a pas été vérifié contre un solveur indépendant ou un essai physique. La valeur de 152,14 MPa ne constitue pas un « passage » sous le comparateur simplifié de 177,5 MPa.

## 4. Conditions obligatoires avant toute libération

1. Mesurer et documenter les efforts maximaux de l’actionneur, notamment poussée de blocage, butée et transitoires ; recalculer l’enveloppe de charge du système.
2. Identifier le RHS réel avec certificat matière, épaisseur mesurée, rayons, couture et tolérances ; confirmer le matériau de la selle et des fixations.
3. Choisir le procédé de fabrication de la selle et définir complètement l’assemblage : préparation, géométrie/longueur des cordons ou fixation mécanique, métal d’apport, accès, inspection et qualification WPS/PQR si soudé.
4. Refaire le modèle local avec une représentation réaliste du joint, des trous/vis et des contacts ; raffiner les zones de concentration et obtenir la convergence locale.
5. Vérifier séparément plastification, flexion locale de paroi, voilement/crippling, fatigue et déformations ; confronter le calcul à un deuxième solveur ou à un essai instrumenté.
6. Revalider les dégagements de la selle V8 dans l’assemblage robot/véhicule complet, puis préparer un plan d’essais progressifs avec dispositifs de retenue et procédure de sécurité.

**Interdiction de passer directement de cette étude numérique à la fabrication, au déplacement télescopique sous charge véhicule ou au levage d’un véhicule.** Une revue d’ingénierie et des validations indépendantes restent indispensables.

## 5. Livrables de référence

| Objet | Fichier |
|---|---|
| Concept V8 | `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v8_rhs_wraparound_saddle_concept.blend` |
| Archive V7 | `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v7_structural_keeper_concept.blend` |
| Constructeur / validateur V8 | `simulation/experiments/mechanical-design/build_front_arm_v8_rhs_wraparound_saddle_concept.py` · `validate_front_arm_v8_rhs_wraparound_saddle_concept.py` |
| Rapport CAO / validation | `cad/reports/robot/front_arm_v8_rhs_wraparound_saddle_concept.json` · `_validation.json` |
| Screen simplifié d’attache | `simulation/experiments/mechanical-design/front_arm_v8_rhs_saddle_load_screen_v1.py` et `simulation/results/front_arm_v8_rhs_saddle_load_screen_v1.*` |
| Solveur FEM / convergence | `simulation/experiments/mechanical-design/front_arm_v8_rhs_shell_fea_screen_v1.py` · `front_arm_v8_rhs_shell_fea_mesh_convergence_v1.py` |
| Résultats FEM | `simulation/results/front_arm_v8_rhs_shell_fea_screen_v1_mesh1p75.json` · `front_arm_v8_rhs_shell_fea_mesh_convergence_v1.json` et fichiers CSV associés |
| Notes détaillées | `docs/mechanical/front-arm-v8-rhs-wraparound-saddle-concept.md` · `docs/mechanical/front-arm-v8-rhs-shell-fea-screen-v1.md` |
| Historique d’ingénierie | `logs/engineering-log.md` |

## 6. Intégrité des scènes et état Git

Les empreintes SHA-256 vérifiées à la clôture sont :

- V7 : `d0c5ac27f05767d2f99df888893e04394558d1182ee342ad8080817c7a7bd0a2`
- V8 : `8736548a89440ff4219f0ea1f3c999b57606b1d33c34808f42b0ec6aaa39f50f`

Les deux scènes n’ont pas été modifiées pendant l’audit final et leurs empreintes SHA-256 restent les références de contrôle. Les rapports et rendus existants sont conservés. Cette note décrit la clôture initiale, publiée sur `main` dans le commit `afc0ee1`. L’extension de convergence décrite à la section 7 est enregistrée dans des commits atomiques séparés ; son état de publication est suivi dans le journal d’ingénierie.


## 7. Extension de convergence FEM — quatre maillages

Après la clôture initiale, le modèle élastique parfait a été recalculé sur deux maillages supplémentaires, 1,50 mm et 1,40 mm, en plus des niveaux 2,25 mm et 1,75 mm. Le maillage 1,40 mm comprend quatre éléments au travers de la paroi RHS nominale de4,5mm. Les deux résolutions de ce maillage convergent avec résidus CG inférieurs à1×10⁻⁸ après extension du budget maximal d'itérations à12 000 (4 555 et3 325 itérations réellement utilisées).

Le rapport multi-niveaux conclut : **déplacement global stable, contraintes locales non convergées**. Sur les deux derniers raffinements, le déplacement varie au maximum de0,90 %, mais les métriques locales P95/P99/pics changent encore jusqu'à27,71 %. Au cas historique haut asymétrique2,1755kN, le maillage1,40mm donne un pic de170,31MPa dans la selle et92,86MPa dans le RHS. Ces valeurs restent des résultats d'un modèle parfaitement lié, sans cordon, sans filetage/contact M5 et avec un effort actionneur non certifié. Elles ne constituent aucun pass structurel.

Le détail des quatre maillages, des comparaisons successives, des contrôles numériques et des limites physiques est dans [l'extension de convergence FEM V2](front-arm-v8-mesh-convergence-update-v2.md). Le script, les rapports JSON/CSV et les tests associés sont répertoriés dans cette note et dans `logs/engineering-log.md`.

La décision ne change pas : la V8 reste non qualifiée pour fabrication ; aucun déplacement télescopique sous charge véhicule et aucun levage ne sont autorisés.


## 8. Raffinement ciblé des parois RHS

Un cinquième modèle conserve le pas global maximal à1,40mm et réduit le pas des quatre intervalles de paroi RHS à0,90mm. Il atteint cinq éléments au travers de l'épaisseur nominale4,5mm, avec104 956 éléments,125 091 nœuds et375 273 DDL. Les deux solutions CG convergent avec des résidus proches de1×10⁻⁸. Dans le cas haut asymétrique, le déplacement maximal est0,011522mm ; les pics sont170,31MPa dans la selle et95,98MPa dans le RHS.

Par rapport au maillage uniforme1,40mm, le raffinement ciblé change les métriques P95/P99/pic locaux d'au plus3,36 %. Le rapport global V3 demeure cependant `GLOBAL_DISPLACEMENT_STABLE_LOCAL_STRESS_NOT_CONVERGED`, car le raffinement uniforme précédent (1,50→1,40mm) montrait encore jusqu'à27,71 % de variation locale. La note [Raffinement ciblé de l'épaisseur de paroi RHS](front-arm-v8-rhs-wall-refinement-v3.md) détaille ce résultat et ses limites.

La décision reste inchangée : pas de qualification, pas de libération fabrication, pas de déplacement télescopique sous charge véhicule et pas de levage.

## 9. Extension de fabrication et FEA avec cordons explicites — 15 décembre 2026

La variante de fabrication documentée utilise une selle monobloc usinée à partir d'un brut nominal100×38×22mm et deux groupes de cordons en C, un par flanc. Chaque côté comprend un talon de22mm et deux retours de21,5mm, soit65mm par côté et130mm au total. Six solides triangulaires CAO sont contrôlés ; la patte égale de3mm et la gorge géométrique2,121mm restent des paramètres de sensibilité, pas des prescriptions.

Le FEA explicite a remplacé la liaison parfaite par les volumes des six cordons, avec nœuds non liés aux zones de contact non soudées et liaison des seuls cordons aux pièces parentes. Maillage :1,4mm global,0,9mm RHS,1,0mm cordon ;116 580 éléments,140 602 nœuds,421 806 DDL et585mm³ de volume effectif de cordon. Les deux cas CG convergent (résidus9,864e-9 et9,963e-9 ; équilibre des forces1,528e-6% et2,461e-7%). L'hypoténuse triangulaire utilise des cellules coupées pondérées par fraction exacte sous hypothèse de déformation uniforme ; il ne s'agit pas d'un maillage tétraédrique conforme.

Par rapport au modèle apparié à liaison parfaite, le déplacement maximal augmente de31,69% dans le cas unilatéral et36,62% dans le cas symétrique. Le pic von Mises du métal de cordon atteint157,59MPa au voisinage du retour avant, mais aucun admissible de soudure ni taux d'utilisation n'est défini. Ce pic est un indicateur local préliminaire, sans convergence de pied/terminaison. Le métal d'apport/HAZ, les contraintes résiduelles, défauts, qualité de fusion, accès, contact et géométrie réelle ne sont pas certifiés.

Les livrables, hypothèses, tableaux P95/P99/pics et comparaisons détaillées figurent dans [l'étude de la selle usinée et des cordons en C](front-arm-v8-machined-saddle-c-weld-study-v1.md). La décision ne change pas : pas de libération fabrication, pas de mouvement télescopique sous charge véhicule et pas de levage. Les étapes obligatoires restent l'identification du RHS réel, la qualification de la procédure de soudage, l'effort réel d'actionneur, le raffinement local et la validation indépendante/physique.

## 10. Sensibilité de maillage du joint explicite — 15 décembre 2026

Trois niveaux de taille locale de cordon1,00/0,75/0,50mm ont été résolus avec pas global1,40mm et paroi RHS0,90mm. Les déplacements globaux sont stables à moins de0,51% entre les deux niveaux les plus fins. Les pics de cordon et de selle ne convergent toutefois pas : entre0,75 et0,50mm, le pic du cordon évolue encore de36,4% et celui de la selle de21,8% au maximum. La géométrie présente des terminaisons et angles idéalisés ; les rayons de pied et le profil réel de fabrication sont inconnus. Un niveau encore plus fin est donc suspendu jusqu'à définition des rayons/terminaisons réels et reconstruction d'un maillage local conforme.

Le rapport complet [sensibilité de maillage locale du joint à cordons explicites](front-arm-v8-explicit-weld-local-mesh-convergence-v1.md) consigne les tailles, éléments, résidus, équilibres, valeurs P95/P99/max et limites de la méthode cut-cell. La V8 reste non qualifiée et non libérée pour fabrication ; aucun déplacement télescopique sous charge véhicule ni levage ne sont autorisés.

