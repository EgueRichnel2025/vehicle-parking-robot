<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Plan 17 — pivot structurel à couronne de rouleaux croisés V1

Date : 10 décembre 2026

## 1. Objet

Cette étude remplace l'idée initiale d'un simple axe vertical monté dans deux petits paliers radiaux par une couronne de rouleaux croisés à faible hauteur. Une seule couronne peut reprendre des efforts radiaux, axiaux et un moment de renversement. Le pivot doit transmettre les efforts du bras vers le châssis sans faire passer le moment de levage dans la vis double écrou de déploiement.

L'assemblage CAD est conceptuel et le calcul est une vérification préliminaire de charge, pas une sélection constructeur approuvée.

## 2. Cas de charge repris du dimensionnement du véhicule

Hypothèses existantes :
- masse véhicule : 1 600 kg, non vérifiée ;
- répartition statique avant/arrière : 60/40 ;
- facteur dynamique : 1,50 ;
- déséquilibre de charge entre les bras d'une roue : 60 % sur le bras dimensionnant ;
- portée de bras : 668 mm ;
- facteur additionnel de dimensionnement du pivot : 1,30.

Résultat :
- charge verticale de conception par bras : 4 237,92 N ;
- moment nominal à la racine : 2 830,93 N·m ;
- effort axial d'étude au pivot après facteur 1,30 : 5,509 kN ;
- moment de renversement d'étude après facteur 1,30 : 3,680 kN·m.

La charge radiale horizontale réelle n'est pas encore déterminée. Une sensibilité Fr = 0 / 5 / 10 kN est calculée, 5 kN étant le cas de référence de comparaison et non une valeur mesurée.

## 3. Candidat constructeur étudié : THK RB20035H

Le catalogue THK RB-H décrit les modèles RB comme des couronnes à rouleaux croisés adaptées à une bague intérieure tournante. Le modèle RB20035H présente les caractéristiques catalogue suivantes :

| Paramètre | Valeur |
|---|---:|
| Alésage d | 200 mm |
| Diamètre extérieur D | 295 mm |
| Diamètre du cercle de rouleaux dp | 247,7 mm |
| Largeur B | 35 mm |
| Charge dynamique de base C | 175 kN |
| Charge statique de base C0 | 296 kN |
| Masse | 9,82 kg |

Le principe d'architecture retenu est donc : bague intérieure reliée au moyeu/bras tournant, bague extérieure maintenue dans un logement fixe et serrée par un dispositif de retenue adapté au modèle RB-H.

La bague extérieure RB-H est de construction séparable. Son logement et son dispositif de serrage doivent être conçus selon les préconisations THK ; ils ne sont pas encore finalisés.

## 4. Vérification des charges combinées selon THK

Pour le cas statique, le catalogue donne :

P0 = X0 × (Fr + 2M/dp) + Y0 × Fa

avec X0 = 1 et Y0 = 0,44.

Pour le cas dynamique :
Pc = X × (Fr + 2M/dp) + Y × Fa

et, dans notre cas, Fa/(Fr + 2M/dp) est inférieur à 1,5, donc X = 1 et Y = 0,45.

Le moment statique admissible catalogue se calcule par :
M0 = C0 × (dp/2) × 10^-3.

### Sensibilité au chargement radial

| Fr hypothétique | P0 équivalent | C0/P0 | C0/P0 ≥ 7 |
|---:|---:|---:|---|
| 0 kN | 32,14 kN | 9,21 | Oui |
| 5 kN | 37,14 kN | 7,97 | Oui |
| 10 kN | 42,14 kN | 7,02 | Oui, de justesse |

Le moment statique admissible M0 calculé vaut 36,66 kN·m, soit environ 9,96 fois le moment d'étude de 3,680 kN·m.

Dans le cas de référence Fr = 5 kN :
- charge dynamique équivalente Pc : 37,19 kN ;
- rapport C/Pc : 4,71 ;
- facteur statique C0/P0 : 7,97.

THK indique des limites statiques minimales de l'ordre de 1 à 2 pour une charge normale et de 2 à 3 pour un choc, et recommande un facteur de 7 ou plus pour de meilleures performances de durée de vie. Cette étude vise ce seuil de 7. La sensibilité à 10 kN radiaux donne 7,02 : elle laisse peu de marge supplémentaire et ne remplace pas le vrai cas de charge latérale.

Le calcul de durée de vie n'est volontairement pas conclu : le pivot effectue un mouvement oscillant de faible fréquence et reste chargé en position. THK avertit que les applications à mouvement de va-et-vient et faible vitesse peuvent nécessiter une étude de lubrification spécifique ; les conditions de fretting et le cycle réel doivent être discutés avec le fournisseur.

## 5. Vérification préliminaire du col de moyeu

Une section circulaire pleine de 80 mm de diamètre a été utilisée pour un premier contrôle de flexion sous 3,680 kN·m :
- module de section : 50 265 mm³ ;
- contrainte nominale calculée : 73,2 MPa ;
- limite d'élasticité supposée S355 : 355 MPa ;
- rapport nominal limite/contrainte : 4,85.

Ce n'est qu'un écran de calcul. Le col réel du moyeu, la transition vers la bride, les concentrations de contrainte, les boulons, la fatigue et la déformation de la bride ne sont pas calculés.

## 6. Architecture représentée

Le modèle CAD montre :
1. une bride annulaire de support de 350 mm de diamètre extérieur et 20 mm d'épaisseur ;
2. la couronne RB20035H, 295 × 35 mm ;
3. une bague intérieure tournante reliée à un moyeu creux ;
4. un sabot de bras et une courte représentation du bras télescopique ;
5. un dispositif de retenue de la bague extérieure ;
6. des nervures de liaison conceptuelles vers le châssis ;
7. un verrou de position déployée/repliée représenté comme interverrouillage de position uniquement.

La pile verticale théorique est de 20 + 35 + 20 = 75 mm, à comparer à la hauteur de référence du robot de 90 mm. Cela laisse 15 mm de marge nominale, avant de tenir compte des vis, capteurs, tolérances, jeux et déformations. La représentation CAD a été corrigée pour respecter cette pile de 75 mm.

Le chemin de charge recherché est : bras → moyeu et bague intérieure → rouleaux croisés → bague extérieure → retenue et bride circulaire → longerons/traverses renforcés du châssis.

Le pion de verrouillage n'est pas dimensionné pour reprendre la charge verticale ni le moment de renversement. Il ne sert qu'à bloquer l'angle de déploiement autour de l'axe vertical. Le mécanisme double écrou ne doit actionner le bras qu'à vide.

## 7. Problème d'encombrement identifié

Le pivot V2 reste au point (X=220, Y=168) dans une base de 620 × 384 mm. Avec une bride circulaire de 350 mm :
- dépassement au-delà de la demi-longueur du châssis en X : 85 mm ;
- dépassement au-delà du bord extérieur en Y : 151 mm ;
- le flasque ne peut donc pas être intégralement soutenu par le châssis actuel.

C'est un blocage d'intégration réel. Il faut soit redessiner le châssis et ses traverses pour supporter toute la bride, soit déplacer le pivot et réétudier la portée et la cinématique des bras. Une simple plaque en porte-à-faux n'est pas une solution acceptable pour le moment de calcul.

## 8. Comparaison de quelques candidats THK RB-H

À Fr = 5 kN et avec le même Fa et M :

| Modèle | OD | dp | C0 | P0 | Facteur statique |
|---|---:|---:|---:|---:|---:|
| RB20030H | 280 mm | 240 mm | 229 kN | 38,09 kN | 6,01 |
| RB20035H | 295 mm | 247,7 mm | 296 kN | 37,14 kN | 7,97 |
| RB25030H | 330 mm | 287,5 mm | 283 kN | 33,03 kN | 8,57 |
| RB25040H | 355 mm | 300,7 mm | 403 kN | 31,90 kN | 12,63 |

RB20035H est retenu comme candidat de travail pour minimiser le diamètre tout en dépassant le seuil statique 7 au cas Fr=5 kN. RB25030H est une alternative de plus grand diamètre avec un facteur statique supérieur dans cette sensibilité. Aucun des deux n'est approuvé pour l'achat ou la fabrication.

## 9. Livrables

- cad/robot/builders/build_arm_pivot_crossroller_v1.py
- cad/exports/robot/mechanisms/arm-pivots/arm_pivot_crossroller_v1.gltf
- cad/reports/robot/arm_pivot_crossroller_v1_report.json
- assets/renders/arm_pivot_crossroller_v1.png
- assets/renders/arm_pivot_crossroller_v1_top.png
- assets/renders/arm_pivot_crossroller_v1_board.png
- simulation/results/arm_pivot_crossroller_v1_load_cases.csv

## 10. Limites et prochaines tâches

Avant l'intégration :
1. choisir l'emplacement final du pivot et résoudre le dépassement actuel de la bride ;
2. obtenir de THK la sélection et les limites d'utilisation applicables au mouvement oscillant et aux efforts combinés ;
3. définir le maintien complet de la bague extérieure RB-H, le serrage de la bague intérieure, le faux-rond, la planéité et la rigidité de la bride ;
4. calculer le groupe de boulons, les soudures, les nervures, les longerons et les traverses ;
5. réaliser un calcul de fatigue/oscillation et valider la lubrification ;
6. vérifier le verrou de position et les capteurs de fin de course ;
7. intégrer les quatre ensembles dans la simulation complète et vérifier l'encombrement sous le véhicule.

Aucune validation par éléments finis, durée de vie, fatigue, tolérances, montage, essai physique ou validation réglementaire n'est couverte par cette version.
