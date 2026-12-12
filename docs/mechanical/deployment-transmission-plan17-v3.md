<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Plan 17 — transmission de déploiement V3 (vis TR24×5-like)

Date : 10 décembre 2026

## 1. Décision de conception provisoire

La V3 conserve l'encombrement et le chemin de transmission de la CAO V2, mais remplace l'avance de vis de 10 mm/tr par une avance de 5 mm/tr de type TR24×5. La réduction totale reste à 20:1 (planétaire conceptuel 10:1 et courroie synchrone 20T/40T, rapport 2:1). Le temps de déploiement passe de 5 s à 10 s.

Ce compromis conserve la vitesse moteur moyenne du concept V2 tout en réduisant le risque de retour en charge de la vis selon le coefficient de frottement retenu. L'auto-freinage calculé ne remplace pas le frein moteur ni les verrous mécaniques.

## 2. Architecture et dimensions conservées

- Moteur brushless, axe X.
- Réducteur planétaire : 10:1 (concept).
- Courroie synchrone 5M : 20 dents vers 40 dents, 88 dents, largeur 20 mm, longueur primitive 440 mm.
- Entraxe des poulies estimé : 144,121 mm.
- Plan de courroie et poulies à X=300 mm, hors extrémité des rails à X=280 mm.
- Deux tiges de guidage Ø16 × 300 mm aux centres Y=135 et 185 mm, Z=145 mm.
- Vis double écrou à filets opposés : avance nominale de test 5 mm/tr.
- Course de chaque écrou : 53,546 mm.
- Deux biellettes : 138,578 mm.
- Rotation demandée de chaque bras : 90°.
- Durée de mouvement : 10 s, profil quintique.

## 3. Résultat de l'audit CAO

Le générateur V3 repasse les 20 contrôles de rapports, encombrement et jeux hérités de V2. Les jeux de référence restent :
- courroie / extrémité du rail en X : 10 mm ;
- cartouche de palier Ø47 / coin supérieur du rail : 2,749 mm ;
- chariot / palier radial : 25 mm ;
- tiges de guidage / enveloppe haute de la courroie : 15,170 mm ;
- jeu entre faces des écrous repliés : 28,908 mm.

Les cartouches de palier Ø47 mm sont les paliers de la vis de déploiement, pas les roulements des pivots des bras. Aucun roulement de pivot réel n'est encore choisi.

## 4. Preuve dynamique de chaîne complète

Le modèle V3 entraîne le rotor moteur, puis applique par égalités idéales :
- sortie planétaire = rotor / 10 ;
- vis = sortie de courroie / 2 ;
- translation de chaque écrou selon l'avance de 5 mm/tr, en directions opposées.

Résultats :
- 10,7092 tours de vis pour 53,546 mm de déplacement par écrou ;
- 214,1841 tours moteur ;
- rapport total idéal 20:1 ;
- angles finaux des bras : -89,886° et +89,886° ;
- erreur maximale de rapport planétaire : 0,007279 rad ;
- erreur maximale de rapport courroie : 0,0000166 rad ;
- erreur maximale du pas vis/écrous : 0,04066 mm ;
- erreur maximale de fermeture des biellettes : 0,0000745 mm ;
- écart angulaire maximal des bras : inférieur à 1e-12 degré ;
- jeu final entre faces des écrous : 28,912 mm.

Les 10 contrôles dynamiques passent. La relecture vidéo passe aussi : 349 images, 30 images/s, 1280×720, 11,633 s. Total : 11/11.

Le couple servo affiché par le contrôleur de position MuJoCo (28,30 N·m) reste un effort d'asservissement idéal. Il n'est pas utilisé pour choisir le moteur.

## 5. Dimensionnement analytique indépendant

Le calcul préliminaire est consigné dans double-nut-deployment-drive-sizing-v1.md et double_nut_deployment_drive_sizing_v1.json.

Cas le plus défavorable de la sensibilité à vide : frottement au pivot supposé 0,50 N·m par bras, avec facteur de sécurité 2 :
- force de conception par écrou : 1,074 kN ;
- couple de conception à la vis (deux écrous) : 5,235 N·m ;
- couple de conception moteur : 0,344 N·m ;
- couple RMS moteur sur le mouvement : 0,108 N·m ;
- vitesse moyenne moteur : 1 285 tr/min ;
- vitesse maximale de trajectoire : 3 069 tr/min ;
- puissance mécanique maximale issue du profil : 2,49 W.

Enveloppe de recherche provisoire du moteur : servo brushless avec frein à manque de courant, puissance nominale de l'ordre de 150 W, vitesse nominale au moins 4 000 tr/min, couple nominal au moins 0,35 N·m et couple de pointe au moins 1,0 N·m. Ce n'est pas une référence commerciale retenue. Le profil couple-vitesse, le cycle thermique, le frein, l'inertie rotor et les rendements réels restent à vérifier avec des données fournisseur.

## 6. Chemin de charge et sécurité

La charge verticale de calcul sur le bras dimensionnant vaut 4,238 kN et le moment à sa racine 2,831 kN·m (avant facteur additionnel de pivot 1,30). L'objectif d'étude au pivot est donc 5,51 kN et 3,68 kN·m.

Le mécanisme de déploiement doit être actionné bras non chargés. Une fois déployé, un verrou mécanique positif et des butées doivent transmettre la charge du véhicule. La vis double écrou, les biellettes et le moteur ne doivent pas servir de support principal au véhicule.

Le pivot est maintenant un point bloquant de conception : selon un modèle à deux paliers radiaux espacés de 100 mm, le couple de 3,68 kN·m conduirait à environ 36,8 kN de réaction radiale par palier avec le facteur additionnel. La CAO actuelle ne définit pas encore un roulement de pivot, son écartement, son axe, son logement ni la fixation au longeron. Il faudra concevoir un support à moment résistant ou un roulement de type moment/croisé avec rating vérifié.

Interverrouillages requis :
1. interdiction de déployer/rétracter en présence de charge verticale sur les bras ;
2. interdiction de lever tant que position déployée et verrouillage de chaque bras ne sont pas confirmés ;
3. interdiction de rétracter tant que le véhicule ne repose pas sur les pneus et que les contacts rouleaux-pneus ne sont pas relâchés ;
4. frein moteur à manque de courant en sécurité secondaire, en plus des verrous mécaniques.

## 7. Livrables

CAO :
- cad/robot/builders/build_double_nut_deployment_transmission_v3.py
- cad/exports/robot/mechanisms/double-nut/double_nut_deployment_transmission_v3.gltf
- cad/reports/robot/double_nut_deployment_transmission_v3_report.json
- assets/renders/double_nut_deployment_transmission_v3_board.png
- assets/renders/double_nut_deployment_transmission_v3.png
- assets/renders/double_nut_deployment_transmission_v3_top.png
- assets/renders/double_nut_deployment_transmission_v3_drive_detail.png

Simulation :
- simulation/experiments/integration/simulate_double_nut_transmission_v3.py
- simulation/models/double_nut_deployment_transmission_v3.xml
- simulation/results/double_nut_deployment_transmission_v3.csv
- simulation/results/double_nut_deployment_transmission_v3_summary.json
- simulation/results/double_nut_deployment_transmission_v3_states.npz
- assets/animations/double_nut_deployment_transmission_v3.mp4
- assets/renders/double_nut_deployment_transmission_v3_board.png

Dimensionnement :
- simulation/experiments/mechanical-design/size_double_nut_deployment_drive_v1.py
- simulation/results/double_nut_deployment_drive_sizing_v1.json
- simulation/results/double_nut_deployment_drive_sizing_v1.csv
- docs/mechanical/double-nut-deployment-drive-sizing-v1.md

## 8. Limites

La preuve dynamique utilise des rapports idéaux, pas de vraies dents planétaires ni de contact dent/courroie. Les bagues de guidage ne sont pas modélisées avec leur contact réel. Le pas de 5 mm, le diamètre moyen de 21 mm et le coefficient de frottement 0,12 sont des hypothèses. Le couple moteur résulte d'un modèle analytique de bras non chargés, avec frottements de pivot supposés.

La masse véhicule et la distribution de charge ne sont pas vérifiées. Le pivot reste à concevoir. Aucune sélection catalogue de la vis, des écrous, roulements, planétaire, courroie, moteur ou frein n'est validée. Aucune analyse de contraintes/fatigue, tolérances, thermique, usure ou essai physique n'est réalisée. La V3 reste une preuve de conception et non un dossier de fabrication.
