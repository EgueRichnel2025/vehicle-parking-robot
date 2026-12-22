<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Dimensionnement préliminaire — vis double écrou et pivot de déploiement

Date : 10 décembre 2026

## 1. Périmètre

Ce calcul dimensionne le système de déploiement des bras du Plan 17 V2 en considérant que les bras tournent avant la prise de charge du véhicule et après son dépôt au sol. La vis double écrou n'est donc pas destinée à porter les charges verticales de levage pendant le transport.

Les fichiers sources sont les hypothèses actuelles de charge roue, la géométrie de la liaison double écrou V2 et la géométrie de transmission V2. Toutes les valeurs restent préliminaires.

## 2. Charge verticale portée par le pivot

Le scénario de calcul existant utilise :
- véhicule : 1 600 kg (hypothèse, non vérifiée) ;
- répartition statique avant/arrière : 60/40 ;
- facteur dynamique : 1,50 ;
- déséquilibre entre les deux bras d'une roue : 60 % de la charge roue sur le bras le plus chargé.

Le bras dimensionnant supporte donc 4 237,92 N. Avec la portée de console existante de 668 mm, le moment de flexion à la racine vaut :

M = 4 237,92 × 0,668 = 2 830,93 N·m.

Un facteur additionnel de 1,30 a été appliqué pour obtenir un objectif d'étude de 5,51 kN vertical et 3,68 kN·m de moment au pivot.

### Effet de l'écartement de deux paliers radiaux

Si un pivot à axe vertical est tenu par deux paliers radiaux séparés verticalement, le couple de réaction simplifié vaut F = M / h.

| Écartement vertical h | Réaction radiale par palier, moment nominal | Avec facteur additionnel 1,30 |
|---:|---:|---:|
| 50 mm | 56,62 kN | 73,60 kN |
| 80 mm | 35,39 kN | 46,00 kN |
| 100 mm | 28,31 kN | 36,80 kN |
| 120 mm | 23,59 kN | 30,67 kN |

Ce résultat montre que le pivot ne peut pas être défini par un petit axe monté dans un seul palier radial. Il faudra soit un support à deux paliers radiaux suffisamment espacés et un palier de butée, soit un roulement de type moment/croisé dimensionné à partir des charges combinées. L'interface de fixation au châssis devra transmettre le moment de 3,68 kN·m dans le cas d'étude.

Le diamètre extérieur de 47 mm utilisé dans la CAO V2 concerne les cartouches de palier de la vis de déploiement ; ce n'est pas une sélection de roulement de pivot.

## 3. Masse et inertie des bras pendant le déploiement à vide

La CAO de déploiement représente un bras principal de 70 × 32 × 300 mm et un bras télescopique de 62 × 27 × 428 mm. À titre conservateur, la masse a été calculée comme si ces enveloppes étaient pleines en acier de densité 7 850 kg/m³ :

| Élément | Masse estimée |
|---|---:|
| Bras principal plein | 5,28 kg |
| Télescopique plein | 5,62 kg |
| Total des deux poutres par bras | 10,90 kg |
| Inertie de rotation, avec 15 % pour les accessoires | 1,389 kg·m² |

Ces valeurs surestiment vraisemblablement une construction tubulaire, mais ne remplacent pas une nomenclature CAO avec épaisseurs, évidements, matière et masses de composants.

Le déploiement modélisé est une rotation de 90° avec un profil quintique de 10 secondes, vitesse et accélération nulles au départ et à l'arrivée. Le couple de frottement au pivot est inconnu ; une sensibilité à 0,10, 0,25 et 0,50 N·m par pivot a été calculée.

Le rapport de transmission de la liaison varie avec l'angle : le Jacobien coulisseau/bras descend jusqu'à environ 0,974 mm/rad près de la position de butée. Cette zone contrôle l'effort axial des écrous. Le mécanisme doit être équipé de butées définies et de capteurs de fin de course ; il ne faut pas commander le coulissement à travers une butée rigide.

## 4. Comparaison de deux vis

L'efficacité théorique du filet est calculée avec :
- diamètre moyen supposé : 21 mm ;
- coefficient de frottement supposé : 0,12 ;
- demi-angle de filet : 15° ;
- rendement planétaire : 0,80 ;
- rendement courroie : 0,95 ;
- coefficient de couple de palier : 1,15 ;
- facteur de sécurité de 2 sur le couple de déploiement à vide.

| Option | Pas/avance | Réduction totale | Déploiement |
|---|---:|---:|---:|
| Concept V2 initial | 10 mm/tr | 20:1 | 5 s |
| Option préférée provisoire | 5 mm/tr, type TR24×5 | 20:1 | 10 s |

### Résultat au cas de frottement pivot 0,50 N·m par bras

| Mesure | 10 mm / 20:1 / 5 s | 5 mm / 20:1 / 10 s |
|---|---:|---:|
| Angle d'avance | 8,619° | 4,334° |
| Angle de frottement | 7,082° | 7,082° |
| Rendement filet estimé | 0,539 | 0,375 |
| Auto-freinage théorique sous μ=0,12 | Non | Oui |
| Force de conception par écrou (facteur 2 inclus) | 1,338 kN | 1,074 kN |
| Couple de conception à la vis (deux écrous) | 9,085 N·m | 5,235 N·m |
| Couple moteur de conception | 0,598 N·m | 0,344 N·m |
| Couple RMS moteur sur le mouvement | 0,196 N·m | 0,108 N·m |
| Vitesse moyenne moteur | 1 285 tr/min | 1 285 tr/min |
| Vitesse maximale de trajectoire | 3 069 tr/min | 3 069 tr/min |
| Puissance mécanique maximale calculée | 4,71 W | 2,49 W |

La vis à avance 5 mm est préférée comme base de conception : elle conserve la transmission 20:1 et la vitesse moteur du concept V2 en prenant 10 secondes pour le déploiement. Sous le coefficient de frottement supposé, l'angle d'avance est inférieur à l'angle de frottement. Cela ne garantit pas l'auto-freinage en service : la lubrification, l'usure, les vibrations et les tolérances peuvent modifier le comportement.

La vis devra donc rester accompagnée d'un frein moteur à manque de courant et de verrous mécaniques positifs en position déployée et repliée. Le verrou déployé doit porter les efforts de service ; les filets de vis et les biellettes ne doivent pas devenir le chemin principal de la charge verticale du véhicule.

## 5. Enveloppe moteur provisoire

Dans le cas de sensibilité le plus défavorable retenu (0,50 N·m de frottement par pivot, facteur de sécurité 2), le calcul donne un couple moteur de conception de 0,344 N·m, un couple RMS de 0,108 N·m et une vitesse maximale de trajectoire de 3 069 tr/min.

Une enveloppe de recherche de moteur servo brushless pourrait être :
- vitesse nominale au moins 4 000 tr/min ;
- couple nominal au moins 0,35 N·m ;
- couple de pointe au moins 1,0 N·m ;
- puissance nominale de l'ordre de 150 W ;
- frein à manque de courant intégré ou accouplé.

Ceci n'est pas une sélection de référence commerciale. Il faut vérifier le profil couple-vitesse du moteur, le couple de pointe admissible pendant 10 s, l'inertie rotor, l'échauffement en cycle réel, la compatibilité du frein et les rendements réels du réducteur.

## 6. Interverrouillage d'utilisation obligatoire

L'automate doit interdire :
1. le déploiement si une charge verticale est détectée sur les bras ;
2. la levée tant que les deux bras de chaque module ne confirment pas leur position déployée et leur verrouillage ;
3. la rétraction tant que la voiture ne repose pas intégralement sur ses pneus et que les contacts rouleaux-pneus ne sont pas relâchés ;
4. le retrait du robot tant que les bras ne sont pas en position repliée confirmée.

La vis ne doit jamais être utilisée comme frein de stationnement du bras ni comme verrou structurel.

## 7. Livrables de calcul

- simulation/experiments/mechanical-design/size_double_nut_deployment_drive_v1.py
- simulation/results/double_nut_deployment_drive_sizing_v1.json
- simulation/results/double_nut_deployment_drive_sizing_v1.csv

## 8. Limites

Les 1 600 kg, 60/40 de répartition, 1,5 de facteur dynamique et 60 % de déséquilibre sont des hypothèses préexistantes, pas des données vérifiées du véhicule final. Les masses utilisent des sections pleines ; les frottements de pivot sont supposés ; la vis est assimilée à un filet trapézoïdal simplifié. La charge réelle au pivot dépendra de la géométrie de fixation, de la flexibilité du châssis, des chocs, des efforts latéraux et du comportement du télescopique.

Aucun roulement, vis, moteur, frein, réducteur, courroie, fixation, matériau réel ou fournisseur n'est validé. Aucune analyse par éléments finis, fatigue, flambement, durée de vie, thermique, tolérances, essais physiques ou validation réglementaire n'est incluse.
