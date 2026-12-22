<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Plan 17 — transmission de déploiement V2

Date : 10 décembre 2026

## 1. Objectif

Concevoir et vérifier une première implantation du chemin de puissance entre le moteur de déploiement et les deux bras :

moteur brushless → réducteur planétaire → courroie synchrone → vis à filetage opposé → écrous mobiles → biellettes → bras.

Cette étape reprend la géométrie des bras et des écrous issue de Plan 17 V2. Elle ne modifie pas les modèles des quatre modules sous le véhicule.

## 2. Architecture proposée

| Étage | Proposition | Rapport |
|---|---|---:|
| Moteur | Brushless, axe X | 1:1 |
| Réducteur primaire | Planétaire, concept | 10:1 |
| Transmission secondaire | Courroie synchrone 5M, poulie 20 dents vers 40 dents | 2:1 |
| Transmission finale | Vis à double filetage opposé | Pas d'essai 10 mm/tr |
| Sortie | Deux écrous guidés, un de chaque côté | Déplacement opposé |

Rapport total idéal : 20:1 entre le rotor moteur et la vis.

Les références planétaire 10:1 et poulies 20T/40T sont des choix conceptuels, pas des composants fournisseurs sélectionnés.

## 3. Géométrie de la transmission

### Courroie et poulies

- Pas nominal de courroie : 5 mm.
- Poulie motrice : 20 dents, diamètre primitif 31,831 mm.
- Poulie menée : 40 dents, diamètre primitif 63,662 mm.
- Courroie proposée : 88 dents, longueur primitive 440 mm.
- Entraxe calculé par approximation de courroie ouverte : 144,121 mm.
- Largeur nominale représentée : 20 mm.

Le plan de courroie est déporté en X à 300 mm. La largeur représentée occupe X = 290 à 310 mm, soit 10 mm de jeu nominal par rapport à l'extrémité des rails à X = 280 mm. Le moteur et le réducteur restent dans la largeur générale de la base.

Cette correction évite l'intersection avec le rail latéral qui avait été repérée dans la première implantation V1.

### Vis, paliers et guidages

- Axe de vis : Y = 165 mm, Z = 90 mm.
- Journaux de vis représentés : Ø20 mm (hypothèse).
- Stations de palier représentées : X = -150, +150, +250 et +266 mm.
- Enveloppe extérieure des cartouches de palier : Ø47 mm (concept).
- Deux tiges de guidage : Ø16 mm, longueur 300 mm, centres Y = 135 et 185 mm, Z = 145 mm.
- Déplacement de chaque écrou : 53,546 mm.
- Course totale entre les deux centres d'écrous : 107,092 mm.

Les cartouches et guidages sont des enveloppes CAO. Les références de roulement, l'ajustement, la précharge, les portées, les épaulements, les écrous de blocage et la lubrification ne sont pas encore définis.

## 4. Audit d'encombrement CAO

Les 20 contrôles statiques passent dans le rapport V2.

| Vérification | Jeu calculé |
|---|---:|
| Courroie / extrémité du rail en X | 10 mm |
| Cartouche Ø47 / coin supérieur du rail | 2,749 mm |
| Chariot d'écrou / palier radial proche | 25 mm |
| Courroie / extrémités des tiges de guidage | 140 mm |
| Tiges de guidage / enveloppe haute de la courroie | 15,170 mm |
| Boîtiers d'écrous repliés, jeu entre faces | 28,908 mm |
| Moteur / dessus du plateau de base | 15 mm |

Les jeux sont issus d'un contrôle d'enveloppes simplifié. Le jeu de 2,749 mm au coin du rail et celui de 10 mm en bout de rail doivent être repris dans une analyse de tolérances et de déformations avant de figer les dimensions.

## 5. Preuve cinématique avec la chaîne complète

Un second modèle MuJoCo a été créé. L'actionneur commande le rotor moteur ; les deux rapports de réduction sont ensuite appliqués comme contraintes cinématiques idéales :

- vitesse de sortie du planétaire = vitesse rotor / 10 ;
- vitesse de la vis = vitesse de la poulie motrice / 2 ;
- chaque écrou suit le pas de vis avec un signe opposé.

La simulation atteint les résultats suivants :

| Grandeur | Résultat |
|---|---:|
| Rapport total nominal | 20:1 |
| Tours de vis pour la course d'écrous | 5,3546 |
| Tours moteur requis | 107,092 |
| Vitesse moyenne moteur pour une course en 5 s | 1 285 tr/min |
| Angle final du bras gauche | -89,756° |
| Angle final du bras droit | +89,756° |
| Erreur max. rapport planétaire | 0,007279 rad |
| Erreur max. rapport courroie | 0,0000168 rad |
| Erreur max. pas vis / écrous | 0,04387 mm |
| Erreur max. fermeture des biellettes | 0,000111 mm |
| Écart angulaire max. des bras | < 1e-12 degré |
| Jeu final entre faces des écrous | 28,917 mm |
| Couple pic de l'asservissement idéal | 28,30 N·m |

Les 10 contrôles cinématiques passent. Le rendu vidéo a été relu en entier : 197 images, 30 images/s, 1280 × 720, durée 6,567 s. Le contrôle de rendu passe également : 11 contrôles sur 11.

Le couple de 28,30 N·m est la sortie d'un asservissement idéal appliqué au rotor dans ce modèle. Il ne constitue pas le couple requis du moteur réel et ne doit pas être utilisé pour choisir un moteur.

## 6. Livrables

### CAO et audit

- cad/robot/builders/build_double_nut_deployment_transmission_v2.py
- cad/exports/robot/mechanisms/double-nut/double_nut_deployment_transmission_v2.gltf
- cad/reports/robot/double_nut_deployment_transmission_v2_report.json
- assets/renders/double_nut_deployment_transmission_v2.png
- assets/renders/double_nut_deployment_transmission_v2_top.png
- assets/renders/double_nut_deployment_transmission_v2_drive_detail.png
- assets/renders/double_nut_deployment_transmission_v2_board.png

### Simulation

- simulation/experiments/integration/simulate_double_nut_transmission_v2.py
- simulation/models/double_nut_deployment_transmission_v2.xml
- simulation/results/double_nut_deployment_transmission_v2.csv
- simulation/results/double_nut_deployment_transmission_v2_summary.json
- simulation/results/double_nut_deployment_transmission_v2_states.npz
- assets/animations/double_nut_deployment_transmission_v2.mp4
- assets/renders/double_nut_deployment_transmission_v2_board.png

## 7. Limites

La preuve dynamique n'utilise pas de maillage de dents réel et ne simule pas la déformation de courroie. Les rapports planétaire et courroie sont imposés par des contraintes idéales. Les pertes, le jeu, l'allongement, la tension de courroie, la friction de vis, le rendement et les comportements transitoires du moteur ne sont pas modélisés.

Les guidages sont présents dans la CAO mais restent des corps visuels simplifiés dans cette preuve ; le contact réel des bagues et tiges n'est pas simulé. Le pas de 10 mm/tr est une hypothèse de test. Le modèle couvre une seule paire de bras et n'est pas encore intégré au véhicule complet.

Aucun dimensionnement couple/puissance, effort axial, torsion d'arbre, résistance des dents, tension de courroie, durée de vie de roulement, fatigue, thermique, vibrations ou validation physique n'est réalisé.

## 8. Suite technique

1. Sélectionner la vis à filets opposés et confirmer pas, diamètre, profil, longueur filetée et extrémités usinées.
2. Sélectionner les roulements et définir le palier fixe/flottant.
3. Calculer l'effort axial des écrous à partir des forces et frottements réellement attendus sur les bras.
4. Dimensionner le moteur, le planétaire, la courroie, les poulies, l'arbre et le support.
5. Ajouter les contacts/contraintes de guidage et une représentation dynamique plus réaliste de la courroie.
6. Répéter les contrôles avec tolérances, puis intégrer quatre ensembles synchronisés dans le modèle véhicule.

Aucun commit ni push n'a été effectué.
