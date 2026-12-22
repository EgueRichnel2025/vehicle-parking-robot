# TR24×5 — Pré-dimensionnement des renvois d'angle coniques droits

**Statut : étude géométrique et criblage Lewis uniquement. Aucun engrenage n'est sélectionné ni libéré pour fabrication.**

## Architecture étudiée
Le module CAO précédent représente deux renvois d'angle latéraux à axes perpendiculaires. Cette étude conserve provisoirement des engrenages coniques droits à dentures égales (rapport 1:1), avec un couple de calcul de 3,423 N·m par vis. Cette valeur provient du scénario analytique défavorable précédent et reste non vérifiée.

## Candidat illustratif m=2,5 ; z=20/20
- Diamètre primitif : 50 mm sur chaque roue.
- Angle de cône primitif : 45° par roue.
- Distance conique : 35,36 mm.
- Largeur de denture de criblage : 10 mm (inférieure à la limite géométrique indicative distance conique / 3).
- Effort tangentiel : environ 136,9 N.
- Composantes radiale et axiale : environ 35,2 N chacune, pour un angle de pression supposé de 20°.
- Effort résultant au contact : environ 145,7 N.
- Contrainte nominale de flexion Lewis simplifiée : environ 50,5 MPa ; environ 75,8 MPa à 1,5 fois le couple.

Ces valeurs sont des efforts de denture idéalisés. Elles ne sont pas des charges de palier : celles-ci exigent la géométrie des arbres, l'entraxe des paliers et le porte-à-faux des roues.

## Comparaison
Le script balaie 10 couples module/nombre de dents et trois niveaux de couple (1×, 1,5× et 2×). Les tableaux JSON et CSV sont dans simulation/results/tr24x5_bevel_gear_stage_v1/.

## Ce qu'il reste à fermer
1. Choisir le rapport global et le sens de rotation requis, puis confirmer la topologie exacte du renvoi central et des deux renvois latéraux.
2. Définir l'implantation des paliers et les portées d'arbres pour calculer leurs réactions.
3. Vérifier flexion et contact selon ISO 10300 ou AGMA avec matériaux, traitements, qualité, durée de vie, lubrification et facteurs de service définis.
4. Vérifier jeu, contact de denture, tolérances de montage, rendement et échauffement.
5. Réconcilier le couple de vis analytique avec le modèle MuJoCo avant tout choix de motoréducteur.

## Limites
Le facteur Lewis utilisé est une approximation de flexion à la racine. Cette étude ne calcule ni pression de contact/pitting, ni grippage, ni fatigue, ni durée de vie, ni réactions et durée de vie des paliers. Le module et le nombre de dents proposés sont des candidats de CAO, pas des composants validés. Aucune capacité de levage réelle n'est établie par cette étude.

## Mise à jour — architecture de réduction 20/47

La comparaison des topologies de réduction montre qu'un couple 20/47 central unique concentre le couple des deux vis dans une seule denture (Lewis ≈216 MPa au scénario analytique), alors que deux couples latéraux identiques répartissent chaque branche (Lewis ≈100 MPa par couple) en conservant le renvoi central 20/20. La prochaine scène CAO explorera donc les deux réductions latérales 20/47 en module 1,5 et largeur de face 8 mm, rapport réel 2,35:1. Voir `tr24x5-bevel-ratio-architecture-screen-v1.md`. La géométrie et Lewis restent des criblages, pas une cotation de fabrication.
