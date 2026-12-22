<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Audit géométrique de la transmission des deux vis de levage — V1

Date : 10 décembre 2026
Périmètre : module de levage d'une roue, générateur `cad/robot/builders/build_tire_lift_mechanism_v1.py`.

## Défaut identifié

L'ancienne barre transversale était centrée à `y = côté × 455 mm`, avec une longueur de 310 mm sur X. Elle couvrait donc `x = ±155 mm` autour de l'essieu, alors que les deux vis TR24×5 sont situées à `x = ±220 mm`. Elle était trop courte de 65 mm à chaque extrémité. En outre, les extrémités intérieures des vis se trouvent à environ `|y| = 511,385 mm`, soit un décalage de 56,385 mm par rapport à l'ancien arbre. La liaison n'était donc pas géométriquement réalisée.

## Géométrie corrigée

La course verticale nominale reste de 40 mm avec une cale inclinée de 8° :

`L_cale = 40 / tan(8°) = 284,615 mm`.

Les nouvelles lignes d'axes sont :

| Élément | Axe | Position / étendue |
|---|---|---|
| Arbre de sortie du réducteur | Y | centre X=0, Z=12 mm ; liaison depuis le coupleur à |y|=330 mm |
| Arbre longitudinal | Y | X=0, Z=12 mm ; de |y|=330 à 511,385 mm |
| Renvoi central | Y vers X | centre X=0, |y|=511,385 mm, Z=12 mm |
| Arbre transversal de synchronisation | X | centre |y|=511,385 mm, Z=12 mm ; longueur 440 mm, de X=-220 à +220 mm |
| Renvois aux vis | X vers Y | centres X=±220 mm, |y|=511,385 mm, Z=12 mm |
| Vis de levage | Y | chacune commence à son renvoi intérieur et se prolonge vers le pneu |

Des enveloppes de carter de renvoi d'angle de 56 × 56 × 24 mm matérialisent le renvoi central et les deux renvois d'extrémité. L'axe transversal rejoint ainsi les deux axes de vis au niveau de leurs extrémités intérieures. Le moteur, le réducteur et le coupleur ont été abaissés dans le modèle afin d'aligner les arbres de transmission sur Z=12 mm.

## Vérifications exécutées

- Compilation Python du générateur : réussie.
- Régénération des vues stowed/deployed/raised, GLTF des modules et assemblage véhicule : terminée avec code de sortie 0.
- Audit numérique de la géométrie des lignes d'axes : `PASS`.
- L'audit confirme la portée X de ±220 mm, l'alignement Y des extrémités intérieures à 511,385 mm et l'alignement nominal Z à 12 mm.

## Limites restantes

Cette correction ferme les écarts géométriques des axes dans le modèle CAO ; elle ne valide pas le dimensionnement d'une transmission réelle. Les dents des engrenages coniques, nombres de dents, rapport, jeu, lubrification, roulements, rigidité torsionnelle, couple admissible et synchronisation sous charge ne sont pas modélisés. Les carters de renvoi sont des enveloppes conceptuelles. Il faut encore réaliser le dimensionnement des engrenages et des paliers, puis effectuer une simulation dynamique avec les deux vis couplées.

Le couple de 3,42 N·m/vis publié par le calcul préliminaire de ce générateur reste une estimation non validée et n'est pas réconcilié avec l'estimation MuJoCo v3 d'environ 0,699 N·m/vis dans son propre périmètre. Aucune sélection finale de moteur ou de réducteur ne doit s'appuyer sur ces valeurs avant rapprochement des hypothèses et pertes.


## Vue d'inspection sans pneu

Le générateur crée aussi `cad/exports/robot/mechanisms/wheel-lift/wheel_lift_transmission_inspection_v1.gltf` et `assets/renders/wheel_lift_transmission_inspection_v1.png`. Cette variante masque uniquement le pneu de référence ; elle conserve la base, les deux bras, les vis, les arbres, les coupleurs et les enveloppes des renvois. Elle est accessible depuis le visualiseur avec `wheel-lift-transmission-inspection`. Elle facilite l'inspection visuelle, mais ne représente pas les dents d'engrenages internes.

## Reprise des liaisons aux extrémités — 10 décembre 2026

### Bras télescopiques et berceau de rouleaux

Le contrôle visuel des captures du 13:15 a révélé un espace d'environ 98 mm entre l'extrémité des bras télescopiques et le centre du berceau de rouleaux. La géométrie est corrigée :

- bras principal : Y=128 à 428 mm ;
- extension télescopique : Y=328 à 796 mm, soit 100 mm de recouvrement nominal avec le bras principal ;
- chape terminale : centrée à Y=780 mm, longueur 64 mm, elle englobe le centre du berceau à Y=796 mm ;
- deux rails du berceau à X relatif ±40 mm ; une traverse terminale relie les rails ;
- chaque extrémité de rouleau reçoit un pont de palier relié aux deux rails par des montants verticaux.

### Guidage vertical

Dans la version précédente, les tiges de guidage et leurs bagues étaient déplacées ensemble de 40 mm, ce qui ne créait aucun mouvement relatif de coulissement. Désormais les tiges sont fixes (centre Z=50 mm, longueur 100 mm) et seules les bagues se déplacent : centre Z=18 mm en position basse, Z=58 mm en position haute. La course relative est 40 mm.

### Arbre transversal

La portée de l'arbre passe à 496 mm (X=-248 à +248 mm) afin de traverser les carters de renvoi de 56 mm centrés sur les axes de vis à X=±220 mm. Des colliers d'entrée coaxiaux rendent les interfaces vis/carter plus lisibles. Les engrenages coniques internes restent des enveloppes conceptuelles.

### Vérifications et vue éclatée

L'audit paramétrique intégré passe 15/15 contrôles de position et de recouvrement. La vue éclatée dédiée est disponible dans `cad/exports/robot/mechanisms/wheel-lift/wheel_lift_module_exploded_v1.gltf` et `assets/renders/wheel_lift_module_exploded_v1.png`, avec six groupes numérotés : châssis/traction, bras télescopiques, cassettes de levage, transmission, motoréducteur/coupleur, arrêts/verrouillage. Le modèle éclaté déplace volontairement les composants pour les identifier ; ce n'est pas une position d'assemblage ni une preuve de fonctionnement.

Limite : les 15 contrôles sont des assertions de géométrie/recouvrement, et non une analyse de collisions complète, une vérification structurelle, un calcul d'engrenages ou une simulation cinématique. Les résistances des chapes, supports de paliers, montants, tiges de guidage et l'extension télescopique doivent encore être dimensionnées.
